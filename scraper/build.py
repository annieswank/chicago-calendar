"""Gather listings from every source and write events.json.

Run from the repository's top folder:

    python -m scraper.build

If a source fails (a site is down or changed its layout), its listings from
the previous events.json are kept until it works again, so one broken site
never empties the calendar. A short report of what each source found is
printed at the end, and also shown on the GitHub Actions run page.
"""

import json
import os
import re
import sys
import traceback
from collections import defaultdict
from pathlib import Path

from .common import today
from .sources import SOURCES

OUT = Path(__file__).resolve().parent.parent / "events.json"
RUN_MIN_DATES = 5  # a show listed on this many dates over more than a week becomes a "Now playing" run


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())[:40]


def load_previous():
    try:
        return json.loads(OUT.read_text())
    except (OSError, ValueError):
        return {}


def collapse_runs(events):
    """Turn a show listed separately on many dates into one run."""
    groups = defaultdict(list)
    for e in events:
        if "e" not in e:
            groups[(e["src"], norm(e["t"]), norm(e["v"]))].append(e)
    out = [e for e in events if "e" in e]
    for evs in groups.values():
        dates = sorted({e["d"] for e in evs})
        span = (_d(dates[-1]) - _d(dates[0])).days
        if len(dates) >= RUN_MIN_DATES and span > 7:
            run = dict(evs[0], d=dates[0], e=dates[-1])
            run.pop("tm", None)
            out.append(run)
        else:
            out.extend(evs)
    return out


def _d(s):
    import datetime as dt
    return dt.date.fromisoformat(s)


def dedupe(events):
    """Drop repeats of one event (same title and date) found in more than one source."""
    order = {k: i for i, k in enumerate(SOURCES)}
    events.sort(key=lambda e: order.get(e["src"], 99))
    seen, out = set(), []
    for e in events:
        k = (norm(e["t"]), e["d"])
        if k in seen:
            continue
        seen.add(k)
        out.append(e)
    return out


def to_json(data):
    """One listing per line, so changes are easy to read in GitHub."""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    return (f'{{"updated":{j(data["updated"])},"sources":[\n'
            + ",\n".join(j(s) for s in data["sources"])
            + '\n],\n"events":[\n'
            + ",\n".join(j(e) for e in data["events"])
            + "\n]}\n")


def main():
    prev = load_previous()
    prev_by_src = defaultdict(list)
    for e in prev.get("events", []):
        if e.get("src"):
            prev_by_src[e["src"]].append(e)
    t = today().isoformat()

    events, report, sources, failed = [], [], [], 0
    for key, mod in SOURCES.items():
        status, err = "ok", ""
        try:
            found = mod.fetch()
        except Exception as ex:  # keep going: one broken site shouldn't stop the rest
            found, status, err = [], "failed", f"{type(ex).__name__}: {ex}"
            traceback.print_exc()
        if not found:
            kept = [e for e in prev_by_src[key] if (e.get("e") or e["d"]) >= t]
            if status == "ok":
                status = "found nothing"
            failed += 1
            events += kept
            note = f"kept {len(kept)} from last time" if kept else ""
        else:
            events += found
            note = ""
        report.append((mod.NAME, status, len(found), note, err))
        sources.append({"n": mod.NAME, "u": mod.LINK, "ok": status == "ok", "count": len(found)})

    events = collapse_runs(dedupe(events))
    events = [e for e in events if (e.get("e") or e["d"]) >= t]
    events.sort(key=lambda e: (e["d"], e.get("e", ""), e["c"], e["t"]))

    all_failed = failed == len(SOURCES) or not events
    if not all_failed:  # never replace the listings with an empty file
        OUT.write_text(to_json({"updated": t, "sources": sources, "events": events}))

    lines = [f"## Chicago Calendar refresh, {t}", "",
             f"**{len(events)} listings** written to events.json.", "",
             "| Source | Result | Listings found | Note |", "| --- | --- | --- | --- |"]
    for name, status, n, note, err in report:
        mark = "✅" if status == "ok" else "⚠️"
        lines.append(f"| {name} | {mark} {status} | {n} | {note}{' — ' + err[:150] if err else ''} |")
    by_cat = defaultdict(int)
    for e in events:
        by_cat[e["c"]] += 1
    lines += ["", "By category: " + ", ".join(f"{k} {v}" for k, v in sorted(by_cat.items()))]
    text = "\n".join(lines)
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(text + "\n")

    if all_failed:
        print("No source worked, so events.json was left as it was. "
              "Marking this run as failed so someone looks.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
