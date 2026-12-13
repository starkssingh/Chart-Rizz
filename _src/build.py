"""Builds one static documentation page per model, plus the library index, sitemap and robots.txt.
Run from the repo root: python3 _src/build.py"""
import json, re, html, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from content_a import A
from content_b import B
from content_c import C

SITE = pathlib.Path(__file__).resolve().parent.parent   # repo root = website root
DOMAIN = "https://chartrizz.in"
V = "2"   # asset version for cache busting
DOCS = {**A, **B, **C}
EXTRA_LINKS = {
    "factor-exposure": [("Indian Fama-French and momentum factor data, IIM Ahmedabad",
                         "https://faculty.iima.ac.in/iffm/Indian-Fama-French-Momentum/")],
}

# read the catalogue (group order, names, one-line summaries, live tools) from models.js
js = (SITE / "assets/js/models.js").read_text()
js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
js = js.split("=", 1)[1].strip().rstrip(";")
js = js.replace("group:", '"group":').replace("items:", '"items":')
CAT = json.loads(js)
ORDER = []
for g in CAT:
    for it in g["items"]:
        ORDER.append(dict(slug=it[0], name=it[1], summary=it[2], live=it[3] if len(it) > 3 else None, group=g["group"]))
BY = {m["slug"]: m for m in ORDER}
missing = [m["slug"] for m in ORDER if m["slug"] not in DOCS]
assert not missing, f"no content for {missing}"

e = html.escape
NUM = {m["slug"]: i + 1 for i, m in enumerate(ORDER)}

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="claude:search" content="{desc}">
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{domain}/assets/img/logo-256.png">
<link rel="icon" href="../assets/img/favicon-64.png">
<link rel="apple-touch-icon" href="../assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..800&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../assets/css/site.css?v={v}">
{extra}</head>
<body>
<header class="top">
  <div class="wrap">
    <a class="brand" href="../index.html"><img src="../assets/img/logo-256.png" alt="">Chart Rizz</a>
    <button class="menu" aria-expanded="false" aria-controls="nav">Menu</button>
    <nav class="nav" id="nav">
      <a href="../index.html#learn">Academy</a>
      <a href="index.html" aria-current="page">Library</a>
      <a href="../lab/monte-carlo.html">Lab</a>
      <a href="../index.html#live">Live</a>
      <a href="../index.html#about">About</a>
    </nav>
  </div>
</header>
"""
KATEX = """<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{delimiters:[{left:'\\\\[',right:'\\\\]',display:true}],throwOnError:false})"></script>
"""
FOOT = """<footer>
  <div class="wrap">
    <div>
      <p><span class="reg">Chart Rizz</span> · chartrizz.in · © <span id="year"></span></p>
      <p>Registered name and SEBI registration number: to be added before launch.</p>
      <p>Model documentation is for education. It is not investment advice or a recommendation to trade any instrument.</p>
    </div>
    <nav aria-label="Footer">
      <a href="../index.html">Home</a>
      <a href="index.html">Model library</a>
      <a href="../lab/monte-carlo.html">Monte Carlo simulator</a>
      <a href="../legal/disclaimer.html">Disclaimer</a>
      <a href="https://www.youtube.com/@chart_rizz_in">YouTube</a>
    </nav>
  </div>
</footer>
<script src="../assets/js/site.js?v={v}"></script>
</body>
</html>
"""
CONVENTIONS = ("In the sketches, <code>px</code> is a pandas Series of daily closing prices, "
               "<code>logret = np.log(px).diff().dropna()</code> its daily log returns, "
               "<code>prices</code> and <code>rets</code> are DataFrames with one column per asset, "
               "and <code>ohlc</code> has open, high, low and close columns. "
               "Imports: <code>import numpy as np, pandas as pd</code>.")


def test_href(m):
    return "../" + m["live"] if m["live"] else f"coming-soon.html#{m['slug']}"


def sidebar(current):
    out = ['<aside class="docnav" aria-label="All models"><details><summary>All 38 models</summary>']
    for g in CAT:
        out.append(f"<p>{e(g['group'])}</p><ul>")
        for it in g["items"]:
            cur = ' aria-current="page"' if it[0] == current else ""
            out.append(f'<li><a href="{it[0]}.html"{cur}>{e(it[1])}</a></li>')
        out.append("</ul>")
    out.append("</details></aside>")
    return "\n".join(out)


def bullets(items):
    return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in items) + "</ul>"


def page(m, i):
    d = DOCS[m["slug"]]
    prev_m = ORDER[i - 1] if i > 0 else None
    next_m = ORDER[i + 1] if i + 1 < len(ORDER) else None
    group_label = "Portfolio analysis" if m["group"] == "Portfolio analysis" else f"Time series · {m['group']}"
    live = bool(m["live"])
    test_label = "Open the live tool" if live else "Test this model"
    test_note = ("This model runs live in your browser now." if live else
                 "The online tool for this model is on its way. New accounts will get 3 free analyses.")
    maths = "".join(f'<figure class="eq"><figcaption>{e(lbl)}</figcaption><div>\\[{e(tex)}\\]</div></figure>'
                    for lbl, tex in d["math"])
    related = "".join(
        f'<a class="rel" href="{r}.html"><b>{e(BY[r]["name"])}</b><span>{e(BY[r]["summary"])}</span></a>'
        for r in d["related"])
    links = "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in EXTRA_LINKS.get(m["slug"], []))
    further = f"<h2>Data and further reading</h2><ul>{links}</ul>" if links else ""
    pn = '<nav class="pn" aria-label="Previous and next model">'
    pn += f'<a href="{prev_m["slug"]}.html"><span>Previous</span>{e(prev_m["name"])}</a>' if prev_m else "<span></span>"
    pn += f'<a class="next" href="{next_m["slug"]}.html"><span>Next</span>{e(next_m["name"])}</a>' if next_m else "<span></span>"
    pn += "</nav>"
    title = f"{m['name']}: principles, maths and uses | Chart Rizz"
    body = f"""<main>
