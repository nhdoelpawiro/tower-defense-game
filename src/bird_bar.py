"""The bottom screen of play.html: each bird type big, with its cost below it.

The cards are made from the bird types, so a new type in BIRD_TYPES shows up
here too, with its TEXTURE and COST.
"""
import os

from domparse.dom import Element

COIN_TEXTURE = "./assets/coin.png"


def buildBirdBar(page, birdTypes, pageDir):
    """Fill #bird-bar with a card per bird type: its picture, and below it a
    coin with the cost. `pageDir` is the HTML file's folder: <img src> is
    relative to it."""
    container = page.query("#bird-bar")
    container.children = []
    for index, birdType in enumerate(birdTypes):
        card = container.append(Element("div", {"id": f"bird-card-{index}", "class": "bird-card"}))
        card.append(Element("img", {
            "src": os.path.relpath(birdType.TEXTURE, pageDir),
            "width": "96",
            "height": "96",
        }))
        cost = card.append(Element("div", {"id": f"bird-cost-{index}", "class": "bird-cost"}))
        cost.append(Element("img", {
            "src": os.path.relpath(COIN_TEXTURE, pageDir),
            "width": "20",
            "height": "20",
        }))
        cost.append(Element("span")).set_text(str(birdType.COST))
    page.refresh()
