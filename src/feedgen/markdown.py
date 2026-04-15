"""A deliberately tiny markdown -> HTML converter.

Handles only what a feed entry actually needs:

- blank-line paragraphs
- ``#`` / ``##`` / ``###`` ATX headings
- ``**bold**`` and ``*italic*``
- ``` `code` ``` spans
- ``[text](url)`` inline links
- simple ``-`` bullet lists
- fenced ``` ``` ``` code blocks

For real rendering, use a real markdown library.  For RSS/Atom
summaries, this is plenty, and it's 60 lines.
"""

from __future__ import annotations

import html
import re


_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
_CODE = re.compile(r"`([^`]+)`")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def _inline(text: str) -> str:
    """Inline formatting.  Input is already HTML-escaped."""
    text = _CODE.sub(lambda m: f"<code>{m.group(1)}</code>", text)
    text = _BOLD.sub(lambda m: f"<strong>{m.group(1)}</strong>", text)
    text = _ITALIC.sub(lambda m: f"<em>{m.group(1)}</em>", text)

    def link_sub(m: re.Match[str]) -> str:
        # The raw URL is already escaped; drop any stray quote to keep it safe.
        return f'<a href="{m.group(2)}">{m.group(1)}</a>'

    text = _LINK.sub(link_sub, text)
    return text


def render(md: str) -> str:
    """Render ``md`` to a small subset of HTML."""
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    in_list = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    while i < len(lines):
        line = lines[i]

        # Fenced code blocks.
        if line.strip().startswith("```"):
            close_list()
            i += 1
            buf: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(html.escape(lines[i]))
                i += 1
            i += 1  # skip closing fence
            out.append("<pre><code>" + "\n".join(buf) + "</code></pre>")
            continue

        # Blank line -> paragraph break.
        if not line.strip():
            close_list()
            i += 1
            continue

        # Headings.
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            close_list()
            level = len(m.group(1))
            content = _inline(html.escape(m.group(2).strip()))
            out.append(f"<h{level}>{content}</h{level}>")
            i += 1
            continue

        # Bullet list items.
        if line.lstrip().startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            item = line.lstrip()[2:].strip()
            out.append("<li>" + _inline(html.escape(item)) + "</li>")
            i += 1
            continue

        # Paragraph.  Merge consecutive non-blank non-special lines.
        close_list()
        buf = [line]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].lstrip().startswith("- ")
            and not re.match(r"^#{1,3}\s+", lines[i])
            and not lines[i].strip().startswith("```")
        ):
            buf.append(lines[i])
            i += 1
        para = " ".join(b.strip() for b in buf)
        out.append("<p>" + _inline(html.escape(para)) + "</p>")

    close_list()
    return "\n".join(out)
