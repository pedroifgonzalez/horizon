"""Resolve a small set of Google News stories to publisher preview images."""

import concurrent.futures as cf
from contextlib import contextmanager
import fcntl
import hashlib
import html
from html.parser import HTMLParser
import json
import mimetypes
import os
from pathlib import Path
import re
import stat
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

from .network import fetch, secure

GOOGLE_HOST = "news.google.com"
GOOGLE_DECODE_ENDPOINT = "https://news.google.com/_/DotsSplashUi/data/batchexecute"
MAX_ARTICLE_BYTES = 800_000
MAX_PREVIEW_BYTES = 2_000_000
MAX_PREVIEW_CACHE_BYTES = 32 * 1024 * 1024
MAX_PREVIEW_CACHE_ENTRIES = 64
PREVIEW_DEADLINE_SECONDS = 6
PREVIEW_CACHE = Path.home() / ".cache/horizon/images"
IMAGE_CANDIDATES_PER_TOPIC = 2
IMAGE_POOL = cf.ThreadPoolExecutor(max_workers=4, thread_name_prefix="horizon-image")


def same_publisher(url, publisher_url):
    """Allow article and redirected page URLs on the source's HTTPS domain."""
    article = urllib.parse.urlsplit(secure(url))
    publisher = urllib.parse.urlsplit(secure(publisher_url))
    if not article.hostname or not publisher.hostname:
        return False

    def normalized(host):
        return host.lower().removeprefix("www.")

    article_host = normalized(article.hostname)
    publisher_host = normalized(publisher.hostname)
    return article_host == publisher_host or article_host.endswith("." + publisher_host)


def decode_google_article(url):
    """Resolve a current Google News RSS article link using its signed RPC."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != GOOGLE_HOST:
        return ""

    match = re.fullmatch(r"/rss/articles/([A-Za-z0-9_-]+)", parsed.path)
    if not match:
        return ""

    article_id = match.group(1)
    page = fetch(url).decode("utf-8", "replace")
    signature = re.search(r'data-n-a-sg="([^"]+)"', page)
    timestamp = re.search(r'data-n-a-ts="([0-9]+)"', page)
    if not signature or not timestamp:
        return ""

    inner = json.dumps(
        [
            "garturlreq",
            [
                [
                    "X",
                    "X",
                    ["X", "X"],
                    None,
                    None,
                    1,
                    1,
                    "GB:en",
                    None,
                    1,
                    None,
                    None,
                    None,
                    None,
                    None,
                    0,
                    1,
                ],
                "X",
                "X",
                1,
                [1, 1, 1],
                1,
                1,
                None,
                0,
                0,
                None,
                0,
            ],
            article_id,
            int(timestamp.group(1)),
            signature.group(1),
        ],
        separators=(",", ":"),
    )
    payload = urllib.parse.urlencode(
        {
            "f.req": json.dumps(
                [[["Fbv4je", inner, None, "generic"]]], separators=(",", ":")
            )
        }
    ).encode()
    request = urllib.request.Request(
        GOOGLE_DECODE_ENDPOINT,
        data=payload,
        headers={
            "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
            "User-Agent": "Horizon/0.11",
        },
    )
    with urllib.request.urlopen(request, timeout=7) as response:
        body = response.read(300_000).decode("utf-8", "replace")

    for line in body.splitlines():
        if not line.startswith("[["):
            continue
        try:
            rows = json.loads(line)
        except ValueError:
            continue
        for row in rows:
            if len(row) < 3 or row[1] != "Fbv4je" or not isinstance(row[2], str):
                continue
            try:
                target = json.loads(row[2])[1]
            except (ValueError, IndexError, TypeError):
                continue
            if secure(target):
                return target
    return ""


class PreviewParser(HTMLParser):
    """Read Open Graph or Twitter image metadata from publisher HTML."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.image = ""

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta" or self.image:
            return
        values = {key.lower(): value for key, value in attrs if key and value}
        key = (values.get("property") or values.get("name") or "").lower()
        if key in {"og:image", "og:image:url", "twitter:image", "twitter:image:src"}:
            self.image = values.get("content", "")


def publisher_image(article_url, publisher_url):
    """Get one preview image while keeping redirects on the RSS publisher."""
    if not same_publisher(article_url, publisher_url):
        return ""

    class PublisherRedirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, response, code, message, headers, new_url):
            if not same_publisher(new_url, publisher_url):
                return None
            return super().redirect_request(
                request, response, code, message, headers, new_url
            )

    request = urllib.request.Request(
        article_url,
        headers={"User-Agent": "Horizon/0.11", "Accept": "text/html"},
    )
    opener = urllib.request.build_opener(PublisherRedirects)
    with opener.open(request, timeout=5) as response:
        if not same_publisher(response.geturl(), publisher_url):
            return ""
        document = response.read(MAX_ARTICLE_BYTES).decode("utf-8", "replace")

    parser = PreviewParser()
    parser.feed(document)
    image = urllib.parse.urljoin(article_url, html.unescape(parser.image))
    return secure(image)


@contextmanager
def preview_cache_lock():
    """Serialize short cache lookups, eviction and atomic insertions."""
    with (PREVIEW_CACHE / ".lock").open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def cached_preview(digest):
    """Return and touch a valid cached file for one source URL hash."""
    for path in PREVIEW_CACHE.glob(digest + ".*"):
        try:
            info = path.stat(follow_symlinks=False)
            if stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_PREVIEW_BYTES:
                os.utime(path, None, follow_symlinks=False)
                return path.resolve().as_uri()
            path.unlink(missing_ok=True)
        except OSError:
            continue
    return ""


