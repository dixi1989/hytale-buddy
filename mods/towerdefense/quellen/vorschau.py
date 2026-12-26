"""Setzt das Vorschaubild zusammen: links die Burg, rechts die Schattenburg in der Dämmerung, davor Figuren und Gegner.

Aufruf (macht bauen.sh): python3 vorschau.py ARBEITSORDNER ZIEL.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ordner, ziel = Path(sys.argv[1]), sys.argv[2]
bild = Image.open(ordner / "vorschau.ppm").convert("RGB")
tag = Image.open(ordner / "vorschau_dunkel.ppm").convert("RGB")
# Aus dem Tag wird Dämmerung: alles dunkler und blauer, nur was leuchtet, bleibt hell und bekommt einen Schein.
nacht = ImageChops.multiply(tag, Image.new("RGB", tag.size, (120, 112, 165)))
hell = tag.convert("HSV").split(); leuchtet = ImageChops.darker(hell[1].point(lambda v: 255 if v > 60 else 0), hell[2].point(lambda v: 255 if v > 224 else 0))
nacht.paste(tag, mask=leuchtet)
schein = Image.composite(tag, Image.new("RGB", tag.size), leuchtet).filter(ImageFilter.GaussianBlur(14)); nacht = ImageChops.screen(nacht, schein)
b, h = bild.size; oben, unten = 660, 520            # hier verläuft die schräge Grenze zwischen beiden Karten
maske = Image.new("L", bild.size); ImageDraw.Draw(maske).polygon([(oben, 0), (b, 0), (b, h), (unten, h)], fill=255)
bild.paste(nacht, mask=maske); ImageDraw.Draw(bild).line([(oben, 0), (unten, h)], fill=(255, 244, 214), width=8)
bild = bild.convert("RGBA")
# Name, Mitte der Füße (x, y), Höhe im Bild, gespiegelt. Hinten zuerst.
for name, x, y, hoehe, spiegeln in [("Schattendrache", 990, 400, 300, True), ("Fledermaus", 740, 330, 100, True), ("Troll", 1010, 850, 370, True), ("Zentaur_2", 390, 790, 270, False), ("Golem", 800, 850, 220, True),
                                    ("Drache_2", 225, 805, 210, False), ("Ritter_3", 110, 885, 270, False), ("Zwerg_3", 330, 890, 210, False), ("Schuetze_3", 470, 890, 240, False), ("Wolf", 660, 890, 120, True), ("Kobold", 1140, 890, 130, True)]:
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
