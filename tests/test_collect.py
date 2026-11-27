"""通信なしで動作確認するテスト。 実行: python3 -m unittest discover -s tests"""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import collect  # noqa: E402
import build  # noqa: E402

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>New model</title><link>https://example.com/a</link>
<pubDate>Thu, 26 Nov 2026 23:00:00 GMT</pubDate></item>
<item><title>Old post</title><link>https://example.com/old</link>
<pubDate>Mon, 01 Jun 2026 00:00:00 GMT</pubDate></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Atom entry</title><link rel="alternate" href="https://example.com/b"/>
<updated>2026-11-27T01:00:00Z</updated></entry></feed>"""

NOW = datetime(2026, 11, 27, 6, 0, tzinfo=timezone.utc)


class CollectTest(unittest.TestCase):
    def test_rss_and_atom_with_period_filter_and_failure(self):
        feeds = {"r": RSS, "a": ATOM}

        def fake(url):
            if url == "bad":
                raise OSError("down")
            return feeds[url]

        sources = [
            {"name": "R", "type": "primary", "lang": "en", "url": "r"},
            {"name": "A", "type": "secondary", "lang": "ja", "url": "a"},
            {"name": "B", "type": "secondary", "lang": "ja", "url": "bad"},
        ]
        articles, errors = collect.collect(sources, 48, now=NOW, fetcher=fake)
        self.assertEqual([a["title"] for a in articles], ["Atom entry", "New model"])
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["source"], "B")

    def test_html_escapes_title(self):
        day = {"date": "2026-11-27", "errors": [], "articles": [
            {"source": "S", "type": "primary", "lang": "en", "title": "<script>x</script>",
             "url": "https://example.com", "published": "2026-11-27T10:00+09:00"}]}
        html = build.build([day])
        self.assertNotIn("<script>x", html)
        self.assertIn("&lt;script&gt;", html)


if __name__ == "__main__":
    unittest.main()
