"""Runs one local transform and returns the XML for Maltego. Imported only after settings.apply_env()."""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

from .. import config
from ..client import TracedClient, TracedError, _ReuseCache
from ..plate import VALUE_KINDS, Edge, Node, Plate, details_html, entity_value, link_label, maltego_type, parse, picture, record_fields, subtitle
from . import settings as st
from .catalog import VALUE_PROP, WHAT, Transform, transforms
from .xmlout import Response, error_xml

PIVOTS_PROP = "pivots"
SEARCH_PROP = "search"
NODE_PROP = "node"
LEVEL_PROP = "level"


#: a lock older than this is left over from a transform that was killed: taken over
LOCK_STALE_S = 120.0


class _FileLock:
    """A lock shared by every process on this computer (each local transform is a process of its
    own): a file created exclusively, removed on release. Works on Windows, macOS and Linux."""

    def __init__(self, path: Path, stale_s: float = LOCK_STALE_S) -> None:
        self.path = path
        self.stale = stale_s
        self.held = False

    def _try(self) -> bool:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return True
        except FileExistsError:
            try:
                if time.time() - self.path.stat().st_mtime > self.stale:
                    self.path.unlink()
            except OSError:
                pass
            return False
        except OSError:
            return True  # the folder can't be written: go on without the lock rather than fail

    def acquire(self) -> None:
        deadline = time.monotonic() + self.stale + 5
        while not self._try():
            if time.monotonic() > deadline:
                return
            time.sleep(0.05)
        self.held = True

    async def acquire_async(self) -> None:
        deadline = time.monotonic() + self.stale + 5
        while not self._try():
            if time.monotonic() > deadline:
                return
            await asyncio.sleep(0.2)
        self.held = True

    def release(self) -> None:
        if self.held:
            self.held = False
            try:
                self.path.unlink()
            except OSError:
                pass

    def __enter__(self) -> "_FileLock":
        self.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()

    async def __aenter__(self) -> "_FileLock":
        await self.acquire_async()
        return self

    async def __aexit__(self, *_exc: object) -> None:
        self.release()


class FileCache(_ReuseCache):
    """The free re-run memory, kept in a file: each local transform is a new process, and several
    run at once (a machine, or a transform on several entities). Every read goes to the file, every
    write merges with it under a lock and replaces it in one step, and one process at a time may
    start the search for a given value (the others then find it and read it, free).
    Keeps only hashes of (key, value, sources) and search ids, never the key or the value."""

    def __init__(self, path: Path, ttl_s: float):
        super().__init__(ttl_s, max_items=2000)
        self.path = path
        self._locks_dir = path.parent / "locks"

    def _read(self) -> dict[str, tuple[str, float]]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            now = time.time()
            return {k: (str(v[0]), float(v[1])) for k, v in raw.items() if now - float(v[1]) <= self.ttl}
        except (OSError, ValueError, TypeError, IndexError, AttributeError, KeyError):
            return {}

    def get(self, k: str) -> Optional[str]:
        hit = self._read().get(k)
        return hit[0] if hit else None

    def _update(self, change) -> None:
        with _FileLock(self._locks_dir / "reuse.lock", stale_s=10):
            items = self._read()
            change(items)
            if len(items) > self.max:
                for old in sorted(items, key=lambda x: items[x][1])[: len(items) - self.max]:
                    items.pop(old, None)
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.tmp")
                tmp.write_text(json.dumps({x: list(v) for x, v in items.items()}), encoding="utf-8")
                os.replace(tmp, self.path)
            except OSError:
                pass

    def put(self, k: str, search_id: str) -> None:
        self._update(lambda items: items.__setitem__(k, (search_id, time.time())))

    def forget(self, k: str) -> None:
        self._update(lambda items: items.pop(k, None))

    def lock(self, k: str) -> _FileLock:  # type: ignore[override]
        # one process at a time starts the search of this value: two quick runs must not both pay
        return _FileLock(self._locks_dir / f"{k[:32]}.lock")


def encode_pivots(values: list[Node]) -> str:
    """A source's values (kind, value, records), kept hidden on its entity for To Contents."""
    raw = json.dumps([[n.kind, n.label, n.records] for n in values], separators=(",", ":"), ensure_ascii=False)
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_pivots(text: str) -> list[Node]:
    try:
        raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)).decode()
        out = []
        for i, x in enumerate(json.loads(raw)):
            if isinstance(x, list) and len(x) >= 2 and x[0] in VALUE_KINDS and isinstance(x[1], str):
                out.append(Node(i + 1, "", x[0], x[1], int(x[2]) if len(x) > 2 and isinstance(x[2], int) else 0))
        return out
    except (ValueError, TypeError):
        return []


