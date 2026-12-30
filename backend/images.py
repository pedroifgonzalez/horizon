"""Resolve a small set of Google News stories to publisher preview images."""

import concurrent.futures as cf
import html
from html.parser import HTMLParser
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from .network import fetch, secure

GOOGLE_HOST = "news.google.com"
GOOGLE_DECODE_ENDPOINT = "https://news.google.com/_/DotsSplashUi/data/batchexecute"
MAX_ARTICLE_BYTES = 800_000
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
