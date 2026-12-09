"""<link rel="stylesheet">, @import and document-order cascade."""
import pathlib
import sys
import warnings

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import domparse  # noqa: E402


def write(root: pathlib.Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def test_link_import_and_document_order(tmp_path):
    write(tmp_path, {
        "ui/index.html": '<link rel="stylesheet" href="css/main.css">'
                         "<style>.b { color: blue }</style>"
                         '<div class="a">x</div><div class="b">y</div>',
        "ui/css/main.css": "@import url('parts/colors.css');\n.a { width: 10px }",
        "ui/css/parts/colors.css": ".a { color: red } .b { color: red }",
    })
    doc = domparse.parse_file(tmp_path / "ui/index.html")
    a, b = doc.query(".a").style, doc.query(".b").style
    assert (a["color"], a["width"]) == ("red", "10px")
    assert b["color"] == "blue"  # <style> comes after the <link>


def test_later_link_wins_and_extra_css_wins_last(tmp_path):
    write(tmp_path, {"one.css": "p { color: red }", "two.css": "p { color: green }"})
    html = '<link rel="stylesheet" href="one.css"><p>x</p><link rel="stylesheet" href="two.css">'
    assert domparse.parse(html, base_path=tmp_path).query("p").style["color"] == "green"
    doc = domparse.parse(html, "p { color: blue }", base_path=tmp_path)
    assert doc.query("p").style["color"] == "blue"


def test_import_inside_style_tag_and_cycles(tmp_path):
    write(tmp_path, {"a.css": '@import "b.css"; p { width: 1px }',
                     "b.css": '@import "a.css"; p { height: 2px }'})
    doc = domparse.parse('<style>@import "a.css";</style><p>x</p>', base_path=tmp_path)
    assert (doc.query("p").style["width"], doc.query("p").style["height"]) == ("1px", "2px")


def test_skips_non_stylesheets_missing_and_remote(tmp_path):
    write(tmp_path, {"alt.css": "p { color: red }", "icon.css": "p { color: red }"})
    html = ('<link rel="alternate stylesheet" href="alt.css">'
            '<link rel="icon" href="icon.css">'
            '<link rel="stylesheet" href="missing.css">'
            '<link rel="stylesheet" href="https://example.com/x.css"><p>x</p>')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = domparse.parse(html, base_path=tmp_path)
    assert doc.query("p").style["color"] == "black"
    assert len(caught) == 2  # missing file + remote URL


def test_demo_page_loads_its_css():
    page = pathlib.Path(__file__).resolve().parents[1] / "demo_ui" / "index.html"
    doc = domparse.parse_file(page)
    assert doc.query(".gold").style["background-color"] == "#fab387"  # from theme.css
    assert doc.query("main").style["display"] == "flex"  # from style.css
