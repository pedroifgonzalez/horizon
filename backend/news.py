"""News providers, topic selection and RSS parsing."""

import re
import html
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from .network import secure

BELGIUM_BACKUP = "https://news.google.com/rss/search?q=site%3Abrusselstimes.com+when%3A7d&hl=en-GB&gl=GB&ceid=GB:en"
SOURCES = {
    "Belgium": "https://www.thebulletin.be/rss.xml",
    "Tech": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Sports": "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "Design": "https://www.smashingmagazine.com/feed/",
}


def articles(raw, topic):
    """Extract up to six linked stories from RSS or Atom bytes.

    Each story contains title, url, image and topic. An empty image selects
    the text layout. Raise ValueError if no usable stories remain so the
    caller can try a fallback or retain the previous snapshot.
    """
    result = []
    for item in ET.fromstring(raw).iter():
        if item.tag.split("}")[-1] not in ("item", "entry"):
            continue
        title = html.unescape(item.findtext("{*}title", "")).strip()
        link = item.find("{*}link")
        url = (
            secure((link.get("href") or link.text or "").strip())
            if link is not None
            else ""
        )
        if not title or not url:
            continue
        pic = ""
        for child in item.iter():
            if child.tag.split("}")[-1] in ("thumbnail", "content", "enclosure"):
                if not child.get("type", "").startswith(("audio", "video")):
                    pic = secure(child.get("url", ""))
                    if pic:
                        break
        if not pic:
            match = re.search(
                r"""<img[^>]+src=["'](https://[^"']+)""",
                " ".join(item.itertext()),
                re.I,
            )
            pic = secure(html.unescape(match[1])) if match else ""
        source = item.find("{*}source")
        publisher_url = secure(source.get("url", "")) if source is not None else ""
        result.append(
            dict(
                title=title[:200],
                url=url,
                image=pic,
                topic=topic,
                publisher_url=publisher_url,
            )
        )
        if len(result) == 6:
            break
    if not result:
        raise ValueError("empty")
    return result


def channels(cfg):
    """Map report keys to feed URLs in display order.

    Prefix custom interests with "# " to keep names such as weather and
    time separate from report fields. The order also drives For you.
    """

    feeds = {
        "# "
        + name: "https://news.google.com/rss/search?"
        + urlencode(dict(q=name, hl="en-GB", gl="GB", ceid="GB:en"))
        for name in cfg["interests"]
    }
    feeds.update({name: SOURCES[name] for name in cfg["sources"]})
    return feeds
