"""Draws the artwork for the "Hytale-Mods" entry in the Steam library into docs/steam/.

Run from the repository root: python3 werkzeuge/steambilder.py
Needs numpy, Pillow and Chromium (other path: CHROMIUM=/path/to/chromium).
"""
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from vorschau import zeichne

HAUPT = Path(__file__).resolve().parent.parent
ZIEL = HAUPT / "docs/steam"
CHROMIUM = os.environ.get("CHROMIUM", "/opt/pw-browsers/chromium")

STIL = f"""<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:Figtree;src:url({(HAUPT / 'docs/schrift/figtree-latin-wght-normal.woff2').as_uri()});font-weight:300 900}}
*{{margin:0;box-sizing:border-box}}html,body{{width:100vw;height:100vh;overflow:hidden;background:transparent}}
.b{{position:absolute;inset:0;background:url({(HAUPT / 'mods/rennstrecke/vorschau.png').as_uri()}) no-repeat}}
.v{{position:absolute;inset:0}}img{{position:absolute;filter:drop-shadow(0 10px 10px #0a0a1a88)}}
h1{{position:absolute;font:900 100px/.88 Figtree;letter-spacing:-.035em;color:#fff}}h1 b{{display:block;color:#ffc629}}
</style><body>"""

# Name: width, height, content
BILDER = {
    # Portrait format for the library
    "cover.jpg": (600, 900, """<div class="b" style="background-size:auto 640px;background-position:-250px 260px"></div>
        <div class="v" style="background:linear-gradient(#2b1d5c 29%,#2b1d5c00 58%,#2b1d5c00 80%,#120c2acc)"></div>
        <h1 style="left:40px;top:40px;font-size:142px">Hytale<b>Mods</b></h1>
        <img src="traktor.png" style="width:300px;left:-14px;top:478px"><img src="mech.png" style="width:340px;left:250px;top:300px">
        <img src="auto.png" style="width:500px;left:54px;top:572px">"""),
    # Landscape format for "Recent Games"
    "breit.jpg": (920, 430, """<div class="b" style="background-size:1000px auto;background-position:-20px -60px"></div>
        <div class="v" style="background:linear-gradient(90deg,#2b1d5c 26%,#2b1d5ccc 40%,#2b1d5c00 66%)"></div>
        <h1 style="left:40px;top:112px;font-size:118px">Hytale<b>Mods</b></h1>
        <img src="mech.png" style="width:280px;left:626px;top:18px"><img src="auto.png" style="width:400px;left:424px;top:170px">"""),
    # Background of the details page, Steam puts the logo on top at the bottom left
    "hintergrund.jpg": (1920, 620, """<div class="b" style="background-size:1920px auto;background-position:0 -190px"></div>
        <div class="v" style="background:linear-gradient(90deg,#2b1d5cee 12%,#2b1d5c00 52%)"></div>
        <img src="traktor.png" style="width:400px;left:850px;top:150px"><img src="mech.png" style="width:430px;left:1420px;top:26px">
        <img src="auto.png" style="width:640px;left:1010px;top:226px">"""),
    "logo.png": (640, 270, """<h1 style="left:14px;top:12px;font-size:140px;text-shadow:0 4px 14px #0a0a1a99">Hytale<b>Mods</b></h1>"""),
    "symbol.png": (256, 256, """<div class="v" style="border-radius:52px;background:#2b1d5c"></div>
        <div class="v" style="border-radius:52px;overflow:hidden"><img src="mech.png" style="width:350px;left:-44px;top:14px"></div>"""),
}


def main():
    ZIEL.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as ordner:
        ordner = Path(ordner)
        for name, mod, modell, blick in (("mech", "mech", "Mech", (-28, 12)), ("traktor", "kids-vehicles", "Traktor", (-35, 16)),
                                         ("auto", "kids-vehicles", "Sportwagen", (35, 18))):
            quelle = HAUPT / f"mods/{mod}/inhalt/Common/NPC/HytaleBuddy/{modell}"
            zeichne(quelle / "Model.blockymodel", quelle / "Texture.png", *blick, 900).save(ordner / f"{name}.png")
        for name, (breite, hoehe, inhalt) in BILDER.items():
            (ordner / "seite.html").write_text(STIL + inhalt, encoding="utf-8")
            subprocess.run([CHROMIUM, "--headless", "--no-sandbox", "--allow-file-access-from-files", "--hide-scrollbars",
                            "--default-background-color=00000000", f"--window-size={breite},{hoehe}",
                            f"--screenshot={ordner / 'bild.png'}", (ordner / "seite.html").as_uri()], check=True, capture_output=True)
            bild = Image.open(ordner / "bild.png")
            if name.endswith(".jpg"):
                bild.convert("RGB").save(ZIEL / name, quality=88)
            else:
                bild.save(ZIEL / name)
    print("Done:", ", ".join(BILDER))


if __name__ == "__main__":
    main()
