"""Checks that each reader understands the layout its source uses.

The samples below copy the shape of each site's listings, so a test failing
here means the parsing code broke, not the site. Run with:  python -m pytest
"""

import datetime as dt
import json

import pytest
from bs4 import BeautifulSoup

from scraper import build, common
from scraper.sources import (choose_chicago, classical_review, comedy_clubs, cpl, newberry,
                             northwestern, theatre_in_chicago, uchicago)

TODAY = dt.date(2026, 12, 10)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(common, "today", lambda: TODAY)
    for mod in (classical_review, comedy_clubs, cpl, newberry, northwestern, theatre_in_chicago,
                uchicago, choose_chicago, build):
        if hasattr(mod, "today"):
            monkeypatch.setattr(mod, "today", lambda: TODAY)
        if hasattr(mod, "window"):
            monkeypatch.setattr(mod, "window",
                                lambda days=90: (TODAY, TODAY + dt.timedelta(days=days)))


def lines(html, base="https://example.org/"):
    return common.text_lines(BeautifulSoup(html, "lxml"), base)


def test_helpers():
    assert common.parse_time("2 p.m. Civic Opera House") == "2 pm"
    assert common.parse_time("7:30pm") == "7:30 pm"
    assert common.iso_parts("2026-12-16T18:00:00.000") == (dt.date(2026, 12, 16), "6 pm")
    assert common.iso_parts("2026-12-09T00:00:00-06:00") == (dt.date(2026, 12, 9), "")
    assert common.date_range_from_text("Dec 12 - Jan 24, 2027") == (dt.date(2026, 12, 12), dt.date(2027, 1, 24))
    assert common.date_from_text("Tue, Jan 5") == dt.date(2027, 1, 5)
    assert common.clean("Rock &amp; <b>Roll</b>") == "Rock & Roll"
    assert common.https("http://x.org") == "https://x.org"
    assert common.https("javascript:alert(1)") == ""


CCR_POST = """
<p class="wp-block-paragraph">Chicago Symphony Orchestra<br>Riccardo Muti, conductor<br>Yefim Bronfman, pianist<br>
Mozart: Piano Concerto No. 24<br>7:30 p.m. Symphony Center<br>cso.org</p>
<p class="wp-block-paragraph">December 17</p>
<p class="wp-block-paragraph">Music of the Baroque<br>Andrew Megill, conductor<br>Holiday Brass &amp; Choral program<br>
7:30 p.m. Grace Lutheran Church, River Forest<br>baroque.org</p>
<p class="wp-block-paragraph">Rush Hour Concert<br>Galvin Cello Quartet<br>5:45 p.m. Holy Name Cathedral<br>Free admission</p>
"""


def test_classical_review():
    evs = classical_review.parse_post("December 10", CCR_POST, "https://chicagoclassicalreview.com/x/")
    assert [e["d"] for e in evs] == ["2026-12-10", "2026-12-17", "2026-12-17"]
    cso, mob, rush = evs
    assert cso["t"] == "Chicago Symphony Orchestra: Mozart: Piano Concerto No. 24"
    assert cso["v"] == "Symphony Center" and cso["a"] == "Loop" and cso["tm"] == "7:30 pm"
    assert cso["u"] == "https://cso.org"
    assert mob["t"] == "Music of the Baroque: Holiday Brass & Choral program"
    assert mob["a"] == "Oak Park"
    assert rush["f"] == 1 and rush["tm"] == "5:45 pm"


TIC = """
<div><a href="/tituba/12345/"><img alt="Tituba"></a><a href="/tituba/12345/"><b>Tituba</b></a>
<br>Dec 10 - Dec 20, 2026<br>Court Theatre<p>A bold new play about the woman at the center of Salem's witch trials.</p></div>
<div><a href="/the-other-cinderella/23456/"><b>The Other Cinderella</b></a><br>Dec 12 - Jan 24, 2027<br>Black Ensemble Theater</div>
"""


