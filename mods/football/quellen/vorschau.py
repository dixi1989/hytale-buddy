"""Setzt das Vorschaubild zusammen: das gezeichnete Stadion, davor Spieler, Ball und Pokal.

Aufruf (macht bauen.sh): python3 vorschau.py ARBEITSORDNER ZIEL.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ordner, ziel = Path(sys.argv[1]), sys.argv[2]
bild = Image.open(ordner / "vorschau.ppm").convert("RGBA")
# Name, Mitte der Füße (x, y), Höhe im Bild, gespiegelt. Hinten zuerst.
for name, x, y, hoehe, spiegeln in [("KeeperRed", 640, 800, 290, False), ("Red_B", 340, 860, 350, False), ("Red_C", 900, 860, 350, True), ("Red_A", 130, 885, 370, False), ("Cup_3", 1090, 885, 210, False), ("Ball", 610, 885, 130, False)]:
    r = Image.open(ordner / "bilder" / f"{name}.png").convert("RGBA")
    r = r.resize((round(r.width * hoehe / r.height), hoehe), Image.LANCZOS)
    if spiegeln:
        r = r.transpose(Image.FLIP_LEFT_RIGHT)
    schatten = Image.new("RGBA", bild.size)
    ImageDraw.Draw(schatten).ellipse((x - r.width * .5, y - 22, x + r.width * .5, y + 12), fill=(0, 0, 0, 130))
    bild.alpha_composite(schatten.filter(ImageFilter.GaussianBlur(9)))
    bild.alpha_composite(r, (x - r.width // 2, y - hoehe))
bild.convert("RGB").save(ziel, optimize=True)
