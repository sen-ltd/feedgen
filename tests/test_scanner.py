from pathlib import Path

import pytest

from feedgen.scanner import ScanError, post_from_text, scan_dir


def _write(tmp_path: Path, name: str, body: str) -> Path:
    p = tmp_path / name
    p.write_text(body, encoding="utf-8")
    return p


def test_post_from_text_minimal():
    text = "---\ntitle: Hello\ndate: 2026-04-10\nslug: hello\n---\nBody"
    post = post_from_text(Path("a.md"), text)
    assert post is not None
    assert post.title == "Hello"
    assert post.slug == "hello"
    assert post.date.year == 2026
    assert post.body_markdown == "Body"


def test_post_from_text_missing_title_raises():
    text = "---\ndate: 2026-04-10\n---\nBody"
    with pytest.raises(ScanError, match="missing required field"):
        post_from_text(Path("a.md"), text)


def test_post_from_text_missing_date_raises():
    text = "---\ntitle: Hi\n---\nBody"
    with pytest.raises(ScanError, match="missing required field"):
        post_from_text(Path("a.md"), text)


def test_post_from_text_bad_date_raises():
    text = "---\ntitle: Hi\ndate: not-a-date\n---\nBody"
    with pytest.raises(ScanError, match="bad date"):
        post_from_text(Path("a.md"), text)


def test_post_from_text_draft_returns_none():
    text = "---\ntitle: Hi\ndate: 2026-04-10\ndraft: true\n---\nBody"
    assert post_from_text(Path("a.md"), text) is None


def test_post_from_text_uses_stem_if_no_slug():
    text = "---\ntitle: Hi\ndate: 2026-04-10\n---\nBody"
    post = post_from_text(Path("my-post.md"), text)
    assert post is not None
    assert post.slug == "my-post"


def test_post_from_text_with_datetime():
    text = "---\ntitle: Hi\ndate: 2026-04-10T12:30:00Z\nslug: hi\n---\n"
    post = post_from_text(Path("a.md"), text)
    assert post is not None
    assert post.date.hour == 12
    assert post.date.minute == 30


def test_scan_dir_sorts_newest_first(tmp_path):
    _write(
        tmp_path,
        "old.md",
        "---\ntitle: Old\ndate: 2026-01-01\nslug: old\n---\n",
    )
    _write(
        tmp_path,
        "new.md",
        "---\ntitle: New\ndate: 2026-04-01\nslug: new\n---\n",
    )
    posts = scan_dir(tmp_path)
    assert [p.slug for p in posts] == ["new", "old"]


def test_scan_dir_skips_drafts(tmp_path):
    _write(
        tmp_path,
        "draft.md",
        "---\ntitle: D\ndate: 2026-04-10\ndraft: true\n---\n",
    )
    _write(
        tmp_path,
        "live.md",
        "---\ntitle: L\ndate: 2026-04-10\nslug: live\n---\n",
    )
    posts = scan_dir(tmp_path)
    assert [p.slug for p in posts] == ["live"]


def test_scan_dir_with_injected_walker(tmp_path):
    f = _write(
        tmp_path,
        "a.md",
        "---\ntitle: A\ndate: 2026-04-01\nslug: a\n---\n",
    )

    def fake_walker(_root):
        return [f]

    posts = scan_dir(tmp_path, walker=fake_walker)
    assert len(posts) == 1
    assert posts[0].title == "A"
