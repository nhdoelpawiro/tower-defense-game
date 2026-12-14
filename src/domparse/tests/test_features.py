import pathlib
import sys
import warnings

# make `import domparse` work when run from inside the package folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import domparse  # noqa: E402
from domparse.paint import ImageItem, RoundRect, TextItem  # noqa: E402

RESET = "body { margin: 0 } * { font-size: 10px }"


def _layout(html: str, css: str = "", size=(800, 600)):
    doc = domparse.parse(html, RESET + css, viewport=size)
    return doc, domparse.layout(doc, *size)


def _box(root, el):
    return next(b for b in root.iter() if b.element is el)


def _silent(html: str, css: str) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error", domparse.DomParseWarning)
        domparse.parse(html, css)


# --- CSS variables -----------------------------------------------------------
def test_variables_inherit_fall_back_and_work_in_shorthands():
    doc = domparse.parse(
        '<div class="a"><p>x</p><span style="--ink: blue; color: var(--ink)">y</span></div>',
        ":root { --ink: #fff; --line: 2px solid var(--ink) }"
        ".a { color: var(--ink); border: var(--line); width: var(--missing, 40px) }",
    )
    a = doc.query(".a")
    assert a.style["color"] == "#fff" and a.style["width"] == "40px"
    assert a.style["border-top-width"] == "2px" and a.style["border-left-color"] == "#fff"
    assert doc.query("p").style["color"] == "#fff"  # inherited
    assert doc.query("span").style["color"] == "blue"  # overridden locally


def test_undefined_variable_drops_the_declaration():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = domparse.parse("<p>x</p>", "p { color: red; color: var(--nope) }")
    assert doc.query("p").style["color"] == "red"
    assert any("var(--nope) is not defined" in str(w.message) for w in caught)


def test_variable_loop_is_reported():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        domparse.parse("<p>x</p>", "p { --a: var(--b); --b: var(--a); color: var(--a) }")
    assert any("loop" in str(w.message) for w in caught)


# --- math functions --------------------------------------------------------
def test_calc_min_max_clamp():
    doc, root = _layout(
        '<div class="a"></div><div class="b"></div><p class="c">t</p>',
        ".a { width: min(100% - 72px, 1440px); height: calc(2 * (5px + 1em)) }"
        ".b { width: max(10px, 50%); height: clamp(1px, 50vh, 20px) }"
        ".c { font-size: clamp(42px, 6vw, 76px) }",
    )
    a, b = _box(root, doc.query(".a")), _box(root, doc.query(".b"))
    assert (a.w, a.h) == (728, 30)
    assert (b.w, b.h) == (400, 20)
    assert doc.query(".c").style["font-size"] == "48px"  # 6vw of 800


# --- grid, flex text, min-height --------------------------------------------
def test_grid_stacks_with_gap_and_place_items_centers():
    doc, root = _layout(
        '<div class="g"><i>1</i><i>2</i></div><div class="c">D</div>',
        ".g { display: grid; gap: 9px } i { display: block; height: 10px }"
        ".c { display: grid; place-items: center; width: 40px; height: 40px }",
    )
    first, second = (_box(root, el) for el in doc.query_all("i"))
    assert second.y - (first.y + first.h) == 9 and first.w == 800
    frag = next(f for b in root.iter() for f in b.fragments if f.text == "D")
    c = _box(root, doc.query(".c"))  # 40x40 at y=29, below the 10+9+10 grid
    assert abs(frag.x + frag.w / 2 - 20) <= 1 and abs(frag.y + frag.h / 2 - (c.y + 20)) <= 1


def test_text_directly_in_flex_container_is_laid_out_and_clickable():
    doc, root = _layout('<button onclick="go" style="display: flex; width: 100px;'
                        ' height: 40px; align-items: center; justify-content: center">×</button>')
    frag = next(f for b in root.iter() for f in b.fragments)
    assert frag.text == "×" and 40 < frag.x < 60 and 10 < frag.y < 25
    clicked = []
    domparse.dispatch_click(root, frag.x + 1, frag.y + 1, {"go": clicked.append})
    assert clicked == [doc.query("button")]


def test_min_height_flex_row_centers_items():
    doc, root = _layout('<div style="display: flex; min-height: 44px; align-items: center">'
                        '<span>x</span></div>')
    assert _box(root, doc.query("span")).y == 16  # (44 - 12px line) / 2


