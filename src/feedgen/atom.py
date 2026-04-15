"""Atom 1.0 feed emitter."""

from __future__ import annotations

from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from feedgen.markdown import render as md_to_html
from feedgen.rss import FeedMeta, _first_paragraph, _permalink
from feedgen.scanner import Post


ATOM_NS = "http://www.w3.org/2005/Atom"


def rfc3339(dt: datetime) -> str:
    """Format a datetime as RFC 3339 (required by Atom <updated>)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def build(
    posts: list[Post],
    meta: FeedMeta,
    *,
    include_content: bool = False,
) -> str:
    ET.register_namespace("", ATOM_NS)
    feed = ET.Element(f"{{{ATOM_NS}}}feed")

    _text(feed, "title", meta.title)
    _text(feed, "subtitle", meta.description or meta.title)

    # The Atom spec requires a unique feed id.  Use the canonical link.
    _text(feed, "id", meta.link)

    # alternate link (HTML) and optional self link.
    _link(feed, meta.link, rel="alternate", type_="text/html")
    if meta.feed_url:
        _link(feed, meta.feed_url, rel="self", type_="application/atom+xml")

    # updated = newest post or "now" for an empty feed.
    updated_dt = posts[0].date if posts else datetime.now(tz=timezone.utc)
    _text(feed, "updated", rfc3339(updated_dt))

    if meta.author:
        author_el = ET.SubElement(feed, f"{{{ATOM_NS}}}author")
        _text(author_el, "name", meta.author)

    _text(feed, "generator", "feedgen (stdlib)")

    for post in posts:
        entry = ET.SubElement(feed, f"{{{ATOM_NS}}}entry")
        _text(entry, "title", post.title)
        link = _permalink(meta, post)
        _text(entry, "id", link)
        _link(entry, link, rel="alternate", type_="text/html")
        _text(entry, "updated", rfc3339(post.date))
        _text(entry, "published", rfc3339(post.date))

        author = post.author or meta.author
        if author:
            a = ET.SubElement(entry, f"{{{ATOM_NS}}}author")
            _text(a, "name", author)

        for tag in post.tags:
            ET.SubElement(entry, f"{{{ATOM_NS}}}category", {"term": tag})

        summary = post.summary
        if summary is None and post.body_markdown:
            summary = _first_paragraph(post.body_markdown)
        if summary:
            s = ET.SubElement(entry, f"{{{ATOM_NS}}}summary", {"type": "text"})
            s.text = summary

        if include_content and post.body_markdown:
            c = ET.SubElement(entry, f"{{{ATOM_NS}}}content", {"type": "html"})
            c.text = md_to_html(post.body_markdown)

    ET.indent(feed, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        feed, encoding="unicode"
    )


def _text(parent: ET.Element, tag: str, value: str) -> ET.Element:
    el = ET.SubElement(parent, f"{{{ATOM_NS}}}{tag}")
    el.text = value
    return el


def _link(parent: ET.Element, href: str, *, rel: str, type_: str) -> ET.Element:
    return ET.SubElement(
        parent,
        f"{{{ATOM_NS}}}link",
        {"href": href, "rel": rel, "type": type_},
    )
