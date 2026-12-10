# The SITREP News

A newspaper-style site for **The SITREP News** — *your daily situation report, rated for spin*. It pulls a wide set of national and world headlines, rates every sampled headline **Matches**, **Stretched** or **Clickbait**, and writes up the stories that matter.

**Site:** [https://thesitrepnews.com/](https://thesitrepnews.com/) (custom domain, HTTPS enforced)

**GitHub Pages URL:** [https://scottsummers.github.io/thenewsjunkie/](https://scottsummers.github.io/thenewsjunkie/) (repo name unchanged)

This is a static site (plain HTML and CSS plus a few lines of JavaScript for the ratings filter), published with GitHub Pages from the `main` branch.

Internal links and asset paths are relative, so the site works both at the custom-domain root and under the `/thenewsjunkie/` project path. The `404.html` page detects which of the two it is being served from.

## Pages

- `index.html` — the latest edition (currently Thursday, December 10, 2026 — Morning Edition): front page, In Brief, More News, Stretched, Clickbait Corner and The Numbers
- `ratings.html` — every sampled headline in the latest edition with its rating, the reason and a by-outlet count
- `editions/<slug>.html` and `editions/<slug>-ratings.html` — archived editions (`slug` is the date, or date plus edition, such as `2026-12-07`, `2026-12-07-evening`, `2026-12-08-morning`); past editions are never deleted
- `archive.html` — list of editions
- `about.html` — what The SITREP News is, how every sampled headline is rated, and what each section means
- `data/<slug>.json` — each edition's data, including every rated headline

## Masthead numbering

The masthead shows `Vol. X, No. Y`, computed by `tools/build_edition.py` on every build (no manual edits needed):

- **Volume** goes up once a year from the launch date. Vol. 1 runs Dec 7, 2026 through Dec 6, 2027; Vol. 2 starts Dec 7, 2027.
- **Number** counts every edition ever published, starting with No. 1 (Monday, Dec 7, 2026 Afternoon Edition), and never resets. Editions are ordered by date, then by time of day (morning, afternoon, evening). Each edition's number depends only on how many editions come before it, so rebuilding an old edition keeps its number.
- `CNAME` — custom domain `thesitrepnews.com`

## Rebuilding

The pages are generated from `data/<date>.json` by `tools/build_edition.py` (Python 3, standard library only). The site itself needs no build step.

```
python3 tools/build_edition.py
```

The paper is a national and world edition only. Local news is not included. Every story links to the original reporting, not to outlet homepages.
