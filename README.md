# Horizon

A personal briefing for the Omarchy bar. Click the shuttle to see your news, a four-day forecast, one football club and the EUR/USD reference rate. Press Escape to close.

![Horizon with illustrative data](preview.png)

## Install

Requires Omarchy Shell 4.6, Python 3.11+ with system time zone data and internet access for fresh information. No API keys, additional plugins or pip packages are needed. Shell plugins run with your user permissions. Review the code before installing.

```sh
omarchy plugin add https://github.com/pedroifgonzalez/horizon.git --enable
```

The widget defaults to the right section. Existing manual installations with the same ID must be moved out of the plugin directory before using the Git installer. Keep your settings and state files.

## Upgrade from 0.8 or 0.9

The plugin ID changed from `pedro.horizon` to `horizon.briefing`. If you already use the new ID, follow the normal update instructions below.

For an older installation, note your bar position and back up any changes inside the old plugin directory. Disable the old widget with `omarchy plugin disable pedro.horizon`, then move its directory out of `~/.config/omarchy/plugins/` before running the install command above. Select your preferred position and replace the old ID in any custom shortcut with `horizon.briefing`. If the old panel remains visible, run `omarchy restart shell`.

The preferences, favourite club and feed cache use the same paths across versions. Keep those files in place.

## Personalize

Open **Settings** and select **Save changes** after editing.

- Search for a city with **Find**, then select a result. **Remove** turns off weather.
- Choose news categories. Under **Your interests**, pick suggestions or type custom topics and press **Add** or Enter. Comma-separated lists work too. Click a selected topic to remove it. Save up to eight interests. Custom topics use English Google News searches. Text-only headlines appear when no photo is supplied.
- Enable **Football**, save, then select **Find club**. Enter at least two characters and choose **Search**. Select a result to follow it or **Unfollow** to clear it. A match opens on ESPN. Kickoff times use your computer's local time.
- Set the refresh interval from 5 to 1440 minutes. News refreshes while open, with a five-minute retry after errors. Football checks every two minutes while open outside club search. **Refresh** requests an immediate update.

## Data and privacy

Open-Meteo receives city searches and selected coordinates. ESPN receives club searches and the chosen team ID. News comes from BBC, Smashing Magazine and The Bulletin, with The Brussels Times via Google News as a Belgian fallback. Google News receives custom topics. Images load from publishers near the viewport. Frankfurter supplies the exchange rate. Third-party services may change or be unavailable. The MIT license covers the plugin code, not third-party content.

Preferences live in `~/.config/horizon/settings.json`, the favourite in `~/.local/state/horizon/football.json`, and the last usable feed data in `~/.cache/horizon/report-en.json`. Failed feeds can show older data. The timestamp reflects the last successful partial or full update.

## Update or remove

```sh
omarchy plugin update horizon.briefing
omarchy plugin remove horizon.briefing
```

Run only the command you need. Remove the three user files above separately if you want to erase local data.

## Development

See the [developer guide](docs/development.md) for the refresh lifecycle, JSON contracts and examples of extending the plugin.

Run `python3 -B -m unittest`, `omarchy plugin validate .` and `omarchy agent look plugin .` from the repository root. Tests use synthetic responses and temporary state.

### Repository layout

| Path | Responsibility |
| --- | --- |
| `manifest.json`, `Horizon.qml` | Omarchy registration, bar widget and panel lifecycle |
| `ui/Controller.qml` | Quickshell processes, timers and data updates |
| `ui/Dashboard.qml` | Panel layout and navigation |
| `ui/cards/` | Weather, club, article and settings views |
| `ui/components/` | Shared controls and icons |
| `backend/` | Python modules for data providers, preferences and local storage |
| `config/settings.example.json` | Default preferences, used on first launch |
| `assets/` | SVG resources |
| `tests/` | Unit and integration tests |

Run Python services from the repository root with `python3 -B -m backend.feed` or `python3 -B -m backend.football scores`. Set a temporary HOME for experiments to keep the live profile untouched. The feed prints a cached snapshot followed by the refreshed report.

For a live integration check, run `bash tests/smoke.sh` inside Omarchy. It launches a temporary Quickshell instance, loads the dashboard and fetches the default feeds under an isolated home directory. Check the printed errors array for unavailable providers.
