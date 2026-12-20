#!/usr/bin/env python3
"""Generate the static pages for The SITREP News from data/<slug>.json (slug = date, or date-edition such as 2026-12-07-evening).

Usage: python3 tools/build_edition.py
Writes index.html (latest edition), editions/<date>.html, editions/<date>-ratings.html,
ratings.html (latest), and archive.html. No dependencies beyond the standard library.

Rating-free aggregation editions (since Dec 20, 2026): an edition whose JSON has no non-empty
"ratings" (or "all_ratings") list is built without rating badges, without the Stretched and
Clickbait Corner sections, without a ratings page, and with a plain stats box. Older editions that
carry ratings build exactly as before. If the newest edition is rating-free, ratings.html (the site-wide
"Full Ratings" page) becomes a short note linking to the archived ratings of earlier editions, so the
"Full Ratings" links on older archived pages never break.
"""
import json, glob, os, collections, datetime
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_NAME = "The SITREP News"
TAGLINE = "Your daily situation report — rated for spin"
TAGLINE_PLAIN = "Your daily situation report"  # rating-free aggregation editions
BASE = "https://thesitrepnews.com/"
FONTS = ('  <link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;0,6..72,800;1,6..72,400;1,6..72,600&family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel="stylesheet">')

def e(s): return escape(s, quote=True)

# Masthead numbering (approved by Scott, Dec 8, 2026):
#   * Volume goes up once a year from the launch date: Vol. 1 = Dec 7, 2026 - Dec 6, 2027, Vol. 2 starts Dec 7, 2027.
#   * The issue number counts every edition ever published, oldest first, and never resets.
LAUNCH = datetime.date(2026, 12, 7)
TIME_OF_DAY = {"morning": 0, "afternoon": 1, "evening": 2}  # order of editions within one day

def edition_key(d):
    """Chronological sort key: date, then time of day (from the slug suffix, else the edition name), then slug."""
    suffix = slug(d)[len(d["date"]):].lstrip("-").lower()
    tod = TIME_OF_DAY.get(suffix)
    if tod is None:
        tod = next((v for k, v in TIME_OF_DAY.items() if k in d.get("edition", "").lower()), 1)
    return (d["date"], tod, slug(d))

def volume(d):
    dt = datetime.date.fromisoformat(d["date"])
    v = dt.year - LAUNCH.year
    if (dt.month, dt.day) < (LAUNCH.month, LAUNCH.day):
        v -= 1
    return v + 1

def number_editions(eds):
    """Assign each edition its issue number from its position among all editions, oldest first.
    The number depends only on the set of editions, so rebuilding an old edition never changes it."""
    for i, d in enumerate(sorted(eds, key=edition_key), start=1):
        d["_number"] = i
        d["_volume"] = volume(d)
    return eds

def vol_no(d):
    return f'Vol. {d["_volume"]}, No. {d["_number"]}'

def normalize(d):
    """Fill in defaults so rating-free aggregation JSON builds cleanly.
    Editions that already carry a non-empty ratings list are left untouched."""
    if not d.get("ratings") and d.get("all_ratings"):
        d["ratings"] = d["all_ratings"]
    for k in ("front", "brief", "more", "stretched", "clickbait", "ratings"):
        if not isinstance(d.get(k), list):
            d[k] = []
    if not isinstance(d.get("pull"), dict):
        d["pull"] = {}
    d["_rated"] = bool(d["ratings"])
    return d

def rated(d):
    """True when the edition carries headline ratings (the original rated format)."""
    return d.get("_rated", bool(d.get("ratings")))

def load_editions():
    eds = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "*.json"))):
        eds.append(normalize(json.load(open(p, encoding="utf-8"))))
    number_editions(eds)
    return sorted(eds, key=edition_key, reverse=True)

def latest_rated(eds):
    """Newest edition that has ratings, or None."""
    return next((x for x in eds if rated(x)), None)

def _label(src):
    return src[0] if isinstance(src, (list, tuple)) else src.get("label")

def outlet_count(d):
    """Outlets represented in a rating-free edition: pull.outlets, else distinct source labels in the paper."""
    n = d.get("pull", {}).get("outlets")
    if isinstance(n, int) and n > 0:
        return n
    labels = set()
    for s in d["front"]:
        for src in s.get("sources", []): labels.add(_label(src))
    for b in d["brief"]:
        if b.get("label"): labels.add(b["label"])
    for m in d["more"]:
        for src in m.get("sources", []): labels.add(_label(src))
    labels.discard(None)
    return len(labels)

