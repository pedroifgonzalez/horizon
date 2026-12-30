import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend import preferences, news


class PreferencesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.enterContext(patch.object(preferences, "SETTINGS", self.base / "settings"))

    def test_settings(self):
        preferences.SETTINGS.write_text('{"minutes":0}')
        self.assertTrue(preferences.settings()[1])
        preferences.SETTINGS.write_text('{"minutes":10,"sources":["Tech","Tech"]}')
        cfg, errors = preferences.settings()
        self.assertFalse(errors)
        self.assertEqual(cfg["sources"], ["Tech"])

    def test_generic_defaults(self):
        cfg, errors = preferences.settings()
        self.assertFalse(errors or cfg["city"] or cfg["football"])
        self.assertNotIn("Belgium", news.channels(cfg))

    def test_save(self):
        data = dict(
            city="Lisbon",
            latitude=38.7,
            longitude=-9.1,
            timezone="Europe/Lisbon",
            interests=["space & science", "weather"],
            sources=[],
        )
        preferences.save(data)
        cfg, errors = preferences.settings()
        self.assertFalse(errors)
        self.assertEqual(cfg["city"], "Lisbon")
        self.assertIn("space+%26+science", news.channels(cfg)["# space & science"])
        self.assertIn("# weather", news.channels(cfg))
        with self.assertRaises(ValueError):
            preferences.save(dict(interests=["Travel", "travel"]))
        self.assertEqual(cfg, preferences.settings()[0])
