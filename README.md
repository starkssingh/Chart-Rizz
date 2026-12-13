# Chart Rizz website (chartrizz.in)

Static site served from Hostinger. The repository root is the website root (`public_html`).

- `index.html`: home page with the live Monte Carlo hero
- `lab/monte-carlo.html`: Monte Carlo strategy simulator (runs in the browser)
- `models/`: model library index, one documentation page per model, and `coming-soon.html` for tools not yet live
- `assets/js/models.js`: the model catalogue (groups, names, summaries, live tools)
- `_src/`: page generator and model documentation content (not served)

## Updating model docs

Edit `_src/content_*.py` or `assets/js/models.js`, then run:

    python3 _src/build.py

This regenerates `models/*.html`, `sitemap.xml` and `robots.txt`. Bump `?v=` in the HTML when CSS or JS changes so browsers fetch the new files.