def stories(n):
    return f'{n} story' if n == 1 else f'{n} stories'

def outlets(n):
    return f'{n} outlet' if n == 1 else f'{n} outlets'

def slug(d):
    """File key for an edition: data/<slug>.json, editions/<slug>.html. Defaults to the date."""
    return d.get("slug", d["date"])

def tally(d):
    c = collections.Counter(r["rating"] for r in d["ratings"])
    n = len(d["ratings"])
    return dict(n=n, h=c["Matches"], s=c["Stretched"], c=c["Clickbait"])

def made_paper(d):
    n = len(d["front"]) + len(d["brief"]) + len(d["more"])
    if rated(d):  # rating-free editions have no Stretched / Clickbait Corner sections
        n += len(d["stretched"]) + len(d["clickbait"])
    return n

def pct(a, n): return f"{round(100*a/n)}%"

def badge(r): return f'<span class="rating {r.lower()}">{e(r)}</span>'

def link(label, url):
    return f'<a href="{e(url)}" rel="noopener noreferrer" target="_blank">{e(label)}</a>'

def sources_line(pairs, rating):
    links = "\n        ".join(link(l, u) for l, u in pairs)
    if not rating:  # rating-free aggregation: source links only, no badge
        return (f'<p class="sources">\n        <span class="sources-label">Read the full article</span>\n        {links}\n'
                f'      </p>')
    return (f'<p class="sources">\n        <span class="sources-label">Read the full article</span>\n        {links}\n'
            f'        {badge(rating)}\n      </p>')

def head(title, desc, canonical, pre):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{e(canonical)}">
  <link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{pre}styles.css">
{FONTS}
</head>
'''

def header(d, pre, current, note=None, logo_tag="p", show_ratings=None):
    """d supplies the masthead. show_ratings controls the site-wide 'Full Ratings' nav item
    (defaults to whether d itself is rated)."""
    is_r = rated(d)
    if show_ratings is None:
        show_ratings = is_r
    items = [("index.html", "Today's Edition", "today")]
    if show_ratings:
        items.append(("ratings.html", "Full Ratings", "ratings"))
    items += [("archive.html", "Archive", "archive"), ("about.html", "About", "about")]
    nav = "\n".join(f'        <a href="{pre}{h}"{" aria-current=\"page\"" if k == current else ""}>{l}</a>' for h, l, k in items)
    note_html = f'\n      <p class="dek edition-note">{e(note)}</p>' if note else ""
    if is_r:
        t = tally(d)
        counts = (f'<span>{t["n"]} headlines rated · {made_paper(d)} stories in this paper</span>\n'
                  f'        <span>{t["h"]} Matches · {t["s"]} Stretched · {t["c"]} Clickbait</span>')
    else:
        counts = f'<span>{stories(made_paper(d))} in this paper · {outlets(outlet_count(d))}</span>'
    return f'''  <div class="wrap">
    <header>
      <div class="masthead-meta">
        <span>{vol_no(d)}</span>
        <span>National &amp; World Edition</span>
        <span>{e(d["edition"])}</span>
      </div>
      <hr class="rule-heavy">
      <{logo_tag} class="logo"><a href="{pre}index.html">{SITE_NAME}</a></{logo_tag}>
      <p class="tagline">{TAGLINE if is_r else TAGLINE_PLAIN}</p>
      <nav class="nav" aria-label="Site">
{nav}
      </nav>
      <div class="dateline">
        <span>{e(d["label"])} — {e(d["edition"])}</span>
        {counts}{f'<span class="updated">{e(d["updated"])}</span>' if d.get("updated") else ""}
      </div>
      <hr class="rule-heavy">{note_html}
    </header>
'''

def footer(d):
    return f'''    <footer class="footer">
      <p>{SITE_NAME} · {e(d["label"])} · {e(d["edition"])}{(" · " + e(d["updated"])) if d.get("updated") else ""} · Source links go to the original reporting</p>
    </footer>
  </div>
</body>
</html>
'''

def section_nav(d=None):
    rating_links = '' if d is not None and not rated(d) else '''      <a href="#stretched">Stretched</a>
      <a href="#clickbait-corner">Clickbait Corner</a>
'''
    return f'''    <nav class="section-nav" aria-label="Sections of this edition">
      <a href="#front-page">Front Page</a>
      <a href="#in-brief">In Brief</a>
      <a href="#more-news">More News</a>
{rating_links}      <a href="#stats">The Numbers</a>
    </nav>
