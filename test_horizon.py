import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import feed


class Horizon(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.enterContext(patch.object(feed, "CACHE", self.base/"cache"))
        self.enterContext(patch.object(feed, "SETTINGS", self.base/"settings"))

    def test_bad_cache(self):
        for value in ("[]", "null", "{", '{"Tech":[null],"weather":{"days":[1,2,3]}}'):
            feed.CACHE.write_text(value)
            data = feed.cached(feed.settings()[0])
            self.assertFalse(data.get("Tech"))
            self.assertNotIn("weather", data)

    def test_settings(self):
        feed.SETTINGS.write_text('{"minutes":0}')
        self.assertTrue(feed.settings()[1])
        feed.SETTINGS.write_text('{"minutes":10,"sources":["Tech","Tech"]}')
        cfg, errors = feed.settings()
        self.assertFalse(errors)
        self.assertEqual(cfg["sources"], ["Tech"])

    def test_offline(self):
        feed.CACHE.write_text('{"fx":"previous","time":"yesterday"}')
        with patch.object(feed,"read",side_effect=OSError), contextlib.redirect_stdout(io.StringIO()):
            feed.main()
        data = json.loads(feed.CACHE.read_text())
        self.assertEqual(data["fx"], "previous")
        self.assertEqual(data["time"], "yesterday")
        self.assertEqual(len(data["errors"]),5)

    def test_rss(self):
        data = feed.articles(b"<rss><item><title>A</title><link>https://example.org</link></item></rss>", "Tech")
        self.assertEqual(data[0]["title"], "A")
        self.assertEqual(feed.secure("file:///tmp"), "")

    def test_generic_defaults(self):
        cfg, errors = feed.settings()
        self.assertFalse(errors or cfg["city"] or cfg["football"])
        self.assertNotIn("Belgium",feed.channels(cfg))

    def test_save(self):
        import preferences
        data = dict(city="Lisbon", latitude=38.7, longitude=-9.1, timezone="Europe/Lisbon",
                    interests=["space & science","weather"], sources=[])
        preferences.save(data)
        cfg, errors = feed.settings()
        self.assertFalse(errors)
        self.assertEqual(cfg["city"],"Lisbon")
        self.assertIn("space+%26+science",feed.channels(cfg)["# space & science"])
        self.assertIn("# weather",feed.channels(cfg))
        with self.assertRaises(ValueError):
            preferences.save(dict(interests=["Travel","travel"]))
        self.assertEqual(cfg,feed.settings()[0])

    def test_city_change(self):
        import preferences
        feed.CACHE.write_text(json.dumps(dict(location=[1,2,"auto"],weather={"days":[] })))
        self.assertNotIn("weather", feed.cached(preferences.validate({})))

    def test_follow_and_clear(self):
        import local
        state = self.base/"football.json"
        with patch.object(local,"STATE",state), patch.object(local,"fetch",side_effect=OSError):
            self.assertFalse(local.football("scores")["name"])
            local.football("follow",json.dumps(dict(id="86",name="Real Madrid")))
            self.assertEqual(local.football("scores")["name"],"Real Madrid")
            self.assertFalse(local.football("clear")["name"])

    def test_live_priority(self):
        import local
        def event(state):
            sides = [dict(homeAway=k,team=dict(displayName=k),score=dict(displayValue=str(i)))
                     for i,k in enumerate(["home","away"])]
            status = dict(type=dict(state=state,description=state),displayClock="52'")
            return dict(id="123",date="2026-01-03T17:00Z",
                        competitions=[dict(status=status,competitors=sides)])
        result = local.fixture([event("pre"),event("post"),event("in")])
        self.assertIn("Live",result["detail"])
        self.assertEqual(result["text"],"home  0 – 1  away")
        self.assertIn("post",local.fixture([event("post")])["detail"])
