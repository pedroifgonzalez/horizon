"""One local favourite, with public football data from ESPN."""

import datetime as dt
import json
import os
import re
import sys

from pathlib import Path
from urllib.parse import urlencode

from .network import fetch
from .storage import save_json

STATE = Path.home() / ".local/state/horizon/football.json"
API = "https://site.api.espn.com/apis/"


def search(query):
    """Return up to eight distinct ESPN soccer teams keyed internally by team ID."""
    if not 2 <= len(query.strip()) <= 80:
        return []
    url = API + "search/v2?" + urlencode({"query": query.strip(), "limit": 30})
    teams = {}
    for group in json.loads(fetch(url))["results"]:
        if group.get("type") != "team":
            continue
        for row in group["contents"]:
            match = re.search(r"~t:([0-9]{1,10})$", row.get("uid", ""))
            if row.get("sport") == "soccer" and match and row.get("displayName"):
                key = match[1]
                teams[key] = dict(
                    id=key,
                    name=row["displayName"][:80],
                    leagueName=(row.get("subtitle") or "Football")[:80],
                )
    return list(teams.values())[:8]


def team(row):
    """Validate the numeric ESPN ID and keep only the ID and club name."""
    key = str(row["id"])
    if (
        not re.fullmatch("[0-9]{1,10}", key)
        or not isinstance(row["name"], str)
        or not row["name"].strip()
    ):
        raise ValueError("Invalid team")
    return dict(id=key, name=row["name"][:80])


def fixture(events):
    """Select a live game, then the earliest scheduled game, then the latest result.

    Skip malformed events and return None when no usable fixture remains.
    Kickoff times use the computer's time zone, independent of the forecast.
    """
    games = []
    for event in events:
        try:
            comp = event["competitions"][0]
            status = comp["status"]["type"]
            when = dt.datetime.fromisoformat(
                event["date"].replace("Z", "+00:00")
            ).astimezone()
            sides = {c["homeAway"]: c for c in comp["competitors"]}
            home, away = sides["home"], sides["away"]
            state = status["state"]
            score = "vs"
            if state in ("in", "post"):

                def goals(side):
                    """Read a score from either a scalar or an ESPN displayValue mapping."""
                    value = side.get("score", "–")
                    return (
                        value.get("displayValue", "–")
                        if isinstance(value, dict)
                        else str(value)
                    )

                score = goals(home) + " – " + goals(away)
            label = status["description"][:48]
            if state == "in":
                label = "Live · " + str(comp["status"].get("displayClock", ""))[:12]
            data = dict(
                text=f'{home["team"]["displayName"][:60]}  {score}  {away["team"]["displayName"][:60]}',
                detail=when.strftime("%a %d %b · %H:%M") + " · " + label,
            )
            if re.fullmatch("[0-9]{1,14}", str(event["id"])):
                data["url"] = "https://www.espn.com/soccer/game/_/gameId/" + str(
                    event["id"]
                )
            games.append(
                (
                    {"in": 0, "pre": 1, "post": 2}[state],
                    when.timestamp() * (-1 if state == "post" else 1),
                    data,
                )
            )
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            continue
    return min(games, key=lambda x: x[:2])[2] if games else None


def football(action, arg=""):
    """Handle search, follow, clear and scores requests from FootballCard.

    Search takes plain text. Follow takes a JSON team and saves it before
    requesting fixtures. Clear removes the selection. Scores reads the
    saved favourite and combines upcoming and recent ESPN events.
    """
    if action == "search":
        return dict(teams=search(arg))
    if action in ("follow", "clear"):
        rows = [team(json.loads(arg))] if action == "follow" else []
        save_json(STATE, dict(favoriteTeams=rows))
    rows = json.loads(STATE.read_text())["favoriteTeams"] if STATE.exists() else []
    if not rows:
        return dict(name="", text="Search for a football club")
    club = team(rows[0])
    url = API + "site/v2/sports/soccer/all/teams/" + club["id"] + "/schedule?fixture="
    events = []
    successful = False
    for flag in ("true", "false"):
        try:
            events.extend(json.loads(fetch(url + flag))["events"])
            successful = True
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return club | (
        fixture(events)
        or dict(text="No fixture listed" if successful else "Fixture unavailable")
    )


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(football(*sys.argv[1:])))
    except Exception:
        print(json.dumps({"error": True}))