def make_cache_room(incoming_bytes):
    """Evict least-recently-used entries until both cache limits will hold."""
    entries = []
    for path in PREVIEW_CACHE.iterdir():
        if path.name.startswith("."):
            continue
        try:
            info = path.stat(follow_symlinks=False)
            if stat.S_ISREG(info.st_mode):
                entries.append((info.st_mtime, path, info.st_size))
        except OSError:
            continue

    entries.sort(key=lambda item: item[0])
    total = sum(size for _, _, size in entries)
    while (
        total + incoming_bytes > MAX_PREVIEW_CACHE_BYTES
        or len(entries) + 1 > MAX_PREVIEW_CACHE_ENTRIES
    ):
        if not entries:
            raise OSError("Preview cache cannot fit the downloaded image")
        _, oldest, size = entries.pop(0)
        oldest.unlink(missing_ok=True)
        total -= size


def download_preview(url):
    """Download one HTTPS preview into a bounded local LRU cache.

    Preview responses must identify themselves as images and stay below the
    per-file byte cap. A total deadline bounds network time, while cache
    locking keeps persistent storage below its byte and entry limits.
    """
    url = secure(url)
    if not url:
        return ""

    digest = hashlib.sha256(url.encode()).hexdigest()
    try:
        PREVIEW_CACHE.mkdir(parents=True, exist_ok=True, mode=0o700)
        with preview_cache_lock():
            cached = cached_preview(digest)
            if cached:
                return cached
    except OSError:
        return ""

    class HttpsRedirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, request, response, code, message, headers, new_url):
            if not secure(new_url):
                return None
            return super().redirect_request(
                request, response, code, message, headers, new_url
            )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Horizon/0.11", "Accept": "image/*"},
    )
    deadline = time.monotonic() + PREVIEW_DEADLINE_SECONDS
    temporary = ""
    try:
        opener = urllib.request.build_opener(HttpsRedirects)
        with opener.open(request, timeout=PREVIEW_DEADLINE_SECONDS) as response:
            if not secure(response.geturl()):
                return ""
            mime = response.headers.get_content_type().lower()
            if not mime.startswith("image/"):
                return ""
            length = response.headers.get("Content-Length", "")
            if length.isdigit() and int(length) > MAX_PREVIEW_BYTES:
                return ""
            suffix = mimetypes.guess_extension(mime) or ".img"
            if suffix == ".jpe":
                suffix = ".jpg"
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=PREVIEW_CACHE, prefix=".preview-", delete=False
            ) as output:
                temporary = output.name
                total = 0
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError("Preview download deadline exceeded")
                    raw = getattr(getattr(response, "fp", None), "raw", None)
                    sock = getattr(raw, "_sock", None)
                    if sock is not None:
                        sock.settimeout(remaining)
                    chunk = response.read(min(65_536, MAX_PREVIEW_BYTES + 1 - total))
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_PREVIEW_BYTES:
                        raise ValueError("Preview exceeds byte limit")
                    output.write(chunk)
                if total == 0:
                    raise ValueError("Empty preview")

        with preview_cache_lock():
            cached = cached_preview(digest)
            if cached:
                return cached
            make_cache_room(total)
            destination = PREVIEW_CACHE / (digest + suffix)
            os.replace(temporary, destination)
            temporary = ""
            return destination.resolve().as_uri()
    except (OSError, ValueError, TypeError, urllib.error.URLError):
        return ""
    finally:
        if temporary:
            Path(temporary).unlink(missing_ok=True)


def enrich_one(story):
    """Return one publisher image or an empty string after any lookup failure."""
    try:
        article_url = decode_google_article(story["url"])
        if not article_url:
            return ""
        publisher = story.get("publisher_url", "")
        if not publisher:
            host = urllib.parse.urlsplit(article_url).hostname
            publisher = "https://" + host if host else ""
        if not same_publisher(article_url, publisher):
            return ""
        return publisher_image(article_url, publisher)
    except (OSError, ValueError, TypeError, KeyError, urllib.error.URLError):
        return ""


def add_interest_images(stories):
    """Look up a cover for up to two image-less stories in a custom topic."""
    candidates = [story for story in stories if not story.get("image")][
        :IMAGE_CANDIDATES_PER_TOPIC
    ]
    futures = [(story, IMAGE_POOL.submit(enrich_one, story)) for story in candidates]
    for story, future in futures:
        image = future.result()
        if image:
            story["image"] = image
    for story in stories:
        story.pop("publisher_url", None)
    return stories


if __name__ == "__main__":
    import signal
    import sys

    if len(sys.argv) != 3 or sys.argv[1] != "download":
        raise SystemExit("Usage: python -m backend.images download HTTPS_URL")
    url = sys.argv[2]

    def stop_slow_preview(_signum, _frame):
        raise TimeoutError("Preview download deadline exceeded")

    signal.signal(signal.SIGALRM, stop_slow_preview)
    signal.setitimer(signal.ITIMER_REAL, PREVIEW_DEADLINE_SECONDS)
    try:
        path = download_preview(url)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    print(json.dumps({"url": url, "path": path}), flush=True)
