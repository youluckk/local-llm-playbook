import io
import json
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import journal  # noqa: E402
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

    def test_frequent_releases_become_one_entry(self):
        day = datetime(2026, 6, 3, tzinfo=timezone.utc)
        items = [{"title": f"b{n}", "url": f"https://github.com/ggml-org/llama.cpp/releases/tag/b{n}", "date": day, "text": "x"} for n in (12, 11, 10)]
        got = veille.group_releases("llama.cpp", items)
        self.assertEqual(len(got), 1)
        self.assertIn("b10", got[0]["title"])
        self.assertEqual(got[0]["url"], "https://github.com/ggml-org/llama.cpp/releases")

    def test_fake_repos_are_dropped(self):
        self.assertTrue(veille.impostor("deshmukhsheng74/koboldcpp"))
        self.assertTrue(veille.impostor("rainworks1989/llama-cpp"))
        self.assertFalse(veille.impostor("ggml-org/llama.cpp"))
        self.assertFalse(veille.impostor("Burgstall-labs/ComfyUI-MeRiTA"))

        def repo(name, stars, text=""):
            return {"full_name": name, "stargazers_count": stars, "created_at": "2026-12-22T10:00:00Z", "description": text}
        farm = [repo(f"u{n}/r{n}", 434 + n) for n in range(4)]
        self.assertEqual(veille.star_farms([*farm, repo("a/vrai", 904)]), {r["full_name"] for r in farm})
        same = "Local LLM is a tool for running local AI language models"
        self.assertEqual(veille.twins([repo("a/x", 60, same), repo("b/y", 70, same), repo("c/z", 80, "Un autre outil, tout à fait différent")]), {"a/x", "b/y"})

    def test_same_page_same_address(self):
        self.assertEqual(veille.address("https://www.ex.org/a/?utm_source=x&id=2"), veille.address("https://ex.org/a?id=2"))


GOOD = {"id": 0, "keep": True, "section": "models", "score": 3, "title": {"fr": "Titre", "en": "Title"}, "summary": {"fr": "Il pèse 5,74 Go.", "en": "It weighs 5.74 GB."}, "url": "https://piege.example"}


def entry(**more):
    return {"state": "raw", "source": "Blog", "source_title": "Truc", "url": "https://ex.org/a", "date": "2026-12-27", "text": "A 5.74 GB model with 1,000 tokens", "alerts": []} | more


class JournalTest(unittest.TestCase):
    def test_reply_keeps_only_valid_items(self):
        self.assertEqual(journal.parse_reply("désolé", 2), {})
        self.assertEqual(journal.parse_reply(json.dumps({"items": [GOOD | {"id": 9}, GOOD | {"id": 1, "section": "pub"}, {"id": 1, "keep": True}]}), 2), {})
        got = journal.parse_reply("Voici :\n" + json.dumps({"items": [GOOD, {"id": 1, "keep": False}]}) + "\nfin", 2)
        self.assertEqual(got[1], {"keep": False})
        self.assertNotIn("url", got[0])
        broken = '{"items":[{"id":0,"keep":true "section"},' + json.dumps({"id": 1, "keep": False}) + "]"
        self.assertEqual(journal.parse_reply(broken, 2), {1: {"keep": False}})

    def test_invented_numbers_are_flagged(self):
        ok = entry(title={"fr": "Truc", "en": "Truc"}, summary={"fr": "5,74 Go et 1 000 tokens", "en": "5.74 GB and 1,000 tokens"})
        self.assertEqual(journal.invented(ok), [])
        self.assertEqual(journal.invented(ok | {"summary": {"fr": "3 fois plus rapide", "en": "Fast"}}), ["3"])
        self.assertEqual(journal.invented(ok | {"summary": {"fr": "Un objet 3D", "en": "A 3D object"}}), [])

    def test_quota_leaves_the_rest_for_later(self):
        def full(_):
            raise urllib.error.HTTPError("https://ex.org", 429, "Too many", None, None)
        queue = {"a": entry()}
        with redirect_stdout(io.StringIO()):
            journal.write_drafts(queue, full, 0)
        self.assertEqual(queue["a"]["state"], "raw")

    def test_nothing_is_published_without_a_yes(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            news, queue = Path(tmp) / "news.json", Path(tmp) / "queue.json"
            data = {"a": entry(), "b": entry(url="https://ex.org/b"), "c": entry(url="https://ex.org/c")}
            journal.write_drafts(data, lambda _: json.dumps({"items": [GOOD, GOOD | {"id": 1}, GOOD | {"id": 2}]}), 0)
            journal.save(queue, data)
            self.assertFalse(news.exists())
            answers = iter(["s", "e", "p"])
            journal.review(lambda _: next(answers), news, queue)
            got = json.loads(news.read_text())
            self.assertEqual([x["url"] for x in got], ["https://ex.org/c"])
            self.assertEqual([e["state"] for e in json.loads(queue.read_text()).values()], ["draft", "dropped", "published"])

    def test_incomplete_entry_cannot_be_published(self):
        with self.assertRaises(ValueError):
            journal.publish(entry(title={"fr": "Titre", "en": ""}, summary=None, section="models"), [], False, "2026-12-27")


if __name__ == "__main__":
    unittest.main()
