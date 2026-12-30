# SPDX-License-Identifier: AGPL-3.0-only
from datetime import datetime
from html import escape as e
from pathlib import Path
from zoneinfo import ZoneInfo

MONTHS = ('januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 'augusti', 'september', 'oktober', 'november', 'december')

def page(title, content, prefix=""):
    return f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} — Yesterink</title><link rel="stylesheet" href="{prefix}style.css"></head>
<body><header><a class="brand" href="{prefix}index.html">yesterink.</a><nav><a href="{prefix}index.html">Dagens bilder</a><a href="{prefix}archive.html">Arkiv</a></nav></header>
<main>{content}</main><footer>Världens nyheter. Dagens konst. · AI-assisterad redaktionell illustration · <a href="https://github.com/marre/yesterink">Yesterink av Markus Eriksson · AGPL-3.0</a></footer></body></html>"""

def edition(b, prefix="", latest=False):
    day = e(b["date"])
    folder = prefix + e(b["manifest"]["preview"].rsplit("/", 1)[0], quote=True) + "/"
    sources = "".join("<li><strong>" + e(n["headline"]) + "</strong><p>" + e(n["summary"]) + "</p>" +
        " · ".join(f'<a href="{e(url, quote=True)}" rel="noopener noreferrer">Källa {i}</a>' for i,url in enumerate(n["sources"],1)) + "</li>" for n in b["news"])
    freshness = f'<p id="freshness" data-date="{day}" hidden>Dagens bilder väntar på publicering. Här visas den senaste publicerade dagen.</p><script src="{prefix}freshness.js" defer></script>' if latest else ""
    return f"""<article>{freshness}<p class="eyebrow">{e(b['date_label'])}</p>
<h1>{e(b['title'])}</h1><figure><a href="{folder}art.png"><img class="hero" width="1280" height="720" src="{folder}art.png" alt="{e(b['title'], quote=True)}"></a><figcaption>{e(b['weather']['text'])} · <a href="{e(b['weather']['source'], quote=True)}">Väderkälla</a></figcaption></figure>
<p class="story">{e(b['story'])}</p><p class="styles">{e(' × '.join(b['styles']))}</p>
<details><summary>Nyheterna bakom bilden · {e(b.get("news_date", b["news"][0]["event_date"]))}</summary><ol>{sources}</ol></details>
<p class="links"><a href="{folder}index.html">Permanent länk</a> · <a href="{folder}art.png">PNG</a> · <a href="{folder}frame.bin">Inkplate</a> · <a href="{folder}prompt.txt">Bildprompt</a></p></article>"""

def edition_folder(b, prefix=""):
    return prefix + e(b["manifest"]["preview"].rsplit("/", 1)[0], quote=True) + "/"


def edition_time(b):
    # Legacy editions have no run timestamp; never invent a time for them.
    edition_id = b["manifest"].get("edition_id") or b["manifest"]["preview"].split("/")[1]
    stamp = edition_id.partition("--")[2]
    if not stamp:
        return '<span class="edition-time">Tid saknas</span>'
    instant = datetime.strptime(stamp, "%Y%m%dT%H%M%S%fZ").replace(tzinfo=ZoneInfo("UTC"))
    local = instant.astimezone(ZoneInfo("Europe/Stockholm"))
    return f'<time datetime="{local.isoformat()}">kl. {local:%H:%M}</time>'


def edition_card(b, prefix=""):
    folder = edition_folder(b, prefix)
    return (f'<a class="edition" href="{folder}index.html">'
            f'<img loading="lazy" decoding="async" width="1280" height="720" src="{folder}art.png" alt="">'
            f'{edition_time(b)}<strong>{e(b["title"])}</strong></a>')


def image_count(count):
    return f"{count} bild" if count == 1 else f"{count} bilder"


def daily_gallery(items, prefix="", latest=False):
    first = items[0]
    day = e(first["date"], quote=True)
    label = e(first["date_label"])
    header = (f'<div class="day-heading"><p class="eyebrow">{label} · {image_count(len(items))}</p>'
              f'<p class="edition-time">Senaste bilden · {edition_time(first)}</p></div>')
    content = header + edition(first, prefix, latest=latest)
    if len(items) > 1:
        content += ('<section class="day-more"><h2>Fler bilder från samma dag</h2>'
                    '<div class="gallery">' + "".join(edition_card(b, prefix) for b in items[1:])
                    + '</div></section>')
    return content + f'<p class="links"><a href="{prefix}archive.html">Alla dagar i arkivet</a></p>'


def day_card(day, items):
    first = items[0]
    folder = edition_folder(first)
    return (f'<a class="edition day-card" href="days/{e(day, quote=True)}/index.html">'
            f'<img loading="lazy" decoding="async" width="1280" height="720" src="{folder}art.png" alt="">'
            f'<strong><time datetime="{e(day, quote=True)}">{e(first["date_label"])}</time></strong>'
            f'<span class="edition-time">{image_count(len(items))}</span></a>')


def month_title(month):
    year, number = month.split("-")
    return f"{MONTHS[int(number) - 1].capitalize()} {year}"


def build_site(site: Path, archive):
    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    # The publisher supplies completed editions in descending date/run order.
    # Group without changing that ordering or mutating the archive/manifest.
    days = {}
    months = {}
    for b in archive:
        day = b["date"]
        days.setdefault(day, []).append(b)
        path = site / b["manifest"]["preview"].rsplit("/", 1)[0] / "index.html"
        content = edition(b, "../../") + (
            f'<p class="links"><a href="../../days/{e(day, quote=True)}/index.html">Alla bilder från dagen</a></p>')
        write(path, page(b["title"], content, "../../"))

    for day, items in days.items():
        months.setdefault(day[:7], []).append(day)
        write(site / "days" / day / "index.html",
              page(items[0]["date_label"], daily_gallery(items, "../../"), "../../"))

    if archive:
        root = daily_gallery(days[archive[0]["date"]], latest=True)
    else:
        root = '<p class="eyebrow">En ny bild varje dag</p><h1>Världens nyheter.<br>Dagens konst.</h1><p>Den första utgåvan har ännu inte publicerats.</p>'
    write(site / "index.html", page("Dagens bilder", root))

    if not days:
        body = "<h1>Arkiv</h1><p>Inga utgåvor ännu.</p>"
    else:
        body = (f'<h1>Arkiv</h1><p class="eyebrow">{len(days)} dagar · {image_count(len(archive))}</p>'
                '<p>Välj en dag för att se alla dess bilder.</p>')
        if len(months) > 1:
            body += ('<nav class="archive-months" aria-label="Månader i arkivet">'
                     + "".join(f'<a href="#month-{m}">{month_title(m)}</a>' for m in months) + '</nav>')
        for month, dates in months.items():
            body += (f'<section class="archive-month" id="month-{month}"><h2>{month_title(month)}</h2>'
                     '<div class="gallery">' + "".join(day_card(day, days[day]) for day in dates)
                     + '</div></section>')
    write(site / "archive.html", page("Arkiv", body))
