import pathlib
import sys

# make `import domparse` work when run from inside the package folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import domparse  # noqa: E402

RESET = "body { margin: 0 }"


# --- DOM ------------------------------------------------------------------
def test_tree_with_implicit_closes_and_skeleton():
    doc = domparse.parse_html("<p>a<p>b<ul><li>x<li>y</ul><br><img src=a.png>")
    assert doc.document_element.tag == "html"
    assert [c.tag for c in doc.body.element_children] == ["p", "p", "ul", "br", "img"]
    assert [li.text_content() for li in doc.query_all("ul > li")] == ["x", "y"]
    assert doc.query("img").attrs["src"] == "a.png"


def test_stray_end_tags_and_entities():
    doc = domparse.parse_html("<div id=a>1 &amp; 2</span></div>")
    assert doc.get_element_by_id("a").text_content() == "1 & 2"


# --- selectors and cascade -------------------------------------------------
def test_selectors():
    doc = domparse.parse_html(
        '<div id="a" class="x"><span class="y">1</span><b>2</b><i data-k="v-w">3</i></div>'
    )
    assert [e.tag for e in doc.query_all("#a > .y + b ~ i")] == ["i"]
    assert [e.tag for e in doc.query_all("div :first-child, [data-k|=v]")] == ["span", "i"]
    try:
        doc.query_all("div:focus")
        raise AssertionError("unsupported pseudo-class should raise")
    except ValueError:
        pass
    assert doc.query("span:last-child") is None


def test_unsupported_selector_drops_rule_only():
    doc = domparse.parse("<p>x</p>", "p::before { color: red } p { color: blue }")
    assert doc.query("p").style["color"] == "blue"


def test_specificity_order_important_and_inline():
    doc = domparse.parse(
        '<div id="a" class="x"><span class="y" style="width: 5px">t</span></div>',
        "div span { color: red; width: 1px } #a .y { color: blue }"
        " span { background: green !important } .y { background: red }",
    )
    span = doc.query("span")
    assert span.style["color"] == "blue"
    assert span.style["width"] == "5px"
    assert span.style["background-color"] == "green"


def test_inheritance_and_font_size():
    doc = domparse.parse(
        '<div><p><span>t</span></p></div>',
        "html { font-size: 20px } div { color: red; font-size: 2em; width: 10px }"
        " span { font-size: 1.5rem; color: inherit }",
    )
    span = doc.query("span")
    assert span.style["color"] == "red"
    assert span.style["font-size"] == "30px"
    assert "width" not in span.style  # width is not inherited


def test_style_tag_and_shorthands():
    doc = domparse.parse(
        "<style>/* c */ @import 'x.css'; .b { margin: 1px 2px; border: 3px solid #0f0 }"
        "@media screen { .b { margin: 9px } }</style><div class=b></div>"
    )
    s = doc.query(".b").style
    assert (s["margin-top"], s["margin-right"], s["margin-bottom"], s["margin-left"]) == (
        "1px", "2px", "1px", "2px")
    assert s["border-left-style"] == "solid" and s["border-left-color"] == "#0f0"


def test_colors():
    pc = domparse.parse_color
    assert pc("#f00") == (255, 0, 0, 255)
    assert pc("#00ff0080") == (0, 255, 0, 128)
    assert pc("rgba(10, 20, 30, 0.5)") == (10, 20, 30, 128)
    assert pc("rgb(10 20 30 / 50%)") == (10, 20, 30, 128)
    assert pc("hsl(120, 100%, 50%)") == (0, 255, 0, 255)
    assert pc("transparent") == (0, 0, 0, 0)
    assert pc("nonsense") is None


# --- layout / tuples ---------------------------------------------------------
def test_block_flow():
    rects = domparse.render(
        '<div class="a"></div><div class="b"></div>',
        RESET + ".a { height: 50px; background: red } "
        ".b { height: 10%; margin: 5px; padding: 5px; background: blue }",
        800, 600,
    )
    assert rects == [(0, 0, 800, 50, (255, 0, 0, 255)), (5, 55, 790, 10, (0, 0, 255, 255))]


def test_margin_auto_box_sizing_and_borders():
    rects = domparse.render(
        '<div></div>',
        RESET + "div { width: 100px; height: 40px; margin: 0 auto; box-sizing: border-box;"
        " border: 2px solid black; background: white }",
        300, 100,
    )
    assert rects[0] == (100, 0, 100, 40, (255, 255, 255, 255))
    assert (100, 0, 100, 2, (0, 0, 0, 255)) in rects  # top border


def test_absolute_relative_and_opacity():
    rects = domparse.render(
        '<div class="p"><div class="c"></div></div>',
        RESET + ".p { position: relative; top: 10px; height: 100px; background: red;"
        " opacity: 0.5 } .c { position: absolute; right: 10px; bottom: 10px;"
        " width: 20px; height: 20px; background: blue }",
        200, 200,
    )
    assert rects == [(0, 10, 200, 100, (255, 0, 0, 128)), (170, 80, 20, 20, (0, 0, 255, 128))]


def test_flex_row_grow_gap_and_center():
    rects = domparse.render(
        '<div class="row"><i class="a"></i><i class="b"></i><i class="c"></i></div>',
        RESET + ".row { display: flex; height: 100px; gap: 10px; align-items: center }"
        " i { display: block; height: 20px; background: red }"
        " .a { width: 100px } .b { flex: 1 } .c { width: 50px; align-self: stretch; height: auto }",
        400, 600,
    )
    assert [r[:4] for r in rects] == [(0, 40, 100, 20), (110, 40, 230, 20), (350, 0, 50, 100)]


def test_flex_column_full_height():
    rects = domparse.render(
        "<header></header><main></main>",
        "html, body { height: 100%; margin: 0 } body { display: flex; flex-direction: column }"
        " header { height: 50px; background: red } main { flex: 1; background: blue }",
        320, 240,
    )
    assert [r[:4] for r in rects] == [(0, 0, 320, 50), (0, 50, 320, 190)]


def test_display_none_and_visibility():
    rects = domparse.render(
        '<div class="n"></div><div class="h"></div><div class="v"></div>',
        RESET + "div { height: 10px; background: red } .n { display: none }"
        " .h { visibility: hidden }",
        100, 100,
    )
    assert [r[:4] for r in rects] == [(0, 10, 100, 10)]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all tests passed")
