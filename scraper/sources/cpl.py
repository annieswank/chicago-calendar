"""Chicago Public Library events, from the city's open data portal
(dataset vsdy-d8k7). We keep author events, lectures and adult concerts."""

from ..common import area_for, clean, event, get, iso_parts, looks_classical, looks_talk, window

NAME = "Chicago Public Library events (city data portal)"
LINK = "https://data.cityofchicago.org/d/vsdy-d8k7"
API = "https://data.cityofchicago.org/resource/vsdy-d8k7.json"


def fetch():
    start, end = window(60)
    rows = get(API, **{
        "$where": f"start >= '{start.isoformat()}T00:00:00' AND start < '{end.isoformat()}T00:00:00'",
        "$limit": 10000,
        "$order": "start",
    }).json()
    return [ev for ev in map(convert, rows) if ev]


def convert(r):
    if r.get("cancelled"):
        return None
    types = r.get("event_types") or ""
    aud = r.get("event_audiences") or ""
    title = clean(r.get("title"))
    desc = clean(r.get("description"))
    if aud and "Adult" not in aud:
        return None  # children's and teen programs
    if "Lectures" in types or "Author Events" in types:
        c = "talks"
    elif "Art, Music and Performances" in types and looks_classical(f"{title} {desc}"):
        c = "classical"
    elif ("History and Genealogy" in types or "Health and Science" in types) and looks_talk(title):
        c = "talks"
    else:
        return None
    d, tm = iso_parts(r.get("start"))
    if not d:
        return None
    branch = clean(r.get("location_name"))
    venue = "Online" if "virtual" in branch.lower() or "online" in branch.lower() else (
        branch if "library" in branch.lower() or not branch else f"{branch} Library")
    page = r.get("event_page") or {}
    return event("cpl", c, title, d, venue, a=area_for(branch) or ("Virtual" if venue == "Online" else ""),
                 w=desc, tm=tm, u=page.get("url") if isinstance(page, dict) else "", f=True,
                 tag="Library")
