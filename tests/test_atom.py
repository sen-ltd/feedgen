from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from feedgen.atom import build, rfc3339
from feedgen.rss import FeedMeta
from feedgen.scanner import Post


NS = {"a": "http://www.w3.org/2005/Atom"}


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


def test_rfc3339_format():
    assert (
        rfc3339(datetime(2026, 4, 10, 12, 30, 45, tzinfo=timezone.utc))
        == "2026-04-10T12:30:45Z"
    )


def test_atom_is_well_formed():
    xml = build([_post()], _meta(author="Alice"))
    root = ET.fromstring(xml)
    assert root.tag == "{http://www.w3.org/2005/Atom}feed"


def test_atom_has_required_feed_elements():
    xml = build([_post()], _meta(author="Alice"))
    root = ET.fromstring(xml)
    assert root.find("a:title", NS).text == "Blog"
    assert root.find("a:id", NS).text == "https://example.com"
    assert root.find("a:updated", NS).text == "2026-04-10T12:00:00Z"
    assert root.find("a:author/a:name", NS).text == "Alice"


def test_atom_entry_required_elements():
    xml = build([_post(tags=["news", "tech"])], _meta())
    root = ET.fromstring(xml)
    entry = root.find("a:entry", NS)
    assert entry is not None
    assert entry.find("a:title", NS).text == "Hello"
    assert entry.find("a:id", NS).text == "https://example.com/hello"
    assert entry.find("a:published", NS).text == "2026-04-10T12:00:00Z"
    cats = [c.attrib["term"] for c in entry.findall("a:category", NS)]
    assert cats == ["news", "tech"]


def test_atom_alternate_link_on_entry():
    xml = build([_post()], _meta())
    root = ET.fromstring(xml)
    link = root.find("a:entry/a:link", NS)
    assert link is not None
    assert link.attrib["href"] == "https://example.com/hello"
    assert link.attrib["rel"] == "alternate"


def test_atom_include_content():
    xml = build(
        [_post(body_markdown="# Title\n\nParagraph")], _meta(), include_content=True
    )
    root = ET.fromstring(xml)
    content = root.find("a:entry/a:content", NS)
    assert content is not None
    assert content.attrib["type"] == "html"
    assert "<h1>Title</h1>" in (content.text or "")
