"""The XML a local transform prints for Maltego (the same format as maltego-trx produces)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional
from xml.etree.ElementTree import Element, SubElement, tostring

_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")


def _clean(v: object) -> str:
    return _BAD.sub("", str(v if v is not None else ""))


def _ascii(el: Element) -> str:
    """The XML as plain ASCII: every other character becomes a character reference (&#8594;).
    Maltego reads the transform's output through a pipe, and on Windows Python writes a pipe in the
    system code page (cp1252 …), which can't hold "→" or non-Latin names: printing them would crash
    the transform. ASCII prints everywhere, and Maltego's XML parser turns the references back."""
    return tostring(el, encoding="us-ascii", xml_declaration=False).decode("ascii")


@dataclass
class Entity:
    type: str
    value: str
    #: (name, display name, value)
    fields: list[tuple[str, str, str]] = field(default_factory=list)
    link_label: str = ""
    #: 1: a dashed link (found only through deep search)
    link_style: int = 0
    #: HTML for Maltego's Detail View (shown when the entity is selected, not on the graph)
    details: str = ""
    #: a picture instead of the type's icon (a profile photo, a site's logo)
    icon_url: str = ""

    def prop(self, name: str, display: str, value: object) -> "Entity":
        self.fields.append((name, display, _clean(value)))
        return self


@dataclass
class Response:
    entities: list[Entity] = field(default_factory=list)
    messages: list[tuple[str, str]] = field(default_factory=list)

    def add(self, type_: str, value: str, link_label: str = "") -> Entity:
        e = Entity(type_, _clean(value), link_label=link_label)
        self.entities.append(e)
        return e

    def inform(self, text: str) -> None:
        self.messages.append(("Inform", text))

    def partial(self, text: str) -> None:
        self.messages.append(("PartialError", text))

    def xml(self) -> str:
        msg = Element("MaltegoMessage")
        res = SubElement(msg, "MaltegoTransformResponseMessage")
        ents = SubElement(res, "Entities")
        for e in self.entities:
            ex = SubElement(ents, "Entity", Type=e.type)
            SubElement(ex, "Value").text = e.value
            SubElement(ex, "Weight").text = "100"
            if e.details:
                di = SubElement(ex, "DisplayInformation")
                SubElement(di, "Label", Name="Details", Type="text/html").text = _clean(e.details)
            fields = list(e.fields)
            if e.link_label:
                fields.append(("link#maltego.link.label", "Label", e.link_label))
            if e.link_style:
                fields.append(("link#maltego.link.style", "Style", str(e.link_style)))
            if fields:
                af = SubElement(ex, "AdditionalFields")
                for name, display, value in fields:
                    SubElement(af, "Field", Name=name, DisplayName=display or name, MatchingRule="loose").text = _clean(value)
            if e.icon_url:
                SubElement(ex, "IconURL").text = _clean(e.icon_url)
        uim = SubElement(res, "UIMessages")
        for kind, text in self.messages:
            SubElement(uim, "UIMessage", MessageType=kind).text = _clean(text)
        return _ascii(msg)


def error_xml(message: str) -> str:
    msg = Element("MaltegoMessage")
    ex = SubElement(SubElement(msg, "MaltegoTransformExceptionMessage"), "Exceptions")
    SubElement(ex, "Exception").text = _clean(message)
    return _ascii(msg)


def parse_props(raw: Optional[str]) -> dict[str, str]:
    """Maltego passes the input entity's properties as name=value#name=value, with \\#, \\= and \\\\ escaped."""
    out: dict[str, str] = {}
    if not raw:
        return out
    buf, parts, i = "", [], 0
    while i < len(raw):
        c = raw[i]
        if c == "\\" and i + 1 < len(raw):
            buf += "\\" + raw[i + 1]
            i += 2
            continue
        if c == "#":
            parts.append(buf)
            buf = ""
        else:
            buf += c
        i += 1
    parts.append(buf)
    for part in parts:
        # split on the first unescaped "="
        j, name = 0, None
        while j < len(part):
            if part[j] == "\\":
                j += 2
                continue
            if part[j] == "=":
                name, value = part[:j], part[j + 1 :]
                break
            j += 1
        if name is None:
            continue
        unesc = lambda s: re.sub(r"\\(.)", r"\1", s)  # noqa: E731
        out[unesc(name)] = unesc(value)
    return out
