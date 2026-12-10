"""The Newberry Library's public programs. Each listing is a title link to
/calendar/<name>, followed by a date ("Dec 17, 2026"), a time
("5:30pm–7:00pm") and a place ("At the Newberry – Trienens Galleries")."""

import re

from ..common import (DATE_TEXT_RE, date_from_text, event, looks_classical, parse_time, soup,
                      text_lines, window)

NAME = "Newberry Library public programs"
LINK = "https://www.newberry.org/events/category/public-programming"
EVENT_LINK = re.compile(r"newberry\.org/calendar/[^/?#]+/?$")


def fetch():
    return parse(text_lines(soup(LINK), LINK))


def parse(lines):
    lo, hi = window(90)
    out, seen = [], set()
    for i, (txt, href) in enumerate(lines):
        if not EVENT_LINK.search(href) or href in seen or DATE_TEXT_RE.fullmatch(txt):
            continue
        nxt = [t for t, _ in lines[i + 1:i + 6]]
        d = next((date_from_text(t) for t in nxt if DATE_TEXT_RE.match(t)), None)
        if not d or not lo <= d <= hi:
            continue
        seen.add(href)
        tm = next((parse_time(t) for t in nxt if parse_time(t)), "")
        place = next((t for t in nxt if re.match(r"(at the newberry|hybrid|online|virtual|zoom)", t, re.I)), "")
        online = bool(re.match(r"(online|virtual|zoom)", place, re.I))
        room = re.split(r"\s+[–-]\s+", place, maxsplit=1)
        w = f"In {room[1]}." if len(room) == 2 and not online else ("Online." if online else "")
        if place.lower().startswith("hybrid"):
            w = "In person or online."
        c = "classical" if looks_classical(txt) else "talks"
        out.append(event("newberry", c, txt, d, "Online" if online else "Newberry Library",
                         a="Virtual" if online else "Near North", w=w, tm=tm, u=href, tag="Library"))
    return out
