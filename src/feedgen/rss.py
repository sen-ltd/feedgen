"""RSS 2.0 feed emitter.

Intentionally uses ``xml.etree.ElementTree`` so we get validator-clean
XML escaping for free.  No ``<atom:link rel="self">`` by default; we
include it only when a ``feed_url`` is passed, because a lot of feeds
forget it and the w3c validator warns.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from feedgen.markdown import render as md_to_html
from feedgen.scanner import Post


@dataclass
class FeedMeta:
    title: str
    link: str
    description: str = ""
    author: str | None = None
    language: str = "en"
    permalink_pattern: str = "{link}/{slug}"
    feed_url: str | None = None


def rfc822(dt: datetime) -> str:
    """Format a datetime as RFC 822 (required by RSS 2.0 <pubDate>)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    # RFC 822 expects English day/month abbreviations regardless of locale.
    day = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[dt.weekday()]
    mon = (
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    )[dt.month - 1]
    return f"{day}, {dt.day:02d} {mon} {dt.year} {dt.hour:02d}:{dt.minute:02d}:{dt.second:02d} +0000"


def _permalink(meta: FeedMeta, post: Post) -> str:
    link = meta.link.rstrip("/")
    return meta.permalink_pattern.format(
        link=link,
        slug=post.slug,
        year=post.date.year,
        month=f"{post.date.month:02d}",
        day=f"{post.date.day:02d}",
    )


def build(
    posts: list[Post],
    meta: FeedMeta,
    *,
    include_content: bool = False,
) -> str:
    rss = ET.Element("rss", {"version": "2.0"})
    if meta.feed_url:
        rss.set("xmlns:atom", "http://www.w3.org/2005/Atom")
    if include_content:
        rss.set("xmlns:content", "http://purl.org/rss/1.0/modules/content/")

    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = meta.title
    ET.SubElement(channel, "link").text = meta.link
    ET.SubElement(channel, "description").text = meta.description or meta.title
    ET.SubElement(channel, "language").text = meta.language
    ET.SubElement(channel, "generator").text = "feedgen (stdlib)"

    if posts:
        ET.SubElement(channel, "lastBuildDate").text = rfc822(posts[0].date)
    else:
        ET.SubElement(channel, "lastBuildDate").text = rfc822(
            datetime.now(tz=timezone.utc)
        )

    if meta.feed_url:
        ET.SubElement(
            channel,
            "atom:link",
            {"href": meta.feed_url, "rel": "self", "type": "application/rss+xml"},
        )

    for post in posts:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = post.title
        link = _permalink(meta, post)
        ET.SubElement(item, "link").text = link
        # Stable GUID: the permalink.  isPermaLink=true so readers can click it.
        guid = ET.SubElement(item, "guid", {"isPermaLink": "true"})
        guid.text = link
        ET.SubElement(item, "pubDate").text = rfc822(post.date)

        author = post.author or meta.author
        if author:
            # RSS 2.0 wants "email (Name)" — most blogs don't have author emails,
            # so we use <dc:creator>-compatible fallback via a plain <author>
            # that readers tolerate.
            ET.SubElement(item, "author").text = author

        for tag in post.tags:
            ET.SubElement(item, "category").text = tag

        summary = post.summary
        if summary is None and post.body_markdown:
            summary = _first_paragraph(post.body_markdown)
        if summary:
            ET.SubElement(item, "description").text = summary

        if include_content and post.body_markdown:
            # content:encoded wraps HTML in CDATA; ElementTree will escape it,
            # which is still well-formed XML and readers unwrap it fine.
            ET.SubElement(
                item,
                "content:encoded",
            ).text = md_to_html(post.body_markdown)

    ET.indent(rss, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        rss, encoding="unicode"
    )


def _first_paragraph(markdown: str) -> str:
    for block in markdown.split("\n\n"):
        block = block.strip()
        if block:
            return " ".join(block.split())
    return ""
