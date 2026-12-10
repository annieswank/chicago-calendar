"""Theatre in Chicago's "coming soon" and "now playing" pages. Each show is a
title link (to /show-name/12345/), then a date line ("Dec 12 - Jan 24, 2027"),
then the theater's name."""

import re

from ..common import (DATE_TEXT_RE, area_for, date_range_from_text, event, looks_comedy,
                      looks_classical, soup, text_lines, window)

NAME = "Theatre in Chicago"
LINK = "https://www.theatreinchicago.com/comingsoon.php"
PAGES = ["https://www.theatreinchicago.com/comingsoon.php",
         "https://www.theatreinchicago.com/nowplayingrs.php"]
SHOW_LINK = re.compile(r"theatreinchicago\.com/[^/?#]+/\d+/?$")


def fetch():
    out, errors = [], []
    for url in PAGES:
        try:
            out += parse(text_lines(soup(url), url))
        except Exception as e:  # one page failing shouldn't lose the other
            errors.append(e)
    if not out and errors:
        raise errors[0]
    return out


def parse(lines):
    lo, hi = window(90)
    out, seen = [], set()
    for i, (txt, href) in enumerate(lines):
        if not SHOW_LINK.search(href) or DATE_TEXT_RE.fullmatch(txt) or len(txt) < 2:
            continue
        nxt = lines[i + 1:i + 6]
        di = next((k for k, (t, _) in enumerate(nxt) if DATE_TEXT_RE.match(t)), None)
        if di is None or di + 1 >= len(nxt):
            continue
        start, end = date_range_from_text(nxt[di][0])
        venue = nxt[di + 1][0]
        if not start or (end or start) < lo or start > hi:
            continue
        key = (txt.lower(), start)
        if key in seen:
            continue
        seen.add(key)
        desc = next((t for t, h in nxt[di + 2:] if len(t) > 40 and not h), "")
        c = "comedy" if looks_comedy(txt) else "classical" if looks_classical(txt) and "opera" in txt.lower() else "stage"
        out.append(event("tic", c, txt, start, venue, a=area_for(venue), w=desc, u=href, e=end))
    return out