<div class="wrap docwrap">
{sidebar(m['slug'])}
<article class="doc">
  <p class="crumb"><a href="index.html">Model library</a> / {e(group_label)} / model {NUM[m['slug']]} of {len(ORDER)}</p>
  <h1>{e(m['name'])}</h1>
  <p class="lead">{e(d['what'])}</p>
  <div class="row">
    <a class="btn" href="{test_href(m)}">{test_label}</a>
    <a class="btn ghost" href="#code">See the Python sketch</a>
  </div>
  <h2 id="idea">The idea</h2>
  {''.join(f'<p>{e(p)}</p>' for p in d['principle'])}
  <h2 id="maths">The maths</h2>
  {maths}
  <h2 id="reading">How to read the results</h2>
  {bullets(d['reading'])}
  <h2 id="uses">Where traders use it</h2>
  {bullets(d['uses'])}
  <h2 id="pitfalls">Watch out for</h2>
  {bullets(d['pitfalls'])}
  <h2 id="code">Python sketch</h2>
  <p class="small muted">{CONVENTIONS}</p>
  <div class="code"><button type="button" class="copy">Copy</button><pre><code>{e(d['code'])}</code></pre></div>
  {further}
  <div class="testbox">
    <div><h3>Try {e(m['name'])} on real data</h3><p class="muted">{test_note}</p></div>
    <a class="btn" href="{test_href(m)}">{test_label}</a>
  </div>
  <h2>Related models</h2>
  <div class="rels">{related}</div>
  {pn}
</article>
</div>
</main>
"""
    desc = d["what"] if len(d["what"]) <= 300 else d["what"][:297] + "..."
    head = HEAD.format(title=e(title), desc=e(desc), canon=f"{DOMAIN}/models/{m['slug']}.html",
                       domain=DOMAIN, v=V, extra=KATEX)
    return head + body + FOOT.format(v=V)


def index_page():
    groups = []
    for g in CAT:
        cards = "".join(
            f'<a class="mcard" href="{it[0]}.html"><span class="n">{NUM[it[0]]}</span><b>{e(it[1])}</b>'
            f'<span>{e(it[2])}</span>{"<em>Live tool</em>" if len(it) > 3 else ""}</a>'
            for it in g["items"])
        groups.append(f'<h2 id="{e(g["group"].lower().replace(" ", "-"))}">{e(g["group"])}</h2><div class="mgrid">{cards}</div>')
    jump = "".join(f'<a href="#{g["group"].lower().replace(" ", "-")}">{e(g["group"])}</a>' for g in CAT)
    desc = (f"{len(ORDER)} time series and portfolio models for traders, each explained with its principle, "
            "maths, how to read it, trading uses, pitfalls and a Python sketch.")
    head = HEAD.format(title="Model library: 38 time series and portfolio models | Chart Rizz",
                       desc=e(desc), canon=f"{DOMAIN}/models/index.html", domain=DOMAIN, v=V, extra="")
    body = f"""<main>
<section style="padding-top:44px">
  <div class="wrap">
    <h1>Model library</h1>
    <p class="lead">{len(ORDER)} models every quant trader should know, from returns and stationarity to GARCH, Hidden Markov Models and portfolio optimisation. Each page explains the idea, the maths, how to read the results, where traders use it, what to watch out for, and a short Python sketch.</p>
    <nav class="jump" aria-label="Model groups">{jump}</nav>
    {''.join(groups)}
  </div>
</section>
</main>
"""
    return head + body + FOOT.format(v=V)


def main():
    out = SITE / "models"
    for i, m in enumerate(ORDER):
        (out / f"{m['slug']}.html").write_text(page(m, i))
    (out / "index.html").write_text(index_page())
    urls = ["", "lab/monte-carlo.html", "legal/disclaimer.html", "models/index.html"] + \
           [f"models/{m['slug']}.html" for m in ORDER]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(f"  <url><loc>{DOMAIN}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
    print(f"built {len(ORDER)} model pages, index, sitemap ({len(urls)} urls), robots.txt")


if __name__ == "__main__":
    main()
