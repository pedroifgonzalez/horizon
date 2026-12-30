"""Exercise the same Python module paths that Quickshell launches."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LayoutTests(unittest.TestCase):
    """Check the plugin layout and executable module paths."""

    def test_plugin_entry(self):
        """Check that each declared QML entry point exists on disk."""
        manifest = json.loads((ROOT / "manifest.json").read_text())
        for entry in manifest["entryPoints"].values():
            self.assertTrue((ROOT / entry).is_file())

    def test_interests_are_entered_by_the_user(self):
        """Keep custom interests out of the shipped UI suggestion list."""
        settings = (ROOT / "ui/cards/PreferencesCard.qml").read_text()
        self.assertNotIn("readonly property var suggestions", settings)
        self.assertIn("addTopics(interests.text)", settings)

    def test_services_in_empty_home(self):
        """Launch the preferences and football CLIs without a real profile."""
        with tempfile.TemporaryDirectory() as home:

            def invoke(module, *args):
                """Run one backend command in the temporary home and parse its JSON."""
                return json.loads(
                    subprocess.check_output(
                        [sys.executable, "-B", "-m", "backend." + module, *args],
                        cwd=ROOT,
                        env={**os.environ, "HOME": home},
                        timeout=5,
                    )
                )

            result = invoke("preferences", "save", '{"interests":["Space"]}')
            self.assertEqual(result["saved"]["interests"], ["Space"])
            self.assertEqual(invoke("football", "scores")["name"], "")
            self.assertTrue((Path(home) / ".config/horizon/settings.json").is_file())
