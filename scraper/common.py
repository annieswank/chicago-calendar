"""Shared helpers for the source fetchers.

Every fetcher returns a list of event dicts that use the same short keys as
events.json (see the README), plus "src", the id of the source it came from.
"""

import datetime as dt
import html
import re
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

CHICAGO = ZoneInfo("America/Chicago")

# A plain browser-like User-Agent. Some venue sites refuse unknown clients.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 chicago-calendar"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

session = requests.Session()
session.headers.update(HEADERS)


def get(url, **params):
    """Download a URL and return the response, raising on HTTP errors."""
    r = session.get(url, params=params or None, timeout=45)
    r.raise_for_status()
    return r


def soup(url, **params):
    return BeautifulSoup(get(url, **params).text, "lxml")


def today():
    return dt.datetime.now(CHICAGO).date()


def window(days=90):
    """The date range the calendar covers: today through `days` ahead."""
    t = today()
    return t, t + dt.timedelta(days=days)


# ---------- text clean-up ----------

def clean(s, limit=None):
    """Strip HTML tags and entities, collapse spaces, and optionally shorten."""
    if not s:
        return ""
    s = html.unescape(str(s))
    if "<" in s:
        s = BeautifulSoup(s, "lxml").get_text(" ")
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        cut = s[:limit].rsplit(" ", 1)[0].rstrip(",;:-")
        s = cut + "…"
    return s


def https(u):
    """Only keep https links (the page refuses anything else)."""
    u = (u or "").strip()
    if u.startswith("http://"):
        u = "https://" + u[7:]
    return u if u.startswith("https://") else ""


# ---------- dates and times ----------

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def month_num(name):
    return MONTHS.get(name[:3].lower())


def nearest_year(month, day, ref=None):
    """Pick the year that puts month/day closest to today (listings rarely give a year)."""
    ref = ref or today()
    best = None
    for y in (ref.year - 1, ref.year, ref.year + 1):
        try:
            d = dt.date(y, month, day)
        except ValueError:
            continue
        if best is None or abs((d - ref).days) < abs((best - ref).days):
            best = d
    return best


def fmt_time(t):
    """datetime.time -> '7:30 pm' or '7 pm'."""
    if t is None:
        return ""
    h = t.hour % 12 or 12
    ap = "am" if t.hour < 12 else "pm"
    return f"{h} {ap}" if t.minute == 0 else f"{h}:{t.minute:02d} {ap}"


TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?\s*m\b\.?", re.I)


def parse_time(s):
    """Find the first clock time in text like '7:30 p.m.' or '7pm'; return '7:30 pm'."""
    m = TIME_RE.search(s or "")
    if not m:
        if re.search(r"\bnoon\b", s or "", re.I):
            return "12 pm"
        return ""
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3).lower()
    if not 1 <= h <= 12 or mi > 59:
        return ""
    return f"{h} {ap}m" if mi == 0 else f"{h}:{mi:02d} {ap}m"


def iso_parts(s):
    """'2026-12-16T18:00:00-06:00' or '2026-12-16 18:00:00' -> (date, '6 pm' or '')."""
    if not s:
        return None, ""
    s = str(s).strip().replace(" ", "T", 1)
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        try:
            return dt.date.fromisoformat(s[:10]), ""
        except ValueError:
            return None, ""
    if d.tzinfo:
        d = d.astimezone(CHICAGO)
    tm = "" if (d.hour, d.minute) == (0, 0) else fmt_time(d.time())
    return d.date(), tm


# ---------- deciding what kind of event it is ----------

def has(text, words):
    t = (text or "").lower()
    return any(re.search(r"\b" + w + r"\b", t) for w in words)


COMEDY = [r"comedy", r"comedian", r"comedians", r"comedic", r"stand-?up", r"improv\w*", r"sketch",
          r"laughs?", r"roast", r"funniest", r"funny", r"jokes?", r"zanies", r"second city",
          r"lincoln lodge", r"annoyance", r"laugh factory", r"comedy bar"]
