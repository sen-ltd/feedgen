import pytest

from feedgen.frontmatter import FrontmatterError, parse, split_frontmatter


def test_split_no_frontmatter():
    fm, body = split_frontmatter("just a body\n")
    assert fm is None
    assert body == "just a body\n"


def test_split_basic():
    fm, body = split_frontmatter("---\ntitle: hi\n---\nbody\n")
    assert fm == "title: hi"
    assert body == "body\n"


def test_split_unterminated_raises():
    with pytest.raises(FrontmatterError):
        split_frontmatter("---\ntitle: hi\nno closing fence\n")


def test_parse_string_values():
    r = parse("---\ntitle: Hello\nslug: hello-world\n---\nhi")
    assert r.data == {"title": "Hello", "slug": "hello-world"}
    assert r.body == "hi"


def test_parse_quoted_string_with_colon():
    r = parse('---\ntitle: "Hello: World"\n---\n')
    assert r.data["title"] == "Hello: World"


def test_parse_bool_values():
    r = parse("---\ndraft: true\npublished: false\n---\n")
    assert r.data == {"draft": True, "published": False}


def test_parse_list_values():
    r = parse("---\ntags: [python, cli, rss]\n---\n")
    assert r.data["tags"] == ["python", "cli", "rss"]


def test_parse_quoted_list_item_with_comma():
    r = parse('---\ntags: ["hello, world", other]\n---\n')
    assert r.data["tags"] == ["hello, world", "other"]


def test_parse_empty_list():
    r = parse("---\ntags: []\n---\n")
    assert r.data["tags"] == []


def test_parse_int_value():
    r = parse("---\npriority: 5\n---\n")
    assert r.data["priority"] == 5


def test_parse_comments_are_skipped():
    r = parse("---\n# a comment\ntitle: X\n---\n")
    assert r.data == {"title": "X"}


def test_parse_missing_colon_raises():
    with pytest.raises(FrontmatterError):
        parse("---\ntitle\n---\n")


def test_parse_empty_key_raises():
    with pytest.raises(FrontmatterError):
        parse("---\n: value\n---\n")
