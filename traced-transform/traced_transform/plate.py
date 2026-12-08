"""The site's plate, in Maltego: the graph of a search exactly as the plate draws it.

The site builds the graph (GET /search/{id}/graph, free) with the same code as its plates: the
searched value, the sources it was found in (breaches, stealer logs, online accounts and their
profiles) and the values found (emails, usernames, phones, names, IPs, passwords, addresses,
masked email / phone hints), each value linked to every source it appears in. This module only
turns that graph into Maltego entities, so Maltego and the plate always match.

Pure functions, no Maltego imports: the hosted server and the local transforms both use it.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from typing import Any, Optional
from urllib.parse import quote

#: the plate's entity kinds: label (as on the plate), and the Maltego type (None: the brand's own)
SOURCE_KINDS = ("leak", "stealer", "platform", "profile")
VALUE_KINDS = ("email", "username", "phone", "name", "ip", "password", "address", "hint_email", "hint_phone")
KIND_LABEL = {
    "leak": "Data breach",
    "stealer": "Info stealer",
    "platform": "Online account",
    "profile": "Profile",
    "email": "Email",
    "username": "Username",
    "phone": "Phone",
    "name": "Name",
    "ip": "IP address",
    "password": "Password",
    "address": "Address",
    "hint_email": "Hint email",
    "hint_phone": "Hint phone",
}
#: the brand's own entity type (suffix after the namespace) for each kind it has no standard one for
OWN_TYPE = {"leak": "Breach", "stealer": "StealerLog", "platform": "OnlineAccount", "profile": "OnlineAccount", "password": "Password", "hint_email": "HintEmail", "hint_phone": "HintPhone"}
STANDARD_TYPE = {"email": "maltego.EmailAddress", "username": "maltego.Alias", "phone": "maltego.PhoneNumber", "name": "maltego.Person", "address": "maltego.Location"}

#: the brand's own value entities, besides the three sources: suffix, value property, display names, description
OWN_VALUES: list[tuple[str, str, str, str, str]] = [
    ("Password", "password.value", "Password", "Passwords", "A password found in a breach or stealer log (masked where the site masks secrets)"),
    ("HintEmail", "hint.email", "Hint Email", "Hint Emails", "A masked email an online service revealed (for example mo****@g****.com)"),
    ("HintPhone", "hint.phone", "Hint Phone", "Hint Phones", "A masked phone number an online service revealed (for example +9*********66)"),
]
#: Maltego shows at most this many records of a source in its Detail View (as many as the plate)
DETAIL_RECORDS = 12


def maltego_type(kind: str, value: str, ns: str) -> str:
    if kind == "ip":
        return "maltego.IPv6Address" if ":" in value else "maltego.IPv4Address"
    if kind in OWN_TYPE:
        return f"{ns}.{OWN_TYPE[kind]}"
    return STANDARD_TYPE[kind]


@dataclass
class Node:
    index: int
    id: str
    kind: str
    label: str
    records: int = 0
    site: str = ""
    linked: bool = False

    @property
    def is_source(self) -> bool:
        return self.kind in SOURCE_KINDS


@dataclass
class Edge:
    a: int
    b: int
    label: str = ""
    #: only "deep search found it": drawn dashed
    weak: bool = False


@dataclass
class Plate:
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    #: source name → {"photo"?, "total", "records": [fields, …]}
    details: dict[str, dict[str, Any]] = field(default_factory=dict)
    truncated: bool = False

    def sources(self) -> list[Node]:
        return [n for n in self.nodes if n.is_source]

    def values_of(self, source: Node) -> list[Node]:
        """The values linked to a source, in the plate's order (most corroborated first)."""
        near = {e.b if e.a == source.index else e.a for e in self.edges if source.index in (e.a, e.b)}
        return [n for n in self.nodes if n.index in near and n.kind in VALUE_KINDS]

    def parent_of(self, node: Node) -> Optional[Node]:
        """The source a profile / record / machine node hangs under ("Raychat Db5" for "Raychat Db5 › mahdi")."""
        if not node.is_source:
            return None
        return next((p for p in self.sources() if p is not node and node.label.startswith(p.label + " › ") and self.edge(p.index, node.index)), None)

    def children_of(self, source: Node) -> list[Node]:
        """The profiles / records / machines drawn under a source, in the plate's order."""
        return [n for n in self.sources() if n is not source and n.label.startswith(source.label + " › ") and self.edge(source.index, n.index)]

    def top_sources(self) -> list[Node]:
        """The sources that hang off the search itself (not under another source)."""
        return [n for n in self.sources() if self.parent_of(n) is None]

    def edge(self, a: int, b: int) -> Optional[Edge]:
        return next((e for e in self.edges if {e.a, e.b} == {a, b}), None)