CLASSICAL = [r"symphon\w*", r"orchestra\w*", r"philharmoni\w*", r"chamber music", r"chamber",
             r"string quartet", r"quartet", r"quintet", r"trio", r"sonatas?", r"concertos?",
             r"baroque", r"choir", r"chorale", r"choral", r"chorus", r"recital", r"opera",
             r"cantata", r"oratorio", r"messiah", r"bach", r"mozart", r"beethoven", r"brahms",
             r"schubert", r"tchaikovsky", r"mahler", r"handel", r"vivaldi", r"chopin",
             r"conductor", r"pianist", r"violinist", r"cellist", r"organ recital", r"wind ensemble",
             r"cso", r"bienen"]
TALK = [r"lectures?", r"talks?", r"conversation", r"in conversation", r"panel", r"discussion",
        r"author", r"book launch", r"reading", r"readings", r"colloquium", r"symposium",
        r"keynote", r"q&a", r"speaker", r"speaks", r"forum"]
NOT_PUBLIC_TALK = [r"dissertation", r"defense", r"thesis", r"office hours", r"orientation",
                   r"workshop", r"training", r"info session", r"information session",
                   r"deadline", r"webinar series for staff", r"faculty meeting", r"journal club",
                   r"lab meeting", r"advising", r"registration", r"commencement", r"study group",
                   r"student group", r"meeting", r"job talk", r"brown bag"]


def looks_comedy(text):
    return has(text, COMEDY)


def looks_classical(text):
    return has(text, CLASSICAL)


def looks_talk(text):
    return has(text, TALK) and not has(text, NOT_PUBLIC_TALK)


# ---------- building an event ----------

def event(src, c, t, d, v, a="", w="", tm="", u="", e=None, f=False, tag=""):
    """Build one listing with the short keys the page expects."""
    ev = {"src": src, "c": c, "t": clean(t, 140), "d": d.isoformat(), "v": clean(v, 90) or "See listing",
          "a": clean(a, 40) or "Chicago", "w": clean(w, 240)}
    if e and e > d:
        ev["e"] = e.isoformat()
    if tm:
        ev["tm"] = tm
    if https(u):
        ev["u"] = https(u)
    if f:
        ev["f"] = 1
    if tag:
        ev["tag"] = tag
    return ev


# ---------- neighborhoods for venues the sources name often ----------

AREAS = [
    (r"symphony center|orchestra hall|civic opera|lyric opera|auditorium theatre|goodman|cadillac palace|"
     r"nederlander|cibc|james m\. nederlander|harris theater|pritzker pavilion|chicago cultural center|"
     r"fine arts building|studebaker|ruth page|chicago temple|harold washington library|"
     r"\broosevelt university\b|ganz hall|art institute|columbia college|182 n\. wabash", "Loop"),
    (r"newberry|fourth presbyterian|holy name|driehaus|chicago shakespeare|navy pier|"
     r"museum of contemporary art|lookingglass|water tower|broadway playhouse|loyola.*water tower", "Near North"),
    (r"second city|zanies|up comedy|judy's beat|donny's skybox|de maat|piper's alley|a red orchid", "Old Town"),
    (r"steppenwolf|royal george|victory gardens|biograph|kingston mines|apollo theater", "Lincoln Park"),
    (r"den theatre|chopin theatre|flat iron|wicker park", "Wicker Park"),
    (r"lincoln lodge|logan square|comfort station|cole's", "Logan Square"),
    (r"annoyance|stage 773|theater wit|briar street|vic theatre|laugh factory|mercury theater|"
     r"music box|athenaeum|steppenwolf 1700|ioimprov|io theater|lakeview|comedy clubhouse", "Lakeview"),
    (r"riviera|uptown|green mill|aragon|black ensemble|kenan", "Uptown"),
    (r"court theatre|logan center|rockefeller chapel|mandel hall|university of chicago|uchicago|"
     r"hyde park|ida noyes|oriental institute|isac|smart museum|bond chapel|fulton recital", "Hyde Park"),
    (r"northwestern|evanston|pick-staiger|ryan center|galvin|block museum|bienen|"
     r"wirtz center|josephine louis", "Evanston"),
    (r"grace lutheran.*river forest|river forest|oak park", "Oak Park"),
    (r"skokie|north shore center", "Skokie"),
    (r"chicago theological|st\.? james cathedral", "Near North"),
    (r"porchlight|writers theatre|glencoe", "Glencoe"),
    (r"emerald city|edge theater|edgewater|raven theatre", "Edgewater"),
    (r"timeline theatre|lincoln square|old town school|davis theater", "Lincoln Square"),
    (r"pilsen|national museum of mexican art", "Pilsen"),
    (r"online|zoom|virtual", "Virtual"),
]


