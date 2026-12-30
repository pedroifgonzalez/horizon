# Developing Horizon

Start with [Horizon.qml](../Horizon.qml) for window behaviour, [Controller.qml](../ui/Controller.qml) for scheduling and [Dashboard.qml](../ui/Dashboard.qml) for layout. The [manifest](../manifest.json) and the widget's `moduleName` must use the same plugin ID.

## Follow one refresh

1. Opening the panel calls `refresh(false)`. The controller checks the news deadline and separately requests scores if football is enabled and club search is closed.
2. A Quickshell worker starts `python3 -B -m backend.feed` from the plugin root. [Preferences](../backend/preferences.py) merges user settings with the [bundled defaults](../config/settings.example.json). A missing file is normal. Invalid settings produce a warning and defaults.
3. [The feed](../backend/feed.py) prints a JSON line immediately, even on a cold start. It includes preferences, topic keys and any usable cached values. The controller replaces the report on each line, so every line must stand alone.
4. Up to seven workers fetch the enabled sources. A successful response replaces one field. Failures leave any cached value in place. The second JSON line contains the combined report and an `errors` array. The backend then saves that report atomically.
5. The controller sets the next deadline on process exit. The open panel checks every minute outside the settings editor. Errors shorten the interval to five minutes. Closing the panel stops the timers. A request already in progress can finish.

The report timestamp reflects the latest successful source update. A cached forecast can therefore be older than the timestamp. Changing coordinates or time zone invalidates the previous forecast. Kickoff times use the computer's time zone.

## Process contracts

The controller passes arguments directly to Python. Keep stdout limited to one JSON object per line. Send diagnostics to stderr. See [the controller](../ui/Controller.qml) for the corresponding parsers.

| Module | Action and input | Output |
| --- | --- | --- |
| `backend.feed` | No arguments | Cached report, then refreshed report |
| `backend.preferences` | `search` and city text | Up to five entries in `places` |
| `backend.preferences` | `save` and a JSON object | Validated profile in `saved` or a message in `error` |
| `backend.football` | `search` and club text | Up to eight entries in `teams` |
| `backend.football` | `follow` and a JSON team with `id` and `name` | Club and match display fields |
| `backend.football` | `scores` or `clear` | Current club or a prompt to choose one |

The football worker can return `{"error": true}`. A fixture lookup can also fail after the favourite has already been saved. The card keeps the club name in that case. Match selection favours live games, then upcoming fixtures, then the latest result.

## Change a topic or preference

- Built-in news categories live in `SOURCES` in [news.py](../backend/news.py) and `categories` in [PreferencesCard.qml](../ui/cards/PreferencesCard.qml). Custom interests are entered by users, up to eight, and use keys such as `# Space` so they cannot overwrite fields like `weather`. The story label omits the prefix.
- For a new setting, add a default, validate it in Python and edit it through the QML draft. Unknown keys are rejected. Keep the saved object unchanged when validation fails.
- Keep the article fields `title`, `url`, `image` and `topic`. Use an empty image string for a text-only story. The combined tab interleaves topic lists and takes the first ten stories.
- Custom Google News RSS entries usually omit preview images. [images.py](../backend/images.py) resolves up to two image-less items per topic, follows Google's signed article lookup, checks that the publisher page stays on the RSS source domain, and reads Open Graph or Twitter image metadata. The QML card starts a Python image worker only near the viewport. It accepts HTTPS image responses up to 2 MB, enforces a six-second download budget plus a seven-second process watchdog, and caches accepted files locally with least-recently-used eviction to stay within both a 32 MiB and a 64-file cap. The Google lookup is undocumented and may change. Any failed lookup leaves a text card.

## Reproduce a problem

Run these commands from the repository root. The subshell uses a new home directory. The first check is offline. The remaining commands contact external services.

```bash
python3 -B -m unittest -v
(
  export HOME="$(mktemp -d)"
  python3 -B -m backend.preferences save '{"sources":["Tech"],"interests":["Space"]}'
  python3 -B -m backend.feed
  python3 -B -m backend.football search Arsenal
)
bash tests/smoke.sh
```

[The smoke test](../tests/smoke.sh) copies the runtime into a temporary directory, launches Quickshell and checks whether a report with preferences arrived. Inspect the printed errors array to catch partial provider failures. Use `omarchy plugin validate .` for the manifest and `omarchy agent look plugin .` for the bar widget. Neither checks the full panel interaction.
