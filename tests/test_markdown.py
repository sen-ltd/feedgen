from feedgen.markdown import render


def test_paragraph():
    assert render("Hello world") == "<p>Hello world</p>"


def test_two_paragraphs():
    out = render("One\n\nTwo")
    assert "<p>One</p>" in out
    assert "<p>Two</p>" in out


def test_bold():
    assert "<strong>loud</strong>" in render("say **loud** now")


def test_italic():
    assert "<em>soft</em>" in render("and *soft* too")


def test_code_span():
    assert "<code>x</code>" in render("use `x` here")


def test_link():
    out = render("see [docs](https://example.com)")
    assert '<a href="https://example.com">docs</a>' in out


def test_heading():
    assert render("# Title") == "<h1>Title</h1>"
    assert render("## Sub") == "<h2>Sub</h2>"


def test_bullet_list():
    out = render("- one\n- two")
    assert "<ul>" in out
    assert "<li>one</li>" in out
    assert "<li>two</li>" in out
    assert "</ul>" in out


def test_escapes_html():
    assert "&lt;script&gt;" in render("<script>")


def test_fenced_code_block():
    out = render("```\nprint('hi')\n```")
    assert "<pre><code>" in out
    assert "print(&#x27;hi&#x27;)" in out or "print('hi')" in out
