# SPDX-License-Identifier: AGPL-3.0-only
from html import escape as e
from pathlib import Path

def page(title, content, prefix=""):
    return f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} — Yesterink</title><link rel="stylesheet" href="{prefix}style.css"></head>
<body><header><a class="brand" href="{prefix}index.html">yesterink.</a><nav><a href="{prefix}index.html">Dagens bild</a><a href="{prefix}archive.html">Arkiv</a></nav></header>
<main>{content}</main><footer>Världens nyheter. Dagens konst. · AI-assisterad redaktionell illustration · <a href="https://github.com/marre/yesterink">Yesterink av Markus Eriksson · AGPL-3.0</a></footer></body></html>"""

def edition(b, prefix="", latest=False):
    day = e(b["date"])
    folder = prefix + e(b["manifest"]["preview"].rsplit("/", 1)[0], quote=True) + "/"
    sources = "".join("<li><strong>" + e(n["headline"]) + "</strong><p>" + e(n["summary"]) + "</p>" +
        " · ".join(f'<a href="{e(url, quote=True)}" rel="noopener noreferrer">Källa {i}</a>' for i,url in enumerate(n["sources"],1)) + "</li>" for n in b["news"])
    freshness = f'<p id="freshness" data-date="{day}" hidden>En tidigare utgåva visas medan dagens bild väntar på publicering.</p><script src="{prefix}freshness.js" defer></script>' if latest else ""
    return f"""<article>{freshness}<p class="eyebrow">{e(b['date_label'])}</p>
<h1>{e(b['title'])}</h1><figure><a href="{folder}art.png"><img class="hero" width="1280" height="720" src="{folder}art.png" alt="{e(b['title'], quote=True)}"></a><figcaption>{e(b['weather']['text'])} · <a href="{e(b['weather']['source'], quote=True)}">Väderkälla</a></figcaption></figure>
<p class="story">{e(b['story'])}</p><p class="styles">{e(' × '.join(b['styles']))}</p>
<details><summary>Nyheterna bakom bilden · {e(b.get("news_date", b["news"][0]["event_date"]))}</summary><ol>{sources}</ol></details>
<p class="links"><a href="{folder}index.html">Permanent länk</a> · <a href="{folder}art.png">PNG</a> · <a href="{folder}frame.bin">Inkplate</a> · <a href="{folder}prompt.txt">Bildprompt</a></p></article>"""

def build_site(site: Path, archive):
    def write(path, value):
        path.write_text(value, encoding="utf-8")
    if archive:
        root = edition(archive[0], latest=True)
    else:
        root = '<p class="eyebrow">En ny bild varje dag</p><h1>Världens nyheter.<br>Dagens konst.</h1><p>Den första utgåvan har ännu inte publicerats.</p>'
    write(site / "index.html", page("Dagens bild", root))
    cards = []
    for b in archive:
        day = e(b["date"])
        folder = e(b["manifest"]["preview"].rsplit("/", 1)[0], quote=True) + "/"
        cards.append(f'<a class="edition" href="{folder}index.html"><img loading="lazy" width="1280" height="720" src="{folder}art.png" alt=""><time datetime="{day}">{e(b["date_label"])}</time><strong>{e(b["title"])}</strong></a>')
        path = site / b["manifest"]["preview"].rsplit("/", 1)[0] / "index.html"
        write(path, page(b["title"], edition(b, "../../"), "../../"))
    write(site / "archive.html", page("Arkiv", '<h1>Arkiv</h1><div class="gallery">' + "".join(cards) + "</div>" if cards else "<h1>Arkiv</h1><p>Inga utgåvor ännu.</p>"))
