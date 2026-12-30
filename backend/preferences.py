"""Public geocoding and per-user settings for Horizon."""

import json
import os
import sys

from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
from .news import SOURCES
from .network import fetch
from .storage import save_json

SETTINGS = Path.home() / ".config/horizon/settings.json"


def settings():
    """Return validated settings and a list of configuration warnings.

    A missing file is normal on first launch. Invalid user settings yield
    the bundled defaults and a settings warning without rewriting the file.
    """

    try:
        return (
            validate(json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {}),
            [],
        )
    except (ValueError, KeyError, TypeError, OSError):
        return validate({}), ["settings"]


def validate(custom):
    """Merge user overrides into the shipped defaults and normalize the result.

    Reject unknown keys, invalid locations and duplicate interests before
    saving. An empty city clears coordinates and disables weather requests.
    """
    cfg = json.loads(
        (
            Path(__file__).resolve().parents[1] / "config" / "settings.example.json"
        ).read_text()
    )
    if not isinstance(custom, dict) or custom.keys() - cfg.keys():
        raise ValueError("Invalid settings")
    c = cfg | custom
    if not isinstance(c["city"], str) or len(c["city"]) > 80:
        raise ValueError("Invalid city")
    if c["city"]:
        for key, limit in (("latitude", 90), ("longitude", 180)):
            if type(c[key]) not in (int, float) or not -limit <= c[key] <= limit:
                raise ValueError("Select a location from the results")
        if c["timezone"] != "auto":
            ZoneInfo(c["timezone"])
    else:
        c.update(latitude=None, longitude=None, timezone="auto")
    if type(c["minutes"]) != int or not 5 <= c["minutes"] <= 1440:
        raise ValueError("Choose 5 to 1440 minutes")
    if not isinstance(c["sources"], list) or not all(
        k in SOURCES for k in c["sources"]
    ):
        raise ValueError("Invalid source")
    c["sources"] = list(dict.fromkeys(c["sources"]))
    if not isinstance(c["interests"], list) or len(c["interests"]) > 8:
        raise ValueError("Choose up to eight interests")
    seen = {k.casefold() for k in [*SOURCES, "For you"]}
    interests = []
    for value in c["interests"]:
        name = " ".join(value.split()) if isinstance(value, str) else ""
        if (
            not 1 <= len(name) <= 42
            or not any(ch.isalnum() for ch in name)
            or "," in name
        ):
            raise ValueError("Use 1–42 characters per interest")
        if name.casefold() in seen:
            raise ValueError("Duplicate or built-in interest: " + name)
        interests.append(name)
        seen.add(name.casefold())
    c["interests"] = interests
    if type(c["football"]) is not bool:
        raise ValueError("Invalid integration")
    return c


def places(query):
    """Return up to five Open-Meteo matches with labels for disambiguation."""
    if not 2 <= len(query.strip()) <= 80:
        raise ValueError("Enter a city name")
    url = "https://geocoding-api.open-meteo.com/v1/search?" + urlencode(
        dict(name=query.strip(), count=5, language="en")
    )
    rows = json.loads(fetch(url)).get("results", [])
    return [
        dict(
            city=r["name"][:80],
            latitude=r["latitude"],
            longitude=r["longitude"],
            timezone=r.get("timezone", "auto"),
            label=", ".join(
                dict.fromkeys(
                    filter(None, [r["name"], r.get("admin1"), r.get("country")])
                )
            )[:150],
        )
        for r in rows[:5]
    ]


def save(data):
    """Validate and persist a complete profile, then return it to the editor."""
    cfg = validate(data)
    save_json(SETTINGS, cfg)
    return cfg


if __name__ == "__main__":
    os.umask(0o077)
    try:
        action, arg = sys.argv[1:]
        if action == "search":
            result = dict(places=places(arg))
        elif action == "save":
            result = dict(saved=save(json.loads(arg)))
        else:
            raise ValueError("Invalid request")
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as e:
        result = dict(
            error=(
                str(e)[:100]
                if isinstance(e, ValueError)
                else "Request failed. Please retry."
            )
        )
    print(json.dumps(result))
