import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend import feed, preferences, news, network


class FeedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.enterContext(patch.object(feed, "CACHE", self.base / "cache"))
        self.enterContext(patch.object(preferences, "SETTINGS", self.base / "settings"))

    def test_bad_cache(self):
        for value in ("[]", "null", "{", '{"Tech":[null],"weather":{"days":[1,2,3]}}'):
            feed.CACHE.write_text(value)
            data = feed.cached(preferences.settings()[0])
            self.assertFalse(data.get("Tech"))
            self.assertNotIn("weather", data)

    def test_offline(self):
        feed.CACHE.write_text('{"fx":"previous","time":"yesterday"}')
        with patch.object(
            feed, "read", side_effect=OSError
        ), contextlib.redirect_stdout(io.StringIO()):
            feed.main()
        data = json.loads(feed.CACHE.read_text())
        self.assertEqual(data["fx"], "previous")
        self.assertEqual(data["time"], "yesterday")
        self.assertEqual(len(data["errors"]), 5)

    def test_rss(self):
        data = news.articles(
            b"<rss><item><title>A</title><link>https://example.org</link></item></rss>",
            "Tech",
        )
        self.assertEqual(data[0]["title"], "A")
        self.assertEqual(network.secure("file:///tmp"), "")

    def test_city_change(self):
        feed.CACHE.write_text(
            json.dumps(dict(location=[1, 2, "auto"], weather={"days": []}))
        )
        self.assertNotIn("weather", feed.cached(preferences.validate({})))
