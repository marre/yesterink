# SPDX-License-Identifier: AGPL-3.0-only
import base64
import hashlib
import io
import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
from PIL import Image, ImageOps
from website import build_site

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1280, 720
LOGICAL = tuple(round(i * 15 / 7) for i in range(8))
PALETTE = tuple(round(i * 255 / 7) for i in range(8))

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def require(ok, message):
    if not ok:
        raise ValueError(message)

def nonempty(value):
    return isinstance(value, str) and bool(value.strip())

def https_url(value):
    if not nonempty(value):
        return False
    p = urlsplit(value)
    return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password

def validate(b, day, styles):
    parsed = date.fromisoformat(day)
    require(parsed.isoformat() == day and b["date"] == day, "Date mismatch")
    for k in ("date_label", "title", "story"):
        require(nonempty(b[k]), f"Missing {k}")
    require(nonempty(b["weather"]["text"]) and https_url(b["weather"]["source"]), "Missing weather/source")
    s = b["styles"]
    require(isinstance(s, list) and len(s) == 2 and len(set(s)) == 2 and all(x in styles for x in s), "Select two known styles")
    news = b["news"]
    require(isinstance(news, list) and 3 <= len(news) <= 5, "Select 3–5 stories")
    for n in news:
        require(n["event_date"] == (parsed - timedelta(days=1)).isoformat(), "Wrong event date")
        require(nonempty(n["headline"]) and nonempty(n["summary"]), "Missing headline/summary")
        sources = n["sources"]
        require(isinstance(sources, list) and bool(sources) and all(https_url(x) for x in sources), "Missing HTTPS sources")

def image_prompt(b):
    return ("Create one original editorial artwork for a 5.2-inch e-paper display, landscape 1280×720, eight grayscale shades, clear silhouettes and contrast. Use Swedish for visible text. Combine these visual approaches throughout the composition: "
            + " and ".join(b["styles"]) + ". Naturally embed the exact date and weather in the artwork itself: "
            + b["date_label"] + "; " + b["weather"]["text"]
            + ". Both must be legible but neither may be in a highlighted section, banner, header, ribbon, box or dashboard. Use a fresh composition, no prior images, no named artists, no decorative frame or device mockup. The setting need not be Stockholm. Keep important details inside the central 80%. Interpret the verified events visually or metaphorically without misrepresenting facts. One coherent image, or a comic strip only if sequential storytelling improves it.\n"
            + "\n".join(n["headline"] + ": " + n["summary"] for n in b["news"]))

def convert(image):
    gray = ImageOps.fit(ImageOps.exif_transpose(image).convert("L"), (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    levels = gray.point([(p * 7 + 127) // 255 for p in range(256)]).tobytes()
    preview = Image.frombytes("L", (WIDTH, HEIGHT), bytes(PALETTE[p] for p in levels))
    frame = bytes((LOGICAL[a] << 4) | LOGICAL[b] for a, b in zip(levels[::2], levels[1::2]))
    require(len(frame) == WIDTH * HEIGHT // 2, "Wrong frame length")
    return preview, frame

def generate(prompt):
    key = os.environ.get("OPENAI_API_KEY")
    require(bool(key), "OPENAI_API_KEY missing")
    payload = {"model": os.environ.get("IMAGE_MODEL") or "gpt-image-2.6-flare",
               "prompt": prompt, "size": "1280x720", "quality": "medium", "output_format": "png", "n": 1}
    request = Request("https://api.openai.com/v1/images/generations", data=json.dumps(payload).encode(),
                      headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=600) as response:
        result = json.load(response)
    return base64.b64decode(result["data"][0]["b64_json"], validate=True), payload["model"]

def publish(root=ROOT, today=None):
    today = today or datetime.now(ZoneInfo("Europe/Stockholm")).date().isoformat()
    styles = set((root / "styles.txt").read_text().splitlines())
    incoming = root / "incoming"
    site = root / "site"
    editions = site / "editions"
    editions.mkdir(parents=True, exist_ok=True)
    for path in sorted(incoming.glob("*.json")):
        day = path.stem
        require(date.fromisoformat(day).isoformat() == day and day <= today, "Invalid/future edition date")
        dest = editions / day
        if dest.exists():
            continue
        brief = read_json(path)
        validate(brief, day, styles)
        source = incoming / (day + ".png")
        prompt_path = incoming / (day + ".prompt.txt")
        if source.exists():
            require(prompt_path.exists(), "Supplied image requires actual prompt")
            data, model = source.read_bytes(), "supplied"
            prompt = prompt_path.read_text(encoding="utf-8")
            require(nonempty(prompt), "Empty image prompt")
        elif day == today and os.environ.get("ENABLE_PAID_IMAGE_API", "").lower() == "true":
            prompt = image_prompt(brief)
            data, model = generate(prompt)
        else:
            print(f"{day}: pending image; not published")
            continue
        with Image.open(io.BytesIO(data)) as original:
            preview, frame = convert(original)
        with TemporaryDirectory(dir=editions) as staging:
            staged = Path(staging) / day
            staged.mkdir()
            preview.save(staged / "art.png", optimize=True)
            (staged / "frame.bin").write_bytes(frame)
            (staged / "prompt.txt").write_text(prompt, encoding="utf-8")
            manifest = {"version": 1, "date": day, "width": WIDTH, "height": HEIGHT,
                        "grayscale_levels": 8, "format": "inkplate-gray4-v1", "size": len(frame),
                        "sha256": hashlib.sha256(frame).hexdigest(),
                        "image": f"editions/{day}/frame.bin", "preview": f"editions/{day}/art.png"}
            write_json(staged / "edition.json", {**brief, "manifest": manifest, "image_model": model})
            staged.rename(dest)
        print(f"{day}: complete")
    archive = [read_json(p) for p in sorted(editions.glob("*/edition.json"), reverse=True)]
    write_json(site / "archive.json", archive)
    if archive:
        latest = archive[0]["manifest"]
        # Stable direct-download aliases are derived from the completed archive,
        # not from incoming briefs. Validate before replacing either alias.
        frame = (site / latest["image"]).read_bytes()
        preview = (site / latest["preview"]).read_bytes()
        require(len(frame) == WIDTH * HEIGHT // 2, "Wrong latest frame length")
        require(hashlib.sha256(frame).hexdigest() == latest["sha256"],
                "Latest frame checksum mismatch")
        (site / "latest.bin").write_bytes(frame)
        (site / "latest.png").write_bytes(preview)
        write_json(site / "latest.json", latest)
    build_site(site, archive)

if __name__ == "__main__":
    publish()