'''

def front_html(d):
    lead, rest = d["front"][0], d["front"][1:]
    def inner(s, tag):
        paras = "\n      ".join(f"<p>{e(p)}</p>" for p in s["body"])
        return (f'<p class="kicker">{e(s["kicker"])}</p>\n      <{tag}>{e(s["headline"])}</{tag}>\n'
                f'      <p class="dek">{e(s["dek"])}</p>\n      {paras}\n      {sources_line(s["sources"], s.get("rating") if rated(d) else None)}')
    lead_paras = "\n        ".join(f"<p>{e(p)}</p>" for p in lead["body"])
    lead_html = (f'    <article class="lead">\n      <p class="kicker">{e(lead["kicker"])}</p>\n      <h2>{e(lead["headline"])}</h2>\n'
                 f'      <p class="dek">{e(lead["dek"])}</p>\n      <div class="lead-body">\n        {lead_paras}\n      </div>\n'
                 f'      {sources_line(lead["sources"], lead.get("rating") if rated(d) else None)}\n    </article>')
    grid = "\n    ".join(f'<article class="story">\n      {inner(s, "h3")}\n    </article>' for s in rest)
    return (f'    <section id="front-page" aria-label="Front page">\n{lead_html}\n    <hr class="rule-heavy">\n'
            f'    <div class="story-grid">\n    {grid}\n    </div>\n    </section>\n')

def brief_html(d):
    items = "\n        ".join(f'<p>{e(b["text"])} {link(b["label"], b["url"])}</p>' for b in d["brief"])
    return (f'    <hr class="rule-heavy">\n    <section id="in-brief" class="in-brief" aria-labelledby="in-brief-h">\n'
            f'      <h2 id="in-brief-h">In Brief</h2>\n      <div class="briefs">\n        {items}\n      </div>\n    </section>\n')

def more_html(d):
    groups = collections.OrderedDict()
    for m in d["more"]:
        groups.setdefault(m["section"], []).append(m)
    out = ['    <hr class="rule-heavy">\n    <section id="more-news" aria-labelledby="more-h">\n'
           f'      <h2 class="section-title" id="more-h">More News</h2>\n'
           f'      <p class="section-sub">{len(d["more"])} more stories, ' + ("all rated Matches, " if rated(d) else "") + 'in short form.</p>']
    for sec, items in groups.items():
        cards = []
        for m in items:
            labels = [s["label"] for s in m["sources"]]
            seen = collections.Counter()
            pairs = []
            for s_ in m["sources"]:
                seen[s_["label"]] += 1
                lab = s_["label"] if labels.count(s_["label"]) == 1 else f'{s_["label"]} ({seen[s_["label"]]})'
                pairs.append((lab, s_["url"]))
            srcs = sources_line(pairs, "Matches" if rated(d) else None)
            cards.append(f'        <article class="card">\n          <h4>{e(m["headline"])}</h4>\n          <p>{e(m["body"])}</p>\n          {srcs}\n        </article>')
        out.append(f'      <h3 class="group-title">{e(sec)}</h3>\n      <div class="card-grid">\n' + "\n".join(cards) + "\n      </div>")
    out.append("    </section>\n")
    return "\n".join(out)

def stretched_html(d):
    byid = {r["id"]: r for r in d["ratings"]}
    cards = []
    for s in d["stretched"]:
        r = byid[s["id"]]
        cards.append(f'''        <article class="card compare">
          <p class="outlet">{e(r["outlet"])}</p>
          <p class="claim"><span class="compare-label">The headline says</span> “{e(r["headline"])}”</p>
          <p class="supports"><span class="compare-label">The story supports</span> {e(s["supports"])}</p>
          <p class="sources"><span class="sources-label">Read the full article</span>
            {link(r["outlet"], r["url"])}
            {badge("Stretched")}
          </p>
        </article>''')
    return ('    <hr class="rule-heavy">\n    <section id="stretched" aria-labelledby="stretched-h">\n'
            '      <h2 class="section-title" id="stretched-h">Stretched</h2>\n'
            '      <p class="section-sub">Real stories, oversold. Each shows what the headline claims next to what the reporting supports. '
            f'{len(d["stretched"])} of the {tally(d)["s"]} Stretched headlines are shown here; the rest are on the <a href="ratings.html">full ratings</a> page.</p>\n'
            '      <div class="card-grid">\n' + "\n".join(cards) + '\n      </div>\n    </section>\n')

def clickbait_html(d):
    byid = {r["id"]: r for r in d["ratings"]}
    cards = []
    for c in d["clickbait"]:
        r = byid[c["id"]]
        cards.append(f'''        <article class="card compare">
          <p class="outlet">{e(r["outlet"])}</p>
          <p class="claim"><span class="compare-label">Original headline</span> “{e(r["headline"])}”</p>
          <p class="supports"><span class="compare-label">What's actually there</span> {e(c["actual"])}</p>
          <p class="sources"><span class="sources-label">See for yourself</span>
            {link(r["outlet"], r["url"])}
            {badge("Clickbait")}
          </p>
        </article>''')
    return ('    <hr class="rule-heavy">\n    <section id="clickbait-corner" aria-labelledby="cb-h">\n'
            '      <h2 class="section-title" id="cb-h">Clickbait Corner</h2>\n'
            '      <p class="section-sub">The day\'s headlines that promise more than the story delivers. Each links to the original so you can judge for yourself. '
            f'Showing {len(d["clickbait"])} of {tally(d)["c"]}; all are on the <a href="ratings.html">full ratings</a> page.</p>\n'
            '      <div class="card-grid">\n' + "\n".join(cards) + '\n      </div>\n    </section>\n')

def stats_plain_html(d):
    """Stats box for a rating-free aggregation edition: counts only, no rating bars or percentages."""
    p = d.get("pull", {})
    cells = []
    if isinstance(p.get("headlines_pulled"), int):
        cells.append(f'        <div><dt>Headlines pulled</dt><dd>{p["headlines_pulled"]}</dd></div>')
    cells.append(f'        <div><dt>Stories in this paper</dt><dd>{made_paper(d)}</dd></div>')
    cells.append(f'        <div><dt>Outlets</dt><dd>{outlet_count(d)}</dd></div>')
    fine = [f'The stories in this paper: {len(d["front"])} on the front page, {len(d["brief"])} in brief and {len(d["more"])} in More News.']
    if isinstance(p.get("feeds_ok"), int) and p.get("window"):
        fine.append(f'Headlines were pulled from {p["feeds_ok"]} feeds across {outlet_count(d)} outlets, {e(p["window"])}'
                    + (f', and exclude {e(p["excluded"])}' if p.get("excluded") else "") + '.')
    elif p.get("window"):
        fine.append(f'Coverage window: {e(p["window"])}.')
    if p.get("sampling"):
        fine.append(e(p["sampling"]))
    fine.append('Read the links and decide for yourself.')
    return f'''    <hr class="rule-heavy">
    <section id="stats" class="stats-box" aria-labelledby="stats-h">
      <h2 class="section-title" id="stats-h">The Numbers</h2>
      <p class="section-sub">A roundup of the biggest national and world stories in this edition's window.</p>
      <dl class="stat-grid">
{chr(10).join(cells)}
      </dl>
      <p class="fine">{" ".join(fine)}</p>
    </section>
