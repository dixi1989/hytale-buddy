"""Setzt das Vorschaubild zusammen: die gezeichnete Burg, davor Figuren und Gegner.

Aufruf (macht bauen.sh): python3 vorschau.py ARBEITSORDNER ZIEL.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ordner, ziel = Path(sys.argv[1]), sys.argv[2]
bild = Image.open(ordner / "vorschau.ppm").convert("RGBA")
# Name, Mitte der Füße (x, y), Höhe im Bild, gespiegelt. Hinten zuerst.
for name, x, y, hoehe, spiegeln in [("Schattendrache", 930, 420, 340, True), ("Fledermaus", 640, 400, 110, True), ("Troll", 1010, 850, 370, True), ("Zentaur_2", 420, 800, 300, False), ("Golem", 790, 850, 230, True),
                                    ("Drache_2", 225, 805, 210, False), ("Ritter_3", 110, 885, 270, False), ("Zwerg_3", 330, 890, 210, False), ("Schuetze_3", 520, 890, 250, False), ("Wolf", 690, 890, 120, True), ("Kobold", 1140, 890, 130, True)]:
    r = Image.open(ordner / "bilder" / f"{name}.png").convert("RGBA")
    r = r.resize((round(r.width * hoehe / r.height), hoehe), Image.LANCZOS)
    if spiegeln:
        r = r.transpose(Image.FLIP_LEFT_RIGHT)
    schatten = Image.new("RGBA", bild.size)
    ImageDraw.Draw(schatten).ellipse((x - r.width * .5, y - hoehe * .1, x + r.width * .5, y + hoehe * .04), fill=(0, 0, 0, 130))
    if name not in ("Schattendrache", "Fledermaus"):
        bild.alpha_composite(schatten.filter(ImageFilter.GaussianBlur(9)))
    bild.alpha_composite(r, (x - r.width // 2, y - hoehe))
bild.convert("RGB").save(ziel, optimize=True)
