"""Publisher image discovery and safe article-domain checks."""

import unittest
from unittest.mock import patch

from backend import images, news


class FakeResponse:
    """Small context manager matching the urllib response methods under test."""

    def __init__(self, body):
        self.body = body
        self.data = b""

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit):
        return self.body


class ImageTests(unittest.TestCase):
    def test_extract_google_source_for_image_lookup(self):
        """Keep Google News publisher metadata for preview resolution."""
        raw = b"""<rss><channel><item>
          <title>New telescope discovers worlds</title>
          <link>https://news.google.com/rss/articles/ABC_123?oc=5</link>
          <source url="https://example.org/">Example</source>
        </item></channel></rss>"""
        story = news.articles(raw, "Space")[0]
        self.assertEqual(story["publisher_url"], "https://example.org/")

    def test_enrich_only_a_small_candidate_set(self):
        """Try at most two missing covers and leave failed stories readable."""
        stories = [
            {
                "title": str(i),
                "image": "",
                "publisher_url": "https://example.org/",
                "url": "https://news.google.com/rss/articles/test",
            }
            for i in range(5)
        ]
        with patch.object(
            images,
            "enrich_one",
            side_effect=["https://cdn.example.net/one.jpg", "", "unexpected"],
        ) as resolve:
            result = images.add_interest_images(stories)
        self.assertEqual(resolve.call_count, 2)
        self.assertEqual(result[0]["image"], "https://cdn.example.net/one.jpg")
        self.assertEqual(result[1]["image"], "")
        self.assertNotIn("publisher_url", result[0])
        self.assertNotIn("publisher_url", result[-1])

    def test_signed_google_article_rpc(self):
        """Resolve one signed RSS identifier to its publisher article URL."""
        article_url = "https://example.org/news/story"
        rpc_row = [[None, "Fbv4je", __import__("json").dumps([None, article_url])]]
        response = FakeResponse((")]}'\n" + __import__("json").dumps(rpc_row)).encode())
        page = '<html data-n-a-sg="signature" data-n-a-ts="123456"></html>'
        with patch.object(images, "fetch", return_value=page.encode()), patch.object(
            images.urllib.request, "urlopen", return_value=response
        ) as request:
            result = images.decode_google_article(
                "https://news.google.com/rss/articles/ABC_123?oc=5"
            )
        self.assertEqual(result, article_url)
        self.assertIn(b"Fbv4je", request.call_args.args[0].data)

    def test_parse_publisher_preview_image(self):
        """Read both common social preview tags from publisher HTML."""
        parser = images.PreviewParser()
        parser.feed('<meta content="/hero.jpg" property="og:image">')
        self.assertEqual(parser.image, "/hero.jpg")

    def test_interest_can_use_image_from_cached_story(self):
        """Resolve an older cached Google link without its original source field."""
        story = {"url": "https://news.google.com/rss/articles/ABC_123"}
        with patch.object(
            images, "decode_google_article", return_value="https://example.org/story"
        ), patch.object(
            images, "publisher_image", return_value="https://cdn.example.net/hero.jpg"
        ) as preview:
            image = images.enrich_one(story)
        self.assertEqual(image, "https://cdn.example.net/hero.jpg")
        self.assertEqual(preview.call_args.args[1], "https://example.org")

    def test_reject_cross_publisher_article_and_http_image(self):
        """Keep page requests on the RSS publisher and images on HTTPS."""
        self.assertTrue(
            images.same_publisher(
                "https://www.example.org/story", "https://example.org/"
            )
        )
        self.assertFalse(
            images.same_publisher("https://example.net/story", "https://example.org/")
        )
        self.assertEqual(images.secure("http://example.org/a.jpg"), "")