'''

def stats_html(d):
    if not rated(d):
        return stats_plain_html(d)
    t = tally(d); n = t["n"]; p = d["pull"]
    bar = (f'<div class="bar" role="img" aria-label="{t["h"]} Matches, {t["s"]} Stretched, {t["c"]} Clickbait">'
           f'<span class="seg matches" style="width:{100*t["h"]/n:.1f}%"></span>'
           f'<span class="seg stretched" style="width:{100*t["s"]/n:.1f}%"></span>'
           f'<span class="seg clickbait" style="width:{100*t["c"]/n:.1f}%"></span></div>')
    return f'''    <hr class="rule-heavy">
    <section id="stats" class="stats-box" aria-labelledby="stats-h">
      <h2 class="section-title" id="stats-h">The Numbers</h2>
      <p class="section-sub">Every headline in the sample was rated, not just the ones that made the paper.</p>
      <dl class="stat-grid">
        <div><dt>Headlines pulled</dt><dd>{p["headlines_pulled"]}</dd></div>
        <div><dt>Sampled and rated</dt><dd>{n}</dd></div>
        <div><dt>Stories in this paper</dt><dd>{made_paper(d)}</dd></div>
      </dl>
      {bar}
      <ul class="legend">
        <li>{badge("Matches")} <strong>{t["h"]}</strong> ({pct(t["h"], n)})</li>
        <li>{badge("Stretched")} <strong>{t["s"]}</strong> ({pct(t["s"], n)})</li>
        <li>{badge("Clickbait")} <strong>{t["c"]}</strong> ({pct(t["c"], n)})</li>
      </ul>
      <p class="fine">The stories in this paper: {len(d["front"])} on the front page, {len(d["brief"])} in brief, {len(d["more"])} in More News, {len(d["stretched"])} in Stretched and {len(d["clickbait"])} in Clickbait Corner.
      Headlines were pulled from {p["feeds_ok"]} feeds across {p["outlets"]} outlets, {p["window"]}, and exclude {e(p["excluded"])}.
      {e(p.get("sampling", "The sample deliberately includes popular, aggregator and tabloid-style outlets, so it is not a random slice of all news."))} These are one editor's judgments; read the links and decide for yourself.
      See the <a href="ratings.html">full ratings</a> for every headline and the reason behind each rating.</p>
    </section>
