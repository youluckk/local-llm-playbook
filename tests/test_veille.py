import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import veille  # noqa: E402

RSS = b"""<?xml version="1.0"?><rss><channel><title>Blog</title>
<item><title>Ancien</title><link>https://ex.org/a</link><pubDate>Mon, 01 Jun 2026 10:00:00 GMT</pubDate></item>
<item><title>Nouveau\n modele &#155;31m</title><link>https://ex.org/b</link><pubDate>Tue, 02 Jun 2026 10:00:00 GMT</pubDate></item>
<item><title>Piege</title><link>javascript:alert(1)</link><pubDate>Tue, 02 Jun 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>b1</title>
<link rel="self" href="https://ex.org/self"/><link rel="alternate" href="https://ex.org/b1"/>
<updated>2026-06-03T10:00:00Z</updated></entry></feed>"""


class VeilleTest(unittest.TestCase):
    def test_rss_sorted_and_filtered(self):
        items = veille.parse_feed(RSS)
        self.assertEqual([i["url"] for i in items], ["https://ex.org/b", "https://ex.org/a"])
        self.assertTrue(items[0]["title"].isprintable())

    def test_atom_uses_alternate_link(self):
        item = veille.parse_feed(ATOM)[0]
        self.assertEqual(item["url"], "https://ex.org/b1")
        self.assertEqual(item["date"], datetime(2026, 6, 3, 10, tzinfo=timezone.utc))

    def test_xml_entities_refused(self):
        with self.assertRaises(ValueError):
            veille.parse_feed(b'<!DOCTYPE r [<!ENTITY a "b">]><rss/>')

    def test_broken_source_does_not_stop_the_others(self):
        name, items, err = veille.attempt(("x", lambda: 1 / 0))
        self.assertEqual((name, items), ("x", []))
        self.assertIn("ZeroDivisionError", err)


if __name__ == "__main__":
    unittest.main()
