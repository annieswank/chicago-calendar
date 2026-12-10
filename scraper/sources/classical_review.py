"""Chicago Classical Review's concert calendar, read from its RSS feed.

Each feed item is a day's (or a few days') listings. Inside, every concert is
a paragraph with one fact per line:

    Lyric Opera<br>Donizetti: <em>Don Pasquale</em><br>...<br>2 p.m. Civic Opera House<br>lyricopera.org

and a paragraph holding just a date ("December 17") starts a new day.
"""

import re
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

from ..common import (TIME_RE, area_for, clean, event, get, month_num, nearest_year, parse_time,
                      window)

NAME = "Chicago Classical Review calendar"
LINK = "https://chicagoclassicalreview.com/category/calendar"
FEED = "https://chicagoclassicalreview.com/category/calendar/feed/"
PERFORMER_RE = re.compile(
    r",\s*(?:conductor|piano|violin|viola|cello|organ|harpsichord|guitar|flute|director|soprano|"
    r"mezzo|alto|tenor|baritone|bass)\b|\b(?:pianist|violinist|cellist|organist|guitarist|soloist)\b", re.I)
NS = {"content": "http://purl.org/rss/1.0/modules/content/"}

DATE_RE = re.compile(
    r"^(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+)?"
    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:,\s*\d{4})?$", re.I)
TIME_VENUE_RE = re.compile(
    r"^((?:\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)|noon)"
    r"(?:\s*(?:and|&|,)\s*\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?))?)\s+(.+)$", re.I)
SITE_RE = re.compile(r"^(?:https?://)?(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:org|com|edu|net|us|info)(?:/\S*)?$", re.I)


def fetch():
    lo, hi = window(90)
    out, seen = [], set()
    for page in (1, 2, 3):
        try:
            xml = get(FEED, paged=page).content if page > 1 else get(FEED).content
        except Exception:
            if page == 1:
                raise
            break
        for item in ET.fromstring(xml).iter("item"):
            link = (item.findtext("link") or "").strip()
            if link in seen:
                continue
            seen.add(link)
            body = item.findtext("content:encoded", default="", namespaces=NS)
            for ev in parse_post(item.findtext("title") or "", body, link):
                if lo.isoformat() <= ev["d"] <= hi.isoformat():
                    out.append(ev)
    return out


def to_date(s):
    m = DATE_RE.match(clean(s))
    if not m:
        return None
    mo = month_num(m.group(1))
    return nearest_year(mo, int(m.group(2))) if mo else None


def lines_of(block):
    """Split a paragraph into its <br>-separated lines of plain text."""
    for br in block.find_all("br"):
        br.replace_with("\n")
    return [clean(x) for x in block.get_text().split("\n") if clean(x)]


def parse_post(title, body, link):
    day = to_date(title)
    out = []
    for block in BeautifulSoup(body or "", "lxml").find_all(["p", "h2", "h3", "h4", "h5", "h6"]):
        lines = lines_of(block)
        if not lines:
            continue
        if len(lines) == 1 and to_date(lines[0]):
            day = to_date(lines[0])
            continue
        if day is None:
            continue
        ev = parse_entry(lines, day, link)
        if ev:
            out.append(ev)
    return out


def parse_entry(lines, day, link):
    tv_i = next((i for i, x in enumerate(lines) if TIME_VENUE_RE.match(x)), None)
    if tv_i is None or tv_i == 0:
        return None  # not a concert listing (an intro paragraph or note)
    when, venue = TIME_VENUE_RE.match(lines[tv_i]).groups()
    times = [parse_time(m.group(0)) for m in TIME_RE.finditer(when)] or [parse_time(when)]
    tm = " and ".join(t for t in times if t)
    head = lines[:tv_i]
    tail = lines[tv_i + 1:]
    site = next((x for x in tail if SITE_RE.match(x)), "")
    free = any("free" in x.lower() for x in tail + head)
    presenter = head[0]
    rest = head[1:]
    # Title: presenter plus the program line when there is one ("Lyric Opera: Donizetti: Don Pasquale").
    program = next((x for x in rest if not PERFORMER_RE.search(x)), "")
    t = f"{presenter}: {program}" if program else presenter
    w = "; ".join(x for x in rest if x != program)
    u = site if site.lower().startswith("http") else (f"https://{site}" if site else link)
    return event("ccr", "classical", t, day, venue, a=area_for(venue, presenter), w=w or program,
                 tm=tm, u=u, f=free)
