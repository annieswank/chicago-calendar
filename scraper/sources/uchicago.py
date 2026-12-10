"""University of Chicago events calendar (LiveWhale), JSON feed of events open
to the public. Gives lectures, concerts and Court Theatre."""

from ..common import (area_for, clean, event, get, iso_parts, looks_classical,
                      NOT_PUBLIC_TALK, has, window)

NAME = "University of Chicago events"
LINK = "https://events.uchicago.edu/"
FEED = ("https://events.uchicago.edu/live/json/events/audience/Open%20to%20the%20Public/"
        "start_date/{start}/end_date/{end}/max/1000/"
        "response_fields/location,summary,group_title,event_types,cost/")

TALK_TYPES = {"Lectures-Seminars", "Discussions-Forums", "Readings", "Conference-Symposium"}
SKIP_GROUPS = ("registrar", "it services", "academic technologies", "professional",
               "career", "admissions", "human resources", "student")


def fetch():
    start, end = window(60)
    j = get(FEED.format(start=start.isoformat(), end=end.isoformat())).json()
    rows = j.get("data", j) if isinstance(j, dict) else j
    return [ev for ev in map(convert, rows or []) if ev]


def types_of(r):
    t = r.get("event_types") or []
    if isinstance(t, str):
        t = [x.strip() for x in t.split(",")]
    return set(t)


def convert(r):
    if r.get("is_canceled"):
        return None
    title = clean(r.get("title"))
    group = clean(r.get("group_title"))
    if any(s in group.lower() for s in SKIP_GROUPS):
        return None
    types = types_of(r)
    summary = clean(r.get("summary"))
    if "Concerts" in types and looks_classical(f"{title} {summary} {group}"):
        c = "classical"
    elif "Theater" in types and group == "Court Theatre":
        c = "stage"
    elif types & TALK_TYPES and not has(title, NOT_PUBLIC_TALK):
        c = "talks"
    else:
        return None
    if r.get("is_all_day") and c != "stage":
        return None  # all-day items are exhibitions and deadlines, not talks
    d, tm = iso_parts(r.get("date_iso"))
    d2, _ = iso_parts(r.get("date2_iso"))
    if not d:
        return None
    loc = clean(r.get("location")) or group
    cost = clean(r.get("cost")).lower()
    return event("uc", c, title, d, loc, a=area_for(loc) or "Hyde Park",
                 w=summary or group, tm=tm, u=r.get("url"), e=d2 if c == "stage" else None,
                 f=cost.startswith("free"), tag="Campus" if c != "stage" else "")