# --- painting --------------------------------------------------------------
def test_border_radius_paints_round_rects_and_to_tuples_still_flat():
    html = '<div style="width: 40px; height: 20px; background: red; border: 2px solid blue;' \
           ' border-radius: 50%"></div>'
    items = domparse.render_items(html, RESET)
    fill, outline = [i for i in items if isinstance(i, RoundRect)]
    assert fill.radius == 12 and fill.width == 0 and outline.width == 2  # 50% of 24
    assert all(len(t) == 5 for t in domparse.render(html, RESET))


def test_text_transform_and_letter_spacing():
    items = domparse.render_items(
        '<p style="text-transform: uppercase; letter-spacing: 2px">ab cd</p>'
        '<p style="text-transform: capitalize">ab cd</p>', RESET)
    texts = [i for i in items if isinstance(i, TextItem)]
    assert [t.text for t in texts] == ["AB CD", "Ab Cd"]
    assert texts[0].letter_spacing == 2 and texts[1].letter_spacing == 0


def test_img_is_painted_with_its_size_and_fit():
    items = domparse.render_items(
        '<img src="a.svg" width="22" height="10"><img src="b.png" style="width: 5px;'
        ' height: 6px; object-fit: cover">', RESET)
    imgs = [i for i in items if isinstance(i, ImageItem)]
    assert [(i.src, i.w, i.h, i.fit) for i in imgs] == [
        ("a.svg", 22, 10, "fill"), ("b.png", 5, 6, "cover")]


# --- interactivity ----------------------------------------------------------
def test_hover_and_restyle_after_dom_changes():
    doc, root = _layout('<button class="b">go</button><p class="t" hidden>x</p>',
                        ".b:hover { color: red } .b.on { color: blue }")
    frag = next(f for b in root.iter() for f in b.fragments)
    assert domparse.update_hover(doc, root, frag.x + 1, frag.y + 1)
    domparse.restyle(doc)
    assert doc.query(".b").style["color"] == "red"
    assert not domparse.update_hover(doc, root, frag.x + 2, frag.y + 1)  # unchanged
    domparse.update_hover(doc, root, 700, 500)
    doc.query(".b").add_class("on")
    doc.query(".t").attrs.pop("hidden")
    doc.query(".t").set_text("shown")
    domparse.restyle(doc)
    assert doc.query(".b").style["color"] == "blue"
    assert doc.query(".t").style["display"] == "block"
    assert doc.query(".t").text_content() == "shown"


def test_cursor_at():
    doc, root = _layout('<button style="cursor: pointer">go</button>')
    frag = next(f for b in root.iter() for f in b.fragments)
    assert domparse.cursor_at(root, frag.x + 1, frag.y + 1) == "pointer"
    assert domparse.cursor_at(root, 700, 500) == "auto"


def test_inline_margin_is_reported_but_flex_items_are_fine():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        domparse.parse('<p>a <span style="margin-left: 20px">b</span></p>'
                       '<div style="display: flex"><span style="margin-left: 4px">c</span></div>')
    msgs = [str(w.message) for w in caught]
    assert len(msgs) == 1 and "margin-left on inline element <span>" in msgs[0]


def test_new_features_are_silent():
    _silent('<div class="a"><img src="x.png" width="2" height="2"></div>',
            ":root { --c: red } .a { display: grid; place-items: center; color: var(--c);"
            " width: min(50%, 10px); border-radius: 4px; text-transform: uppercase;"
            " letter-spacing: .1em; cursor: pointer } .a:hover { color: blue }"
            " img { object-fit: cover }")


def test_round_snaps_to_step():
    from domparse import calc
    sizes = {"80%": 819.2, "32px": 32.0}
    assert calc.evaluate("round(down, 80%, 32px)", sizes.get) == 800.0
    assert calc.evaluate("round(up, 80%, 32px)", sizes.get) == 832.0
    assert calc.evaluate("round(80%, 32px)", sizes.get) == 832.0  # nearest
    assert calc.evaluate("round(sideways, 80%, 32px)", sizes.get) is None
    assert calc.is_valid("calc(100% - round(down, 100% - 28%, 32px))")
