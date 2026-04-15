"""CLI entry point for feedgen."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from feedgen import atom as atom_mod
from feedgen import rss as rss_mod
from feedgen.rss import FeedMeta
from feedgen.scanner import ScanError, scan_dir


EXIT_OK = 0
EXIT_NO_POSTS = 1
EXIT_BAD_INPUT = 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="feedgen",
        description=(
            "Generate a validator-clean RSS 2.0 or Atom 1.0 feed from a "
            "directory of markdown posts with YAML frontmatter.  Zero "
            "dependencies."
        ),
    )
    p.add_argument("dir", type=Path, help="Directory containing markdown posts")
    p.add_argument("--title", required=True, help="Feed title")
    p.add_argument("--link", required=True, help="Canonical URL of the site/blog")
    p.add_argument("--description", default="", help="Feed description")
    p.add_argument("--author", default=None, help="Default author name")
    p.add_argument(
        "--permalink",
        default="{link}/{slug}",
        help="Permalink pattern.  Placeholders: {link}, {slug}, {year}, {month}, {day}",
    )
    p.add_argument(
        "--feed-url",
        default=None,
        help="Canonical URL of the feed itself (emitted as atom:link rel=self)",
    )
    p.add_argument(
        "--format",
        default="rss",
        choices=("rss", "atom", "both"),
        help="Output format (default: rss)",
    )
    p.add_argument(
        "--out",
        type=Path,
        default=None,
        help=(
            "Output file (default: feed.xml for rss, atom.xml for atom).  "
            "For --format both, this is the base name and .rss.xml/.atom.xml "
            "are appended."
        ),
    )
    p.add_argument("--limit", type=int, default=None, help="Keep N most recent posts")
    p.add_argument(
        "--include-content",
        action="store_true",
        help="Include full rendered markdown as HTML in each entry",
    )
    p.add_argument(
        "--language",
        default="en",
        help="Feed language code (default: en)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.dir.exists() or not args.dir.is_dir():
        print(f"feedgen: not a directory: {args.dir}", file=sys.stderr)
        return EXIT_BAD_INPUT

    try:
        posts = scan_dir(args.dir)
    except ScanError as exc:
        print(f"feedgen: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT

    if args.limit is not None and args.limit > 0:
        posts = posts[: args.limit]

    if not posts:
        print("feedgen: no publishable posts found (all drafts?)", file=sys.stderr)
        return EXIT_NO_POSTS

    meta = FeedMeta(
        title=args.title,
        link=args.link,
        description=args.description,
        author=args.author,
        language=args.language,
        permalink_pattern=args.permalink,
        feed_url=args.feed_url,
    )

    try:
        if args.format == "rss":
            xml = rss_mod.build(posts, meta, include_content=args.include_content)
            _write(xml, args.out or Path("feed.xml"))
        elif args.format == "atom":
            xml = atom_mod.build(posts, meta, include_content=args.include_content)
            _write(xml, args.out or Path("atom.xml"))
        else:  # both
            base = args.out or Path("feed")
            rss_xml = rss_mod.build(posts, meta, include_content=args.include_content)
            atom_xml = atom_mod.build(
                posts, meta, include_content=args.include_content
            )
            _write(rss_xml, base.with_suffix(".rss.xml"))
            _write(atom_xml, base.with_suffix(".atom.xml"))
    except OSError as exc:
        print(f"feedgen: cannot write output: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT

    print(f"feedgen: wrote {len(posts)} post(s)", file=sys.stderr)
    return EXIT_OK


def _write(xml: str, path: Path) -> None:
    if str(path) == "-":
        sys.stdout.write(xml)
        if not xml.endswith("\n"):
            sys.stdout.write("\n")
    else:
        path.write_text(xml, encoding="utf-8")