'''

def edition_page(d, pre, current, canonical, title, note=None, ratings_href=None):
    ratings_href = ratings_href or (pre + "ratings.html")
    if rated(d):
        middle = stretched_html(d) + clickbait_html(d)
    else:
        middle = ""
    body = section_nav(d) + "<main>\n" + front_html(d) + brief_html(d) + more_html(d) + middle + stats_html(d) + "    </main>\n"
    # the in-page links to ratings.html should respect the prefix
    body = body.replace('href="ratings.html"', f'href="{ratings_href}"')
    if rated(d):
        desc = f"{SITE_NAME}, {d['label']} {d['edition']}: national and world news with every sampled headline rated Matches, Stretched or Clickbait."
    else:
        desc = f"{SITE_NAME}, {d['label']} {d['edition']}: a roundup of the biggest national and world news, with links to the original reporting."
    # Archived rated editions keep their site-wide "Full Ratings" nav link (it points at ratings.html, which
    # stays available as a note page once the newest edition is rating-free). Rating-free editions drop it.
    return (head(title, desc, canonical, pre)
            + "<body>\n" + header(d, pre, current, note, logo_tag="h1", show_ratings=rated(d)) + body + footer(d))

def ratings_page(d, pre, current, canonical):
    rows = []
    place = {"front": "Front page", "brief": "In brief", "stretched": "Stretched", "clickbait": "Clickbait Corner"}
    order = {"Clickbait": 0, "Stretched": 1, "Matches": 2}
    for r in sorted(d["ratings"], key=lambda r: (order[r["rating"]], r["outlet"], r["headline"])):
        pl = r["placement"]
        if pl.startswith("more:"): pl = "More News"
        else: pl = place.get(pl, "—")
        rows.append(f'''        <tr data-rating="{r["rating"].lower()}">
          <td data-label="Rating">{badge(r["rating"])}</td>
          <td data-label="Headline"><a href="{e(r["url"])}" rel="noopener noreferrer" target="_blank">{e(r["headline"])}</a></td>
          <td data-label="Outlet">{e(r["outlet"])}</td>
          <td data-label="Why">{e(r["reason"])}</td>
          <td data-label="In the paper">{e(pl)}</td>
        </tr>''')
    # by outlet
    by = collections.defaultdict(lambda: collections.Counter())
    for r in d["ratings"]: by[r["outlet"]][r["rating"]] += 1
    orows = []
    for o, c in sorted(by.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
        tot = sum(c.values())
        orows.append(f'        <tr><td data-label="Outlet">{e(o)}</td><td data-label="Rated">{tot}</td><td data-label="Matches">{c["Matches"]}</td><td data-label="Stretched">{c["Stretched"]}</td><td data-label="Clickbait">{c["Clickbait"]}</td></tr>')
    t = tally(d)
    jsonlink = f'{pre}data/{slug(d)}.json'
    main = f'''    <main>
      <h1 class="page-title">Full Ratings — {e(d["label"])}</h1>
      <p class="dek">All {t["n"]} sampled headlines: {t["h"]} Matches, {t["s"]} Stretched, {t["c"]} Clickbait. Each rating compares the headline with what the story and its sources support. Stretched and Clickbait calls were checked against the article text where it could be retrieved; where it could not, the reason says so. Matches ratings for headlines that did not make the paper rest on the headline and the outlet's own summary. Also available as <a href="{jsonlink}">JSON</a>.</p>
      <div class="filters" role="group" aria-label="Filter by rating">
        <button type="button" data-filter="all" aria-pressed="true">All ({t["n"]})</button>
        <button type="button" data-filter="matches" aria-pressed="false">Matches ({t["h"]})</button>
        <button type="button" data-filter="stretched" aria-pressed="false">Stretched ({t["s"]})</button>
        <button type="button" data-filter="clickbait" aria-pressed="false">Clickbait ({t["c"]})</button>
      </div>
      <div class="table-wrap">
      <table class="ratings-table" id="ratings-table">
        <thead><tr><th>Rating</th><th>Headline</th><th>Outlet</th><th>Why</th><th>In the paper</th></tr></thead>
        <tbody>
{chr(10).join(rows)}
        </tbody>
      </table>
      </div>
      <h2 class="section-title">By outlet</h2>
      <p class="section-sub">{e(d["pull"].get("outlet_note", "Counts of the sampled headlines on this day only. The sample deliberately over-represents tabloid and aggregator-style outlets, and small counts say little about an outlet overall."))}</p>
      <div class="table-wrap">
      <table class="ratings-table outlet-table">
        <thead><tr><th>Outlet</th><th>Rated</th><th>Matches</th><th>Stretched</th><th>Clickbait</th></tr></thead>
        <tbody>
{chr(10).join(orows)}
        </tbody>
      </table>
      </div>
    </main>
    <script>
      (function () {{
        var buttons = document.querySelectorAll('.filters button');
        var rows = document.querySelectorAll('#ratings-table tbody tr');
        buttons.forEach(function (b) {{
          b.addEventListener('click', function () {{
            var f = b.getAttribute('data-filter');
            buttons.forEach(function (x) {{ x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }});
            rows.forEach(function (r) {{ r.hidden = !(f === 'all' || r.getAttribute('data-rating') === f); }});
          }});
        }});
      }})();
    </script>
