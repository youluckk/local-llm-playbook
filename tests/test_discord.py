import io
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import discord_veille as dv  # noqa: E402
import journal  # noqa: E402
import veille  # noqa: E402

ME, OTHER, BOT = "500", "400", "900"
ENV = {"DISCORD_BOT_TOKEN": "jeton-secret", "DISCORD_CHANNEL_ID": "1", "DISCORD_USER_ID": ME}


def draft(n, **more):
    t = {"fr": f"Titre {n}", "en": f"Title {n}"}
    return {"state": "draft", "section": "models", "score": 2, "source": "Blog", "source_title": "x", "url": f"https://ex.org/{n}", "date": "2026-12-27", "text": "", "alerts": [], "title": t, "summary": dict(t)} | more


class FakeDiscord:
    """Garde les messages et les réactions comme le ferait Discord."""

    def __init__(self):
        self.messages, self.reactions = {}, {}

    def react(self, mid, emoji, user):
        self.reactions[mid].setdefault(emoji, set()).add(user)

    def __call__(self, method, path, body=None):
        parts = urllib.parse.urlsplit(path)
        bits = parts.path.strip("/").split("/")
        if method == "POST":
            mid = str(len(self.messages) + 10)
            self.messages[mid], self.reactions[mid] = body, {}
            return {"id": mid}
        mid = bits[3]
        if mid not in self.messages:
            return "gone"
        if method == "PUT":
            self.react(mid, urllib.parse.unquote(bits[5]), BOT)
        elif method == "PATCH":
            self.messages[mid] = body
        elif len(bits) > 5:
            q = urllib.parse.parse_qs(parts.query)
            users = sorted((u for u in self.reactions[mid].get(urllib.parse.unquote(bits[5]), ()) if int(u) > int(q["after"][0])), key=int)
            return [{"id": u} for u in users[: int(q["limit"][0])]]
        else:
            return {"reactions": [{"emoji": {"name": e}, "count": len(u), "me": BOT in u} for e, u in self.reactions[mid].items()]}


class DiscordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.news, self.queue = Path(self.tmp.name) / "news.json", Path(self.tmp.name) / "queue.json"
        env = mock.patch.dict(os.environ, ENV)
        env.start()
        self.addCleanup(env.stop)
        self.api = FakeDiscord()

    def start(self, **entries):
        journal.save(self.queue, entries)
        return self.sync()

    def sync(self):
        return dv.sync(self.api, self.news, self.queue)

    def states(self):
        return {k: e["state"] for k, e in journal.load(self.queue, {}).items()}

    def test_reactions_decide_and_messages_are_sent_once(self):
        self.assertEqual(self.start(a=draft("a", score=3), b=draft("b"), c=draft("c", score=1)), (0, 0, 3))
        self.assertEqual(self.sync(), (0, 0, 0))
        self.assertFalse(self.news.exists())
        a, b, _ = self.api.messages
        self.api.react(a, dv.LEAD, ME)
        self.api.react(b, dv.NO, ME)
        self.assertEqual(self.sync(), (1, 1, 0))
        self.assertEqual(self.states(), {"a": "published", "b": "dropped", "c": "draft"})
        news = json.loads(self.news.read_text())
        self.assertEqual([(n["url"], n.get("lead")) for n in news], [("https://ex.org/a", True)])
        self.assertEqual(self.api.messages[a]["embeds"][0]["footer"]["text"], "Publiée")
        self.assertEqual(self.sync(), (0, 0, 0))

    def test_only_the_owner_decides(self):
        self.start(a=draft("a"))
        self.api.react("10", dv.YES, OTHER)
        self.api.react("10", dv.YES, "600")
        self.assertEqual(self.sync(), (0, 0, 0))
        self.api.react("10", dv.YES, ME)
        self.assertEqual(self.sync(), (1, 0, 0))

    def test_contradiction_waits(self):
        self.start(a=draft("a"))
        self.api.react("10", dv.YES, ME)
        self.api.react("10", dv.NO, ME)
        self.assertEqual(self.sync(), (0, 0, 0))

    def test_edited_text_needs_a_new_answer(self):
        self.start(a=draft("a"))
        self.api.react("10", dv.YES, ME)
        q = journal.load(self.queue, {})
        q["a"]["summary"]["fr"] = "Autre texte"
        journal.save(self.queue, q)
        self.assertEqual(self.sync(), (0, 0, 1))
        self.assertFalse(self.news.exists())
        self.assertIn("Remplacée", self.api.messages["10"]["embeds"][0]["footer"]["text"])

    def test_deleted_message_is_not_sent_again(self):
        self.start(a=draft("a"))
        del self.api.messages["10"]
        self.assertEqual(self.sync(), (0, 0, 0))
        self.assertEqual(self.sync(), (0, 0, 0))
        self.assertEqual(self.states(), {"a": "draft"})

    def test_terminal_decision_updates_the_message(self):
        self.start(a=draft("a"))
        q = journal.load(self.queue, {})
        q["a"]["state"] = "dropped"
        journal.save(self.queue, q)
        self.sync()
        self.assertEqual(self.api.messages["10"]["embeds"][0]["footer"]["text"], "Écartée")

    def test_incomplete_draft_stays_in_the_terminal(self):
        self.assertEqual(self.start(a=draft("a", title=None, summary=None)), (0, 0, 0))

    def test_missing_settings_are_named(self):
        with mock.patch.dict(os.environ, {"DISCORD_USER_ID": "victor"}):
            self.assertIn("DISCORD_USER_ID", dv.ready())
        with mock.patch.dict(os.environ, {"DISCORD_BOT_TOKEN": ""}):
            self.assertIn("DISCORD_BOT_TOKEN", dv.ready())
        self.assertIsNone(dv.ready())

    def test_failed_build_is_tried_again(self):
        with mock.patch.object(journal, "QUEUE", self.queue), mock.patch.object(journal, "NEWS", self.news), mock.patch.object(dv, "sync") as sync, redirect_stdout(io.StringIO()):
            def first():
                self.news.write_text("[1]")
                return 1, 0, 0
            sync.side_effect = first
            self.assertNotEqual(veille.discord("exit 3"), 0)
            sync.side_effect = lambda: (0, 0, 0)
            done = Path(self.tmp.name) / "fait"
            self.assertEqual(veille.discord(f"touch '{done}'"), 0)
            self.assertTrue(done.exists())
            done.unlink()
            veille.discord(f"touch '{done}'")
            self.assertFalse(done.exists())


class CallTest(unittest.TestCase):
    def serve(self, answers):
        seen = []

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append((self.path, self.headers["User-Agent"], self.headers["Authorization"]))
                code, body = answers[min(len(seen), len(answers)) - 1]
                self.send_response(code)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def log_message(self, *_):
                pass
        s = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        for p in (mock.patch.object(dv, "API", f"http://127.0.0.1:{s.server_port}"), mock.patch.dict(os.environ, ENV)):
            p.start()
            self.addCleanup(p.stop)
        return seen

    def test_waits_when_asked(self):
        seen = self.serve([(429, {"retry_after": 0.05}), (200, {"id": "1"})])
        self.assertEqual(dv.call("GET", "/channels/1"), {"id": "1"})
        self.assertEqual(len(seen), 2)
        self.assertTrue(seen[0][1].startswith("DiscordBot ("))

    def test_errors_are_clear_and_never_show_the_token(self):
        self.serve([(401, {}), (404, {}), (404, {}), (429, {"retry_after": 900})])
        for path, text in (("/channels/1", "jeton"), ("/channels/1", "salon"), ("/channels/1/messages/2", None), ("/channels/1", "attendre")):
            if text is None:
                self.assertEqual(dv.call("GET", path), "gone")
                continue
            with self.assertRaises(dv.Refused) as c:
                dv.call("GET", path)
            self.assertIn(text, str(c.exception))
            self.assertNotIn(ENV["DISCORD_BOT_TOKEN"], str(c.exception))


if __name__ == "__main__":
    unittest.main()
