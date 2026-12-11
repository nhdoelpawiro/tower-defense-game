import pathlib
import sys
import warnings

# make `import domparse` work when run from inside the package folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import domparse  # noqa: E402


def _warnings(html: str, css: str = "") -> list[str]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        domparse.parse(html, css)
    return [str(w.message) for w in caught if w.category is domparse.DomParseWarning]


def _raises(fn, exc_type, *needles):
    try:
        fn()
    except exc_type as exc:
        for needle in needles:
            assert needle in str(exc), (needle, str(exc))
        return
    raise AssertionError(f"{exc_type.__name__} not raised")


def test_supported_input_is_silent():
    html = '<div class="a" style="width: 50%; color: #fff">x<span>y</span></div><p>z</p>'
    css = (".a { display: flex; margin: 0 auto; border: 1px solid rgba(0,0,0,.5);"
           " font-weight: 850; flex: 1; background: red } p:first-child { opacity: .5 }")
    assert _warnings(html, css) == []


def test_unsupported_css_is_reported_with_context():
    msgs = _warnings("<p class=a>x</p>", """
        .a { display: table; box-shadow: 0 1px red; color: var(--nope); width: calc(5foo) }
        .b:focus { color: red }
        .c { grid-template-columns: 1fr 1fr; border-radius: 1px 2px }
        @media (max-width: 9px) { .c { color: red } }
    """)
    text = "\n".join(msgs)
    for needle in ("display: table  (in .a)", "box-shadow", "var(--nope) is not defined",
                   "width: calc(5foo)", ":focus", "single-column", "one radius", "@media"):
        assert needle in text, needle


def test_unusable_declarations_are_dropped_so_fallbacks_win():
    doc = domparse.parse("<div>x</div>", "div { min-height: 720px; min-height: 100svh;"
                         " display: block; display: table }")
    div = doc.query("div")
    assert div.style["min-height"] == "720px"
    assert div.style["display"] == "block"


def test_gradient_background_keeps_plain_color_or_is_dropped():
    doc = domparse.parse('<a class="x">1</a><a class="y">2</a>',
                         ".x { background: blue; background: linear-gradient(red, blue) }"
                         ".y { background: url(a.png) green }")
    assert doc.query(".x").style["background-color"] == "blue"
    assert doc.query(".y").style["background-color"] == "green"


def test_missing_colon_is_reported():
    assert any("missing `:`" in m for m in _warnings("<p>x</p>", "p { color red }"))


def test_html_problems_have_line_numbers():
    msgs = _warnings("<div>\n<span>a\n</div>\n</b>\n<buton>x</buton>\n<svg><path/></svg>\n"
                     '<p onmouseover="x()">y</p>\n<section>')
    text = "\n".join(msgs)
    for needle in ("<span> (line 2) is never closed, </div> (line 3)",
                   "</b> (line 4) has no matching", "unknown tag <buton> (line 5)",
                   "<svg> (line 6)", "only onclick", "<section> (line 8) is never closed"):
        assert needle in text, needle
    assert "<path>" not in text  # svg internals are covered by the one <svg> warning


def test_hidden_dialog_and_svg_are_not_laid_out():
    doc = domparse.parse('<p hidden>a</p><dialog>b</dialog><dialog open>c</dialog><svg></svg>')
    shown = [e.tag for e in doc.body.element_children if e.style["display"] != "none"]
    assert shown == ["dialog"] and doc.query("dialog[open]").style["display"] == "block"


def test_broken_css_raises():
    _raises(lambda: domparse.parse("<p>x</p>", "p { color: red"),
            domparse.DomParseError, "never closed", "p {")
    _raises(lambda: domparse.parse("<p>x</p>", "p { color: red } } a { color: blue }"),
            domparse.DomParseError, "`}`")


def test_strict_mode_turns_warnings_into_errors():
    _raises(lambda: domparse.parse("<p>x</p>", "p { display: table }", strict=True),
            domparse.DomParseWarning, "display: table")
    domparse.parse("<p>x</p>", "p { display: flex }", strict=True)


def test_javascript_onclick_is_an_error():
    doc = domparse.parse('<p>\n<button onclick="start()">go</button>')
    _raises(lambda: domparse.check_handlers(doc, {"start": print}),
            domparse.DomParseError, "start()", "line 2", "Python handler")


def test_warnings_print_as_one_plain_line():
    import io
    out = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("always")
        warnings.showwarning = lambda m, c, f, n, file=None, line=None: out.write(
            warnings.formatwarning(m, c, f, n, line))
        domparse.parse("<p>x</p>", "p { display: table }")
        warnings.warn("other", UserWarning)
    lines = out.getvalue().splitlines()
    assert lines[0] == ("domparse: unsupported or invalid value, declaration ignored: "
                        "display: table  (in p) — use block, inline, inline-block, flex, "
                        "inline-flex, grid or none")
    assert "UserWarning: other" in lines[1]  # other warnings keep the normal format
