"""Builds the .mtz file the user imports once in Maltego (Import | Export → Import Config).

It holds the local transforms (each one a command: this Python, running this package), the
transform set, the brand's three entity types and their icons. The transform XML follows
maltego-trx's (MIT); the entity XML follows Maltego's own config exports.
"""

from __future__ import annotations

import datetime
import io
import os
import re
import sys
import zipfile
from xml.etree.ElementTree import Element, SubElement, tostring

from ..plate import OWN_VALUES
from .catalog import RECORDS, WHAT, Transform

ICONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")
SIZES = ("", "24", "32", "48", "96")  # "" = 16 px


def _xml(el: Element) -> str:
    return tostring(el, encoding="unicode")


def _prop_field(parent: Element, name: str, type_: str, display: str, desc: str) -> None:
    SubElement(parent, "Property", name=name, type=type_, nullable="true" if type_ == "boolean" or name.endswith(("parameters", "directory")) else "false",
               hidden="false", readonly="false", description=desc, popup="false", abstract="false", visibility="public", auth="false", displayName=display)


def transform_xml(t: Transform, author: str) -> str:
    x = Element("MaltegoTransform", name=t.id, displayName=t.display, abstract="false", template="false", visibility="public",
                description=t.description, author=author, requireDisplayInfo="false")
    SubElement(x, "TransformAdapter").text = "com.paterva.maltego.transform.protocol.v2api.LocalTransformAdapterV2"
    fields = SubElement(SubElement(x, "Properties"), "Fields")
    _prop_field(fields, "transform.local.command", "string", "Command line", "The command to execute for this transform")
    _prop_field(fields, "transform.local.parameters", "string", "Command parameters", "The parameters to pass to the transform command")
    _prop_field(fields, "transform.local.working-directory", "string", "Working directory", "The working directory used when invoking the executable")
    _prop_field(fields, "transform.local.debug", "boolean", "Show debug info", "When this is set, the transform's text output will be printed to the output window")
    SubElement(SubElement(x, "InputConstraints"), "Entity", type=t.input_type, min="1", max="1")
    SubElement(x, "OutputEntities")
    SubElement(x, "defaultSets")
    SubElement(x, "StealthLevel").text = "0"
    return _xml(x)


def settings_xml(command: str, params: str, working_dir: str) -> str:
    s = Element("TransformSettings", enabled="true", disclaimerAccepted="false", showHelp="true", runWithAll="true", favorite="false")
    props = SubElement(s, "Properties")
    for name, type_, value in (
        ("transform.local.command", "string", command),
        ("transform.local.parameters", "string", params),
        ("transform.local.working-directory", "string", working_dir),
        ("transform.local.debug", "boolean", "false"),
    ):
        SubElement(props, "Property", name=name, type=type_, popup="false").text = value
    return _xml(s)


def server_xml(ids: list[str]) -> str:
    s = Element("MaltegoServer", name="Local", enabled="true", description="Local transforms hosted on this machine", url="http://localhost")
    SubElement(s, "LastSync").text = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    SubElement(s, "Protocol", version="0.0")
    SubElement(s, "Authentication", type="none")
    ts = SubElement(s, "Transforms")
    for i in ids:
        SubElement(ts, "Transform", name=i)
    SubElement(s, "Seeds")
    return _xml(s)


def set_xml(name: str, description: str, ids: list[str]) -> str:
    s = Element("TransformSet", name=name, description=description)
    ts = SubElement(s, "Transforms")
    for i in ids:
        SubElement(ts, "Transform", name=i)
    return _xml(s)


