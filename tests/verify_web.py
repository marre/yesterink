# SPDX-License-Identifier: AGPL-3.0-only
"""Verify the deployed site against the source archive, without modifying either."""
import hashlib
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

BASE = "/yesterink/"

class Links(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value:
                self.links.append(value)

def verify(source, dist):
    archive = json.loads((source / "archive.json").read_text())
    def same(path):
        assert (dist / path).read_bytes() == (source / path).read_bytes(), path
    same("archive.json")
    assert (dist / "index.html").is_file()
    assert (dist / "archive.html").is_file()
    if archive:
        for name in ("latest.bin", "latest.png", "latest.json"):
            same(name)
        latest = json.loads((dist / "latest.json").read_text())
        assert latest == archive[0]["manifest"]
        assert (dist / "latest.bin").read_bytes() == (dist / latest["image"]).read_bytes()
        assert (dist / "latest.png").read_bytes() == (dist / latest["preview"]).read_bytes()
        assert (dist / "latest.bin").stat().st_size == 460800
        assert hashlib.sha256((dist / "latest.bin").read_bytes()).hexdigest() == latest["sha256"]
    else:
        for name in ("latest.bin", "latest.png", "latest.json"):
            assert not (dist / name).exists()
    days = {}
    for entry in archive:
        folder = entry["manifest"]["preview"].rsplit("/", 1)[0]
        for name in ("art.png", "frame.bin", "edition.json", "prompt.txt"):
            same(folder + "/" + name)
        assert (dist / folder / "index.html").is_file()
        days.setdefault(entry["date"], []).append(folder)
        assert BASE + "days/" + entry["date"] + "/index.html" in Links(dist / folder / "index.html").links
    archive_links = Links(dist / "archive.html").links
    for date, folders in days.items():
        page = "days/" + date + "/index.html"
        assert BASE + page in archive_links
        assert BASE + folders[0] + "/art.png" in archive_links
        assert all(BASE + f + "/art.png" not in archive_links for f in folders[1:])
        links = Links(dist / page).links
        images = [l for l in links if l.endswith("/art.png")]
        assert list(dict.fromkeys(images)) == [BASE + f + "/art.png" for f in folders], (page, images)
    root = Links(dist / "index.html").links
    expected = [BASE + f + "/art.png" for f in next(iter(days.values()), [])]
    assert list(dict.fromkeys(l for l in root if l.endswith("/art.png"))) == expected
    for page in dist.rglob("*.html"):
        for link in Links(page).links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            assert parsed.path.startswith(BASE), (page, link)
            target = dist / unquote(parsed.path[len(BASE):])
            assert target.is_file() or (target / "index.html").is_file(), (page, link)
    print(f"Verified {len(archive)} editions, {len(days)} days, links and exact panel assets.")

if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