'''
    return (head(f"Full Ratings — {d['label']} — {SITE_NAME}", f"Every headline sampled for {SITE_NAME} on {d['label']}, with its rating and the reason.", canonical, pre)
            + "<body>\n" + header(d, pre, current) + main + footer(d))

def ratings_retired_page(eds):
    """ratings.html when the newest edition is rating-free: points to the archived ratings of earlier editions."""
    latest = eds[0]
    old = [x for x in eds if rated(x)]
    lis = "\n".join(f'''        <li>
          <a href="editions/{slug(x)}-ratings.html">
            <span>
              <span class="archive-date">{e(x["label"])}</span><br>
              <span class="archive-title">{e(x["edition"])}</span>
            </span>
            <span class="smallcaps">{tally(x)["n"]} rated</span>
          </a>
        </li>''' for x in old)
    main = f'''    <main>
      <h1 class="page-title">Full Ratings</h1>
      <p class="dek">Starting with the {e(latest["label"])} {e(latest["edition"].lower())}, {SITE_NAME} is a straight news roundup and no longer rates headlines. The ratings from earlier editions are kept below.</p>
      <ul class="archive-list">
{lis}
      </ul>
    </main>
'''
    return (head(f"Full Ratings — {SITE_NAME}", f"Archived headline ratings from earlier editions of {SITE_NAME}.", BASE + "ratings.html", "")
            + "<body>\n" + header(latest, "", "ratings", show_ratings=True) + main + footer(latest))

def archive_page(eds):
    latest = eds[0]
    lis = []
    for d in eds:
        if rated(d):
            t = tally(d)
            summary = f'{made_paper(d)} stories · {t["n"]} rated · {t["h"]} Matches · {t["s"]} Stretched · {t["c"]} Clickbait'
        else:
            summary = f'{stories(made_paper(d))} · {outlets(outlet_count(d))}'
        lis.append(f'''        <li>
          <a href="editions/{slug(d)}.html">
            <span>
              <span class="archive-date">{e(d["label"])}</span><br>
              <span class="archive-title">{e(d["edition"])}</span>
            </span>
            <span class="smallcaps">{summary}</span>
          </a>
        </li>''')
    main = f'''    <main>
      <h1 class="page-title">Archive</h1>
      <p class="dek">Past editions of {SITE_NAME}.</p>
      <ul class="archive-list">
{chr(10).join(lis)}
      </ul>
    </main>