def _source(res: Response, plate: Plate, src: Node, report: str, search_id: str, parent: Optional[Node] = None) -> None:
    """A source as on the plate: its name, picture, records, and the values found in it."""
    suffix = maltego_type(src.kind, src.label, config.NS).split(".")[-1]
    # one level per local run: a source deep search reached through a value hangs off the search too
    edge = (plate.edge(parent.index, src.index) if parent else plate.edge(0, src.index)) or Edge(0, src.index, weak=src.linked)
    value = entity_value(src, plate)
    e = res.add(f"{config.NS}.{suffix}", value, link_label=link_label(edge, src))
    e.link_style = 1 if edge.weak else 0
    e.prop(VALUE_PROP[suffix], VALUE_PROP[suffix], value)
    if parent is not None:
        # a profile / record / machine: the full graph machine draws the values of these
        e.prop(LEVEL_PROP, "Level", "record")
    e.prop("kind", "Kind", subtitle(src))
    if src.records:
        e.prop("records", "Records", src.records)
    if src.site:
        e.prop("site", "Site", src.site)
    for name, display, value in record_fields(src, plate, report):
        e.prop(name, display, value)
    values = plate.values_of(src)
    if values:
        e.prop(PIVOTS_PROP, "Contents", encode_pivots(values))
    if plate.children_of(src):
        # its profiles / records / machines: To Contents reads them from the site's graph (free)
        e.prop(SEARCH_PROP, "Search", search_id).prop(NODE_PROP, "Node", src.id)
    e.icon_url = picture(src, plate)
    e.details = details_html(src, plate, report)


def _t_title(t: Transform) -> str:
    return WHAT[t.what][1]


class Settled:
    """When a local run stops waiting, like the plate shows results as they come: once the fast
    sources (breaches, stealer logs) are done and nothing new came for LOCAL_QUIET seconds, or after
    LOCAL_WAIT seconds. The online checks go on on the site; running the transform again reads
    the same search (free) and draws what they found since."""

    def __init__(self, now=time.monotonic) -> None:
        self.now = now
        self.start = now()
        self.count = -1
        self.changed = self.start

    def __call__(self, search: dict[str, Any]) -> bool:
        t = self.now()
        n = len(search.get("records") or [])
        if n != self.count:
            self.count, self.changed = n, t
        if t - self.start >= config.LOCAL_WAIT:
            return True
        prog = search.get("progress")
        fast_done = not isinstance(prog, dict) or all(
            isinstance(v, dict) and v.get("status") in ("done", "error") for k, v in prog.items() if k != "modules"
        )
        return fast_done and n > 0 and t - self.changed >= config.LOCAL_QUIET


def _credits_left(me: dict[str, Any]) -> Optional[str]:
    sub = me.get("subscription")
    if isinstance(sub, dict) and sub.get("active"):
        rem = sub.get("remainingToday")
        return "unlimited" if rem is None else f"{rem} today ({sub.get('plan') or 'plan'})"
    credits = me.get("credits")
    return str(credits) if isinstance(credits, (int, float)) else None


async def _search(t: Transform, value: str, data: dict[str, Any], client: Optional[TracedClient] = None) -> Response:
    res = Response()
    sources, _title, wait = WHAT[t.what]
    wait_s = config.WAIT_ONLINE if wait == "online" else config.WAIT_FAST
    cache = FileCache(st.brand_dir(config.NS) / "reuse.json", config.REUSE_HOURS * 3600)
    api = client or TracedClient(str(data.get("key") or ""), cache=cache)
    outcome = await api.search(t.search_type, value, sources, wait_s=wait_s, note=res.inform, enough=Settled())
    search = outcome.search
    charged = search.get("creditsCharged")
    if outcome.reused:
        res.inform("Read your earlier search of this value again: no new charge.")
    elif isinstance(charged, (int, float)):
        res.inform(f"Credits charged: {charged:g}")
    if search.get("status") == "blocked":
        res.inform("This value can't be searched (its owner opted out).")
        return res
    if search.get("status") == "error":
        raise TracedError("The search failed. Try again later.")
    cap = int(data.get("maxResults") or st.DEFAULT_MAX_RESULTS)
    # the plate's graph of this search, built by the site (free): the same sources, in its order
    plate = parse(await api.graph(str(search.get("id")), max_sources=cap))
    report = f"{config.BASE_URL}/app/search/{search.get('id')}"
    # the sources on the search itself; their profiles / records / machines come with To Contents
    sources = plate.top_sources()
    for src in sources:
        _source(res, plate, src, report, str(search.get("id")))
    if not sources:
        res.inform("Nothing found." if outcome.finished else "Nothing found yet.")
    else:
        if plate.truncated:
            res.inform(f"More was found than shown here: open the full report at {report}. To show more sources, run setup again with --max-results.")
        res.inform(
            f"To draw the values found in them, linked like on the plate: select the results (Ctrl+A) → right-click → To Contents [{config.BRAND}] (free). "
            f"Next time, right-click → Machines → \"{_t_title(t)}, full graph [{config.BRAND}]\" draws it all in one go."
        )
    if not outcome.finished:
        res.inform(
            f"{config.BRAND} is still searching (online checks take a few minutes): {len(sources)} sources drawn so far. "
            "Run the same transform (or machine) again in a minute for the rest: it reads the same search, free."
        )
    try:
        left = _credits_left(await api.me())
        if left is not None:
            res.inform(f"Credits left: {left}")
    except TracedError:
        pass
    return res


