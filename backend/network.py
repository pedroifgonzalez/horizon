"""Shared HTTP transport and link validation."""

import urllib.request as web
from urllib.parse import urlsplit


def fetch(url):
    """Read up to 3,000,000 bytes with a seven-second socket timeout."""
    request = web.Request(url, headers={"User-Agent": "Horizon/0.10"})
    with web.urlopen(request, timeout=7) as r:
        return r.read(3000000)


def secure(url):
    """Return an HTTPS URL with a host and no username, or an empty string."""
    try:
        p = urlsplit(url)
        return url if p.scheme == "https" and p.hostname and not p.username else ""
    except ValueError:
        return ""