def test_theatre_in_chicago():
    evs = theatre_in_chicago.parse(lines(TIC, "https://www.theatreinchicago.com/comingsoon.php"))
    assert [(e["t"], e["d"], e.get("e"), e["v"]) for e in evs] == [
        ("Tituba", "2026-12-10", "2026-12-20", "Court Theatre"),
        ("The Other Cinderella", "2026-12-12", "2027-01-24", "Black Ensemble Theater")]
    assert evs[0]["a"] == "Hyde Park" and evs[0]["w"].startswith("A bold new play")


NEWBERRY = """
<div><span>Event—Public Programming</span><h3><a href="https://www.newberry.org/calendar/colloquium-lisa-schoblasky">
Colloquium with Lisa Schoblasky, Director of Reader Services</a></h3>
<div>Jan 13, 2027</div><div>4:00pm–5:00pm</div><div>At the Newberry – Baskes Boardroom</div></div>
<div><h3><a href="/calendar/romeo-y-julieta">Romeo y Julieta Preview</a></h3>
<div>Jan 14, 2027</div><div>6:00pm–7:00pm</div><div>Hybrid – Ruggles Hall and Zoom</div></div>
"""


def test_newberry():
    evs = newberry.parse(lines(NEWBERRY, "https://www.newberry.org/events/"))
    assert [(e["d"], e["tm"]) for e in evs] == [("2027-01-13", "4 pm"), ("2027-01-14", "6 pm")]
    assert evs[0]["w"] == "In Baskes Boardroom." and evs[1]["w"] == "In person or online."
    assert evs[0]["c"] == "talks" and evs[1]["u"] == "https://www.newberry.org/calendar/romeo-y-julieta"


ZANIES = """
<div class="card"><a href="https://chicago.zanies.com/show/drew-tessier/zanies-comedy-club-chicago/chicago-illinois/">Drew Tessier</a>
<div>Tue, Dec 15</div><div>Doors: 6 pm Show: 7 pm</div><div>$32.25</div>
<a href="https://www.etix.com/ticket/p/56479759/drew-tessier">Buy Tickets</a></div>
"""


def test_zanies_text():
    evs = comedy_clubs.from_text(lines(ZANIES), "Zanies", "Old Town",
                                 __import__("re").compile(comedy_clubs.CLUBS[0][3]))
    assert len(evs) == 1
    assert (evs[0]["t"], evs[0]["d"], evs[0]["tm"], evs[0]["v"]) == ("Drew Tessier", "2026-12-15", "7 pm", "Zanies")


def test_den_date_from_link():
    html = '<a href="https://thedentheatre.com/performances/2026/12/13/liz-miele-the-den">Liz Miele</a><span>Heath Mainstage</span>'
    evs = comedy_clubs.from_text(lines(html), "The Den Theatre", "Wicker Park",
                                 __import__("re").compile(comedy_clubs.CLUBS[1][3]))
    assert [(e["t"], e["d"]) for e in evs] == [("Liz Miele", "2026-12-13")]


def test_jsonld():
    html = """<script type="application/ld+json">{"@context":"https://schema.org","@graph":[
      {"@type":"ComedyEvent","name":"Liz Miele","startDate":"2026-12-13T19:15:00-06:00",
       "location":{"@type":"Place","name":"The Den Theatre","address":{"streetAddress":"1331 N Milwaukee"}},
       "url":"https://thedentheatre.com/x"}]}</script>"""
    evs = comedy_clubs.from_jsonld(common.jsonld_events(BeautifulSoup(html, "lxml")), "The Den Theatre", "Wicker Park")
    assert (evs[0]["t"], evs[0]["d"], evs[0]["tm"], evs[0]["a"]) == ("Liz Miele", "2026-12-13", "7:15 pm", "Wicker Park")


def test_choose_chicago():
    e = {"title": "Chicago&#8217;s Best Comedy Show at The Comedy Bar", "description": "<p>Stand-up.</p>",
         "start_date": "2026-12-09 19:00:00", "end_date": "2026-12-09 20:30:00", "all_day": False,
         "url": "https://www.choosechicago.com/event/x/", "cost": "$22 – $25",
         "venue": {"venue": "The Comedy Bar", "address": "500 N LaSalle"}, "categories": [{"slug": "music-comedy"}]}
    ev = choose_chicago.convert(e)
    assert ev["c"] == "comedy" and ev["tm"] == "7 pm" and "e" not in ev and ev["t"].startswith("Chicago’s")
    rock = dict(e, title="Indie Rock Night", description="Bands.", venue={"venue": "Metro"})
    assert choose_chicago.convert(rock) is None
    play = dict(e, title="Tituba", description="A play.", venue={"venue": "Court Theatre"},
                categories=[{"slug": "theater-performing-arts"}])
    assert choose_chicago.convert(play)["c"] == "stage"