def parse(graph: dict[str, Any]) -> Plate:
    """GET /search/{id}/graph as a Plate; anything malformed is skipped."""
    nodes: list[Node] = []
    for i, n in enumerate(graph.get("nodes") or []):
        if not isinstance(n, dict) or not isinstance(n.get("label"), str):
            continue
        kind = str(n.get("kind") or "")
        if i and kind not in SOURCE_KINDS and kind not in VALUE_KINDS:
            continue
        nodes.append(Node(i, str(n.get("id") or ""), kind, n["label"], int(n.get("records") or 0), str(n.get("site") or ""), bool(n.get("linked"))))
    known = {n.index for n in nodes}
    edges = [
        Edge(int(e["a"]), int(e["b"]), str(e.get("label") or ""), bool(e.get("weak")))
        for e in graph.get("edges") or []
        if isinstance(e, dict) and isinstance(e.get("a"), int) and isinstance(e.get("b"), int) and e["a"] in known and e["b"] in known
    ]
    details = graph.get("details") if isinstance(graph.get("details"), dict) else {}
    return Plate(nodes, edges, details, bool(graph.get("truncated")))


def entity_value(node: Node, plate: Plate) -> str:
    """What Maltego shows on the node. A profile / record / machine under a source shows its own
    name first, "mahdi (Raychat Db5)" for "Raychat Db5 › mahdi": Maltego cuts long labels, and
    every profile of a breach would read the same."""
    p = plate.parent_of(node)
    if p is None:
        return node.label
    return f"{node.label[len(p.label) + 3:]} ({p.label})"


def favicon(site: str, size: int = 64) -> str:
    """The site's logo, from the same service the plate uses."""
    url = site if site.lower().startswith(("http://", "https://")) else f"https://{site}/"
    return f"https://t2.gstatic.com/faviconV2?client=SOCIAL&type=FAVICON&fallback_opts=TYPE,SIZE,URL&url={quote(url, safe='')}&size={size}"


def picture(node: Node, plate: Plate) -> str:
    """A source's picture, like its plate card: the profile photo, else the site's logo."""
    photo = (plate.details.get(node.label) or {}).get("photo")
    if isinstance(photo, str) and photo.lower().startswith("https://"):
        return photo
    return favicon(node.site) if node.site else ""


def subtitle(node: Node) -> str:
    """The plate card's second line: "Data breach · via deep search · 3 records"."""
    parts = [KIND_LABEL.get(node.kind, node.kind)]
    if node.linked:
        parts.append("via deep search")
    if node.records:
        parts.append(f"{node.records:,} record{'s' if node.records != 1 else ''}")
    return " · ".join(parts)


def link_label(edge: Optional[Edge], target: Node) -> str:
    """What a link says: the plate's own label ("email alias", "deep search"), else a source's records."""
    if edge and edge.weak:
        return "deep search"
    if edge and edge.label:
        return edge.label
    if target.is_source and target.records > 1:
        return f"{target.records:,} records"
    return ""


