"""Offline club state and ESPN match selection."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend import football


class FootballTests(unittest.TestCase):
    """Exercise favourite persistence and match selection with synthetic data."""
    def setUp(self):
        """Isolate each test from the installed user profile."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def test_follow_and_clear(self):
        """Verify that following and clearing a club work during an outage."""
        state = self.base / "football.json"
        with patch.object(football, "STATE", state), patch.object(
            football, "fetch", side_effect=OSError
        ):
            self.assertFalse(football.football("scores")["name"])
            football.football("follow", json.dumps(dict(id="86", name="Real Madrid")))
            self.assertEqual(football.football("scores")["name"], "Real Madrid")
            self.assertFalse(football.football("clear")["name"])

    def test_live_priority(self):
        """Prefer live scores to scheduled games and completed results."""
        def event(state):
            """Build a two-team scoreboard with the requested ESPN game state."""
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
