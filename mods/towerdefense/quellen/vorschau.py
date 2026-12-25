"""Setzt das Vorschaubild zusammen: die gezeichnete Burg, davor Figuren und Gegner.

Aufruf (macht bauen.sh): python3 vorschau.py ARBEITSORDNER ZIEL.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ordner, ziel = Path(sys.argv[1]), sys.argv[2]
bild = Image.open(ordner / "vorschau.ppm").convert("RGBA")
# Name, Mitte der Füße (x, y), Höhe im Bild, gespiegelt. Hinten zuerst.
for name, x, y, hoehe, spiegeln in [("Troll", 985, 840, 400, True), ("Magier_2", 395, 830, 300, False), ("Ork", 790, 868, 230, True), ("Ritter_3", 130, 875, 300, False),
                                    ("Schuetze_1", 270, 885, 270, False), ("Kobold", 640, 885, 150, True), ("Kobold", 1130, 888, 140, True)]:
    r = Image.open(ordner / "bilder" / f"{name}.png").convert("RGBA")
    r = r.resize((round(r.width * hoehe / r.height), hoehe), Image.LANCZOS)
    if spiegeln:
        r = r.transpose(Image.FLIP_LEFT_RIGHT)
    schatten = Image.new("RGBA", bild.size)
    ImageDraw.Draw(schatten).ellipse((x - r.width * .5, y - hoehe * .1, x + r.width * .5, y + hoehe * .04), fill=(0, 0, 0, 130))
    bild.alpha_composite(schatten.filter(ImageFilter.GaussianBlur(9)))
    bild.alpha_composite(r, (x - r.width // 2, y - hoehe))
bild.convert("RGB").save(ziel, optimize=True)
