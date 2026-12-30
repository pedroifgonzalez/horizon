"""Shared HTTP transport and link validation."""

import urllib.request as web
from urllib.parse import urlsplit


def fetch(url):
    request = web.Request(url, headers={"User-Agent": "Horizon/0.9"})
    with web.urlopen(request, timeout=7) as r:
        return r.read(3000000)


def secure(url):
    try:
        p = urlsplit(url)
        return url if p.scheme == "https" and p.hostname and not p.username else ""
    except ValueError:
        return ""
