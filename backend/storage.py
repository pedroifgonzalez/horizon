"""Atomic writes for user settings, favourite and cached feeds."""

import json
import os
import tempfile
from pathlib import Path


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    file = tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False)
    try:
        with file:
            json.dump(data, file, indent=2)
        os.replace(file.name, path)
    finally:
        Path(file.name).unlink(missing_ok=True)
