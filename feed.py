"""One bounded refresh. Keep the last successful result per source."""
import concurrent.futures as cf
import datetime as dt
import html
import json
import os
import re
import tempfile
import urllib.request as web
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from itertools import zip_longest

BELGIUM_BACKUP = "https://news.google.com/rss/search?q=site%3Abrusselstimes.com+when%3A7d&hl=en-GB&gl=GB&ceid=GB:en"
SOURCES = {
    "Belgium": "https://www.thebulletin.be/rss.xml",
    "Tech": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Sports": "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "Design": "https://www.smashingmagazine.com/feed/",
}
WEATHER = "https://api.open-meteo.com/v1/forecast?current=temperature_2m,weather_code,apparent_temperature,wind_speed_10m,relative_humidity_2m,is_day&wind_speed_unit=kmh&daily=weather_code,temperature_2m_max,temperature_2m_min&forecast_days=4"
FX = "https://api.frankfurter.dev/v1/latest?base=EUR&symbols=USD"
CACHE = Path.home()/".cache/horizon/report-en.json"


def fetch(url):
    request = web.Request(url, headers={"User-Agent": "Horizon/0.8"})
    with web.urlopen(request, timeout=7) as r:
        return r.read(3000000)


def secure(url):
    try:
        p = urlsplit(url)
        return url if p.scheme == "https" and p.hostname and not p.username else ""
    except ValueError:
        return ""


def articles(raw, topic):
    result = []
    for item in ET.fromstring(raw).iter():
        if item.tag.split("}")[-1] not in ("item", "entry"):
            continue
        title = html.unescape(item.findtext("{*}title", "")).strip()
        link = item.find("{*}link")
        url = secure((link.get("href") or link.text or "").strip()) if link is not None else ""
        if not title or not url:
            continue
        pic = ""
        for child in item.iter():
            if child.tag.split("}")[-1] in ("thumbnail","content","enclosure"):
                if not child.get("type","").startswith(("audio","video")):
                    pic = secure(child.get("url",""))
                    if pic:
                        break
        if not pic:
            match = re.search(r"""<img[^>]+src=["'](https://[^"']+)""", " ".join(item.itertext()), re.I)
            pic = secure(html.unescape(match[1])) if match else ""
        result.append(dict(title=title[:200], url=url, image=pic, topic=topic))
        if len(result) == 6:
            break
    if not result:
        raise ValueError("empty")
    return result


def read(key, url):
    if key not in ("weather", "fx"):
        try:
            return articles(fetch(url), key.removeprefix("# "))
        except (OSError, ValueError, ET.ParseError):
            if key != "Belgium":
                raise
            return articles(fetch(BELGIUM_BACKUP), key)
    raw = fetch(url)
    data = json.loads(raw)
    if key == "fx":
        return f"EUR/USD   {data['rates']['USD']:.4f}   ·   {data['date']}"
    return weather_report(data)


def condition(code, daylight=True):
    if code == 0:
        return "Clear", "sun" if daylight else "moon"
    if code in (1,2):
        return "Partly cloudy", "partly" if daylight else "cloud"
    if code == 3:
        return "Cloudy", "cloud"
    if code in (45,48):
        return "Fog", "fog"
    if code in (56,57,66,67):
        return "Freezing rain", "rain"
    if code in (51,53,55):
        return "Drizzle", "rain"
    if code in (61,63,65,80,81,82):
        return ("Showers" if code>=80 else "Rain"), "rain"
    if code in (71,73,75,77,85,86):
        return "Snow", "snow"
    if code in (95,96,99):
        return "Thunderstorms", "storm"
    return "Unavailable", "unknown"


