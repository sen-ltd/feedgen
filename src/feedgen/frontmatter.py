"""A deliberately minimal YAML-subset frontmatter parser.

Handles the ~95% of real-world blog frontmatter:

    ---
    title: Hello
    date: 2026-04-10
    slug: hello
    tags: [python, cli]
    draft: false
    ---

Supported shapes (per line, one key per line):

- ``key: value``                      -> string / int / bool / date
- ``key: "value with: colons"``       -> quoted string
- ``key: [a, b, c]``                  -> list of strings
- ``key: true`` / ``false``           -> bool
- ``key:`` (empty)                    -> empty string

What we deliberately do NOT support:

- Nested maps / block lists (``-``-prefixed multi-line lists)
- Multi-line scalars (``>``, ``|``)
- YAML anchors, tags, flow maps
- JSON-in-YAML

If you need those things, use a real YAML library.  Frontmatter for
a blog does not.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class FrontmatterError(ValueError):
    """Raised for malformed frontmatter."""


@dataclass
class ParsedFrontmatter:
    data: dict[str, Any]
    body: str


_DELIM = "---"


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Split a text blob into (frontmatter_block, body).

    Returns ``(None, text)`` if there is no frontmatter.  The frontmatter
    block is returned WITHOUT the ``---`` fences.
    """
    # Allow a leading BOM and blank lines before the opening fence.
    stripped = text.lstrip("\ufeff")
    if not stripped.startswith(_DELIM):
        return None, text

    # Split from the first line
    lines = stripped.splitlines()
    if not lines or lines[0].strip() != _DELIM:
        return None, text

    # Find the closing fence
    for i in range(1, len(lines)):
        if lines[i].strip() == _DELIM:
            fm = "\n".join(lines[1:i])
            body = "\n".join(lines[i + 1 :])
            # Preserve a trailing newline if the original had one
            if text.endswith("\n") and not body.endswith("\n"):
                body += "\n"
            return fm, body
    raise FrontmatterError("frontmatter opened with '---' but never closed")


def _parse_scalar(raw: str) -> Any:
    """Convert a bare scalar into its Python value."""
    raw = raw.strip()
    if raw == "":
        return ""

    # Quoted strings — strip the quotes, no escape handling (YAML-lite).
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"'):
        return raw[1:-1]

    low = raw.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "~"):
        return None

    # int
    if raw.lstrip("-").isdigit():
        try:
            return int(raw)
        except ValueError:
            pass

    return raw


def _parse_list(raw: str) -> list[Any]:
    """Parse an inline flow list: ``[a, b, "c, d"]``."""
    inner = raw.strip()
    if not (inner.startswith("[") and inner.endswith("]")):
        raise FrontmatterError(f"expected flow list, got: {raw!r}")
    inner = inner[1:-1].strip()
    if not inner:
        return []

    items: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in inner:
        if quote:
            if ch == quote:
                quote = None
            else:
                buf.append(ch)
            continue
        if ch in ("'", '"'):
            quote = ch
            continue
        if ch == ",":
            items.append("".join(buf).strip())
            buf = []
            continue
        buf.append(ch)
    if quote is not None:
        raise FrontmatterError(f"unterminated quote in list: {raw!r}")
    items.append("".join(buf).strip())
    return [_parse_scalar(item) for item in items if item != ""]


def parse(text: str) -> ParsedFrontmatter:
    """Parse a full document into (frontmatter dict, body)."""
    fm_block, body = split_frontmatter(text)
    if fm_block is None:
        return ParsedFrontmatter(data={}, body=body)

    data: dict[str, Any] = {}
    for lineno, raw_line in enumerate(fm_block.splitlines(), start=1):
        line = raw_line.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        if ":" not in line:
            raise FrontmatterError(
                f"line {lineno}: expected 'key: value', got {raw_line!r}"
            )

        # Split only on the FIRST colon so ``title: Foo: Bar`` works.
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()

        if not key:
            raise FrontmatterError(f"line {lineno}: empty key in {raw_line!r}")

        if value.startswith("["):
            data[key] = _parse_list(value)
        else:
            data[key] = _parse_scalar(value)

    return ParsedFrontmatter(data=data, body=body)
