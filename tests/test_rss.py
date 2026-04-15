from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from feedgen.rss import FeedMeta, build, rfc822
from feedgen.scanner import Post


def _post(**kw) -> Post:
    defaults = dict(
        path=Path("a.md"),
        title="Hello",
        date=datetime(2026, 4, 10, 12, 0, 0, tzinfo=timezone.utc),
        slug="hello",
        author=None,
        summary="summary text",
        tags=[],
        body_markdown="body",
    )
    defaults.update(kw)
    return Post(**defaults)  # type: ignore[arg-type]


def _meta(**kw) -> FeedMeta:
    defaults = dict(title="Blog", link="https://example.com", description="Hi")
    defaults.update(kw)
    return FeedMeta(**defaults)


def test_rfc822_format():
    dt = datetime(2026, 4, 10, 12, 30, 45, tzinfo=timezone.utc)
    assert rfc822(dt) == "Fri, 10 Apr 2026 12:30:45 +0000"


def test_rfc822_naive_datetime_treated_as_utc():
    dt = datetime(2026, 4, 10, 12, 30, 45)
    assert rfc822(dt).endswith("+0000")


def test_rss_is_well_formed_xml():
    xml = build([_post()], _meta())
    root = ET.fromstring(xml)
    assert root.tag == "rss"
    assert root.attrib["version"] == "2.0"


def test_rss_has_required_channel_elements():
    xml = build([_post()], _meta())
    root = ET.fromstring(xml)
    channel = root.find("channel")
    assert channel is not None
    assert channel.findtext("title") == "Blog"
    assert channel.findtext("link") == "https://example.com"
    assert channel.findtext("description") == "Hi"


def test_rss_item_has_required_elements():
    xml = build([_post(tags=["news"])], _meta())
    root = ET.fromstring(xml)
    item = root.find("channel/item")
    assert item is not None
    assert item.findtext("title") == "Hello"
    assert item.findtext("link") == "https://example.com/hello"
    assert item.findtext("guid") == "https://example.com/hello"
    assert item.findtext("pubDate") == "Fri, 10 Apr 2026 12:00:00 +0000"
    assert item.findtext("category") == "news"


def test_rss_permalink_pattern_interpolation():
    xml = build(
        [_post()],
        _meta(permalink_pattern="{link}/posts/{year}/{slug}"),
    )
    root = ET.fromstring(xml)
    assert (
        root.findtext("channel/item/link")
        == "https://example.com/posts/2026/hello"
    )


def test_rss_empty_feed_still_well_formed():
    xml = build([], _meta())
    root = ET.fromstring(xml)
    assert root.find("channel") is not None
    assert root.find("channel/item") is None


def test_rss_include_content_adds_encoded():
    xml = build([_post(body_markdown="**bold**")], _meta(), include_content=True)
    # Namespaced lookup
    root = ET.fromstring(xml)
    ns = {"content": "http://purl.org/rss/1.0/modules/content/"}
    enc = root.find("channel/item/content:encoded", ns)
    assert enc is not None
    assert "<strong>bold</strong>" in (enc.text or "")


def test_rss_summary_falls_back_to_first_paragraph():
    post = _post(summary=None, body_markdown="First para.\n\nSecond para.")
    xml = build([post], _meta())
    root = ET.fromstring(xml)
    assert root.findtext("channel/item/description") == "First para."
