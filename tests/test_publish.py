# SPDX-License-Identifier: AGPL-3.0-only
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from publish import convert, publish, validate, PALETTE, LOGICAL, WIDTH, HEIGHT

class PublicationTests(unittest.TestCase):
    def test_news_date_windows(self):
        for day, morning, afternoon in (
            ("2026-12-30", "20261230T040000000000Z", "20261230T135600000000Z"),
            ("2027-07-01", "20270701T030000000000Z", "20270701T125600000000Z"),
        ):
            previous = "2026-12-29" if day == "2026-12-30" else "2027-06-30"
            brief = {"date":day,"date_label":"Test","title":"Test","story":"Test",
                     "weather":{"text":"Stockholm","source":"https://example.org"},
                     "styles":["A","B"],"news":[{"headline":"Test","summary":"Test",
                     "event_date":previous,"sources":["https://example.org"]} for _ in range(3)]}
            am, pm = day + "--" + morning, day + "--" + afternoon
            # Legacy afternoon and date-only briefs must continue to work.
            validate(brief, day, {"A","B"})
            validate(brief, pm, {"A","B"})
            brief["news_date"] = previous
            validate(brief, am, {"A","B"})
            with self.assertRaisesRegex(ValueError, "Wrong news date"):
                validate(brief, pm, {"A","B"})
            brief["news_date"] = day
            for n in brief["news"]:
                n["event_date"] = day
            validate(brief, pm, {"A","B"})
            with self.assertRaisesRegex(ValueError, "Wrong news date"):
                validate(brief, am, {"A","B"})
            brief["news"][0]["event_date"] = previous
            with self.assertRaisesRegex(ValueError, "Wrong event date"):
                validate(brief, pm, {"A","B"})
            brief["news_date"] = "2099-01-01"
            with self.assertRaisesRegex(ValueError, "Wrong news date"):
                validate(brief, pm, {"A","B"})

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
            self.assertFalse((root / "site/latest.bin").exists())
            self.assertFalse((root / "site/latest.png").exists())
            Image.new("L",(WIDTH,HEIGHT),255).save(root / "incoming" / (day+".png"))
            (root / "incoming" / (day+".prompt.txt")).write_text("Test prompt")
            publish(root, day)
            manifest = json.loads((root / "site/latest.json").read_text())
            frame = (root / "site" / manifest["image"]).read_bytes()
            self.assertEqual(manifest["sha256"],hashlib.sha256(frame).hexdigest())
            self.assertEqual(frame,b"\xff"*460800)
            self.assertEqual((root / "site/latest.bin").read_bytes(), frame)
            preview = (root / "site" / manifest["preview"]).read_bytes()
            self.assertEqual((root / "site/latest.png").read_bytes(), preview)
            self.assertIn("&lt;Test&gt;", (root/"site/index.html").read_text())
            self.assertTrue((root/"site/editions"/day/"index.html").exists())
            self.assertIn(day,(root/"site/archive.html").read_text())
            Image.new("L",(WIDTH,HEIGHT),0).save(root / "incoming" / (day+".png"))
            publish(root, day)
            self.assertEqual(frame,(root / "site" / manifest["image"]).read_bytes())

            # A pending newer brief must not replace the completed aliases.
            next_day = "2026-12-28"
            brief["date"] = next_day
            brief["date_label"] = "måndag 28 december 2026"
            for item in brief["news"]:
                item["event_date"] = day
            (root / "incoming" / (next_day+".json")).write_text(json.dumps(brief))
            publish(root, next_day)
            self.assertEqual((root / "site/latest.bin").read_bytes(), frame)
            self.assertEqual((root / "site/latest.png").read_bytes(), preview)
            self.assertEqual(json.loads((root / "site/latest.json").read_text())["date"], day)
            self.assertIn(f'data-date="{day}"', (root / "site/index.html").read_text())
            self.assertNotIn(next_day, (root / "site/archive.html").read_text())
            # Once the new edition completes, both aliases switch together.
            Image.new("L", (WIDTH, HEIGHT), 0).save(root / "incoming" / (next_day+".png"))
            (root / "incoming" / (next_day+".prompt.txt")).write_text("New prompt")
            publish(root, next_day)
            latest = json.loads((root / "site/latest.json").read_text())
            self.assertEqual(latest["date"], next_day)
            self.assertNotIn("editions/"+day+"/art.png", (root / "site/index.html").read_text())
            self.assertIn("days/"+day+"/index.html", (root / "site/archive.html").read_text())
            self.assertIn("days/"+next_day+"/index.html", (root / "site/archive.html").read_text())
            self.assertEqual((root / "site/latest.bin").read_bytes(), bytes(460800))
            self.assertEqual((root / "site/latest.png").read_bytes(),
                             (root / "site" / latest["preview"]).read_bytes())
            self.assertEqual((root / "site" / manifest["image"]).read_bytes(), frame)
            # Rebuild is idempotent and restores missing aliases.
            (root / "site/latest.bin").unlink()
            (root / "site/latest.png").unlink()
            publish(root, next_day)
            self.assertEqual((root / "site/latest.bin").read_bytes(), bytes(460800))
            self.assertEqual((root / "site/latest.png").read_bytes(),
                             (root / "site" / latest["preview"]).read_bytes())

    def test_multiple_editions_same_day(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ENABLE_PAID_IMAGE_API": "false"}):
            root = Path(tmp)
            incoming = root / "incoming"
            incoming.mkdir()
            (root / "styles.txt").write_text("A\nB\n")
            day = "2026-12-27"
            brief = {"date":day,"date_label":"söndag 27 december 2026","title":"Test","story":"Test",
                     "weather":{"text":"Stockholm","source":"https://example.org"},
                     "styles":["A","B"],"news":[{"headline":"Test","summary":"Test","event_date":"2026-12-26","sources":["https://example.org"]}]*3}
            first = day + "--20261227T030000000000Z"
            second = day + "--20261227T120000000000Z"
            def supply(edition_id, level=None):
                (incoming / (edition_id+".json")).write_text(json.dumps(brief))
                if level is not None:
                    Image.new("L", (WIDTH, HEIGHT), level).save(incoming / (edition_id+".png"))
                    (incoming / (edition_id+".prompt.txt")).write_text("Prompt "+edition_id)
            supply(day, 255)
            supply(first, 255)
            supply(second)
            publish(root, day)
            site = root / "site"
            first_frame = site / "editions" / first / "frame.bin"
            self.assertEqual(json.loads((site / "latest.json").read_text())["edition_id"], first)
            self.assertEqual(first_frame.read_bytes(), b"\xff"*460800)
            # A current-day afternoon edition can replace the morning alias.
            brief["news_date"] = day
            for n in brief["news"]:
                n["event_date"] = day
            supply(second, 0)
            publish(root, day)
            archive = json.loads((site / "archive.json").read_text())
            self.assertEqual([a["manifest"]["edition_id"] for a in archive], [second, first, day])
            self.assertEqual((site / "latest.bin").read_bytes(), bytes(460800))
            self.assertEqual((site / "latest.png").read_bytes(), (site / "editions" / second / "art.png").read_bytes())
            self.assertEqual(first_frame.read_bytes(), b"\xff"*460800)
            for edition_id in (day, first, second):
                folder = site / "editions" / edition_id
                self.assertTrue((folder / "index.html").exists())
                self.assertIn("editions/"+edition_id+"/index.html", (site / "index.html").read_text())
                self.assertIn("../../editions/"+edition_id+"/index.html",
                              (site / "days" / day / "index.html").read_text())
                self.assertIn("../../days/"+day+"/index.html", (folder / "index.html").read_text())
            archive_html = (site / "archive.html").read_text()
            self.assertEqual(archive_html.count('class="edition day-card"'), 1)
            self.assertIn("days/"+day+"/index.html", archive_html)
            self.assertIn("3 bilder", archive_html)
            self.assertIn("editions/"+second+"/art.png", archive_html)
            self.assertNotIn("editions/"+first+"/art.png", archive_html)
            today_html = (site / "index.html").read_text()
            self.assertIn("kl. 13:00", today_html)
            self.assertIn("kl. 04:00", today_html)
            self.assertIn("Tid saknas", today_html)
            self.assertLess(today_html.index("editions/"+second+"/art.png"),
                            today_html.index("editions/"+first+"/art.png"))
            self.assertIn("editions/"+second+"/art.png", (site / "index.html").read_text())
            self.assertIn("../../editions/"+second+"/art.png", (site / "editions" / second / "index.html").read_text())
            self.assertEqual(archive[0]["news_date"], day)
            self.assertIn("Nyheterna bakom bilden · " + day, (site / "index.html").read_text())
            supply(first, 0)
            publish(root, day)
            self.assertEqual(first_frame.read_bytes(), b"\xff"*460800)
            self.assertEqual(json.loads((site / "latest.json").read_text())["edition_id"], second)
