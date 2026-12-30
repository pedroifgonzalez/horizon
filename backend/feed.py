"""Combine news, weather and exchange rates into a cached snapshot."""

import concurrent.futures as cf
import datetime as dt
import json
import os
import xml.etree.ElementTree as ET
from itertools import zip_longest
from pathlib import Path
from .network import fetch, secure
from .news import articles, channels, BELGIUM_BACKUP
from .preferences import settings
from .storage import save_json
from .weather import forecast_url, weather_report

FX = "https://api.frankfurter.dev/v1/latest?base=EUR&symbols=USD"
CACHE = Path.home() / ".cache/horizon/report-en.json"


def read(key, url):
    """Fetch one source and return its value for the dashboard report.

    News yields a list, weather yields a mapping and fx yields display text.
    Belgium retries through Google News on transport or parsing failures.
    """
    if key not in ("weather", "fx"):
        try:
            stories = articles(fetch(url), key.removeprefix("# "))
            if key.startswith("# "):
                return stories
            for story in stories:
                story.pop("publisher_url", None)
            return stories
        except (OSError, ValueError, ET.ParseError):
            if key != "Belgium":
                raise
            stories = articles(fetch(BELGIUM_BACKUP), key)
            for story in stories:
                story.pop("publisher_url", None)
            return stories
    raw = fetch(url)
    data = json.loads(raw)
    if key == "fx":
        return f"EUR/USD   {data['rates']['USD']:.4f}   ·   {data['date']}"
    return weather_report(data)


def cached(cfg):
    """Recover usable fields for the current profile from the disk snapshot.

    Filter stories to enabled topics and check their links again. Reuse a
    forecast only when the stored location matches the active location.
    """
    try:
        old = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(old, dict):
        return {}
    out = {k: old[k] for k in ("time", "fx") if isinstance(old.get(k), str)}
    loc = [cfg[k] for k in ("latitude", "longitude", "timezone")]
    w = old.get("weather")
    if (
        old.get("location", [51.22, 4.4, "Europe/Brussels"]) == loc
        and isinstance(w, dict)
        and isinstance(w.get("days"), list)
        and len(w["days"]) == 3
        and all(
            isinstance(v, dict)
            and all(
                isinstance(v.get(k), str)
                for k in ("name", "icon", "desc", "high", "low")
            )
            for v in w["days"]
        )
    ):
        out["weather"] = w
    for topic in channels(cfg):
        rows = old.get(topic)
        if isinstance(rows, list):
            out[topic] = [
                dict(
                    title=r["title"][:200],
                    topic=topic.removeprefix("# "),
                    url=r["url"],
                    image=(
                        secure(r.get("image", ""))
                        if isinstance(r.get("image"), str)
                        else ""
                    ),
                )
                for r in rows[:6]
                if isinstance(r, dict)
                and isinstance(r.get("title"), str)
                and isinstance(r.get("url"), str)
                and secure(r["url"])
            ]
    return out


def main():
    """Emit the cached report, refresh sources concurrently and emit the result.

    Each flushed JSON line replaces the full QML report. Failed jobs leave
    cached values in place. Persist the final report after publishing it.
    """

    os.umask(0o077)
    cfg, failed = settings()
    urls = channels(cfg)
    topics = list(urls)
    report = cached(cfg)
    loc = {k: cfg[k] for k in ("latitude", "longitude", "timezone")}
    report.update(
        preferences=cfg,
        location=list(loc.values()),
        city=cfg["city"],
        minutes=cfg["minutes"],
        topics=["For you"] + topics,
    )

    def publish():
        """Interleave topics in rounds, then flush one complete JSON line to QML."""
        rows = zip_longest(*(report.get(k, []) for k in topics))
        report["For you"] = [a for row in rows for a in row if a][:10]
        print(json.dumps(report), flush=True)

    publish()
    urls["fx"] = FX
    if cfg["city"]:
        urls["weather"] = forecast_url(loc)
    with cf.ThreadPoolExecutor(7) as pool:
        jobs = {pool.submit(read, k, v): k for k, v in urls.items()}
        for job in cf.as_completed(jobs):
            try:
                report[jobs[job]] = job.result()
                report["time"] = dt.datetime.now().strftime("%d/%m · %H:%M")
            except Exception:
                failed.append(jobs[job])
    from .images import add_interest_images

    for topic in topics:
        if topic.startswith("# ") and topic in report:
            report[topic] = add_interest_images(report[topic])
    report["errors"] = sorted(failed)
    publish()
    save_json(CACHE, report)


if __name__ == "__main__":
    main()
