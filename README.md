# Chicago Calendar

A newspaper-style events calendar for Chicago: classical concerts, theater, comedy and public talks. Filter by category, date range, free events or a search word, and see long-running shows in a "Now playing" column beside the day-by-day list.

This repository holds everything the calendar needs: the page, the listings, and small programs ("fetchers") that gather the listings from each source by themselves. GitHub runs them every morning and publishes the page on GitHub Pages, so anyone with the link can see it.

## What's here

| File or folder | What it is |
| --- | --- |
| `index.html` | The whole page: layout, styles and the script that filters and draws the listings. |
| `events.json` | The listings. The page loads this file when it opens. Rewritten every morning. |
| `scraper/` | The fetchers. `scraper/sources/` has one file per source; `scraper/build.py` runs them all and writes `events.json`. |
| `tests/` | Checks that each fetcher still understands its source's layout. |
| `.github/workflows/refresh.yml` | The daily schedule: run the fetchers, save `events.json`, publish the site. |
| `.github/workflows/tests.yml` | Runs the checks on every pull request. |

## How the listings stay fresh

Every morning at about 5:15 am Chicago time, GitHub Actions (GitHub's free robot that runs code on a schedule) does four things:

1. Runs each fetcher. Most read a feed the source publishes for exactly this purpose; a few read the listing web page.
2. Merges what they found, removes duplicates, and turns shows listed on many nights into a single "Now playing" run.
3. Saves the new `events.json` back into this repository, as a commit by "calendar-bot".
4. Publishes `index.html` and `events.json` to GitHub Pages.

If a source is down or changes its layout, the calendar keeps that source's listings from the day before, and the footer of the page says which source couldn't be reached. Each run's page on the Actions tab shows a table of what every source found.

To refresh right away instead of waiting for morning: Actions tab → **Refresh listings and publish site** → **Run workflow** → **Run workflow**.

| Source | Gives | How it's read |
| --- | --- | --- |
| Chicago Classical Review calendar | Classical, pro and collegiate | RSS feed |
| Theatre in Chicago | Theater runs | Web page |
| Zanies, The Den Theatre, The Lincoln Lodge | Stand-up | Web pages |
| Newberry Library | Talks | Web page |
| University of Chicago events | Talks, concerts, Court Theatre | JSON feed (events open to the public) |
| Northwestern PlanIt Purple | Talks, Bienen concerts | XML feed (public audience) |
| Chicago Public Library | Author talks, lectures | City data portal, dataset `vsdy-d8k7` |
| Choose Chicago | Comedy and theater across the city | JSON feed |

When two sources list the same event, the one higher in this table wins.

## Putting the calendar online (GitHub Pages)

GitHub Pages is GitHub's free web hosting for public repositories. It's turned on once, in the repository's settings:

1. On the repository page, click **Settings** (top right, the gear).
2. In the left sidebar, under "Code and automation", click **Pages**.
3. Under "Build and deployment", open the **Source** menu and pick **GitHub Actions**. This tells GitHub the site is published by the `refresh.yml` workflow rather than copied straight from a branch.

After that, the site lives at **https://annieswank.github.io/chicago-calendar/** and updates itself every morning.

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
| `src` | Which source it came from (used to keep a source's listings when it fails) | `ccr` |

Events whose run is longer than a few days appear under "Now playing" instead of on every day.

## Viewing it on your own computer

Browsers won't let a page opened straight from a file load `events.json`, so serve the folder instead. From this folder, run:

```
python3 -m http.server
```

then open http://localhost:8000.

To run the fetchers yourself (they need internet access to the sources):

```
pip install -r requirements.txt
python -m scraper.build
python -m pytest
```

## Adding a source

Write a new file in `scraper/sources/` with a `NAME`, a `LINK` and a `fetch()` function that returns listings (the helpers in `scraper/common.py` do most of the work), add it to the list in `scraper/sources/__init__.py`, and add a test with a small sample of the source's layout to `tests/test_parsers.py`.
