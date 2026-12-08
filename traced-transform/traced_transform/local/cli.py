"""Command line: setup, check, and run (what Maltego calls)."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from . import settings as st
from .site import SITE

PACKAGE = __name__.split(".")[0]


def _ns_of(transform_id: str) -> str:
    return transform_id.split(".local.", 1)[0]


def cmd_run(args: list[str]) -> int:
    from .xmlout import error_xml

    if not args:
        print(error_xml("No transform given."))
        return 0
    tid, value, raw = args[0], (args[1] if len(args) > 1 else ""), (args[2] if len(args) > 2 else "")
    data = st.load(_ns_of(tid))
    if not data or not data.get("key"):
        print(error_xml("Not set up yet. Run the setup command from your API page, then import the .mtz file again."))
        return 0
    st.apply_env(data)
    from .run import run  # after apply_env: config reads the brand from the environment

    print(run(tid, value, raw, data))
    return 0


_BAD_NAME = re.compile(r'[\x00-\x1f\x7f/\\:*?"<>|]')


def site_name(site: str) -> str:
    """The site's own name, from its web app manifest; the domain when it can't be read."""
    host = urlsplit(site).hostname or "Lookup"
    fallback = host.removeprefix("www.").split(".")[0].capitalize()
    try:
        import httpx

        r = httpx.get(f"{site}/manifest.webmanifest", timeout=10, follow_redirects=True)
        name = str(r.json().get("name") or "") if r.status_code == 200 else ""
    except Exception:  # offline, not JSON, …: the domain will do
        name = ""
    name = " ".join(_BAD_NAME.sub(" ", name).split())[:60]
    return name or fallback


def desktop_dir() -> Path:
    """The user's Desktop (Windows often keeps it in OneDrive), else the current folder."""
    home = Path.home()
    places = [home / "Desktop"]
    if sys.platform == "win32":
        places = [Path(os.environ[v]) / "Desktop" for v in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial") if os.environ.get(v)] + places
    return next((p for p in places if p.is_dir()), Path.cwd())


def cmd_setup(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog=f"{PACKAGE.replace('_', '-')} setup", description="Connect the local Maltego transforms to your account.")
    p.add_argument("--site", default=SITE, help=f"Your site (default: {SITE})" if SITE else "Your site, e.g. https://traced.sh")
    p.add_argument("--brand", default="", help=argparse.SUPPRESS)  # override the name read from the site
    p.add_argument("--ns", default="", help=argparse.SUPPRESS)
    p.add_argument("--max-results", type=int, default=st.DEFAULT_MAX_RESULTS, help=f"Results drawn per transform, up to {st.MAX_RESULTS} (Community Edition shows 12)")
    p.add_argument("--out", default="", help="Where to write the .mtz file (default: your Desktop or this folder)")
    a = p.parse_args(argv)
    site = (a.site or input("Your site's address, e.g. https://traced.sh: ")).strip().rstrip("/")
    u = urlsplit(site)
    if u.scheme != "https" or not u.netloc:
        print("The site must be an https:// address, e.g. https://traced.sh", file=sys.stderr)
        return 2
    brand = " ".join(_BAD_NAME.sub(" ", a.brand).split())[:60] or site_name(site)
    ns = st.clean_ns(a.ns or brand)
    old = st.load(ns) or {}
    key = os.environ.get("MALTEGO_API_KEY", "").strip() or getpass.getpass(f"{brand} API key (from {site}/app/api, hidden while typing){' [Enter keeps the saved one]' if old.get('key') else ''}: ").strip()
    key = key or str(old.get("key") or "")
    if not key:
        print("No key entered.", file=sys.stderr)
        return 2
    data = {"site": site, "brand": brand, "ns": ns, "key": key, "maxResults": max(1, min(a.max_results, st.MAX_RESULTS))}
    st.apply_env(data)
    from ..client import TracedClient, TracedError

    try:
        me = asyncio.run(TracedClient(key, base_url=site).me())
    except TracedError as e:
        print(f"The key didn't work: {e.message}", file=sys.stderr)
        return 1
    path = st.save(data)

    from .. import config
    from .catalog import transforms
    from .mtz import build

    mtz = build(transforms(ns, data["brand"], config.REUSE_HOURS), ns=ns, brand=data["brand"], package=PACKAGE, working_dir=str(path.parent))
    out = Path(a.out) if a.out else desktop_dir() / f"{data['brand']} - Maltego transforms.mtz"
    out.write_bytes(mtz)
    who = me.get("email") or "your account"
    print(f"\n  Connected to {data['brand']} as {who}. Key saved in {path} (only you can read it).")
    print(f"  Maltego file written: {out}\n")
    print("  In Maltego: Import | Export → Import Config → choose that file → Next until Finish.")
    print(f"  Then right-click an email, username, phone or name → {data['brand']} → To Breaches.\n")
    return 0


def cmd_check(argv: list[str]) -> int:
    """Free: checks Python, the saved settings and the API key (GET /me) for every set-up brand."""
    print(f"  Python {sys.version.split()[0]} at {sys.executable}")
    if sys.version_info < (3, 9):
        print("  ✗ Python 3.9 or newer is needed.")
        return 1
    root = st.base_dir()
    brands = sorted(p.parent.name for p in root.glob("*/settings.json")) if root.is_dir() else []
    if not brands:
        print("  ✗ Not set up yet: run the setup command first.")
        return 1
    ok = True
    for ns in brands:
        data = st.load(ns) or {}
        if not data.get("key") or not data.get("site"):
            print(f"  ✗ {ns}: settings incomplete. Run the setup command again.")
            ok = False
            continue
        st.apply_env(data)
        from ..client import TracedClient, TracedError

        try:
            me = asyncio.run(TracedClient(str(data["key"]), base_url=str(data["site"])).me())
        except TracedError as e:
            print(f"  ✗ {data.get('brand', ns)}: {e.message}")
            ok = False
            continue
        sub = me.get("subscription") if isinstance(me.get("subscription"), dict) else {}
        left = ("unlimited" if sub.get("remainingToday") is None else f"{sub.get('remainingToday')} today") if sub.get("active") else me.get("credits")
        print(f"  ✓ {data.get('brand', ns)} ({data['site']}): key works, credits left: {left if left is not None else '?'}")
    if ok:
        print("\n  All good. In Maltego, right-click an email → " + ", ".join(str((st.load(n) or {}).get("brand", n)) for n in brands) + " → To Breaches.")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    # setup / check print "✓" and "→": where the output can't hold them (a redirected Windows
    # console), print "?" instead of crashing. The transform's own XML is ASCII (xmlout).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "run":
        return cmd_run(argv[1:])
    if argv and argv[0] == "setup":
        return cmd_setup(argv[1:])
    if argv and argv[0] == "check":
        return cmd_check(argv[1:])
    cmd = PACKAGE.replace("_", "-")
    print(
        f"Maltego transforms: data breaches, stealer logs and online accounts.\n\n"
        f"  {cmd} setup     asks for your API key, writes a .mtz file to import in Maltego\n"
        f"  {' ' * len(cmd)}           (--max-results N: results per run, up to {st.MAX_RESULTS})\n"
        f"  {cmd} check     checks the key and the setup (free)\n"
        f"  {cmd} run ...   what Maltego runs for each transform (prints XML)\n\n"
        f"Windows: py -m {PACKAGE}.local setup"
    )
    return 0 if not argv or argv[0] in ("-h", "--help", "help") else 2
