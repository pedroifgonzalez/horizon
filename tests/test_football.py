import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend import football


class FootballTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def test_follow_and_clear(self):
        state = self.base / "football.json"
        with patch.object(football, "STATE", state), patch.object(
            football, "fetch", side_effect=OSError
        ):
            self.assertFalse(football.football("scores")["name"])
            football.football("follow", json.dumps(dict(id="86", name="Real Madrid")))
            self.assertEqual(football.football("scores")["name"], "Real Madrid")
            self.assertFalse(football.football("clear")["name"])

    def test_live_priority(self):
        def event(state):
            sides = [
                dict(
                    homeAway=k,
                    team=dict(displayName=k),
                    score=dict(displayValue=str(i)),
                )
                for i, k in enumerate(["home", "away"])
            ]
            status = dict(type=dict(state=state, description=state), displayClock="52'")
            return dict(
                id="123",
                date="2026-01-03T17:00Z",
                competitions=[dict(status=status, competitors=sides)],
            )

        result = football.fixture([event("pre"), event("post"), event("in")])
        self.assertIn("Live", result["detail"])
        self.assertEqual(result["text"], "home  0 – 1  away")
        self.assertIn("post", football.fixture([event("post")])["detail"])