'''
    return (head(f"Archive — {SITE_NAME}", f"Archive of {SITE_NAME} editions.", BASE + "archive.html", "")
            + "<body>\n" + header(latest, "", "archive") + main + footer(latest))

NOT_FOUND_SCRIPT = """  <script>
    /* The 404 page is served for any missing URL, so links and styles are resolved against the site root:
       the custom-domain root (/) or the github.io project path (/thenewsjunkie/). Without JavaScript the
       root-relative fallbacks (/...) are correct on the custom domain. */
    window.SITREP_ROOT = (function () {
      var p = location.pathname;
      return (p === '/thenewsjunkie' || p.indexOf('/thenewsjunkie/') === 0) ? '/thenewsjunkie/' : '/';
    })();
    document.write('<link rel="icon" href="' + SITREP_ROOT + 'favicon.svg" type="image/svg+xml">');
    document.write('<link rel="stylesheet" href="' + SITREP_ROOT + 'styles.css">');
  </script>"""

def not_found_page(d):
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Page not found — {SITE_NAME}</title>
  <meta name="description" content="That page could not be found on {SITE_NAME}.">
{NOT_FOUND_SCRIPT}
{FONTS}
</head>
<body>
  <div class="wrap">
    <header>
      <hr class="rule-heavy">
      <p class="logo"><a href="/" data-root-link="">{SITE_NAME}</a></p>
      <p class="tagline">{TAGLINE if rated(d) else TAGLINE_PLAIN}</p>
      <nav class="nav" aria-label="Site">
        <a href="/" data-root-link="">Today's Edition</a>
{('        <a href="/ratings.html" data-root-link="ratings.html">Full Ratings</a>' + chr(10)) if rated(d) else ''}        <a href="/archive.html" data-root-link="archive.html">Archive</a>
        <a href="/about.html" data-root-link="about.html">About</a>
      </nav>
      <hr class="rule-heavy">
    </header>
    <main class="prose">
      <h1 class="page-title">Page not found</h1>
      <p>That address could not be found. You can go back to <a href="/" data-root-link="">today’s edition</a> or the <a href="/archive.html" data-root-link="archive.html">archive</a>.</p>
    </main>
    <footer class="footer">
      <p>{SITE_NAME} · National &amp; World Edition</p>
    </footer>
  </div>
  <script>
    (function () {{
      var root = window.SITREP_ROOT || '/';
      document.querySelectorAll('[data-root-link]').forEach(function (a) {{
        a.setAttribute('href', root + a.getAttribute('data-root-link'));
      }});
    }})();
  </script>
</body>
</html>
'''

def about_plain_page(d):
    p = d.get("pull", {})
    built = ""
    if isinstance(p.get("headlines_pulled"), int):
        built = (f'''
      <h2>How an edition is built</h2>
      <p>For the {e(d["label"])} {e(d["edition"].lower())}, {p["headlines_pulled"]} distinct headlines were pulled'''
                 + (f' from {p["feeds_ok"]} feeds' if isinstance(p.get("feeds_ok"), int) else "")
                 + f' across {outlet_count(d)} outlets' + (f', {e(p["window"])}' if p.get("window") else "")
                 + '. Sports, betting promotions, shopping and affiliate posts and local news were left out.</p>'
                 + (f'\n      <p><strong>How the selection is balanced.</strong> {e(p.get("sampling_long", p.get("sampling", "")))}</p>'
                    if p.get("sampling_long") or p.get("sampling") else ""))
    main = f'''    <main class="prose">
      <h1 class="page-title">About {SITE_NAME}</h1>
      <p>{SITE_NAME} is a daily situation report on national and world news. Each edition starts from a wide pull of headlines and writes up the biggest stories of the period, with links back to the original reporting.</p>
      <p>This website is the newspaper-style home of those digests, with a front page, more news by section, and an archive of past editions. Earlier editions also rated headlines Matches, Stretched or Clickbait; their ratings pages are kept in the archive.</p>
{built}
      <h2>The sections</h2>
      <ul>
        <li><strong>Front Page</strong> — the top stories of the day with full write-ups and links to the sources.</li>
        <li><strong>In Brief</strong> — one-line items worth knowing.</li>
        <li><strong>More News</strong> — a larger set of stories in short form, grouped by section: World, U.S. Politics &amp; Law, U.S. National, Business &amp; Tech, and Science &amp; Health.</li>
        <li><strong>The Numbers</strong> — how many stories are in the paper and how many outlets they come from.</li>
      </ul>

      <h2>What the paper leaves out</h2>
      <p>The paper is a national and world edition only. It does not include local news, and it is not affiliated with the news organizations it cites.</p>
    </main>
'''
    return (head(f"About — {SITE_NAME}", f"What {SITE_NAME} is, how each edition is put together, and what each section means.", BASE + "about.html", "")
            + "<body>\n" + header(d, "", "about") + main + footer(d))

