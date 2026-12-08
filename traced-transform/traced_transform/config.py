"""Server configuration, from environment variables.

One server serves one brand: the brand's site is TRACED_BASE_URL and its name appears in the
transform names ("To Breaches [Traced]"). Run one server (one seed URL) per brand.
"""

import os
import re


def _load_dotenv(path: str = ".env") -> None:
    """KEY=value lines from .env in the working folder; variables already set win."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip().removeprefix("export ").strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, default)))
    except ValueError:
        return default


#: the brand's site; the API is at {BASE_URL}/api/v1
BASE_URL = os.environ.get("TRACED_BASE_URL", "https://traced.sh").rstrip("/")
#: the brand's name, shown in transform names and messages
BRAND = os.environ.get("TRACED_BRAND", "Traced").strip() or "Traced"
#: namespace of the transforms and of the brand's own entity types (lowercase letters, digits, dots)
NS = re.sub(r"[^a-z0-9.]", "", os.environ.get("TRACED_NS", "traced").lower()) or "traced"

#: how long a transform waits for a search to finish (seconds), per kind of source
WAIT_FAST = _int("TRACED_WAIT_FAST", 120)  # breaches, stealer logs
WAIT_ONLINE = _int("TRACED_WAIT_ONLINE", 300)  # online accounts: a live check, can take minutes
# installed version: Maltego shows a local transform's results only when it ends, so it draws what
# was found within this many seconds (or once nothing new came for LOCAL_QUIET) and says to run it
# again (free) for the rest, instead of keeping Maltego waiting for minutes of online checks
LOCAL_WAIT = _int("TRACED_LOCAL_WAIT", 20)
LOCAL_QUIET = _int("TRACED_LOCAL_QUIET", 5)
POLL_EVERY = 2.0

#: a search already run with the same key, type, value and sources is read again (free) for this long
REUSE_HOURS = _int("TRACED_REUSE_HOURS", 24)

#: most entities per result record (pivots), so one huge breach row can't flood the graph
MAX_PIVOTS_PER_RECORD = 25

#: searches one account may run at a time on the site;
#: more transforms at once wait here for a free slot instead of being refused
MAX_RUNNING = _int("TRACED_MAX_RUNNING", 3)

API_URL = f"{BASE_URL}/api/v1"
