"""Setzt das Vorschaubild zusammen: die gezeichnete Arena, davor die vier Roboter, unten die zehn Abzeichen.

Aufruf (macht bauen.sh): python3 vorschau.py ARBEITSORDNER ZIEL.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ordner, ziel = Path(sys.argv[1]), sys.argv[2]
bild = Image.open(ordner / "vorschau.ppm").convert("RGBA")
# Name, Mitte der Füße (x, y), Höhe im Bild, gespiegelt. Hinten zuerst.
for name, x, y, hoehe, spiegeln in [("Titan", 600, 640, 400, False), ("Brocken", 935, 690, 260, True), ("Schuetze", 265, 690, 215, False),
                                    ("Krabbler", 430, 745, 90, False), ("Krabbler", 760, 755, 95, True)]:
    r = Image.open(ordner / "bilder" / f"{name}.png").convert("RGBA")
    r = r.resize((round(r.width * hoehe / r.height), hoehe), Image.LANCZOS)
    if spiegeln:
        r = r.transpose(Image.FLIP_LEFT_RIGHT)
    schatten = Image.new("RGBA", bild.size)
    ImageDraw.Draw(schatten).ellipse((x - r.width * .55, y - hoehe * .13, x + r.width * .55, y + hoehe * .04), fill=(0, 0, 0, 130))
    bild.alpha_composite(schatten.filter(ImageFilter.GaussianBlur(9)))
    bild.alpha_composite(r, (x - r.width // 2, y - hoehe))
leiste = Image.new("RGBA", bild.size)
ImageDraw.Draw(leiste).rectangle((0, 776, 1200, 900), fill=(20, 24, 34, 215))
bild.alpha_composite(leiste)
for i in range(10):
    a = Image.open(ordner / "bilder" / f"Abzeichen_{i + 1:02}.png").convert("RGBA").resize((88, 110), Image.LANCZOS)
    bild.alpha_composite(a, (60 + i * 110, 783))
bild.convert("RGB").save(ziel, optimize=True)