def icon_name(brand: str, suffix: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", brand) + suffix


def entity_xml(ns: str, brand: str, suffix: str, prop: str, display: str, plural: str, desc: str, *, source: bool = True) -> str:
    icon = icon_name(brand, suffix)
    e = Element("MaltegoEntity", id=f"{ns}.{suffix}", displayName=display, displayNamePlural=plural, description=f"{desc} ({brand})",
                category=brand, smallIconResource=icon, largeIconResource=icon, allowedRoot="true", conversionOrder="2147483647", visible="true")
    props = SubElement(e, "Properties", value=prop, displayValue=prop)
    SubElement(props, "Groups")
    fields = SubElement(props, "Fields")
    f = SubElement(fields, "Field", name=prop, type="string", nullable="true", hidden="false", readonly="false", description="", displayName=display)
    SubElement(f, "SampleValue").text = "-"
    if source:
        # the source's values (as on the plate), read by To Contents: not shown
        SubElement(fields, "Field", name="pivots", type="string", nullable="true", hidden="true", readonly="false", description="Values found in this source", displayName="Contents")
        # where To Contents reads the profiles / records under this source (the site's graph, free)
        SubElement(fields, "Field", name="search", type="string", nullable="true", hidden="true", readonly="false", description="The search it was found in", displayName="Search")
        SubElement(fields, "Field", name="node", type="string", nullable="true", hidden="true", readonly="false", description="Its node in the search's graph", displayName="Node")
        SubElement(fields, "Field", name="level", type="string", nullable="true", hidden="true", readonly="false", description="record: a profile / record / machine under a source", displayName="Level")
    return _xml(e)


def _msl(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def machines(transforms: list[Transform], ns: str, brand: str) -> dict[str, str]:
    """One machine per search ("To Breaches, full graph"): the search, then To Contents on every
    source it drew, then again on the profiles / records / machines that drew (their values), so one click draws the plate's whole graph (local transforms link their results
    only to their input; Maltego merges the values shared by several sources into hubs)."""
    contents = [t.id for t in transforms if t.action == "contents"]
    out: dict[str, str] = {}
    for what, (_sources, title, _wait) in WHAT.items():
        searches = [t.id for t in transforms if t.action == "search" and t.what == what]
        if not searches or not contents:
            continue
        mid = f"{ns}.local.machine_{what}"
        runs = "\n".join(f'            run("{i}", slider:255)' for i in searches)
        tos = "\n".join(f'            run("{i}", slider:255)' for i in contents)
        # the last step picks every profile / record / machine on the graph (by type and its hidden
        # level, not only what the step before passed on, which Maltego cut short): each draws its
        # values, and the sources already opened aren't run again
        every = "\n".join(
            f'            path {{\n                type("{t.input_type}", scope:"global")\n                property("level", like:"record")\n                run("{t.id}", slider:255)\n            }}'
            for t in transforms if t.action == "contents"
        )
        out[mid] = f"""machine("{mid}",
    displayName:"{_msl(f"{title}, full graph [{brand}]")}",
    author:"{_msl(brand)}",
    description:"{_msl(f"{title}, then To Contents on every source found: the whole graph, like on the plate. Uses credits like {title}; To Contents is free.")}") {{
    start {{
        paths {{
{runs}
        }}
        paths {{
{tos}
        }}
        paths {{
{every}
        }}
    }}
}}
"""
    return out


def build(transforms: list[Transform], *, ns: str, brand: str, package: str, working_dir: str, python: str = sys.executable) -> bytes:
    """The .mtz file's bytes."""
    ids = [t.id for t in transforms]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Servers/Local.tas", server_xml(ids))
        for t in transforms:
            z.writestr(f"TransformRepositories/Local/{t.id}.transform", transform_xml(t, brand))
            z.writestr(f"TransformRepositories/Local/{t.id}.transformsettings", settings_xml(python, f"-m {package}.local run {t.id}", working_dir))
        for mid, text in machines(transforms, ns, brand).items():
            z.writestr(f"Machines/{mid}.machine", text)
            z.writestr(f"Machines/{mid}.properties", "favorite=false\nenabled=true\n")
        z.writestr(f"TransformSets/{brand}.set", set_xml(brand, f"{brand} searches: data breaches, stealer logs and online accounts", ids))
        z.writestr(f"EntityCategories/{re.sub(r'[^a-z0-9]', '', brand.lower()) or 'brand'}.category", _xml(Element("EntityCategory", name=brand)))
        for (suffix, prop, display, plural, desc), source in [*((r, True) for r in RECORDS), *((v, False) for v in OWN_VALUES)]:
            z.writestr(f"Entities/{ns}.{suffix}.entity", entity_xml(ns, brand, suffix, prop, display, plural, desc, source=source))
            for size in SIZES:
                path = os.path.join(ICONS, "sizes", f"{suffix}{size}.png")
                if os.path.exists(path):
                    z.write(path, f"Icons/{brand}/{icon_name(brand, suffix)}{size}.png")
    return buf.getvalue()
