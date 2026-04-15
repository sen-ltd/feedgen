# feedgen

A zero-dependency RSS 2.0 / Atom 1.0 feed generator for a directory of
markdown posts with YAML frontmatter. Written for **hand-rolled blogs**,
**docs sites that lost their feed plugin**, and any project where pulling
in PyYAML + a markdown library + a feed library just to emit 2 KB of XML
feels like too much ceremony.

![feedgen screenshot](assets/screenshot.png)

## Why

Every static site generator ships a feed plugin. Until yours doesn't.
Maybe you wrote your own tooling. Maybe your CMS deprecated the
generator. Maybe your docs site lives in `/docs` served from S3 and
you just need a feed *right now*.

Writing a valid RSS 2.0 feed from scratch is about 100 lines of Python.
Writing Atom 1.0 on top is another 60. The reason nobody bothers is the
40-line detour through a YAML parser to read frontmatter and another 80
lines of markdown rendering. `feedgen` does the minimum correct thing
on each of those, stays in stdlib, and moves on.

## Features

- **RSS 2.0 and Atom 1.0** — pick one or emit both in one run
- **YAML-subset frontmatter parser** — handles `key: value`, flow lists
  `[a, b, c]`, booleans, quoted strings. ~50 lines. Enough for ~95% of
  real blog frontmatter.
- **Optional minimal markdown renderer** — only when `--include-content`
  is passed. Paragraphs, headings, bold/italic, inline code, links,
  bullet lists, fenced code. ~80 lines. Use a real renderer for your
  site; use this for feed summaries.
- **Permalink templates** — `{link}/posts/{year}/{slug}`,
  `{link}/{slug}`, or whatever your URL scheme needs
- **Draft handling** — `draft: true` posts are skipped by default
- **Zero dependencies** — `pyproject.toml` has empty `dependencies = []`
- **Validator-clean XML** — built via `xml.etree.ElementTree`, not
  string concatenation, so escaping is free and well-formedness is
  guaranteed
- **Sort-stable** — posts are emitted newest-first by `date:`

## Install

```sh
pip install feedgen-cli
```

> **Naming note.** The CLI command is `feedgen`, but the PyPI distribution
> is `feedgen-cli` because the name `feedgen` is already taken on PyPI by
> an unrelated (excellent) library. If you're here for that one, you
> probably want [`feedgen`](https://pypi.org/project/feedgen/) instead —
> it's an API builder, not a markdown-directory generator.

Or just run it from Docker (below) with no install at all.

## Usage

Your content lives in a directory of markdown files with YAML frontmatter:

```markdown
---
title: Hello world
date: 2026-04-10
slug: hello
author: alice
tags: [news, launch]
---

This is the body of the post. It goes into the feed entry summary
(first paragraph by default) or the full `content:encoded` block if you
pass `--include-content`.
```

Generate a feed:

```sh
# RSS 2.0 (the default).
feedgen ./posts \
    --title "My Blog" \
    --link "https://example.com/blog/" \
    --description "Occasional writing" \
    --author "Alice" \
    --out feed.xml

# Atom 1.0.
feedgen ./posts \
    --title "My Blog" \
    --link "https://example.com/blog/" \
    --format atom \
    --out atom.xml

# Both at once (writes feed.rss.xml + feed.atom.xml).
feedgen ./posts \
    --title "My Blog" \
    --link "https://example.com/blog/" \
    --format both \
    --out feed

# Permalink that matches /posts/2026/hello.
feedgen ./posts \
    --title "My Blog" \
    --link "https://example.com/blog" \
    --permalink "{link}/posts/{year}/{slug}" \
    --out feed.xml

# Cap at 20 most-recent posts and include full content.
feedgen ./posts \
    --title "My Blog" \
    --link "https://example.com/blog/" \
    --limit 20 \
    --include-content \
    --out feed.xml
```

### Frontmatter fields

| Field         | Required | Meaning                                                  |
| ------------- | -------- | -------------------------------------------------------- |
| `title`       | yes      | Post title                                               |
| `date`        | yes      | ISO date (`YYYY-MM-DD`) or datetime                      |
| `slug`        | no       | URL slug; defaults to the filename stem                  |
| `author`      | no       | Per-post author; falls back to `--author`                |
| `summary`     | no       | Short description; defaults to first paragraph           |
| `description` | no       | Alias for `summary`                                      |
| `tags`        | no       | Flow list, becomes `<category>` in RSS / Atom            |
| `draft`       | no       | `true` to skip the post                                  |

### Flags

| Flag                 | Default        | Meaning                                                     |
| -------------------- | -------------- | ----------------------------------------------------------- |
| `--title`            | —              | Feed title (required)                                       |
| `--link`             | —              | Canonical site URL (required)                               |
| `--description`      | `""`           | Feed description                                            |
| `--author`           | —              | Default author when a post doesn't specify one              |
| `--permalink`        | `{link}/{slug}`| Permalink template                                          |
| `--feed-url`         | —              | Canonical URL of the feed file (enables `atom:link rel=self`) |
| `--format`           | `rss`          | `rss` \| `atom` \| `both`                                   |
| `--out`              | `feed.xml`     | Output path, or `-` for stdout                              |
| `--limit`            | —              | Keep N most-recent posts                                    |
| `--include-content`  | off            | Emit full rendered markdown in each entry                   |
| `--language`         | `en`           | Feed `<language>` code                                      |

### Exit codes

- `0` — feed written
- `1` — no publishable posts (all drafts or empty directory)
- `2` — bad input (missing required frontmatter, unparseable date, unwritable output)

## Docker

```sh
docker build -t feedgen .

# Generate a feed for markdown in the current directory.
docker run --rm -v "$PWD":/work feedgen . \
    --title "My Blog" \
    --link "https://example.com/" \
    --out /work/feed.xml
```

The image is multi-stage Alpine, runs as non-root, and stays under 60 MB.

## What it intentionally doesn't do

- **Full YAML.** The frontmatter parser handles flat key/value, flow
  lists, and primitive types. Nested maps, block lists, anchors, and
  multi-line scalars are not supported. If your posts need those, drop
  in PyYAML and the rest of this tool still works — you'd just import
  and call the feed generators directly.
- **Real markdown rendering.** The bundled markdown subset is enough for
  a feed summary, not enough for your actual site. Render your site
  HTML with a real library; only hand the raw markdown to `feedgen` if
  you want a cheap summary.
- **Enclosures, iTunes tags, media RSS.** Trivial to add to
  `src/feedgen/rss.py`, but out of scope for the base tool.
- **HTTP fetching.** This tool reads files from a directory. If your
  posts live elsewhere, resolve them first.

## Development

```sh
pip install -e '.[dev]'
pytest -q
```

All tests are hermetic — no filesystem work beyond `tmp_path` fixtures,
no network.

## License

MIT. See [LICENSE](LICENSE).

<!-- sen-publish:links -->
## Links

- 📝 dev.to: https://dev.to/sendotltd/generating-a-valid-rss-feed-from-scratch-in-stdlib-python-4mdk
<!-- /sen-publish:links -->
