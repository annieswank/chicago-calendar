"""Choose Chicago, the city's tourism site. Its events calendar has a public
JSON API (WordPress "The Events Calendar"), which gives comedy and theater."""

from ..common import (area_for, clean, event, get, iso_parts, looks_classical,
                      looks_comedy, window)

NAME = "Choose Chicago events"
LINK = "https://www.choosechicago.com/events/"
API = "https://www.choosechicago.com/wp-json/tribe/events/v1/events"
MAX_PAGES = 30


def fetch():
    start, end = window(60)
    out = []
    for cat in ("music-comedy", "theater-performing-arts"):
        url, params, pages = API, {"categories": cat, "start_date": start.isoformat(),
                                   "end_date": end.isoformat(), "per_page": 50}, 0
        while url and pages < MAX_PAGES:
            j = get(url, **params).json()
            pages += 1
            for e in j.get("events", []):
                ev = convert(e)
                if ev:
                    out.append(ev)
            url, params = j.get("next_rest_url"), {}
    return out


def convert(e):
    title = clean(e.get("title"))
    desc = clean(e.get("description"))
    venue = e.get("venue") or {}
    if isinstance(venue, list):
        venue = venue[0] if venue else {}
    vname = clean(venue.get("venue"))
    cats = {c.get("slug") for c in e.get("categories") or []}

    if looks_comedy(f"{title} {vname}") or ("music-comedy" in cats and looks_comedy(desc)):
        c = "comedy"
    elif looks_classical(f"{title} {vname}"):
        c = "classical"
    elif "theater-performing-arts" in cats:
        c = "stage"
    else:
        return None  # pop, rock and other music are outside the calendar's scope

    d, tm = iso_parts(e.get("start_date"))
    d2, _ = iso_parts(e.get("end_date"))
    if not d:
        return None
    if e.get("all_day"):
        tm = ""
    cost = clean(e.get("cost"))
    return event("choose", c, title, d, vname, a=area_for(vname, venue.get("address")),
                 w=desc, tm=tm, u=e.get("url") or e.get("website"), e=d2,
                 f=cost.lower() in ("free", "$0"))
