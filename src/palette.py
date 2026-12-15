"""The picker in play.html's side panel: labelled sections of image buttons.

It only shows what can be picked and which one is picked; what happens when
you click the field is up to editor.py. A pick is a (kind, index) pair such
as ("tile", 2) or ("bird", 0). Every button calls the "pickItem" handler and
carries data-kind and data-index; use pickOf(element) to read them.
"""
import os

from domparse.dom import Element

PER_ROW = 5  # 5 buttons of 36px with 10px gaps fit the side panel


def buildPicker(page, sections, pageDir):
    """Fill #picker. `sections` is a list of (kind, label, texturePaths);
    `pageDir` is the HTML file's folder: <img src> is relative to it."""
    container = page.query("#picker")
    container.children = []
    for kind, label, textures in sections:
        heading = container.append(Element("p", {"class": "side-label"}))
        heading.set_text(label)
        for start in range(0, len(textures), PER_ROW):
            row = container.append(Element("div", {"class": "pick-row"}))
            for index in range(start, min(start + PER_ROW, len(textures))):
                button = row.append(Element("button", {
                    "id": f"{kind}-{index}",
                    "class": "pick-choice",
                    "type": "button",
                    "onclick": "pickItem",
                    "data-kind": kind,
                    "data-index": str(index),
                    "aria-pressed": "false",
                }))
                button.append(Element("img", {
                    "src": os.path.relpath(textures[index], pageDir),
                    "width": "32",
                    "height": "32",
                }))
    page.refresh()


def pickOf(element):
    """The (kind, index) of a picker button."""
    return element.attrs["data-kind"], int(element.attrs["data-index"])


def showPicked(page, picked):
    """Highlight the button of `picked` ((kind, index), or None for nothing)."""
    for button in page.query_all(".pick-choice"):
        on = picked is not None and pickOf(button) == tuple(picked)
        button.attrs["aria-pressed"] = "true" if on else "false"
