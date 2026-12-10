# Chicago Calendar

A newspaper-style events calendar for Chicago: classical concerts, theater, comedy and public talks. Filter by category, date range, free events or a search word, and see long-running shows in a "Now playing" column beside the day-by-day list.

This repository holds the code and data behind the Chicago Calendar demo that runs as a Claude artifact.

## What's here

| File | What it is |
| --- | --- |
| `index.html` | The whole page: layout, styles and the script that filters and draws the listings. |
| `events.json` | The listings. The page loads this file when it opens. |

## How the listings stay fresh

A weekly scheduled task (Mondays, 6:47 am Central) gathers events from the sources below, rebuilds `events.json`, and republishes the artifact. For now that task updates the artifact, not this repository, so the copy of `events.json` here is a snapshot from the date in its `updated` field.

Sources: Chicago Classical Review calendar, Chicago Symphony Orchestra, UChicago Presents, Theatre in Chicago, Choose Chicago, Chicago Public Library (city data portal, dataset `vsdy-d8k7`), Northwestern PlanIt Purple, the Newberry Library, and UChicago Physical Sciences.

## The listings format

`events.json` has three parts: `updated` (the date it was built), `sources` (name `n` and link `u` for each source), and `events`. Each event uses short keys to keep the file small:

| Key | Meaning | Example |
| --- | --- | --- |
| `t` | Title | `CSO: Muti conducts Mozart and Strauss` |
| `c` | Category: `classical`, `stage`, `comedy` or `talks` | `classical` |
| `d` | Date, or first date of a run (YYYY-MM-DD) | `2026-12-10` |
| `e` | Last date of a run (optional) | `2027-01-04` |
| `tm` | Start time (optional) | `7:30 pm` |
| `v` | Venue | `Symphony Center` |
| `a` | Neighborhood or area | `Loop` |
| `w` | Who and what: performers, program, short description | |
| `u` | Link for details or tickets (optional, https only) | `https://cso.org` |
| `f` | `true` if free (optional) | |
| `tag` | A short label such as "Library" or "Campus" (optional) | |

Events whose run is longer than a few days appear under "Now playing" instead of on every day.

## Viewing it on your own computer

Browsers won't let a page opened straight from a file load `events.json`, so serve the folder instead. From this folder, run:

```
python3 -m http.server
```

then open http://localhost:8000.