async def _contents(props: dict[str, str], data: dict[str, Any], client: Optional[TracedClient] = None) -> Response:
    """A source's values, each linked to it, and the profiles / records / machines under it (each a
    source of its own: To Contents on it draws its values). Run on several sources, shared values
    become hubs. At most maxResults entities in all (Community Edition keeps only 12 per run):
    values first, the rest of the places for the profiles under it."""
    res = Response()
    values = decode_pivots(props.get(PIVOTS_PROP, ""))
    cap = max(1, int(data.get("maxResults") or st.DEFAULT_MAX_RESULTS))
    children: list[Node] = []
    plate: Optional[Plate] = None
    me: Optional[Node] = None
    search_id, node_id = props.get(SEARCH_PROP, ""), props.get(NODE_PROP, "")
    if search_id and node_id:
        api = client or TracedClient(str(data.get("key") or ""))
        plate = parse(await api.graph(search_id, max_sources=40))
        me = next((n for n in plate.nodes if n.id == node_id), None)
        if me is not None:
            children = plate.children_of(me)
    if not values and not children:
        res.inform("Nothing else to pivot on in this source.")
        return res
    # with profiles under it, keep at least half the places for them (else they could never be opened)
    n_children = min(len(children), cap - min(len(values), cap - min(len(children), cap // 2)))
    n_values = min(len(values), cap - n_children)
    for v in values[:n_values]:
        e = res.add(maltego_type(v.kind, v.label, config.NS), v.label)
        if v.records:
            e.prop("records", "Records", v.records)
    if plate is not None and me is not None:
        report = f"{config.BASE_URL}/app/search/{search_id}"
        for c in children[:n_children]:
            _source(res, plate, c, report, search_id, parent=me)
    if n_values < len(values):
        res.inform(f"Showing {n_values} of {len(values)} values found in it.")
    if children:
        shown = f"{n_children} of {len(children)}" if n_children < len(children) else str(len(children))
        res.inform(f"{shown} profiles / records under it: To Contents on them draws what each one holds (free).")
    if n_values < len(values) or n_children < len(children):
        res.inform("To show more per run, run setup again with --max-results (up to 40), then import the new .mtz file. Everything is in the full report.")
    return res


def breach_url(name: str) -> str:
    # a profile of a breach ("mahdi (Raychat Db5)"): the breach's page
    m = re.search(r"\(([^()]+)\)$", name)
    name = m.group(1) if m else name
    q = " ".join(w for w in name.split() if not (w.isdigit() and len(w) == 4)) or name
    return f"{config.BASE_URL}/breaches?q={quote(q)}"


def _page(value: str) -> Response:
    res = Response()
    url = breach_url(value)
    e = res.add("maltego.URL", url, link_label="breach page")
    e.prop("url", "URL", url).prop("short-title", "Short title", f"{value} on {config.BRAND}").prop("title", "Title", f"{value} on {config.BRAND}")
    return res


def run(transform_id: str, value: str, raw_props: str, data: dict[str, Any], *, client: Optional[TracedClient] = None) -> str:
    """The XML Maltego reads: results, or an error message it shows to the user."""
    t = next((x for x in transforms(config.NS, config.BRAND, config.REUSE_HOURS) if x.id == transform_id), None)
    if t is None:
        return error_xml(f"Unknown transform {transform_id}. Run setup again and import the new .mtz file.")
    from .xmlout import parse_props

    props = parse_props(raw_props)
    value = (value or "").strip()
    if not value:
        return error_xml("This entity has no value.")
    try:
        if t.action == "search":
            res = asyncio.run(_search(t, value, data, client))
        elif t.action == "contents":
            res = asyncio.run(_contents(props, data, client))
        else:
            res = _page(value)
    except TracedError as e:
        msg = e.message
        if e.status == 401:
            why = "Your API key has expired" if "expired" in e.detail.lower() else f"{config.BRAND} did not accept the API key"
            msg = f"{why}. Create one at {config.BASE_URL}/app/api and run the setup command again."
        return error_xml(msg)
    except Exception as e:  # noqa: BLE001 - Maltego must always get XML
        return error_xml(f"Unexpected error: {type(e).__name__}. Try again.")
    return res.xml()
