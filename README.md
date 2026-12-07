# The News Junkie

A sample newspaper-style site for **The News Junkie**, a daily digest that pulls a wide set of national and world headlines, rates every sampled headline **Honest**, **Stretched** or **Clickbait**, and writes up the stories that matter.

**Live demo:** [https://scottsummers.github.io/thenewsjunkie/](https://scottsummers.github.io/thenewsjunkie/)

This is a static site (plain HTML and CSS plus a few lines of JavaScript for the ratings filter), published with GitHub Pages from the `main` branch. It is a draft, not a finished product, and it does not yet update on a public schedule.

## Pages

- `index.html` — the latest sample edition (Monday, December 7, 2026): front page, In Brief, More News, Stretched, Clickbait Corner and The Numbers
- `ratings.html` — every sampled headline with its rating, the reason and a by-outlet count
- `editions/2026-12-07.html` and `editions/2026-12-07-ratings.html` — the same edition, archived
- `archive.html` — list of editions
- `about.html` — what The News Junkie is, how every sampled headline is rated, and what each section means
- `data/2026-12-07.json` — the edition's data, including every rated headline

## Rebuilding

The pages are generated from `data/<date>.json` by `tools/build_edition.py` (Python 3, standard library only). The site itself needs no build step.

```
python3 tools/build_edition.py
```

The sample is a national and world edition only. Local news is not included. Every story links to the original reporting, not to outlet homepages.
