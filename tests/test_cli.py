from pathlib import Path
from xml.etree import ElementTree as ET

from feedgen.cli import main


def _write_post(dir: Path, name: str, body: str) -> None:
    (dir / name).write_text(body, encoding="utf-8")


def _fixture_dir(tmp_path: Path) -> Path:
    d = tmp_path / "posts"
    d.mkdir()
    _write_post(
        d,
        "hello.md",
        "---\ntitle: Hello\ndate: 2026-04-10\nslug: hello\n---\nFirst post.",
    )
    _write_post(
        d,
        "second.md",
        "---\ntitle: Second\ndate: 2026-04-12\nslug: second\ntags: [news, update]\n---\nSecond.",
    )
    return d


def test_cli_writes_rss(tmp_path):
    d = _fixture_dir(tmp_path)
    out = tmp_path / "feed.xml"
    rc = main(
        [
            str(d),
            "--title",
            "Test Blog",
            "--link",
            "https://example.com/",
            "--description",
            "A test",
            "--out",
            str(out),
        ]
    )
    assert rc == 0
    assert out.exists()
    root = ET.fromstring(out.read_text())
    items = root.findall("channel/item")
    assert len(items) == 2
    # Newest (Apr 12) first
    assert items[0].findtext("title") == "Second"


def test_cli_writes_atom(tmp_path):
    d = _fixture_dir(tmp_path)
    out = tmp_path / "atom.xml"
    rc = main(
        [
            str(d),
            "--title",
            "Test",
            "--link",
            "https://example.com/",
            "--format",
            "atom",
            "--out",
            str(out),
        ]
    )
    assert rc == 0
    root = ET.fromstring(out.read_text())
    assert root.tag == "{http://www.w3.org/2005/Atom}feed"


def test_cli_format_both_writes_two_files(tmp_path):
    d = _fixture_dir(tmp_path)
    base = tmp_path / "feed"
    rc = main(
        [
            str(d),
            "--title",
            "T",
            "--link",
            "https://example.com/",
            "--format",
            "both",
            "--out",
            str(base),
        ]
    )
    assert rc == 0
    assert (tmp_path / "feed.rss.xml").exists()
    assert (tmp_path / "feed.atom.xml").exists()


def test_cli_limit(tmp_path):
    d = _fixture_dir(tmp_path)
    out = tmp_path / "feed.xml"
    rc = main(
        [
            str(d),
            "--title",
            "T",
            "--link",
            "https://example.com/",
            "--limit",
            "1",
            "--out",
            str(out),
        ]
    )
    assert rc == 0
    root = ET.fromstring(out.read_text())
    assert len(root.findall("channel/item")) == 1


def test_cli_no_posts_returns_1(tmp_path):
    d = tmp_path / "posts"
    d.mkdir()
    rc = main(
        [
            str(d),
            "--title",
            "T",
            "--link",
            "https://example.com/",
        ]
    )
    assert rc == 1


def test_cli_bad_dir_returns_2(tmp_path):
    rc = main(
        [
            str(tmp_path / "nonexistent"),
            "--title",
            "T",
            "--link",
            "https://example.com/",
        ]
    )
    assert rc == 2


def test_cli_bad_frontmatter_returns_2(tmp_path):
    d = tmp_path / "posts"
    d.mkdir()
    (d / "bad.md").write_text("---\ndate: 2026-04-10\n---\nMissing title")
    rc = main(
        [
            str(d),
            "--title",
            "T",
            "--link",
            "https://example.com/",
        ]
    )
    assert rc == 2
