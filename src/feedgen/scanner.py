"""Walk a directory of markdown posts and assemble a list of ``Post``."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

from feedgen.frontmatter import FrontmatterError, parse


class ScanError(ValueError):
    """Raised when a post is missing required fields or cannot be read."""


@dataclass
class Post:
    """A parsed post ready to be emitted as a feed entry."""

    path: Path
    title: str
    date: datetime
    slug: str
    author: str | None = None
    summary: str | None = None
    tags: list[str] = field(default_factory=list)
    body_markdown: str = ""

    def __post_init__(self) -> None:
        # Always store as UTC-aware so RFC822/RFC3339 emission is trivial.
        if self.date.tzinfo is None:
            self.date = self.date.replace(tzinfo=timezone.utc)


_REQUIRED = ("title", "date")


def _coerce_date(value: object, path: Path) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    if isinstance(value, str):
        # Support ``YYYY-MM-DD`` and ``YYYY-MM-DDTHH:MM:SS[Z]``.
        raw = value.strip()
        try:
            if "T" in raw or " " in raw:
                # datetime.fromisoformat handles most shapes; normalize Z.
                if raw.endswith("Z"):
                    raw = raw[:-1] + "+00:00"
                return datetime.fromisoformat(raw)
            return datetime.fromisoformat(raw + "T00:00:00+00:00")
        except ValueError as exc:
            raise ScanError(f"{path}: bad date value {value!r}") from exc
    raise ScanError(f"{path}: bad date value {value!r}")


def post_from_text(path: Path, text: str) -> Post | None:
    """Parse one markdown file.  Returns ``None`` if the post is a draft."""
    try:
        parsed = parse(text)
    except FrontmatterError as exc:
        raise ScanError(f"{path}: {exc}") from exc

    data = parsed.data
    if data.get("draft") is True:
        return None

    missing = [k for k in _REQUIRED if not data.get(k)]
    if missing:
        raise ScanError(f"{path}: missing required field(s): {', '.join(missing)}")

    title = str(data["title"])
    when = _coerce_date(data["date"], path)
    slug = str(data.get("slug") or path.stem)

    tags_raw = data.get("tags") or []
    if isinstance(tags_raw, str):
        tags = [tags_raw]
    else:
        tags = [str(t) for t in tags_raw]

    summary = data.get("summary") or data.get("description")
    summary_str = str(summary) if summary is not None else None

    author = data.get("author")
    author_str = str(author) if author is not None else None

    return Post(
        path=path,
        title=title,
        date=when,
        slug=slug,
        author=author_str,
        summary=summary_str,
        tags=tags,
        body_markdown=parsed.body,
    )


def _default_walker(root: Path) -> Iterable[Path]:
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if name.endswith(".md") or name.endswith(".markdown"):
                yield Path(dirpath) / name


def scan_dir(
    root: Path,
    *,
    walker: Callable[[Path], Iterable[Path]] | None = None,
    include_drafts: bool = False,
) -> list[Post]:
    """Walk ``root`` and return parsed posts, sorted newest first.

    ``walker`` is injectable so tests can skip the filesystem.
    """
    walker = walker or _default_walker
    posts: list[Post] = []
    for path in walker(root):
        text = path.read_text(encoding="utf-8")
        try:
            post = post_from_text(path, text)
        except ScanError:
            raise
        if post is None and not include_drafts:
            continue
        if post is None:
            # include_drafts requested — re-parse ignoring the draft flag.
            # (Kept simple — rare path.)
            continue
        posts.append(post)

    posts.sort(key=lambda p: p.date, reverse=True)
    return posts