def test_cpl():
    row = {"title": "Author Talk: Jane Doe", "description": "<p>A talk.</p>", "event_types": "Author Events",
           "event_audiences": "Adults (Adults: 18 and up)", "location_name": "Harold Washington",
           "start": "2026-12-16T18:00:00.000", "event_page": {"url": "https://chipublib.bibliocommons.com/events/1"},
           "cancelled": False}
    ev = cpl.convert(row)
    assert (ev["c"], ev["v"], ev["tm"], ev["f"], ev["tag"]) == ("talks", "Harold Washington Library", "6 pm", 1, "Library")
    assert cpl.convert(dict(row, event_types="Story Time")) is None
    assert cpl.convert(dict(row, event_audiences="Kids (Ages 0-5)")) is None


def test_northwestern():
    import xml.etree.ElementTree as ET
    xml = """<planitpurple><event><title>Public Lecture: The Future of Cities</title>
      <isodate format="ISO8601">2026-12-14T18:00:00-06:00</isodate><time>6:00 PM - 7:30 PM</time>
      <location>Harris Hall</location><address><city>Evanston</city></address><group><name>Buffett Institute</name></group>
      <category-name>Academic (general)</category-name><cost>Free</cost><ppurl>https://planitpurple.northwestern.edu/event/1</ppurl>
      <description>A talk.</description><cancelled>0</cancelled></event>
      <event><title>Office Hours</title><isodate>2026-12-14T10:00:00-06:00</isodate></event></planitpurple>"""
    evs = [e for e in map(northwestern.convert, ET.fromstring(xml).iter("event")) if e]
    assert len(evs) == 1 and evs[0]["c"] == "talks" and evs[0]["a"] == "Evanston" and evs[0]["f"] == 1


def test_uchicago():
    r = {"title": "Neubauer Lecture", "date_iso": "2026-12-15T17:00:00-06:00", "group_title": "Neubauer Collegium",
         "event_types": ["Lectures-Seminars"], "location": "Neubauer Collegium", "url": "https://events.uchicago.edu/event/1",
         "cost": "Free"}
    ev = uchicago.convert(r)
    assert (ev["c"], ev["tm"], ev["a"], ev["f"]) == ("talks", "5 pm", "Hyde Park", 1)
    assert uchicago.convert(dict(r, group_title="Registrar")) is None
    assert uchicago.convert(dict(r, is_all_day=1)) is None


def test_build_keeps_last_good_listings(tmp_path, monkeypatch):
    out = tmp_path / "events.json"
    out.write_text(json.dumps({"events": [
        {"src": "ccr", "c": "classical", "t": "Old", "d": "2026-12-20", "v": "X", "a": "Loop", "w": ""},
        {"src": "ccr", "c": "classical", "t": "Past", "d": "2026-12-01", "v": "X", "a": "Loop", "w": ""}]}))

    class Broken:
        NAME, LINK = "Broken", "https://x"

        @staticmethod
        def fetch():
            raise RuntimeError("site down")

    class Works:
        NAME, LINK = "Works", "https://y"

        @staticmethod
        def fetch():
            return [common.event("w", "comedy", f"Nightly Show", TODAY + dt.timedelta(days=i), "Club")
                    for i in range(10)]

    monkeypatch.setattr(build, "OUT", out)
    monkeypatch.setattr(build, "SOURCES", {"ccr": Broken, "w": Works})
    build.main()
    data = json.loads(out.read_text())
    titles = sorted((e["t"], e["d"], e.get("e")) for e in data["events"])
    assert titles == [("Nightly Show", "2026-12-10", "2026-12-19"), ("Old", "2026-12-20", None)]
    assert [s["ok"] for s in data["sources"]] == [False, True]