def about_page(d):
    if not rated(d):
        return about_plain_page(d)
    t = tally(d); p = d["pull"]
    main = f'''    <main class="prose">
      <h1 class="page-title">About {SITE_NAME}</h1>
      <p>{SITE_NAME} is a daily situation report on national and world news. Each edition starts from a wide pull of headlines, rates every headline it samples, and then writes up the stories that matter most with links back to the original reporting.</p>
      <p>This website is the newspaper-style home of those digests, with a front page, more news by section, the Stretched and Clickbait Corner sections, and an archive of past editions.</p>

      <h2>How an edition is built</h2>
      <p>For the {e(d["label"])} {e(d["edition"].lower())}, {p["headlines_pulled"]} distinct headlines were pulled from {p["feeds_ok"]} feeds across {p["outlets"]} outlets, {p["window"]}. A sample of {t["n"]} was rated one by one. Sports, betting promotions, shopping and affiliate posts and local news were left out.</p>
      <p><strong>How the sample is balanced.</strong> {e(p.get("sampling_long", p.get("sampling", "")))}</p>

      <h2>The sections</h2>
      <ul>
        <li><strong>Front Page</strong> — the top stories of the day with full write-ups and links to the sources.</li>
        <li><strong>In Brief</strong> — one-line items worth knowing.</li>
        <li><strong>More News</strong> — a larger set of Matches stories in short form, grouped by section: World, U.S. Politics &amp; Law, U.S. National, Business &amp; Tech, and Science &amp; Health.</li>
        <li><strong>Stretched</strong> — real stories that are oversold. Each shows what the headline claims next to what the story supports.</li>
        <li><strong>Clickbait Corner</strong> — headlines that promise more than the story delivers, with the original headline, what is actually there, and a link so you can check.</li>
        <li><strong>The Numbers</strong> — the full distribution of every sampled headline.</li>
        <li><strong>Full Ratings</strong> — every sampled headline with its rating and the reason, plus a by-outlet count.</li>
      </ul>

      <h2>How ratings work</h2>
      <p>Every sampled headline gets one of three ratings. The rating is about the headline compared with what the story and its sources support. It is not a score of the news outlet, and it is not an opinion about whether the events themselves are good or bad. Ratings are one editor's judgments, and the reason for each is on the Full Ratings page.</p>
      <div class="rating-key">
        <div>
          <span class="rating matches">Matches</span>
          <p>The headline accurately reflects what the story reports. Important caveats stay in view, and the headline does not promise more than the reporting supports.</p>
        </div>
        <div>
          <span class="rating stretched">Stretched</span>
          <p>The story is real, but the framing, emphasis or wording goes beyond what the sources support. Examples include presenting a lab result as a cure, a private rumor as a developing event, or a hedged quote as a flat claim.</p>
        </div>
        <div>
          <span class="rating clickbait">Clickbait</span>
          <p>The headline withholds the key fact, overpromises, or is written mainly to earn a click rather than to describe the story accurately.</p>
        </div>
      </div>
      <p>Stretched and Clickbait calls were checked against the article text where it could be retrieved. Matches ratings for headlines that did not make the paper rest on the headline and the outlet's own summary. Some articles are behind paywalls or block automated readers; where that limited the check, the reason says so.</p>

      <h2>What the paper leaves out</h2>
      <p>The paper is a national and world edition only. It does not include local news, and it is not affiliated with the news organizations it cites.</p>
    </main>
'''
    return (head(f"About — {SITE_NAME}", f"What {SITE_NAME} is, how every sampled headline is rated, and what each section means.", BASE + "about.html", "")
            + "<body>\n" + header(d, "", "about") + main + footer(d))

def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)

def main():
    eds = load_editions()
    latest = eds[0]
    write("index.html", edition_page(latest, "", "today", BASE, f"{SITE_NAME} — {latest['label']}"))
    for d in eds:
        write(f"editions/{slug(d)}.html", edition_page(d, "../", "", BASE + f"editions/{slug(d)}.html",
              f"{SITE_NAME} — Edition of {d['label']}", f"Archived edition · originally published as the {d['edition'].lower()} of {d['label']}.", ratings_href=f"{slug(d)}-ratings.html"))
        if rated(d):
            write(f"editions/{slug(d)}-ratings.html", ratings_page(d, "../", "", BASE + f"editions/{slug(d)}-ratings.html"))
    if rated(latest):
        write("ratings.html", ratings_page(latest, "", "ratings", BASE + "ratings.html"))
    elif latest_rated(eds) is not None:
        write("ratings.html", ratings_retired_page(eds))
    write("archive.html", archive_page(eds))
    write("about.html", about_page(latest))
    write("404.html", not_found_page(latest))
    print("built", len(eds), "edition(s)")

if __name__ == "__main__":
    main()
