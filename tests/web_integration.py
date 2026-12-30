# SPDX-License-Identifier: AGPL-3.0-only
"""End-to-end build fixtures: empty, legacy, two days, pending and escaping."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from PIL import Image
from publish import publish, WIDTH, HEIGHT
from verify_web import verify

WEB = Path(__file__).resolve().parents[1] / "web"

def build(root):
    source = root / "site"
    before = {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()}
    subprocess.run(["npm", "run", "build"], cwd=WEB, check=True,
                   env={**os.environ, "YESTERINK_ARCHIVE_DIR": str(source)})
    verify(source, WEB / "dist")
    after = {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()}
    assert before == after, "Web build must never change published data"
    return WEB / "dist"

with TemporaryDirectory() as tmp, patch.dict(os.environ, {"ENABLE_PAID_IMAGE_API": "false"}):
    root = Path(tmp)
    (root / "incoming").mkdir()
    (root / "styles.txt").write_text("A\nB\n")
    publish(root, "2027-01-02")
    build(root)
    def supply(id, day, previous, level=None):
        brief = {"date":day,"date_label":day,"title":"<Test>","story":"Test",
                 "weather":{"text":"Stockholm","source":"https://example.org"},
                 "styles":["A","B"],"news":[{"headline":"Test","summary":"Test",
                 "event_date":previous,"sources":["https://example.org"]}]*3}
        incoming = root / "incoming"
        (incoming / (id+".json")).write_text(json.dumps(brief))
        if level is not None:
            Image.new("L", (WIDTH, HEIGHT), level).save(incoming / (id+".png"))
            (incoming / (id+".prompt.txt")).write_text("Prompt")
    supply("2026-12-31","2026-12-31","2026-12-30",255)
    day = "2027-01-01"
    supply(day,day,"2026-12-31",255)
    first = day+"--20270101T040000000000Z"
    second = day+"--20270101T140000000000Z"
    supply(first,day,"2026-12-31",255)
    supply(second,day,"2026-12-31",0)
    supply("2027-01-02","2027-01-02",day)
    publish(root, "2027-01-02")
    dist = build(root)
    today = (dist / "index.html").read_text()
    assert "&lt;Test&gt;" in today and "<Test>" not in today
    assert "kl. 15:00" in today and "kl. 05:00" in today and "Tid saknas" in today
    assert 'data-date="2027-01-01"' in today
    assert not (dist / "days/2027-01-02").exists()
    archive = (dist / "archive.html").read_text()
    assert "Januari 2027" in archive and "December 2026" in archive
    assert "3 bilder" in archive
