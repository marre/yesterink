# Yesterink web

Astro static site, TypeScript, semantic HTML and ordinary CSS. No client-side framework. The sole client script checks the Stockholm date on the homepage. Global CSS is split into tokens, base and layout; components own scoped styles.

The publisher owns `../site/archive.json` and all immutable edition assets, plus stable panel aliases. The prepare script copies only completed assets into ignored `.public/`; Astro builds to ignored `dist/`. Never set Astro's output directory to the permanent archive.

Routes retain `index.html`, `archive.html`, `days/<date>/index.html` and `editions/<id>/index.html` under the GitHub Pages base `/yesterink/`. The publisher's ordering is authoritative; legacy entries have no fabricated timestamps. No migration of existing image files.

Use Node 24. Run `npm install`, `npm run dev` or `npm run build`. Build requires a published archive (an empty archive.json is valid). For test fixtures set YESTERINK_ARCHIVE_DIR to an absolute alternative archive directory. Run `python tests/verify_web.py site web/dist` from the repository root.
