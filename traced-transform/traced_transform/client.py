"""A small async client for the Traced search API (/api/v1).

- `search()` starts a search, polls it until it is done (or a time limit), and returns it.
- The same search (same API key, type, value and sources) run again within REUSE_HOURS is read
  again instead of started again, so running a transform twice never charges twice.
- API errors become `TracedError` with a message meant for the Maltego user.

The API key is never logged or stored; the reuse cache only keeps a hash of it.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Optional, Sequence

import httpx

from . import __version__, config

Json = dict[str, Any]


class TracedError(Exception):
    def __init__(self, message: str, *, status: int = 0, code: str = "error", detail: str = ""):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        #: the API's own message
        self.detail = detail


def error_message(status: int, body: Json, base_url: str) -> TracedError:
    """A readable message for an error answer of the API."""
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    code = str(err.get("code") or "error")
    said = str(err.get("message") or "").strip()[:300]
    if status == 401:
        msg = f"{config.BRAND} did not accept the API key. Check the key in this transform's settings (create one at {base_url}/app/api)."
        if "expired" in said.lower():
            msg = f"Your {config.BRAND} API key has expired. Create a new one at {base_url}/app/api."
    elif status == 402:
        msg = said or "Not enough credits for this search."
        msg += f" Add credits at {base_url}/app/billing."
    elif status == 403 and code == "plan_required":
        msg = f"Your {config.BRAND} plan does not include API access, which these transforms need. See {base_url}/app/billing."
    elif status == 403 and code == "api_disabled":
        msg = f"API access is not enabled on {base_url}."
    elif status == 429:
        msg = f"Too many searches at once on your {config.BRAND} account. Wait a minute and run the transform again."
    elif status == 503:
        msg = "Search is unavailable right now. Try again later."
    elif status == 404:
        msg = said or "Not found."
    else:
        msg = said or f"{config.BRAND} answered with an error ({status})."
    return TracedError(msg, status=status, code=code, detail=said)


@dataclass
class Outcome:
    search: Json
    #: an earlier search was read again (no new charge)
    reused: bool
    #: the search had finished when we stopped waiting
    finished: bool


class _ReuseCache:
    """(key hash, type, value, sources) → search id, for REUSE_HOURS. In memory, per server process."""

    def __init__(self, ttl_s: float, max_items: int = 20_000):
        self.ttl = ttl_s
        self.max = max_items
        self._items: dict[str, tuple[str, float]] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._slots: dict[str, asyncio.Semaphore] = {}

    @staticmethod
    def key(base_url: str, api_key: str, type_: str, query: str, sources: Sequence[str]) -> str:
        raw = "\x1f".join([base_url, api_key, type_, query.strip().lower(), ",".join(sorted(sources))])
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, k: str) -> Optional[str]:
        hit = self._items.get(k)
        if not hit:
            return None
        if time.monotonic() - hit[1] > self.ttl:
            self._items.pop(k, None)
            return None
        return hit[0]

    def put(self, k: str, search_id: str) -> None:
        if len(self._items) >= self.max:
            # drop the oldest tenth
            for old in sorted(self._items, key=lambda x: self._items[x][1])[: self.max // 10]:
                self._items.pop(old, None)
        self._items[k] = (search_id, time.monotonic())

    def forget(self, k: str) -> None:
        self._items.pop(k, None)

    def lock(self, k: str) -> asyncio.Lock:
        # one search at a time per cache key: two quick runs must not both pay
        if len(self._locks) > self.max:
            self._locks = {x: l for x, l in self._locks.items() if l.locked()}
        return self._locks.setdefault(k, asyncio.Lock())

    def slots(self, account: str, n: int) -> asyncio.Semaphore:
        """At most n searches per API key at a time (the site refuses more)."""
        return self._slots.setdefault(account, asyncio.Semaphore(n))


CACHE = _ReuseCache(config.REUSE_HOURS * 3600)


class TracedClient:
    def __init__(self, api_key: str, *, base_url: str = config.BASE_URL, http: Optional[httpx.AsyncClient] = None, cache: _ReuseCache = CACHE):
        key = (api_key or "").strip()
        if not key:
            raise TracedError(f"Enter your {config.BRAND} API key in this transform's settings (create one at {base_url}/app/api).", status=401, code="unauthorized")
        self.base_url = base_url.rstrip("/")
        self._key = key
        if os.environ.get("TRACED_DEBUG_KEYS") == "1":
            # local troubleshooting only: which key arrived, never the key itself
            logging.getLogger("traced_maltego").warning("API key received: %s… (%d characters)", key[:9], len(key))
        self._http = http
        self._cache = cache

    async def _call(self, method: str, path: str, body: Optional[Json] = None) -> tuple[int, Json]:
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Accept": "application/json",
            "User-Agent": f"{config.BRAND.lower()}-maltego/{__version__}",
            "X-Client": "maltego",
        }
        url = f"{self.base_url}/api/v1{path}"
        try:
            if self._http is not None:
                res = await self._http.request(method, url, json=body, headers=headers, timeout=30)
            else:
                async with httpx.AsyncClient(timeout=30, follow_redirects=False) as http:
                    res = await http.request(method, url, json=body, headers=headers)
        except httpx.TimeoutException:
            raise TracedError(f"{config.BRAND} did not answer in time. Try again.", code="timeout") from None
        except httpx.HTTPError:
            raise TracedError(f"Could not reach {self.base_url}. Try again.", code="network") from None
        try:
            data = res.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        if res.status_code >= 400:
            raise error_message(res.status_code, data, self.base_url)
        return res.status_code, data

    async def me(self) -> Json:
        return (await self._call("GET", "/me"))[1]

    async def start(self, type_: str, query: str, sources: Sequence[str]) -> Json:
        return (await self._call("POST", "/search", {"type": type_, "query": query, "sources": list(sources)}))[1]

    async def get(self, search_id: str) -> Json:
        return (await self._call("GET", f"/search/{search_id}"))[1]

    async def graph(self, search_id: str, max_sources: int = 40, per_kind: int = 15) -> Json:
        """The search as the site's plate draws it (free)."""
        return (await self._call("GET", f"/search/{search_id}/graph?maxSources={max(1, min(max_sources, 40))}&perKind={max(1, min(per_kind, 15))}"))[1]

    async def search(
        self,
        type_: str,
        query: str,
        sources: Sequence[str],
        *,
        wait_s: float,
        poll_s: float = config.POLL_EVERY,
        note: Optional[Callable[[str], None]] = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        max_running: int = config.MAX_RUNNING,
        progress: Optional[Callable[[Json], Awaitable[None]]] = None,
        enough: Optional[Callable[[Json], bool]] = None,
    ) -> Outcome:
        """Runs (or reads again) a search and waits for it, up to wait_s seconds in all
        (waiting for a free search slot included). While it runs, progress (if given) gets the
        search after every poll, so a caller can draw what has been found so far; enough (if given)
        can stop waiting early, the search going on on the site (read it again later, free)."""
        say = note or (lambda _m: None)
        deadline = time.monotonic() + wait_s
        k = self._cache.key(self.base_url, self._key, type_, query, sources)
        slot: Optional[asyncio.Semaphore] = None
        try:
            async with self._cache.lock(k):
                found: Optional[Json] = None
                reused = False
                cached = self._cache.get(k)
                if cached:
                    try:
                        found = await self.get(cached)
                        reused = found.get("status") != "error"
                    except TracedError as e:
                        if e.status != 404:
                            raise
                    if not reused:
                        self._cache.forget(k)
                        found = None
                if found is None:
                    slot = await self._take_slot(max_running, deadline, say)
                    found = await self._start(type_, query, sources, deadline, say, sleep)
                    if found.get("id") and found.get("status") != "error":
                        self._cache.put(k, str(found["id"]))

            while found.get("status") == "running" and time.monotonic() < deadline:
                if enough is not None and enough(found):
                    break
                if progress is not None:
                    await progress(found)
                await sleep(poll_s)
                found = await self.get(str(found["id"]))
            return Outcome(search=found, reused=reused, finished=found.get("status") != "running")
        finally:
            if slot is not None:
                slot.release()

    async def _take_slot(self, n: int, deadline: float, say: Callable[[str], None]) -> asyncio.Semaphore:
        account = hashlib.sha256(f"{self.base_url}\x1f{self._key}".encode()).hexdigest()
        sem = self._cache.slots(account, n)
        if not sem.locked():
            await sem.acquire()  # free: no wait
            return sem
        if sem.locked():
            say(f"Waiting for a free search slot ({n} searches at a time per account)…")
        try:
            await asyncio.wait_for(sem.acquire(), timeout=max(0.0, deadline - time.monotonic()))
        except asyncio.TimeoutError:
            raise TracedError(f"Your other {config.BRAND} searches are still running. Run the transform again in a minute.", status=429, code="busy") from None
        return sem

    async def _start(self, type_: str, query: str, sources: Sequence[str], deadline: float, say: Callable[[str], None], sleep: Callable[[float], Awaitable[None]]) -> Json:
        """Starts the search; when the site says too many at once, waits and tries again while time is left."""
        told = False
        for _ in range(30):
            try:
                return await self.start(type_, query, sources)
            except TracedError as e:
                if e.status != 429:
                    raise
                m = re.search(r"in (\d+)\s*s", e.detail)
                delay = min(max(int(m.group(1)) if m else 5, 2), 30)
                if time.monotonic() + delay > deadline:
                    raise
                if not told:
                    say("Other searches on your account are still running: waiting for one to finish…")
                    told = True
                await sleep(delay)
        raise TracedError(f"Too many searches at once on your {config.BRAND} account. Wait a minute and run the transform again.", status=429, code="rate_limited")