def weather_report(data):
    cur, day = data["current"], data["daily"]
    def fmt(value, suffix="°"):
        return "—" if value is None else str(round(value))+suffix
    desc, icon = condition(cur["weather_code"], cur["is_day"])
    forecast = []
    for i in range(1,4):
        date = dt.date.fromisoformat(day["time"][i])
        label, symbol = condition(day["weather_code"][i])
        forecast.append(dict(date=date.isoformat(), name=date.strftime("%A"), icon=symbol,
                             desc=label, high=fmt(day["temperature_2m_max"][i]),
                             low=fmt(day["temperature_2m_min"][i])))
    return dict(temp=fmt(cur["temperature_2m"],"°C"), desc=desc, icon=icon,
                feels=fmt(cur["apparent_temperature"],"°C"),
                wind=fmt(cur["wind_speed_10m"]," km/h"),
                humidity=fmt(cur["relative_humidity_2m"],"%"),
                range=fmt(day["temperature_2m_max"][0])+" / "+fmt(day["temperature_2m_min"][0]),
                days=forecast, observed=cur["time"])


SETTINGS = Path.home()/".config/horizon/settings.json"


def settings():
    from preferences import validate
    try:
        return validate(json.loads(SETTINGS.read_text()) if SETTINGS.exists() else {}), []
    except (ValueError, KeyError, TypeError, OSError):
        return validate({}), ["settings"]


def channels(cfg):
    from urllib.parse import urlencode
    feeds = {"# "+name: "https://news.google.com/rss/search?"+urlencode(
        dict(q=name, hl="en-GB", gl="GB", ceid="GB:en")) for name in cfg["interests"]}
    feeds.update({name:SOURCES[name] for name in cfg["sources"]})
    return feeds


def cached(cfg):
    try:
        old = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(old, dict):
        return {}
    out = {k: old[k] for k in ("time", "fx") if isinstance(old.get(k), str)}
    loc = [cfg[k] for k in ("latitude","longitude","timezone")]
    w = old.get("weather")
    if old.get("location", [51.22,4.4,"Europe/Brussels"]) == loc and isinstance(w,dict) and isinstance(w.get("days"),list) and len(w["days"])==3 and all(isinstance(v,dict) and all(isinstance(v.get(k),str) for k in ("name","icon","desc","high","low")) for v in w["days"]):
        out["weather"] = w
    for topic in channels(cfg):
        rows = old.get(topic)
        if isinstance(rows,list):
            out[topic] = [dict(title=r["title"][:200], topic=topic.removeprefix("# "), url=r["url"],
                               image=secure(r.get("image","")) if isinstance(r.get("image"),str) else "")
                          for r in rows[:6] if isinstance(r,dict) and isinstance(r.get("title"),str)
                          and isinstance(r.get("url"),str) and secure(r["url"])]
    return out


def main():
    from urllib.parse import urlencode, parse_qsl
    os.umask(0o077)
    cfg, failed = settings()
    urls = channels(cfg)
    topics = list(urls)
    report = cached(cfg)
    loc = {k:cfg[k] for k in ("latitude","longitude","timezone")}
    report.update(preferences=cfg, location=list(loc.values()), city=cfg["city"], minutes=cfg["minutes"],
                  topics=["For you"]+topics)

    def publish():
        rows = zip_longest(*(report.get(k,[]) for k in topics))
        report["For you"] = [a for row in rows for a in row if a][:10]
        print(json.dumps(report), flush=True)

    publish()
    base, query = WEATHER.split("?")
    weather = base+"?"+urlencode(dict(parse_qsl(query)) | loc)
    urls["fx"] = FX
    if cfg["city"]:
        urls["weather"] = weather
    with cf.ThreadPoolExecutor(7) as pool:
        jobs = {pool.submit(read,k,v): k for k,v in urls.items()}
        for job in cf.as_completed(jobs):
            try:
                report[jobs[job]] = job.result()
                report["time"] = dt.datetime.now().strftime("%d/%m · %H:%M")
            except Exception:
                failed.append(jobs[job])
    report["errors"] = sorted(failed)
    publish()
    CACHE.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CACHE.parent,delete=False,mode="w") as f:
        json.dump(report,f)
    os.replace(f.name,CACHE)


if __name__ == "__main__":
    main()
