# Yesterink

**The world's news. Today's artwork.**

An illustrated almanac inspired by significant news and today's Stockholm weather. Morning editions (05:00–10:00 Stockholm time) cover yesterday's events; afternoon and evening editions (15:00–20:00) cover today's developments. Designed for e-paper and the web.

## Read
Once GitHub Pages is enabled: [Today's edition](https://marre.github.io/yesterink/) · [Archive](https://marre.github.io/yesterink/archive.html).

## Publish
Each ChatGPT run writes a fresh verified editorial brief to incoming/<edition-id>.json (see editorial.md). The ID is YYYY-MM-DD--YYYYMMDDTHHMMSSffffffZ: local Stockholm date and full UTC run-start timestamp with microseconds. If image generation and binary upload are available it also supplies a PNG and the actual image prompt as incoming/<edition-id>.png and incoming/<edition-id>.prompt.txt. Multiple runs on one date are independent editions; reuse an ID only to retry that same incomplete run. Otherwise the brief is retained until an image is supplied. No invented or placeholder artwork is published.

Optional separately billed fallback: add an Actions secret OPENAI_API_KEY and set the repository variable ENABLE_PAID_IMAGE_API to true. Default off. IMAGE_MODEL can override the default gpt-image-2.6-flare. Alternatively upload a genuine PNG and prompt yourself. The Publish workflow runs on main pushes and supports manual retries. Completed editions are immutable. The Python publisher writes only the data archive under site/; Astro consumes that archive read-only and generates the deployable website under web/dist/. The raw GitHub panel URLs remain unchanged.

Enable Pages under **Settings → Pages → Build and deployment → Source → GitHub Actions**, then run Publish. The workflow deploys its own artifact after persisting each edition, avoiding the restriction on Pages builds triggered by GITHUB_TOKEN commits. Default branch must accept workflow commits.

## Inkplate
Direct download (no manifest round trip): [latest.bin](https://marre.github.io/yesterink/latest.bin) or [raw GitHub mirror](https://raw.githubusercontent.com/marre/yesterink/main/site/latest.bin). For ordinary image viewers: [latest.png](https://marre.github.io/yesterink/latest.png).

The stable files are byte-for-byte copies of the latest completed edition, updated in the same publication as the archive. They are absent before the first completed edition and never replaced by a pending brief or placeholder. They may therefore still show an earlier day if publication is delayed.

Clients can use a conditional GET with If-None-Match when the host supplies an ETag. Treat 304 as unchanged only if the validator belongs to a successfully displayed image from the same URL. On 200, validate TLS and require exactly 460800 decoded response bytes before display; save a new validator only after successful refresh. Without a usable ETag, a locally computed image hash can suppress redundant refreshes. Do not rely on a particular hosting provider's ETag or cache behavior without testing it.

The optional [latest.json](https://marre.github.io/yesterink/latest.json) manifest remains supported for consumers that need edition dates or independent SHA-256 verification. Resolve its relative image path against the manifest URL.

Format inkplate-gray4-v1: 1280×720, 460800 bytes, rows top to bottom, no padding, left pixel high nibble, black 0 and white 15. Eight physical shades encoded as 0,2,4,6,9,11,13,15. Compatible with [Inkplate 5 Gen 2 BSP](https://github.com/marre/inkplate5v2-rs/blob/main/src/framebuffer.rs).

Every edition preserves art.png, frame.bin, edition.json and prompt.txt under site/editions/<edition-id>/. Astro builds a permanent HTML page at the same public edition URL. Existing date-only directories and links remain unchanged. Root shows all completed editions from the latest published Stockholm date, with the newest artwork featured first and a stale-date warning when appropriate. The archive groups dates by month, showing one cover (the newest image) and an image count per date. Each date has a permanent gallery at site/days/YYYY-MM-DD/index.html, linked from the archive and each individual edition. Run times are shown in Europe/Stockholm; legacy date-only editions have no invented time. The machine-readable archive.json still lists every completed edition, newest first by editorial date and UTC run-start timestamp. A pending or late-completing older edition does not replace a newer completed edition. Images are AI-assisted editorial interpretations, not documentary photographs.

## Development
Python 3.12+ and Node.js 24:
```sh
pip install -r requirements.txt
python -m unittest discover -s tests
python publish.py                       # optional, only to process incoming artwork
cd web
npm install
npm run dev                            # /yesterink/
npm run build                          # static web/dist, never rewrites site/
cd ..
python tests/verify_web.py site web/dist
```

The Python publisher owns the edition IDs, ordering, data validation, image conversion and stable panel aliases. Astro reads the completed archive only, uses reusable components and scoped CSS plus global design tokens, and emits the same permanent routes. `web/scripts/prepare.mjs` stages only the published data files; generated HTML and frontend assets are not committed. CI verifies all public links and byte-for-byte copies of the archive and panel files, and runs an isolated synthetic publication fixture (including pending and legacy editions). No server, React or CSS framework is needed. See `web/README.md`.

## License
Software and original project documentation: AGPL-3.0-only. See LICENSE and NOTICE for attribution. Generated artwork and third-party material have separate copyright considerations.
