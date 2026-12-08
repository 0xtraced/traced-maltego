"""The local transforms: the same searches as the server's, by plain type names (no SDK)."""

from __future__ import annotations

from dataclasses import dataclass

#: what a search transform searches: sources, title, which wait (fast / online)
WHAT: dict[str, tuple[list[str], str, str]] = {
    "breaches": (["leaks"], "To Breaches", "fast"),
    "stealers": (["stealers"], "To Stealer Logs", "fast"),
    "online": (["modules"], "To Online Accounts", "online"),
    "all": (["leaks", "stealers", "modules"], "Everything", "online"),
}
HINT = {
    "breaches": "breached and leaked databases",
    "stealers": "infostealer malware logs and leaked URL · login · password combos",
    "online": "accounts registered on online services (a live check: can take a few minutes)",
    "all": "data breaches, stealer logs and online accounts (every source: the highest cost)",
}

#: input entity type → (search type, slug, transforms); mirrors transforms.INPUTS on the server
INPUTS: list[tuple[str, str, str, list[str]]] = [
    ("maltego.EmailAddress", "email", "email", ["breaches", "stealers", "online", "all"]),
    ("maltego.Alias", "username", "alias", ["breaches", "stealers", "online", "all"]),
    ("maltego.PhoneNumber", "phone", "phone", ["breaches", "stealers", "online", "all"]),
    ("maltego.Person", "name", "person", ["breaches", "stealers", "online", "all"]),
    ("maltego.Domain", "domain", "domain", ["stealers"]),
]

#: the brand's own entity types: suffix, value property, display names, description
RECORDS: list[tuple[str, str, str, str, str]] = [
    ("Breach", "breach.name", "Data Breach", "Data Breaches", "A breached or leaked database where the searched value was found"),
    ("StealerLog", "stealer.name", "Stealer Log", "Stealer Logs", "An infostealer malware log, or a leaked URL · login · password combo"),
    ("OnlineAccount", "account.site", "Online Account", "Online Accounts", "An account registered on an online service"),
]
VALUE_PROP = {r[0]: r[1] for r in RECORDS}


@dataclass(frozen=True)
class Transform:
    id: str
    display: str
    description: str
    input_type: str
    #: "search" | "contents" | "page"
    action: str
    search_type: str = ""
    what: str = ""


def transforms(ns: str, brand: str, reuse_hours: int) -> list[Transform]:
    out: list[Transform] = []
    for input_type, search_type, slug, whats in INPUTS:
        for what in whats:
            title = WHAT[what][1]
            out.append(Transform(
                id=f"{ns}.local.{slug}_to_{what}",
                display=f"{title} [{brand}]",
                description=f"Searches {HINT[what]} for this {search_type}. Uses credits of your {brand} account; running it again within {reuse_hours} h is free.",
                input_type=input_type,
                action="search",
                search_type=search_type,
                what=what,
            ))
    for suffix, _prop, display, _plural, _desc in RECORDS:
        out.append(Transform(
            id=f"{ns}.local.{suffix.lower()}_to_contents",
            display=f"To Contents [{brand}]",
            description=f"The emails, usernames, phones, names, IP addresses, passwords and addresses found in this {display.lower()}, as on the plate. Free: no new search.",
            input_type=f"{ns}.{suffix}",
            action="contents",
        ))
    out.append(Transform(
        id=f"{ns}.local.breach_to_page",
        display=f"To Breach Page [{brand}]",
        description=f"The breach in {brand}'s free breach directory: what leaked and when. Free.",
        input_type=f"{ns}.Breach",
        action="page",
    ))
    return out
