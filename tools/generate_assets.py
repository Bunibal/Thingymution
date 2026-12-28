"""Regenerate every file in resources/ (maps, sprites, cards, UI, music).

    python tools/generate_assets.py            # everything
    python tools/generate_assets.py --no-maps  # skip the slow big map
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "..", "resources")

import maps  # noqa: E402
import music  # noqa: E402
import ui  # noqa: E402
from sprites import ANIMALS  # noqa: E402


def save(img, name):
    img.save(os.path.join(OUT, name), optimize=True)
    print("wrote", name)


def main():
    os.makedirs(OUT, exist_ok=True)
    sprites = {name: draw() for name, draw in ANIMALS.items()}
    for name, img in sprites.items():
        save(img, name + ".png")
    for name, (title, cat, art) in ui.CARDS.items():
        save(ui.card(title, cat, art), name + ".png")
    save(ui.wood_button(200, 40), "buttons1.png")
    save(ui.wood_button(300, 60), "buttonbig.png")
    save(ui.turn_badge(), "zugbutton.png")
    save(ui.stone(), "Magic_button_grey.png")
    save(ui.side_bar(), "bar.png")
    save(ui.menu_background(sprites), "menubackground.png")
    # music.make_music(OUT)  # replaced by real CC0/OGA-BY tracks, see resources/MUSIC_CREDITS.txt
    # print("wrote music")
    if "--cards" in sys.argv:  # nur Tiere, Karten und Oberflaeche
        return
    if "--no-maps" not in sys.argv:
        maps.make_map(OUT, "maplvl1", 200, seed=3)
        maps.make_map(OUT, "maplvl2", 60, seed=7)
        print("wrote maps")


if __name__ == "__main__":
    main()
