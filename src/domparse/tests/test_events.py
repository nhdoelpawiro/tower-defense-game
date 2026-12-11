import pathlib
import sys

# make `import domparse` work when run from inside the package folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import domparse  # noqa: E402

RESET = "body { margin: 0 } * { font-size: 16px }"


def _setup(html: str, css: str = ""):
    doc = domparse.parse(html, RESET + css)
    calls: list[str] = []
    handlers = {
        "start": lambda el: calls.append("start:" + el.attrs.get("data-level", "")),
        "quit": lambda el: calls.append("quit"),
    }
    return doc, domparse.layout(doc, 800, 600), handlers, calls


def test_inline_button_text_is_clickable():
    doc, root, handlers, calls = _setup('<button onclick="start">Start</button>')
    assert domparse.dispatch_click(root, 5, 5, handlers)
    assert calls == ["start:"]


def test_click_outside_does_nothing():
    doc, root, handlers, calls = _setup('<button onclick="start">Start</button>')
    assert not domparse.dispatch_click(root, 700, 500, handlers)
    assert calls == []


def test_block_button_whole_box_and_bubbling_from_child():
    doc, root, handlers, calls = _setup(
        '<button onclick="start" data-level="2"><span>Go</span></button>',
        "button { display: block; width: 200px; height: 50px }",
    )
    assert domparse.dispatch_click(root, 150, 40, handlers)  # empty part of the box
    assert domparse.dispatch_click(root, 3, 3, handlers)     # on the inner <span>
    assert calls == ["start:2", "start:2"]


def test_disabled_swallows_click():
    doc, root, handlers, calls = _setup(
        '<div onclick="quit"><button disabled onclick="start">x</button></div>'
    )
    assert not domparse.dispatch_click(root, 3, 3, handlers)
    assert calls == []


def test_topmost_element_wins():
    doc, root, handlers, calls = _setup(
        '<div onclick="start" style="height: 100px"></div>'
        '<div onclick="quit" style="position: absolute; top: 0; left: 0;'
        ' width: 50px; height: 50px"></div>'
    )
    domparse.dispatch_click(root, 10, 10, handlers)
    domparse.dispatch_click(root, 100, 10, handlers)
    assert calls == ["quit", "start:"]


def test_hidden_elements_are_not_hit():
    doc, root, handlers, calls = _setup(
        '<div onclick="start" style="height: 50px; visibility: hidden"></div>'
    )
    assert domparse.hit_test(root, 10, 10) is not doc.query("div")
    assert not domparse.dispatch_click(root, 10, 10, handlers)


def test_check_handlers_reports_missing_names():
    doc = domparse.parse('<button onclick="start">a</button><a onclick="nope">b</a>')
    domparse.check_handlers(doc, {"start": print, "nope": print})
    try:
        domparse.check_handlers(doc, {"start": print})
        raise AssertionError("missing handler should raise")
    except ValueError as e:
        assert "nope" in str(e)
