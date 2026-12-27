# Yesterink

**Yesterday's world. Today's artwork.**

A daily illustrated almanac, inspired by yesterday's significant news and today's Stockholm weather. Designed for e-paper and the web.

## Read
Once GitHub Pages is enabled: [Today's edition](https://marre.github.io/yesterink/) · [Archive](https://marre.github.io/yesterink/archive.html).

## Publish
A fresh ChatGPT task writes a verified daily editorial brief to incoming/YYYY-MM-DD.json (see editorial.md). If image generation and binary upload are available it also supplies a PNG and the actual image prompt as incoming/YYYY-MM-DD.png and incoming/YYYY-MM-DD.prompt.txt. Otherwise the brief is retained until an image is supplied. No invented or placeholder artwork is published.

Optional separately billed fallback: add an Actions secret OPENAI_API_KEY and set the repository variable ENABLE_PAID_IMAGE_API to true. Default off. IMAGE_MODEL can override the default gpt-image-2.6-flare. Alternatively upload a genuine PNG and prompt yourself. The Publish workflow runs on main pushes and supports manual retries. Completed editions are immutable.

Enable Pages under **Settings → Pages → Build and deployment → Source → GitHub Actions**, then run Publish. The workflow deploys its own artifact after persisting each edition, avoiding the restriction on Pages builds triggered by GITHUB_TOKEN commits. Default branch must accept workflow commits.

## Inkplate
Fetch https://raw.githubusercontent.com/marre/yesterink/main/site/latest.json (or https://marre.github.io/yesterink/latest.json). Resolve its relative image path against the manifest URL. Check byte count and SHA-256 before refresh. Skip unchanged dates; retain the old image on error.

Format inkplate-gray4-v1: 1280×720, 460800 bytes, rows top to bottom, no padding, left pixel high nibble, black 0 and white 15. Eight physical shades encoded as 0,2,4,6,9,11,13,15. Compatible with [Inkplate 5 Gen 2 BSP](https://github.com/marre/inkplate5v2-rs/blob/main/src/framebuffer.rs).

Every edition preserves art.png, frame.bin, edition.json, prompt.txt and a permanent HTML page under site/editions/YYYY-MM-DD/. Root shows the latest completed edition with a stale-date warning when appropriate; archive lists all editions, newest first. Images are AI-assisted editorial interpretations, not documentary photographs.

## Development
Python 3.12+: pip install -r requirements.txt; python -m unittest discover -s tests; python publish.py; python -m http.server --directory site 8000.

## License
Software and original project documentation: AGPL-3.0-only. See LICENSE and NOTICE for attribution. Generated artwork and third-party material have separate copyright considerations.
