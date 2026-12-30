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
    def test_plugin_entry(self):
        manifest = json.loads((ROOT / "manifest.json").read_text())
        for entry in manifest["entryPoints"].values():
            self.assertTrue((ROOT / entry).is_file())

    def test_services_in_empty_home(self):
        with tempfile.TemporaryDirectory() as home:

            def invoke(module, *args):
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
