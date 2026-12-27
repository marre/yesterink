# SPDX-License-Identifier: AGPL-3.0-only
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from publish import convert, publish, PALETTE, LOGICAL, WIDTH, HEIGHT

class PublicationTests(unittest.TestCase):
    def test_native_order(self):
        im = Image.new("L", (WIDTH, HEIGHT))
        im.putdata(list(PALETTE) * (WIDTH * HEIGHT // 8))
        preview, frame = convert(im)
        self.assertEqual(preview.size, (WIDTH, HEIGHT))
        self.assertEqual(set(preview.getdata()), set(PALETTE))
        self.assertEqual(len(frame), 460800)
        self.assertEqual(frame[:4], bytes((a << 4) | b for a,b in zip(LOGICAL[::2], LOGICAL[1::2])))

    def test_pending_then_publish_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ENABLE_PAID_IMAGE_API": "false"}):
            root = Path(tmp)
            (root / "incoming").mkdir()
            (root / "styles.txt").write_text("A\nB\n")
            day = "2026-12-27"
            brief = {"date":day,"date_label":"söndag 27 december 2026","title":"<Test>","story":"Test",
                     "weather":{"text":"Stockholm","source":"https://example.org"},
                     "styles":["A","B"],"news":[{"headline":"Test","summary":"Test","event_date":"2026-12-26","sources":["https://example.org"]}]*3}
            (root / "incoming" / (day+".json")).write_text(json.dumps(brief))
            publish(root, day)
            self.assertFalse((root / "site/latest.json").exists())
            Image.new("L",(WIDTH,HEIGHT),255).save(root / "incoming" / (day+".png"))
            (root / "incoming" / (day+".prompt.txt")).write_text("Test prompt")
            publish(root, day)
            manifest = json.loads((root / "site/latest.json").read_text())
            frame = (root / "site" / manifest["image"]).read_bytes()
            self.assertEqual(manifest["sha256"],hashlib.sha256(frame).hexdigest())
            self.assertEqual(frame,b"\xff"*460800)
            self.assertIn("&lt;Test&gt;", (root/"site/index.html").read_text())
            self.assertTrue((root/"site/editions"/day/"index.html").exists())
            self.assertIn(day,(root/"site/archive.html").read_text())
            Image.new("L",(WIDTH,HEIGHT),0).save(root / "incoming" / (day+".png"))
            publish(root, day)
            self.assertEqual(frame,(root / "site" / manifest["image"]).read_bytes())
