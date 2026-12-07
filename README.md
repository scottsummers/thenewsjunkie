# The SITREP

A sample newspaper-style site for **The SITREP** — *your daily situation report, rated for spin*. It pulls a wide set of national and world headlines, rates every sampled headline **Honest**, **Stretched** or **Clickbait**, and writes up the stories that matter.

**Site:** [https://thesitrepnews.com/](https://thesitrepnews.com/) (custom domain; needs DNS records at the registrar before it resolves)

**GitHub Pages URL:** [https://scottsummers.github.io/thenewsjunkie/](https://scottsummers.github.io/thenewsjunkie/) (repo name unchanged)

This is a static site (plain HTML and CSS plus a few lines of JavaScript for the ratings filter), published with GitHub Pages from the `main` branch. It is a draft, not a finished product, and it does not yet publish on a regular public schedule.

Internal links and asset paths are relative, so the site works both at the custom-domain root and under the `/thenewsjunkie/` project path. The `404.html` page detects which of the two it is being served from.

## Pages

- `index.html` — the latest sample edition (Monday, December 7, 2026): front page, In Brief, More News, Stretched, Clickbait Corner and The Numbers
- `ratings.html` — every sampled headline with its rating, the reason and a by-outlet count
- `editions/2026-12-07.html` and `editions/2026-12-07-ratings.html` — the same edition, archived
- `archive.html` — list of editions
- `about.html` — what The SITREP is, how every sampled headline is rated, and what each section means
- `data/2026-12-07.json` — the edition's data, including every rated headline
- `CNAME` — custom domain `thesitrepnews.com`

## Rebuilding

The pages are generated from `data/<date>.json` by `tools/build_edition.py` (Python 3, standard library only). The site itself needs no build step.

```
python3 tools/build_edition.py
```

The sample is a national and world edition only. Local news is not included. Every story links to the original reporting, not to outlet homepages.