def area_for(*texts):
    blob = " ".join(t or "" for t in texts).lower()
    for pat, area in AREAS:
        if re.search(pat, blob):
            return area
    return ""


# ---------- reading ordinary web pages ----------

def text_lines(page, base=""):
    """Walk a page's visible text in reading order.

    Returns a list of (text, href) pairs, one per piece of text, where href is
    the link the text sits inside (or ""). Listing pages are easiest to read
    this way: a title link, then its date line, then its venue line, and so on.
    """
    from urllib.parse import urljoin
    out = []
    body = page.body or page
    for tag in body.find_all(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    for s in body.find_all(string=True):
        t = clean(s)
        if not t:
            continue
        a = s.find_parent("a")
        href = urljoin(base, a.get("href", "")) if a is not None and a.get("href") else ""
        if out and a is not None and out[-1][2] is a:
            out[-1] = (out[-1][0] + " " + t, href, a)  # pieces of one link's text
        else:
            out.append((t, href, a))
    return [(t, h) for t, h, _ in out]


def jsonld_events(page):
    """Events a page describes in schema.org JSON-LD, if it has any."""
    import json
    found = []

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            typ = x.get("@type")
            types = typ if isinstance(typ, list) else [typ]
            if any(isinstance(t, str) and t.endswith("Event") for t in types):
                found.append(x)
            for k in ("@graph", "itemListElement", "item", "subEvent", "event", "events"):
                if k in x:
                    walk(x[k])

    for tag in page.find_all("script", type="application/ld+json"):
        try:
            walk(json.loads(tag.string or tag.get_text() or "null"))
        except ValueError:
            continue
    return found


def jsonld_place(x):
    loc = x.get("location") or {}
    if isinstance(loc, list):
        loc = loc[0] if loc else {}
    if isinstance(loc, str):
        return loc, ""
    addr = loc.get("address") or ""
    if isinstance(addr, dict):
        addr = " ".join(str(addr.get(k, "")) for k in ("streetAddress", "addressLocality"))
    return clean(loc.get("name")), clean(addr)


DATE_TEXT_RE = re.compile(
    r"(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+)?"
    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:,?\s+(\d{4}))?", re.I)


def date_from_text(s, ref=None):
    """'Tue, Dec 15' / 'Dec 17, 2026' / 'December 9' -> date (year guessed when missing)."""
    m = DATE_TEXT_RE.search(s or "")
    if not m:
        return None
    mo, day, yr = month_num(m.group(1)), int(m.group(2)), m.group(3)
    try:
        return dt.date(int(yr), mo, day) if yr else nearest_year(mo, day, ref)
    except ValueError:
        return None


def date_range_from_text(s):
    """'Dec 12 - Jan 24, 2027' -> (2026-12-12, 2027-01-24); 'Dec 11' -> (2026-12-11, None)."""
    parts = re.split(r"\s+[-–—]\s+|\s+through\s+|\s+to\s+", s or "", maxsplit=1)
    if len(parts) == 2:
        end = date_from_text(parts[1])
        m = DATE_TEXT_RE.search(parts[0])
        if end and m:
            mo, day = month_num(m.group(1)), int(m.group(2))
            yr = int(m.group(3)) if m.group(3) else (end.year if mo <= end.month else end.year - 1)
            try:
                return dt.date(yr, mo, day), end
            except ValueError:
                return None, None
    return date_from_text(s), None
