"""Comedy clubs' own calendars: Zanies, the Den Theatre and the Lincoln Lodge.

Each page is read two ways. First we look for schema.org event data hidden in
the page (many ticketing systems add it). If there is none, we fall back to
reading the listing text: a show link, then a date line such as
"Tue, Dec 15", then a time such as "Show: 7 pm".
"""

import datetime as dt
import re

from ..common import (DATE_TEXT_RE, area_for, clean, date_from_text, event, iso_parts, jsonld_events,
                      jsonld_place, parse_time, soup, text_lines, window)

NAME = "Chicago comedy clubs (Zanies, The Den Theatre, The Lincoln Lodge)"
LINK = "https://chicago.zanies.com/"

CLUBS = [
    # (page, venue name, neighborhood, pattern for links to a single show)
    ("https://chicago.zanies.com/", "Zanies", "Old Town", r"zanies\.com/show/|etix\.com/ticket/p/"),
    ("https://thedentheatre.com/calendar", "The Den Theatre", "Wicker Park", r"thedentheatre\.com/performances/"),
    ("https://www.thelincolnlodge.com/calendar", "The Lincoln Lodge", "Logan Square", r"thelincolnlodge\.com/.+|tix|ticket"),
]
DEN_DATE = re.compile(r"/performances/(\d{4})/(\d{1,2})/(\d{1,2})/")


def fetch():
    out, errors = [], []
    for url, venue, area, link_re in CLUBS:
        try:
            out += club(url, venue, area, re.compile(link_re, re.I))
        except Exception as e:
            errors.append(f"{venue}: {e}")
    if not out and errors:
        raise RuntimeError("; ".join(errors))
    return out


def club(url, venue, area, link_re):
    page = soup(url)
    lo, hi = window(60)
    found = from_jsonld(jsonld_events(page), venue, area)
    if not found:
        found = from_text(text_lines(page, url), venue, area, link_re)
    return [e for e in found if lo.isoformat() <= e["d"] <= hi.isoformat()]


def from_jsonld(items, venue, area):
    out = []
    for x in items:
        d, tm = iso_parts(x.get("startDate"))
        if not d:
            continue
        place, addr = jsonld_place(x)
        out.append(event("comedy", "comedy", x.get("name"), d, place or venue,
                         a=area_for(place, addr) or area, w=clean(x.get("description"), 200) or "Stand-up.",
                         tm=tm, u=x.get("url") if isinstance(x.get("url"), str) else ""))
    return out


def from_text(lines, venue, area, link_re):
    out, seen = [], set()
    for i, (txt, href) in enumerate(lines):
        if not href or not link_re.search(href) or DATE_TEXT_RE.fullmatch(txt):
            continue
        if len(txt) < 3 or re.search(r"tickets?|buy|more|info|details|calendar|sold out", txt, re.I):
            continue
        nxt = [t for t, _ in lines[i + 1:i + 8]]
        prev = [t for t, _ in lines[max(0, i - 3):i]]
        m = DEN_DATE.search(href)
        if m:
            try:
                d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                d = None
        else:
            d = next((date_from_text(t) for t in nxt + prev if DATE_TEXT_RE.search(t)), None)
        if not d:
            continue
        key = (txt.lower(), d)
        if key in seen:
            continue
        seen.add(key)
        show = next((t for t in nxt if re.search(r"\bshow\b", t, re.I) and parse_time(t)), "")
        tm = parse_time(re.sub(r".*\bshow\b", "", show, flags=re.I)) if show else \
            next((parse_time(t) for t in nxt if parse_time(t) and not re.search(r"doors", t, re.I)), "")
        out.append(event("comedy", "comedy", txt, d, venue, a=area, w="Stand-up.", tm=tm, u=href))
    return out
