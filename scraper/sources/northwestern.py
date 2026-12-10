"""Northwestern University's PlanIt Purple calendar, XML feed, public events
only. The feed is noisy, so we keep lectures/talks and classical concerts."""

import xml.etree.ElementTree as ET

from ..common import (area_for, clean, event, get, iso_parts, looks_classical, looks_talk,
                      parse_time, today)

NAME = "Northwestern PlanIt Purple"
LINK = "https://planitpurple.northwestern.edu/"
FEED = "https://planitpurple.northwestern.edu/xmlfeed"


def fetch():
    t = today()
    xml = get(FEED, cal=0, audience=3, days=60, start=t.strftime("%m-%d-%Y")).content
    root = ET.fromstring(xml)
    return [ev for ev in map(convert, root.iter("event")) if ev]


def text(el, path):
    x = el.find(path)
    return (x.text or "").strip() if x is not None and x.text else ""


def convert(el):
    if text(el, "cancelled").lower() in ("1", "true", "yes"):
        return None
    title = clean(text(el, "title"))
    desc = clean(text(el, "description"))
    group = clean(text(el, "group/name"))
    cat = clean(text(el, "category-name"))
    blob = f"{title} {group} {cat}"
    if looks_classical(blob) and not looks_talk(title):
        c = "classical"
    elif looks_talk(f"{title} {cat}"):
        c = "talks"
    else:
        return None
    d, tm = iso_parts(text(el, "isodate"))
    if not d:
        return None
    tm = tm or parse_time(text(el, "time"))
    loc = clean(text(el, "location")) or clean(text(el, "address/building_name"))
    city = clean(text(el, "address/city"))
    cost = clean(text(el, "cost")).lower()
    return event("nu", c, title, d, loc, a=area_for(loc, city) or city or "Evanston",
                 w=desc, tm=tm, u=text(el, "externalurl") or text(el, "ppurl"),
                 f=cost.startswith("free"), tag="Campus")