def field_label(k: str) -> str:
    """A record field's name as the plate shows it: "userId" → "User Id", "social_media" → "Social Media"."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(k).replace("_", " ")).lower()
    return " ".join(w[:1].upper() + w[1:] for w in text.split())


#: keys the plate leaves out of a listed object (pictures, links, hashes, tokens)
_SKIP_KEY = re.compile(r"image|url|hash|token", re.I)


def _object_text(o: dict[str, Any]) -> str:
    """One listed object as the plate shows it: its value alone ({"address": "a@b.c"} → a@b.c),
    else up to four "Key: value" pairs."""
    pairs = []
    for k, v in o.items():
        for x in v if isinstance(v, list) else [v]:
            if isinstance(x, (str, int, float)) and not isinstance(x, bool) and x != "" and not _SKIP_KEY.search(str(k)):
                pairs.append((k, x))
    if len(pairs) == 1:
        return str(pairs[0][1])
    return " · ".join(f"{field_label(str(k))}: {x}" for k, x in pairs[:4])


def _value_text(v: Any) -> str:
    # lists and objects some sources send as JSON text read like the real ones
    if isinstance(v, str) and v.startswith(("[", "{")):
        try:
            v = json.loads(v)
        except ValueError:
            pass
    if isinstance(v, list):
        items = [_object_text(x) if isinstance(x, dict) else _value_text(x) for x in v if x not in (None, "")]
        return ", ".join(t for t in items if t)
    if isinstance(v, dict):
        return _object_text(v)
    # flags some sources store as text ("true" / "false") read like real yes / no flags, as on the plate
    if isinstance(v, str) and v.strip().lower() in ("true", "false"):
        v = v.strip().lower() == "true"
    if v is True:
        return "yes"
    if v is False:
        return "no"
    return str(v)


def record_fields(node: Node, plate: Plate, report_url: str = "") -> list[tuple[str, str, str]]:
    """A source's records as entity properties (name, display name, value), so Maltego's Properties
    tab shows the same fields as the plate's side panel: "email", or "#2 email" when there are several."""
    d = plate.details.get(node.label) or {}
    records = [r for r in d.get("records") or [] if isinstance(r, dict)][:DETAIL_RECORDS]
    many = len(records) > 1
    out: list[tuple[str, str, str]] = []
    for i, r in enumerate(records, 1):
        for k, v in r.items():
            if v in (None, "") or (isinstance(v, str) and v == d.get("photo")):
                continue
            if k == "site" and isinstance(v, str) and node.site and v.rstrip("/") == node.site.rstrip("/"):
                continue  # already the source's own Site property
            label = field_label(str(k))
            out.append((f"record{i}.{k}", f"#{i} {label}" if many else label, _value_text(v)[:500]))
    if report_url:
        out.append(("report", "Full report", report_url))
    return out


def details_html(node: Node, plate: Plate, report_url: str = "") -> str:
    """A source's Detail View, like the plate's side panel: photo, then its records field by field."""
    d = plate.details.get(node.label) or {}
    records = [r for r in d.get("records") or [] if isinstance(r, dict)][:DETAIL_RECORDS]
    total = int(d.get("total") or len(records))
    photo = picture(node, plate) if (d.get("photo") and node.is_source) else ""
    out = [f"<p><b>{html.escape(node.label)}</b><br>{html.escape(subtitle(node))}</p>"]
    if photo:
        out.append(f'<p><img src="{html.escape(photo, quote=True)}" width="96" height="96"></p>')
    if records:
        out.append(f"<p><b>{'Record' if total == 1 else f'Records ({total:,})'}</b></p>")
    for r in records:
        rows = "".join(
            f"<tr><td><b>{html.escape(field_label(str(k)))}</b></td><td>{html.escape(_value_text(v)[:500])}</td></tr>"
            for k, v in r.items()
            if v not in (None, "") and not (isinstance(v, str) and v == d.get("photo"))
        )
        out.append(f'<table border="0" cellpadding="2">{rows}</table><hr>')
    if total > len(records) and report_url:
        out.append(f'<p>The first {len(records)} are shown here. <a href="{html.escape(report_url, quote=True)}">Open the full report</a></p>')
    elif report_url:
        out.append(f'<p><a href="{html.escape(report_url, quote=True)}">Open the report on the site</a></p>')
    return "".join(out)
