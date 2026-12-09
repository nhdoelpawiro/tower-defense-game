"""Text layout tests. They use the default ApproxMeasurer: every character
is 0.5em wide (bold x1.1), glyphs are 1em tall and line-height is 1.2em,
so at 16px a character is 8px wide and a line is 19.2px tall."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import domparse  # noqa: E402
from domparse import TextItem  # noqa: E402

RESET = "body { margin: 0 } p { margin: 0 } "


def texts(html, css="", width=800, height=600):
    items = domparse.render_items(html, RESET + css, width, height)
    return [(t.text, t.x, t.y) for t in items if isinstance(t, TextItem)]


def rects(html, css="", width=800, height=600):
    return [r[:4] for r in domparse.render(html, RESET + css, width, height)]


def test_word_wrap():
    assert texts("<div>Hello world</div>", "div { width: 60px }") == [
        ("Hello", 0, 2), ("world", 0, 21)]


def test_inline_elements_keep_their_style():
    items = domparse.render_items("<p>Hi <b>there</b> you</p>", RESET)
    text = [t for t in items if isinstance(t, TextItem)]
    assert [(t.text, t.x) for t in text] == [("Hi ", 0), ("there", 24), (" you", 68)]
    assert text[1].font.bold and not text[0].font.bold


def test_text_align_and_br():
    assert texts('<div style="text-align: center">ab<br>abcd</div>', "", 100) == [
        ("ab", 42, 2), ("abcd", 34, 21)]


def test_whitespace_collapses_and_blank_runs_take_no_space():
    assert texts("<div>\n   a \n\n  b  </div>\n  <div>c</div>") == [
        ("a b", 0, 2), ("c", 0, 21)]


def test_text_gives_auto_height():
    assert rects('<div class="a">x</div><div class="b"></div>',
                 ".a { background: red } .b { height: 10px; background: blue }") == [
        (0, 0, 800, 19), (0, 19, 800, 10)]


def test_color_line_height_and_font_size():
    items = domparse.render_items(
        "<p>x</p>", RESET + "p { color: #0f08; font-size: 20px; line-height: 2 }")
    (item,) = [t for t in items if isinstance(t, TextItem)]
    assert item.color == (0, 255, 0, 136)
    assert (item.font.size, item.y) == (20.0, 10)  # (40 - 20) / 2


def test_flex_item_shrinks_to_text():
    assert rects('<div class="row"><div class="btn">Play</div></div>',
                 ".row { display: flex } .btn { padding: 0 4px; background: red }") == [
        (0, 0, 40, 19)]


def test_absolute_shrinks_to_text():
    assert rects('<div class="tip">Hi</div>',
                 ".tip { position: absolute; left: 10px; top: 5px; background: red }") == [
        (10, 5, 16, 19)]


def test_inline_background():
    assert rects('<p>a <span style="background: yellow">bc</span></p>') == [(16, 2, 16, 16)]


def test_pre_and_nowrap():
    assert texts("<pre>a  b\nc</pre>") == [("a  b", 0, 2), ("c", 0, 21)]
    assert texts('<div style="width: 20px; white-space: nowrap">aaa bbb</div>') == [
        ("aaa bbb", 0, 2)]


def test_hidden_text_is_skipped():
    assert texts('<p>a<span style="visibility: hidden">b</span></p>') == [("a", 0, 2)]


def test_pygame_backend():
    try:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        import pygame
        from domparse.pygame_backend import PygameFonts, draw
    except ImportError:
        return  # pygame not installed
    fonts = PygameFonts()
    items = domparse.render_items("<p>Hello pygame</p>", RESET, 400, 100, measurer=fonts)
    (item,) = [t for t in items if isinstance(t, TextItem)]
    assert fonts.text_width("Hello pygame", item.font) > 0
    surface = pygame.Surface((400, 100))
    draw(surface, items, fonts)
    assert surface.get_bounding_rect().width > 0  # something was drawn


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("all tests passed")
