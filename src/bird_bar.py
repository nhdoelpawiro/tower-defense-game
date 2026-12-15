"""The bottom screen of play.html: each bird type big, with a number below it.

The number is how many birds of that type are on the field. The cards are
made from the bird types, so a new type in BIRD_TYPES shows up here too.
"""
import os

from domparse.dom import Element


def buildBirdBar(page, birdTypes, pageDir):
    """Fill #bird-bar with a card per bird type: its TEXTURE and a count.
    `pageDir` is the HTML file's folder: <img src> is relative to it."""
    container = page.query("#bird-bar")
    container.children = []
    for index, birdType in enumerate(birdTypes):
        card = container.append(Element("div", {"id": f"bird-card-{index}", "class": "bird-card"}))
        card.append(Element("img", {
            "src": os.path.relpath(birdType.TEXTURE, pageDir),
            "width": "96",
            "height": "96",
        }))
        count = card.append(Element("p", {"id": f"bird-count-{index}", "class": "bird-count"}))
        count.set_text("0")
    page.refresh()


def updateBirdBar(page, birdTypes, birds):
    """Show how many of each type are in `birds`. Only re-lays out the page
    when a number changed, so it is cheap to call every frame."""
    changed = False
    for index, birdType in enumerate(birdTypes):
        text = str(sum(1 for bird in birds if type(bird) is birdType))
        count = page.query(f"#bird-count-{index}")
        if count.text_content() != text:
            count.set_text(text)
            changed = True
    if changed:
        page.refresh()
