"""Erzeugt die Mod "TowerDefense" (Figuren, Gegner, Blöcke, Klänge, Menü, Programm) in mods/towerdefense/inhalt, außer den Weltdateien.

Aufruf: python3 gen.py. Alles zusammen, auch die Welt, baut bauen.sh.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Modellraum der Figuren: Y oben, vorne = +Z, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte.
Preise, Schaden und Wellen stehen in java/hytalebuddy/towerdefense/Figur.java und Wellen.java, Leben und Tempo der Gegner hier unter GEGNER.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / "inhalt"; VER = "1.2.0"
sys.path.insert(0, str(MOD.parent.parent / "werkzeuge"))
from vorschau import zeichne
WELT = "HytaleBuddy_TowerDefense"; DUNKEL_WELT = WELT + "_Dark"; G = 80
# Eine schon besuchte Welt bekommt nie neue Blöcke. Ändert sich eine Welt, braucht sie hier einen neuen Schlüssel, der mit dem Ordnernamen anfängt.
SCHLUESSEL = {WELT: WELT + "_V2", DUNKEL_WELT: DUNKEL_WELT}
for teil in ("Common", "hytalebuddy", "Server/Item", "Server/NPC", "Server/Models", "Server/Audio", "Server/Languages", "Server/ProjectileConfigs", "Server/Entity", "Server/Particles"):
    shutil.rmtree(R / teil, ignore_errors=True)      # die Weltdateien unter Server/Instances bleiben stehen


def out(p, o):
    p = R / p; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(o if isinstance(o, str) else json.dumps(o, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def png(p, im):
    p = R / "Common" / p; p.parent.mkdir(parents=True, exist_ok=True); im.save(p)


V = lambda x, y, z: {"x": round(x, 4), "y": round(y, 4), "z": round(z, 4)}
P = lambda x, y, z: {"X": x, "Y": y, "Z": z}
Q = {"x": 0, "y": 0, "z": 0, "w": 1}
def rot(x=0, z=0):       # Drehung in Grad, zuerst um X, dann um Z
    a, c = math.radians(x) / 2, math.radians(z) / 2
    return {"x": round(math.cos(c) * math.sin(a), 5), "y": round(math.sin(c) * math.sin(a), 5), "z": round(math.sin(c) * math.cos(a), 5), "w": round(math.cos(c) * math.cos(a), 5)}


# ---------------------------------------------------------------- Textur und Modellbau
HAUT = (232, 184, 144); STAHL = (170, 180, 194); DUNKEL = (62, 66, 78); LEDER = (120, 78, 46); HOLZ = (146, 98, 56); GOLD = (250, 200, 60); SCHWARZ = (26, 26, 32); WEISS = (244, 244, 240)
BLAU = (52, 104, 200); GRUEN = (62, 142, 70); LILA = (122, 66, 184); ROT = (206, 52, 46); MAGIE = (120, 226, 255)
# Mehrere Texturen, damit keine zu groß wird. atlas_wahl() sagt, in welche die nächsten Teile kommen.
ATLANTEN = {}
def atlas_wahl(name):
    global atlas, regale, schon
    atlas, regale, schon = ATLANTEN.setdefault(name, (np.zeros((1024, 1024, 4), np.uint8), [], {}))
def bild_von(name):
    a, r, _ = ATLANTEN[name]; return Image.fromarray(a[:next(h for h in (64, 128, 256, 512, 1024) if h >= sum(x[1] for x in r))])
atlas_wahl("Textur")


def male(w, h, farbe, seite, art):
    a = np.full((h, w, 4), 255.0); a[..., :3] = farbe; yy, xx = np.mgrid[0:h, 0:w]
    if art == "licht":
        return a
    f = np.full((h, w), {"top": 1.1, "bottom": .62, "back": .92}.get(seite, 1.0)); e = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy])
    r = np.random.default_rng(w * 1000 + h + sum(farbe)); f *= .94 + .12 * np.kron(r.random((h // 3 + 1, w // 3 + 1)), np.ones((3, 3)))[:h, :w]
    if min(w, h) >= 6:
        f = np.where(e == 0, f * .76, np.where(e == 1, f * 1.1, f))
    if art == "kette":
        f = np.where((xx // 2 + yy // 2) % 2 == 0, f * .84, f)
    if art == "falten":
        f = np.where(xx % 7 < 2, f * .84, f)
    if art == "flecken":
        f = np.where(np.kron(r.random((h // 5 + 1, w // 5 + 1)), np.ones((5, 5)))[:h, :w] > .72, f * .8, f)
    a[..., :3] *= f[..., None]
    return a


def layout(w, h, t, farbe, art):
    lay = {}
    for s, (b, c) in {"top": (w, t), "bottom": (w, t), "front": (w, h), "back": (w, h), "left": (t, h), "right": (t, h)}.items():
        k = (b, c, farbe, "seite" if s in ("left", "right") else s, art)
        if k not in schon:
            # ins niedrigste Regalbrett, in das die Fläche passt, sonst ein neues anlegen
            brett = min((r for r in regale if c <= r[1] <= c * 1.25 + 3 and r[2] + b <= 1024), key=lambda r: r[1], default=None)
            if not brett:
                brett = [sum(r[1] for r in regale), c, 0]; regale.append(brett); assert brett[0] + c <= 1024, "Atlas voll"
            schon[k] = (brett[2], brett[0]); atlas[brett[0]:brett[0] + c, brett[2]:brett[2] + b] = np.clip(male(b, c, farbe, s, art), 0, 255); brett[2] += b
        lay[s] = {"offset": dict(zip("xy", schon[k])), "mirror": {"x": False, "y": False}, "angle": 0}
    return lay


nummer = [0]
def node(name, pos, gr=None, farbe=None, art="", kids=(), dreh=None):
    nummer[0] += 1
    s = {"type": "box" if gr else "none", "offset": V(0, 0, 0), "stretch": V(1, 1, 1), "settings": {"isPiece": False}, "textureLayout": {}, "unwrapMode": "custom",
         "visible": True, "doubleSided": False, "shadingMode": "fullbright" if art == "licht" else "flat"}
    if gr:
        gr = [max(1, round(g)) for g in gr]; s["settings"]["size"] = dict(zip("xyz", gr)); s["textureLayout"] = layout(*gr, farbe, art)
    return {"id": str(nummer[0]), "name": name, "position": V(*pos), "orientation": dreh or dict(Q), "shape": s, "children": list(kids)}


def mensch(k, bein, hemd, haut, hose, schuh, breit=1.0, kopf=1.0, hemdart="", rumpf=(), kopfteile=(), rechts=(), links=(), aermel=None):
    """Baukasten für alle Figuren: bein = Beinlänge, breit = Breite des Körpers, kopf = Größe des Kopfes. Zusatzteile als (Name, Ort, Größe, Farbe, Art, Drehung)."""
    m = lambda w: tuple(x * k for x in w); aermel = aermel or hemd
    teile = lambda liste: [node(n, m(o), m(g), f, *(a[:1] or [""]), **({"dreh": rot(*a[1])} if len(a) > 1 else {})) for n, o, g, f, *a in liste]
    beine = [node(f"Bein-{n}", m((s * 9 * breit, bein, 0)), kids=teile([(f"Hose-{n}", (0, -bein * .36, 0), (13 * breit, bein * .72, 14), hose), (f"Schuh-{n}", (0, -bein * .86, 3), (15 * breit, bein * .28, 21), schuh)])) for s, n in ((1, "L"), (-1, "R"))]
    arm = lambda s, n, mehr: node(f"Arm-{n}", m((s * (18 * breit + 7), 34, 0)), kids=teile([(f"Aermel-{n}", (0, -9, 0), (13 * breit, 22, 15), aermel, hemdart), (f"Hand-{n}", (0, -26, 0), (11 * breit, 14, 12), haut), *mehr]))
    hk = 26 * kopf
    gesicht = [("Kopf", (0, hk / 2, 0), (hk, hk, hk), haut), ("AugeL", (hk * .22, hk * .52, hk / 2), (hk * .16, hk * .2, 2), SCHWARZ), ("AugeR", (-hk * .22, hk * .52, hk / 2), (hk * .16, hk * .2, 2), SCHWARZ)]
    return node("Bot", (0, 0, 0), kids=[*beine, node("Rumpf", m((0, bein, 0)), kids=[*teile([("Koerper", (0, 20, 0), (36 * breit, 40, 22 * min(breit, 1.4)), hemd, hemdart), ("Guertel", (0, 4, 0), (37 * breit, 6, 23 * min(breit, 1.4)), LEDER), *rumpf]),
        node("Kopfteil", m((0, 40, 0)), kids=teile([*gesicht, *kopfteile])), arm(1, "L", links), arm(-1, "R", rechts)])])


def ritter(st):
    c = (STAHL, (196, 208, 224), (252, 214, 110))[st - 1]; zier = (BLAU, BLAU, ROT)[st - 1]
    klinge = [("Griff", (0, -26, 10), (4, 4, 12), LEDER), ("Parier", (0, -26, 16), (18, 5, 4), GOLD), ("Klinge", (0, -26, 16 + 20 + 3 * st), (7, 3, 36 + 6 * st), (226, 236, 246) if st < 3 else MAGIE, "licht" if st == 3 else "")]
    schild = [("Schild", (10, -18, 6), (5, 34 + 2 * st, 30), zier), ("Schildkreuz1", (13, -18, 6), (2, 24, 5), GOLD if st > 1 else WEISS), ("Schildkreuz2", (13, -14, 6), (2, 5, 18), GOLD if st > 1 else WEISS)]
    helm = [("Helm", (0, 20, -1), (30, 15, 30), c), ("HelmL", (13.5, 10, -1), (4, 14, 28), c), ("HelmR", (-13.5, 10, -1), (4, 14, 28), c), ("HelmH", (0, 10, -13.5), (30, 14, 4), c), ("Nase", (0, 12, 14), (4, 12, 3), c), ("Feder", (0, 31, -4), (4, 9 + 3 * st, 20), zier)]
    schulter = [(f"Schulter{i}", (s * 24, 38, 0), (16, 9, 20), GOLD if st == 3 else c) for i, s in enumerate((1, -1))] if st > 1 else []
    umhang = [("Umhang", (0, 14, -13), (34, 46, 3), zier, "falten")] if st > 1 else []
    return mensch(1.2, 32, c, HAUT, DUNKEL, c, hemdart="kette", rumpf=[("Wappen", (0, 22, 11.5), (18, 22, 2), zier), *schulter, *umhang], kopfteile=helm, rechts=klinge, links=schild)


def schuetze(st, farbe=None):
    c = farbe or (GRUEN, (46, 124, 92), (34, 96, 70))[st - 1]; bogen = (HOLZ, (110, 66, 40), GOLD)[st - 1]
    ohren = [("OhrL", (18, 12, -2), (14, 6, 3), HAUT, "", (0, 24)), ("OhrR", (-18, 12, -2), (14, 6, 3), HAUT, "", (0, -24)), ("Haar", (0, 21, 11), (24, 7, 6), (240, 212, 120)), ("HaarL", (11, 5, 12), (5, 20, 4), (240, 212, 120)), ("HaarR", (-11, 5, 12), (5, 20, 4), (240, 212, 120))]
    waffe = [("Bogen1", (0, -28, 8), (4, 22, 5), bogen), ("Bogen2", (0, -14, 5), (4, 14, 4), bogen, "", (-25, 0)), ("Bogen3", (0, -42, 5), (4, 14, 4), bogen, "", (25, 0)), ("Sehne", (0, -28, 1), (1, 42, 1), WEISS)]
    hut = [("Kapuze", (0, 21, -2), (30, 13, 30), c), ("KapuzeH", (0, 10, -13), (30, 18, 5), c), ("KapuzeL", (13.5, 11, -4), (4, 16, 22), c), ("KapuzeR", (-13.5, 11, -4), (4, 16, 22), c), ("Zipfel", (0, 26, -14), (12, 8, 14), c), *([("Feder", (14, 30, -4), (3, 22, 6), ROT if st == 2 else GOLD, "", (-20, 0))] if st > 1 else [])]
    koecher = [("Koecher", (8, 26, -15), (12, 32, 9), LEDER, "", (0, 18)), *[(f"Pfeil{i}", (0 + i * 4 - 2, 47 + i, -15), (2, 10, 2), WEISS if st < 3 else MAGIE, "licht" if st == 3 else "") for i in range(3)]]
    return mensch(1.2, 32, c, HAUT, LEDER, (84, 54, 34), rumpf=[*koecher, ("Kragen", (0, 38, 0), (38, 6, 25), GOLD if st == 3 else LEDER), *([("Umhang", (0, 12, -12), (32, 44, 2), c, "falten")] if st > 1 else [])], kopfteile=hut + ohren, links=waffe)


def magier(st):
    c = (LILA, (96, 60, 200), (60, 44, 150))[st - 1]; licht = ((190, 120, 255), MAGIE, (255, 214, 110))[st - 1]
    stab = [("Stab", (0, -20, 10), (4, 76, 4), HOLZ if st < 3 else GOLD), ("Kristall", (0, 24, 10), (10 + 2 * st, 14 + 2 * st, 10 + 2 * st), licht, "licht"), ("Fassung", (0, 15, 10), (14, 4, 14), GOLD)]
    hut = [("Krempe", (0, 24, 0), (46, 4, 46), c), ("Hut1", (0, 32, 0), (30, 14, 30), c), ("Hut2", (0, 44, -2), (20, 12, 20), c), ("Hut3", (0, 55, -6), (11, 12, 11), c), ("Hutband", (0, 28, 0), (32, 4, 32), GOLD), ("Bart", (0, 1, 13), (20, 16, 6), WEISS), ("Bart2", (0, -10, 13), (12, 12, 5), WEISS), *([("Stern", (0, 36, 15.5), (8, 8, 2), licht, "licht")] if st > 1 else [])]
    robe = [("Robe", (0, -12, 0), (40, 32, 30), c, "falten"), ("Saum", (0, -26, 0), (42, 5, 32), GOLD if st > 1 else (90, 48, 140)), *([("KragenL", (15, 42, -4), (12, 14, 20), licht if st == 3 else GOLD), ("KragenR", (-15, 42, -4), (12, 14, 20), licht if st == 3 else GOLD)] if st > 1 else [])]
    return mensch(1.2, 32, c, HAUT, DUNKEL, LEDER, rumpf=robe, kopfteile=hut, rechts=stab)


def kobold():
    h = (120, 176, 72)
    ohr = [(f"Ohr{n}", (s * 27, 18, -2), (22, 9, 4), h, "", (0, s * 18)) for n, s in (("L", 1), ("R", -1))]
    return mensch(.72, 20, LEDER, h, (96, 62, 40), h, kopf=1.35, rumpf=[("Sack", (0, 24, -16), (28, 28, 14), (190, 160, 104))], kopfteile=[*ohr, ("Nase", (0, 13, 20), (7, 7, 9), h), ("Maul", (0, 6, 18), (18, 3, 2), SCHWARZ), ("AugeGL", (8, 19, 17.8), (9, 9, 1.5), (255, 220, 60), "licht"), ("AugeGR", (-8, 19, 17.8), (9, 9, 1.5), (255, 220, 60), "licht")],
                  rechts=[("Keule", (0, -26, 12), (6, 6, 28), HOLZ)])


def ork():
    h = (84, 128, 62); c = (110, 100, 96)
    kopf = [("Kiefer", (0, 6, 5), (26, 12, 24), h), ("HauerL", (8, 13, 17), (4, 10, 4), WEISS), ("HauerR", (-8, 13, 17), (4, 10, 4), WEISS), ("Helm", (0, 24, -1), (31, 9, 31), c), ("HornL", (20, 28, 0), (14, 6, 6), WEISS, "", (0, 25)), ("HornR", (-20, 28, 0), (14, 6, 6), WEISS, "", (0, -25)), ("AugeGL", (6, 14, 14), (6, 5, 1.5), (255, 90, 50), "licht"), ("AugeGR", (-6, 14, 14), (6, 5, 1.5), (255, 90, 50), "licht")]
    return mensch(1.0, 28, (94, 60, 44), h, LEDER, DUNKEL, breit=1.35, kopf=1.05, aermel=h, rumpf=[("Platte", (0, 26, 15), (38, 22, 5), c, "kette"), ("SchulterL", (32, 40, 0), (24, 10, 24), c), ("SchulterR", (-32, 40, 0), (24, 10, 24), c)], kopfteile=kopf,
                  rechts=[("Stiel", (0, -26, 16), (5, 5, 50), HOLZ), ("Axt", (0, -17, 36), (4, 24, 16), STAHL)])


def troll():
    h = (92, 116, 132); moos = (92, 150, 70); glut = (255, 150, 40)
    kopf = [("Brauen", (0, 18, 13), (28, 5, 5), (66, 86, 100)), ("Kiefer", (0, 4, 6), (28, 11, 24), h), ("ZahnL", (9, 11, 18), (4, 8, 4), WEISS), ("ZahnR", (-9, 11, 18), (4, 8, 4), WEISS), ("Moos", (0, 27, -2), (24, 6, 24), moos, "flecken"), ("AugeGL", (6, 13, 13.4), (6, 5, 1.5), glut, "licht"), ("AugeGR", (-6, 13, 13.4), (6, 5, 1.5), glut, "licht"), ("Krone", (0, 31, 0), (22, 4, 22), GOLD), *[(f"Zacke{i}", (x, 36, z), (4, 7, 4), GOLD) for i, (x, z) in enumerate(((-9, 9), (9, 9), (-9, -9), (9, -9)))]]
    return mensch(1.75, 26, h, h, (96, 70, 48), h, breit=1.6, kopf=1.0, hemdart="flecken", rumpf=[("Buckel", (0, 38, -10), (52, 18, 24), moos, "flecken"), ("Bauch", (0, 14, 13), (40, 22, 14), (130, 152, 164)), ("Schurz", (0, -4, 8), (36, 18, 26), LEDER, "falten")], kopfteile=kopf,
                  rechts=[("Stamm", (0, -26, 26), (14, 14, 66), HOLZ, "flecken"), ("Dorn1", (0, -16, 46), (5, 8, 5), STAHL), ("Dorn2", (-9, -26, 52), (8, 5, 5), STAHL), ("Dorn3", (9, -26, 40), (8, 5, 5), STAHL)])


def tier(k, bein, rumpf, farbe, kopf, kopfort, schwanz=(), extra=(), fuss=None, fluegel=None, art=""):
    """Baukasten für Vierbeiner: rumpf = (Breite, Höhe, Länge), kopfort = Hals am Rumpf. fluegel = (Farbe der Haut, Knochen, Spannweite, Tiefe, Ort)."""
    m = lambda w: tuple(x * k for x in w); b, h, l = rumpf; bd = max(5, b * .28)
    teile = lambda liste: [node(n, m(o), m(g), f, *(a[:1] or [""]), **({"dreh": rot(*a[1])} if len(a) > 1 else {})) for n, o, g, f, *a in liste]
    beine = [node(f"Bein-{n}", m((sx * (b / 2 - bd * .45), bein, sz * (l / 2 - bd * .6))), kids=teile([(f"Bein{n}", (0, -bein / 2 + 1, 0), (bd, bein + 2, bd), farbe, art), (f"Fuss{n}", (0, -bein + 2, 1.5), (bd * 1.15, 4, bd * 1.4), fuss or farbe)])) for n, sx, sz in (("VL", 1, 1), ("VR", -1, 1), ("HL", 1, -1), ("HR", -1, -1))] if bein else []
    fl = fluegelpaar(k, *fluegel) if fluegel else []
    return node("Bot", (0, 0, 0), kids=[*beine, node("Rumpf", m((0, bein, 0)), kids=[*teile([("Koerper", (0, h / 2 - 2, 0), rumpf, farbe, art), *extra]), node("Kopfteil", m(kopfort), kids=teile(kopf)), node("Schwanz", m((0, h * .6, -l / 2)), kids=teile(schwanz)), *fl])])


def fluegelpaar(k, haut, knochen, weite, tiefe, ort):
    """Flügel aus drei Feldern, die nach außen kleiner werden. Angelenkt an der Schulter."""
    paar = []
    for s, n in ((1, "L"), (-1, "R")):
        t = [node(f"Knochen{n}", ((s * weite / 2) * k, 0, tiefe * .42 * k), (weite * k, 4 * k, 4 * k), knochen)]
        for i, (a, b, d) in enumerate(((0, .36, 1), (.36, .7, .8), (.7, 1, .5))):
            t.append(node(f"Haut{n}{i}", (s * weite * (a + b) / 2 * k, -1 * k, tiefe * (.42 - d / 2) * k), (weite * (b - a) * k, 2 * k, tiefe * d * k), haut, "falten"))
        paar.append(node(f"Fluegel-{n}", (s * ort[0] * k, ort[1] * k, ort[2] * k), kids=t))
    return paar


def zwerg(st):
    c = ((176, 74, 48), (150, 60, 120), (60, 70, 96))[st - 1]; m = ((110, 104, 100), STAHL, GOLD)[st - 1]; bart = ((206, 110, 44), (222, 150, 70), WEISS)[st - 1]
    kopf = [("Bart", (0, 0, 14), (26, 18, 8), bart), ("Bart2", (0, -13, 14), (16, 12, 7), bart), ("Nase", (0, 13, 16), (8, 7, 6), (240, 160, 130)), ("Helm", (0, 26, 0), (33, 12, 33), m), ("Helmspitze", (0, 35, 0), (14, 8, 14), m), ("HornL", (21, 30, 0), (12, 7, 7), WEISS, "", (0, 30)), ("HornR", (-21, 30, 0), (12, 7, 7), WEISS, "", (0, -30)), ("Brille", (0, 15.5, 15), (24, 5, 3), LEDER)]
    kanone = [("Rohr", (0, -22, 20), (15 + st, 15 + st, 46 + 3 * st), DUNKEL if st < 3 else GOLD), ("Muendung", (0, -22, 44 + st), (20 + st, 20 + st, 7), m), ("Loch", (0, -22, 48.5 + st), (11, 11, 1.5), SCHWARZ), ("Lunte", (0, -12, 2), (3, 8, 3), (255, 170, 50), "licht")]
    return mensch(1.15, 20, c, HAUT, LEDER, DUNKEL, breit=1.3, kopf=1.08, rumpf=[("Schurz", (0, 14, 15), (34, 30, 3), LEDER), ("Schnalle", (0, 4, 16), (12, 8, 4), GOLD), ("Fass", (0, 22, -20), (26, 30, 18), HOLZ), ("FassRing", (0, 22, -20), (27, 5, 19), m)], kopfteile=kopf, rechts=kanone)


def zentaur(st):
    """Unten Pferd, oben Bogenschütze."""
    fell = ((150, 96, 56), (236, 230, 220), (70, 60, 84))[st - 1]; maehne = ((80, 50, 32), (240, 206, 120), (170, 120, 240))[st - 1]; zier = (GRUEN, BLAU, GOLD)[st - 1]
    oben = next(n for n in schuetze(st, ((128, 84, 58), (60, 92, 150), (96, 56, 130))[st - 1])["children"] if n["name"] == "Rumpf"); oben["children"] = [n for n in oben["children"] if n["name"] != "Umhang"]
    kopf = next(n for n in oben["children"] if n["name"] == "Kopfteil"); m = lambda *w: tuple(x * 1.2 for x in w)     # wilde Mähne statt Kapuze
    kopf["children"] = [n for n in kopf["children"] if not n["name"].startswith(("Kapuze", "Zipfel", "Haar", "Feder"))] + [node(n, m(*o), m(*g), maehne, "falten") for n, o, g in (("Maehne1", (0, 27, -1), (29, 6, 29)), ("Maehne2", (0, 12, -14), (28, 32, 6)), ("Maehne3", (0, -10, -15), (20, 16, 6)), ("BartZ", (0, -1, 12), (18, 10, 6)))] + [node("Stirnband", m(0, 20, 0), m(28, 4, 28), zier)]
    pferd = tier(1.1, 28, (26, 25, 56), fell, [], (0, 0, 0), schwanz=[("Schweif", (0, -8, -5), (8, 30, 8), maehne, "falten", (18, 0))], fuss=DUNKEL, extra=[("Decke", (0, 12, -8), (28, 24, 28), zier, "falten"), ("Saum", (0, 1, -8), (29, 4, 29), GOLD), ("Brust", (0, 22, 21), (27, 14, 16), fell)])
    oben["name"] = "Oben"; oben["position"] = V(0, 52, 21); pferd["children"] = [*pferd["children"], oben]
    return pferd


def drache(k, haut, bauch, fluegelhaut, horn, auge, gross=False, zier=None):
    kopf = [("Hals", (0, 4, 2), (15, 26, 14), haut, "flecken", (18, 0)), ("Schaedel", (0, 22, 10), (24, 18, 22), haut, "flecken"), ("Schnauze", (0, 18, 25), (18, 11, 16), haut), ("Kiefer", (0, 11, 23), (15, 4, 16), bauch), ("AugeL", (12, 25, 14), (2, 7, 6), auge, "licht"), ("AugeR", (-12, 25, 14), (2, 7, 6), auge, "licht"), ("HornL", (8, 35, 2), (5, 14, 5), horn, "", (-35, 0)), ("HornR", (-8, 35, 2), (5, 14, 5), horn, "", (-35, 0)),
            ("LochL", (5, 22, 33.5), (3, 3, 1.5), auge, "licht"), ("LochR", (-5, 22, 33.5), (3, 3, 1.5), auge, "licht"), *([("Krone", (0, 32, 10), (20, 4, 18), zier)] if zier else []), *([("ZahnL", (6, 9, 29), (3, 7, 3), WEISS), ("ZahnR", (-6, 9, 29), (3, 7, 3), WEISS)] if gross else [])]
    schwanz = [("Schwanz1", (0, -1, -11), (15, 13, 26), haut, "flecken"), ("Schwanz2", (0, -3, -32), (10, 9, 24), haut), ("Pfeil", (0, -3, -47), (18, 4, 12), horn)]
    zacken = [(f"Zacke{i}", (0, 28 - abs(i - 1) * 1, 14 - 13 * i), (4, 9, 8), horn) for i in range(3)]
    return tier(k, 14, (30, 26, 44), haut, kopf, (0, 20, 20), schwanz, [("Bauch", (0, 7, 2), (24, 16, 46), bauch, "falten"), *zacken], fuss=horn, fluegel=(fluegelhaut, haut, 78 if gross else 52, 40 if gross else 30, (13, 24, 6)), art="flecken")


def jungdrache(st):
    return drache(1.0 + .12 * st, *(((220, 84, 52), (250, 206, 120), (250, 150, 60)), ((64, 150, 210), (214, 240, 250), (120, 210, 250)), ((120, 60, 170), (240, 200, 120), (236, 120, 220)))[st - 1], (250, 236, 200), (255, 236, 90), zier=GOLD if st == 3 else None)


def wolf():
    f = (74, 70, 92); hell = (120, 114, 140); glut = (120, 240, 255)
    kopf = [("Schaedel", (0, 4, 7), (17, 16, 16), f), ("Schnauze", (0, 0, 19), (10, 8, 12), hell), ("Nase", (0, 3, 25.5), (5, 4, 2), SCHWARZ), ("OhrL", (6, 15, 4), (5, 9, 4), f), ("OhrR", (-6, 15, 4), (5, 9, 4), f), ("AugeL", (5, 7, 15.3), (4, 3, 1.5), glut, "licht"), ("AugeR", (-5, 7, 15.3), (4, 3, 1.5), glut, "licht"), ("ZahnL", (3, -5, 23), (2, 4, 2), WEISS), ("ZahnR", (-3, -5, 23), (2, 4, 2), WEISS)]
    return tier(1.1, 19, (18, 19, 44), f, kopf, (0, 15, 22), [("Rute", (0, 0, -12), (8, 8, 26), hell, "falten", (-20, 0))], [("Maehne", (0, 10, 13), (23, 23, 18), hell, "falten"), *[(f"Zacke{i}", (0, 20, 4 - 10 * i), (4, 7, 5), glut, "licht") for i in range(3)]])


def golem():
    h = (128, 124, 136); d = (92, 88, 102); g = (110, 230, 255)
    kr = lambda n, o, s, z=0: (n, o, s, g, "licht", (0, z))
    return mensch(1.2, 22, h, h, d, d, breit=1.6, kopf=.8, hemdart="flecken", rumpf=[("Herz", (0, 22, 16), (14, 14, 4), g, "licht"), ("Brust", (0, 30, 12), (48, 14, 10), d, "flecken"), kr("KristallL", (32, 46, -4), (8, 24, 8), -20), kr("KristallR", (-32, 44, -4), (7, 18, 7), 22), kr("KristallM", (6, 46, -14), (8, 20, 8), 8), ("Moos", (-14, 41, 4), (22, 4, 20), (92, 150, 70), "flecken")],
                  kopfteile=[("Stirn", (0, 19, 2), (23, 6, 22), d), ("AugeGL", (5, 11, 11), (6, 4, 1.5), g, "licht"), ("AugeGR", (-5, 11, 11), (6, 4, 1.5), g, "licht")], rechts=[("FaustR", (0, -30, 2), (24, 20, 24), d, "flecken")], links=[("FaustL", (0, -30, 2), (24, 20, 24), d, "flecken")])


def fledermaus():
    f = (92, 52, 120); ohr = (190, 110, 170); glut = (255, 80, 80)
    kopf = [("Gesicht", (0, 4, 4), (20, 18, 14), f), ("Bauch", (0, -8, 4), (14, 10, 10), (150, 100, 170)), ("OhrL", (8, 19, 2), (8, 14, 4), f, "", (0, -14)), ("OhrR", (-8, 19, 2), (8, 14, 4), f, "", (0, 14)), ("InnenL", (8, 18, 4.3), (4, 9, 1), ohr, "", (0, -14)), ("InnenR", (-8, 18, 4.3), (4, 9, 1), ohr, "", (0, 14)), ("AugeL", (5, 6, 11.4), (5, 5, 1.5), glut, "licht"), ("AugeR", (-5, 6, 11.4), (5, 5, 1.5), glut, "licht"), ("ZahnL", (3, -3, 11.4), (2, 5, 2), WEISS), ("ZahnR", (-3, -3, 11.4), (2, 5, 2), WEISS)]
    return tier(1.1, 0, (14, 14, 12), f, kopf, (0, 14, 0), fluegel=((140, 74, 150), f, 40, 24, (7, 16, 0)))


def gargoyle():
    h = (98, 104, 118); d = (70, 74, 88); g = (255, 190, 60)
    m = mensch(1.0, 24, h, h, d, d, breit=1.15, kopf=.95, hemdart="flecken", rumpf=[("Schurz", (0, -2, 4), (26, 16, 24), (120, 40, 50), "falten")], kopfteile=[("HornL", (10, 28, 0), (5, 14, 5), WEISS, "", (0, -22)), ("HornR", (-10, 28, 0), (5, 14, 5), WEISS, "", (0, 22)), ("Schnabel", (0, 7, 16), (10, 8, 10), d), ("AugeGL", (6, 14, 12.6), (6, 5, 1.5), g, "licht"), ("AugeGR", (-6, 14, 12.6), (6, 5, 1.5), g, "licht")],
               rechts=[("Speer", (0, -26, 14), (4, 4, 70), HOLZ), ("Spitze", (0, -26, 54), (9, 4, 14), STAHL)])
    next(n for n in m["children"] if n["name"] == "Rumpf")["children"].extend(fluegelpaar(1.0, d, h, 50, 34, (10, 34, -12)))
    return m


def dorf(nr):
    c, hose, haar = (((80, 130, 190), (110, 80, 54), (120, 70, 40)), ((196, 96, 110), (236, 226, 206), (230, 180, 90)), ((190, 150, 70), (70, 90, 70), (60, 44, 36)))[nr - 1]
    kopf = [("Haar", (0, 26, -1), (30, 8, 31), haar), ("HaarH", (0, 12, -13), (29, 16, 5), haar)] + ([("Krempe", (0, 23, 0), (42, 3, 42), (222, 190, 110)), ("Hut", (0, 28, 0), (24, 9, 24), (222, 190, 110))] if nr == 3 else []) + ([("ZopfL", (16, 4, -4), (6, 20, 6), haar), ("ZopfR", (-16, 4, -4), (6, 20, 6), haar)] if nr == 2 else [])
    return mensch(1.05, 30, c, HAUT, hose, LEDER, kopf=1.05, rumpf=[("Schuerze", (0, 6, 12), (28, 30, 2), WEISS)] if nr != 1 else [("Tasche", (18, 4, 4), (8, 14, 14), LEDER)], kopfteile=kopf)


def wache():
    return mensch(1.15, 32, BLAU, HAUT, DUNKEL, STAHL, aermel=STAHL, rumpf=[("Platte", (0, 26, 1), (38, 22, 25), STAHL, "kette"), ("Wappen", (0, 25, 14), (14, 14, 2), GOLD)], kopfteile=[("Helm", (0, 21, 0), (30, 13, 30), STAHL), ("Rand", (0, 15, 0), (36, 3, 36), STAHL), ("Busch", (0, 31, 0), (5, 10, 22), BLAU)], rechts=[("Schaft", (0, -14, 10), (4, 100, 4), HOLZ), ("Klinge", (0, 42, 10), (10, 18, 3), WEISS), ("Fahne", (9, 24, 10), (16, 14, 2), BLAU)])


def schaf():
    w = (244, 240, 230); d = (72, 62, 62)
    return tier(1.0, 14, (28, 24, 38), w, [("Kopf", (0, 4, 6), (14, 16, 16), d), ("Schopf", (0, 13, 4), (16, 7, 14), w, "flecken"), ("OhrL", (10, 7, 3), (8, 4, 4), d), ("OhrR", (-10, 7, 3), (8, 4, 4), d), ("AugeL", (4, 6, 14.3), (3, 4, 1), WEISS), ("AugeR", (-4, 6, 14.3), (3, 4, 1), WEISS)], (0, 17, 19), [("Stummel", (0, 0, -2), (6, 8, 6), w)], fuss=d, art="flecken")


def vogel(f=(240, 246, 252), feder=(150, 170, 200), schwinge=(200, 214, 232)):
    return tier(.8, 0, (10, 9, 24), f, [("Kopf", (0, 3, 3), (9, 9, 10), f), ("Schnabel", (0, 2, 11), (4, 4, 8), GOLD)], (0, 6, 12), [("Federn", (0, 0, -6), (9, 2, 14), feder)], fluegel=(schwinge, f, 34, 14, (4, 7, 0)))


def anim(pfad, dauer, knoten, halten=False):
    leer = lambda: {k: [] for k in ("position", "orientation", "shapeStretch", "shapeVisible", "shapeUvOffset")}; A = {}
    for n, (pos, dreh) in knoten.items():
        A[n] = leer(); A[n]["position"] = [{"time": t, "delta": V(*d), "interpolationType": "smooth"} for t, d in pos]
        A[n]["orientation"] = [{"time": t, "delta": rot(*d), "interpolationType": "smooth"} for t, d in dreh]
    out(f"Common/{pfad}.blockyanim", {"formatVersion": 1, "duration": dauer, "holdLastKeyframe": halten, "nodeAnimations": A})


def dreh(*z): return [(t, (g, 0)) for t, g in z]


def alle_anim(D, art, k, bein):
    if art in ("tier", "drache", "zentaur", "flug"): return tier_anim(D, art, k)
    ruhe = {"Rumpf": ([(0, (0, 0, 0)), (30, (0, 1.2 * k, 0)), (60, (0, 0, 0))], [])}
    if art == "zwerg": ruhe["Arm-R"] = ([], dreh((0, -6), (30, -9), (60, -6)))
    if art == "schuetze": ruhe["Arm-L"] = ([], dreh((0, -72), (30, -76), (60, -72)))
    if art == "magier": ruhe["Arm-R"] = ([], dreh((0, -8), (30, -14), (60, -8)))
    anim(f"{D}/Stand", 60, ruhe)
    for name, T, w in (("Gehen", 36, 28), ("Rennen", 22, 38)):
        N = {"Rumpf": ([], [])}
        for i in range(9):
            t = T * i // 8; f = 2 * math.pi * t / T; N["Rumpf"][0].append((t, (0, abs(math.sin(f)) * 2.5 * k, 0))); N["Rumpf"][1].append((t, (4, 3 * math.sin(f))))
            for s, n in ((1, "L"), (-1, "R")):
                for g, st in (("Bein", 1), ("Arm", -.7)): N.setdefault(f"{g}-{n}", ([], [])); N[f"{g}-{n}"][1].append((t, (w * st * s * math.sin(f), 0)))
        anim(f"{D}/{name}", T, N)
    anim(f"{D}/Tod", 36, {"Bot": ([(0, (0, 0, 0)), (8, (0, 4 * k, 0)), (30, (0, 9 * k, -10 * k)), (36, (0, 9 * k, -10 * k))], dreh((0, 0), (8, 8), (30, -88), (36, -88)))}, True)
    if art == "zwerg":
        anim(f"{D}/Angriff", 24, {"Arm-R": ([(0, (0, 0, 0)), (3, (0, 3, -12)), (24, (0, 0, 0))], dreh((0, -6), (3, -30), (24, -6))), "Rumpf": ([(0, (0, 0, 0)), (3, (0, 0, -5)), (24, (0, 0, 0))], dreh((0, 0), (3, -12), (24, 0)))})
    if art == "ritter":
        anim(f"{D}/Angriff", 18, {"Arm-R": ([], dreh((0, 0), (5, -150), (9, -30), (12, -20), (18, 0))), "Rumpf": ([(0, (0, 0, 0)), (9, (0, 0, 5)), (18, (0, 0, 0))], dreh((0, 0), (5, -8), (9, 14), (18, 0)))})
    if art == "schuetze":
        anim(f"{D}/Angriff", 18, {"Arm-L": ([(0, (0, 0, 0)), (4, (0, 0, -4)), (18, (0, 0, 0))], dreh((0, -84), (12, -84), (18, -74))), "Arm-R": ([], dreh((0, -80), (3, -60), (18, 0)))})
    if art == "magier":
        anim(f"{D}/Angriff", 26, {"Arm-R": ([], dreh((0, -10), (7, -110), (12, -60), (26, -10))), "Arm-L": ([], dreh((0, 0), (7, -90), (14, -80), (26, 0))), "Rumpf": ([(0, (0, 0, 0)), (7, (0, 4, 0)), (26, (0, 0, 0))], [])})


def tier_anim(D, art, k):
    """Vierbeiner und alles mit Flügeln. Knoten, die ein Modell nicht hat, überspringt das Spiel."""
    def schlag(T, hub, mitte=0, n=8):        # Flügelschlag über die Dauer T, einmal auf und ab
        f = lambda i: mitte + hub * math.cos(2 * math.pi * i / n)
        return {"Fluegel-L": ([], [(T * i // n, (0, f(i))) for i in range(n + 1)]), "Fluegel-R": ([], [(T * i // n, (0, -f(i))) for i in range(n + 1)])}
    wedeln = lambda T, w: {"Schwanz": ([], [(0, (0, 0)), (T // 4, (w, 0)), (T // 2, (0, 0)), (3 * T // 4, (-w, 0)), (T, (0, 0))])}
    if art == "flug":
        T = 16 if k < 1.5 else 34
        flug = schlag(T, 38, 8) | wedeln(T, 6) | {"Rumpf": ([(T * i // 8, (0, -3 * k * math.cos(2 * math.pi * i / 8), 0)) for i in range(9)], [(0, (6, 0)), (T, (6, 0))])} | {f"Bein-{n}": ([], [(0, (30, 0)), (T, (30, 0))]) for n in ("L", "R", "VL", "VR", "HL", "HR")}
        for n in ("Stand", "Gehen", "Rennen"): anim(f"{D}/{n}", T, flug)
    else:
        falten = {"Fluegel-L": ([], [(0, (0, 38)), (30, (0, 44)), (60, (0, 38))]), "Fluegel-R": ([], [(0, (0, -38)), (30, (0, -44)), (60, (0, -38))])}
        anim(f"{D}/Stand", 60, {"Rumpf": ([(0, (0, 0, 0)), (30, (0, 1.2 * k, 0)), (60, (0, 0, 0))], []), "Kopfteil": ([], dreh((0, 0), (30, 5), (60, 0))), "Arm-L": ([], dreh((0, -72), (30, -76), (60, -72)))} | wedeln(60, 8) | falten)
        for name, T, w in (("Gehen", 32, 26), ("Rennen", 18, 44)):
            N = {"Rumpf": ([(T * i // 8, (0, abs(math.sin(2 * math.pi * i / 8)) * 3 * k, 0)) for i in range(9)], [])} | wedeln(T, 10)
            for n, ph in (("VL", 0), ("HR", .15), ("VR", .5), ("HL", .65)): N[f"Bein-{n}"] = ([], [(T * i // 8, (w * math.sin(2 * math.pi * (i / 8 + ph)), 0)) for i in range(9)])
            anim(f"{D}/{name}", T, N)
    anim(f"{D}/Tod", 36, {"Bot": ([(0, (0, 0, 0)), (8, (0, 5 * k, 0)), (30, (0, 10 * k, 0)), (36, (0, 10 * k, 0))], [(0, (0, 0)), (8, (0, 12)), (30, (0, 88)), (36, (0, 88))])}, True)
    if art == "drache":
        anim(f"{D}/Angriff", 14, {"Kopfteil": ([(0, (0, 0, 0)), (3, (0, 3, -4)), (6, (0, -2, 6)), (14, (0, 0, 0))], dreh((0, 0), (3, -18), (6, 14), (14, 0)))} | {n: ([], [(0, (0, s * 38)), (5, (0, s * 10)), (14, (0, s * 38))]) for n, s in (("Fluegel-L", 1), ("Fluegel-R", -1))})
    if art == "zentaur":
        anim(f"{D}/Angriff", 18, {"Arm-L": ([(0, (0, 0, 0)), (4, (0, 0, -4)), (18, (0, 0, 0))], dreh((0, -84), (12, -84), (18, -74))), "Arm-R": ([], dreh((0, -80), (3, -60), (18, 0)))})


# ---------------------------------------------------------------- Modelle
# Gegner: Modell, Leben, Tempo (Blöcke je Sekunde), halbe Breite des Trefferkastens (unter 0.5, damit alle durch die Gänge passen), Höhe
atlas_wahl("Gegner")
GEGNER = {"Kobold": (kobold(), .72, 40, 3.2, .35, 1.2), "Ork": (ork(), 1, 130, 2.3, .42, 1.8), "Troll": (troll(), 1.75, 1500, 1.7, .45, 3.0),
          "Wolf": (wolf(), 1.1, 35, 5.0, .4, 1.1), "Golem": (golem(), 1.2, 420, 1.6, .45, 2.0), "Fledermaus": (fledermaus(), 1.1, 35, 3.4, .4, .9), "Gargoyle": (gargoyle(), 1.0, 170, 2.6, .45, 1.8),
          "Schattendrache": (drache(2.1, (58, 44, 84), (120, 84, 150), (120, 50, 150), (220, 200, 240), (255, 90, 220), gross=True), 2.1, 1800, 1.8, .8, 2.4)}
FLIEGER = {"Fledermaus", "Gargoyle", "Schattendrache"}
atlas_wahl("Textur"); FIGUREN = {"Ritter": ritter, "Schuetze": schuetze, "Magier": magier, "Zwerg": zwerg, "Drache": jungdrache, "Zentaur": zentaur}
MODELLE = {n: (m, "flug" if n in FLIEGER else "tier" if n == "Wolf" else "gegner", k, halb, hoch, "Gegner") for n, (m, k, _, _, halb, hoch) in GEGNER.items()}
for n, f in FIGUREN.items():
    atlas_wahl("Textur" if n in ("Ritter", "Schuetze", "Magier") else "Textur2")
    MODELLE |= {f"{n}_{st}": (f(st), n.lower(), 1.1, .5, 2.1, "Textur" if n in ("Ritter", "Schuetze", "Magier") else "Textur2") for st in (1, 2, 3)}
atlas_wahl("Bewohner")      # nur zur Zierde: Modell, Art der Bewegung, Größe, Höhe, Tempo, Umkreis
BEWOHNER = {**{f"Deko_Dorf_{i}": (dorf(i), "gegner", 1.05, 1.9, 1.4, 4) for i in (1, 2, 3)}, "Deko_Wache": (wache(), "gegner", 1.15, 2, 0, 0), "Deko_Schaf": (schaf(), "tier", 1, 1, 1.0, 3), "Deko_Vogel": (vogel(), "flug", .8, .5, 5, 22),
            "Deko_Rabe": (vogel((44, 42, 56), (30, 28, 40), (58, 54, 74)), "flug", .9, .5, 5, 22)}
MODELLE |= {n: (m, art, k, .35, hoch, "Bewohner") for n, (m, art, k, hoch, _, _) in BEWOHNER.items()}
atlas_wahl("Textur")
pfeil = node("Handle", (0, 0, 0), kids=[node("Schaft", (0, 0, 0), (3, 3, 44), HOLZ), node("Spitze", (0, 0, 24), (6, 6, 7), WEISS), node("Feder1", (0, 0, -18), (12, 2, 10), ROT), node("Feder2", (0, 0, -18), (2, 12, 10), ROT)])
kugel = node("Handle", (0, 0, 0), kids=[node("Kern", (0, 0, 0), (12, 12, 12), WEISS, "licht"), node("Huelle1", (0, 0, 0), (20, 10, 10), (200, 130, 255), "licht"), node("Huelle2", (0, 0, 0), (10, 20, 10), (200, 130, 255), "licht"), node("Schweif", (0, 0, -16), (8, 8, 20), MAGIE, "licht")])
atlas_wahl("Geschosse")
bombe = node("Handle", (0, 0, 0), kids=[node("Kugel1", (0, 0, 0), (20, 14, 14), DUNKEL), node("Kugel2", (0, 0, 0), (14, 20, 14), DUNKEL), node("Kugel3", (0, 0, 0), (14, 14, 20), DUNKEL), node("Funke", (0, 13, 0), (5, 6, 5), (255, 190, 60), "licht")])
flamme = node("Handle", (0, 0, 0), kids=[node("Kern", (0, 0, 4), (10, 10, 10), (255, 240, 150), "licht"), node("Glut", (0, 0, 0), (16, 13, 14), (255, 170, 50), "licht"), node("Schweif", (0, 0, -13), (10, 9, 16), (250, 96, 40), "licht")])
GESCHOSSE = {"Pfeil": (pfeil, "Textur", None, 40, "Pfeil"), "Kugel": (kugel, "Textur", "#a6f", 22, "Zauber"), "Bombe": (bombe, "Geschosse", None, 18, "Kanone"), "Flamme": (flamme, "Geschosse", "#f94", 20, "Fauchen")}   # Modell, Textur, Licht, Tempo, Klang
for a in ("Textur", "Textur2", "Gegner", "Bewohner"): png(f"NPC/HytaleBuddy/TD/{a}.png", bild_von(a))
for a in ("Textur", "Geschosse"): png(f"Items/Projectiles/HytaleBuddy_TD/{a}.png", bild_von(a))
for b, (modell, art, k, halb, hoch, tex) in MODELLE.items():
    D = f"NPC/HytaleBuddy/TD/{b}"; out(f"Common/{D}/Model.blockymodel", {"nodes": [modell], "format": "character", "lod": "auto"}); alle_anim(D, art, k, 30)
    A = lambda n, **m: {"Animations": [{"Animation": f"{D}/{n}.blockyanim", "BlendingDuration": .12, **m}]}
    saetze = {x: A("Stand") for x in "Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide Fall FallFar Fly FlyFast FlyBackward Jump JumpWalk JumpRun JumpFar SwimJump".split()}
    saetze |= {x: A("Gehen") for x in "Walk WalkBackward CrouchWalk CrouchWalkBackward Swim FluidWalk FluidWalkBackward SwimBackward RunBackward".split()} | {x: A("Rennen") for x in "Run Sprint FluidRun SwimFast".split()}
    saetze["Death"] = A("Tod", Looping=False)
    out(f"Server/Models/HytaleBuddy/HB_TD_{b}.json", {"Model": f"{D}/Model.blockymodel", "Texture": f"NPC/HytaleBuddy/TD/{tex}.png", "EyeHeight": round(hoch * .8, 2), "MinScale": 1, "MaxScale": 1,
        "HitBox": {"Min": P(-halb, 0, -halb), "Max": P(halb, hoch, halb)}, "AnimationSets": saetze})
for n, (m, tex, licht, _, _) in GESCHOSSE.items():
    out(f"Common/Items/Projectiles/HytaleBuddy_TD/{n}.blockymodel", {"nodes": [m], "format": "prop", "lod": "off"})
    out(f"Server/Models/Projectiles/HytaleBuddy/HB_TD_{n}.json", {"Model": f"Items/Projectiles/HytaleBuddy_TD/{n}.blockymodel", "Texture": f"Items/Projectiles/HytaleBuddy_TD/{tex}.png",
        "HitBox": {"Min": P(-.1, -.1, -.1), "Max": P(.1, .1, .1)}, "MinScale": 1, "MaxScale": 1, **({"Light": {"Radius": 4, "Color": licht}} if licht else {})})
bew = lambda b: {"ThirdPerson": f"NPC/HytaleBuddy/TD/{b}/Angriff.blockyanim", "ThirdPersonMoving": f"NPC/HytaleBuddy/TD/{b}/Angriff.blockyanim", "Speed": 1, "BlendingDuration": .05, "Looping": False, "KeepPreviousFirstPersonAnimation": True}
out("Server/Item/Animations/HB_TD_Figuren.json", {"Parent": "Item", "Animations": {f"{n}_Angriff": bew(f"{n}_1") for n in FIGUREN}})

# ---------------------------------------------------------------- Verhalten. Schießen, Schaden und Geld macht das Programm (Spiel.java)
rolle = lambda b, leben, **m: out(f"Server/NPC/Roles/HytaleBuddy/HB_TD_{b}.json", {"Type": "Generic", "Appearance": f"HB_TD_{b}", "MaxHealth": leben, "KnockbackScale": 0, "BreathesInWater": True, "DefaultPlayerAttitude": "Ignore", "DefaultNPCAttitude": "Ignore",
                                                                                                     "SpawnLockTime": .2, "NameTranslationKey": f"server.npcRoles.HB_TD_{b.split('_')[0]}.name", **m})
for b, (_, _, leben, tempo, _, _) in GEGNER.items():
    if b in FLIEGER:
        rolle(b, leben, DeathAnimationTime=.9, MotionControllerList=[{"Type": "Fly", "MinAirSpeed": 0, "MaxHorizontalSpeed": tempo, "Gravity": 0.01, "MinHeightOverGround": 0, "MaxHeightOverGround": 60}],
              Instructions=[{"BodyMotion": {"Type": "Nothing"}}])   # die Bahn rechnet Spiel.fliegen aus
        continue
    rolle(b, leben, DeathAnimationTime=.9, MotionControllerList=[{"Type": "Walk", "MaxWalkSpeed": tempo, "Acceleration": 12, "Gravity": 20, "MaxFallSpeed": 20, "MaxRotationSpeed": 360, "MaxClimbHeight": .6}],
          Instructions=[{"Sensor": {"Type": "ReadPosition", "Slot": "Ziel", "Range": 200}, "BodyMotion": {"Type": "Seek", "StopDistance": .3, "SlowDownDistance": .4, "UsePathfinder": True, "RecomputeDistance": .5, "MaxPathLength": 400, "MaxOpenNodes": 900, "MaxTotalNodes": 5000}}, {"BodyMotion": {"Type": "Nothing"}}])
for n in FIGUREN:
    for st in (1, 2, 3): rolle(f"{n}_{st}", 100, MotionControllerList=[{"Type": "Walk"}], Instructions=[{"BodyMotion": {"Type": "Nothing"}}])
for n, (_, art, _, _, tempo, umkreis) in BEWOHNER.items():
    gang = {"Type": "Fly", "MinAirSpeed": 0, "MaxHorizontalSpeed": tempo, "MaxClimbSpeed": 2, "MaxSinkSpeed": 2, "Acceleration": 6, "Gravity": 0.01, "MaxTurnSpeed": 90, "MinHeightOverGround": 10, "MaxHeightOverGround": 40} if art == "flug" else {"Type": "Walk", "MaxWalkSpeed": max(tempo, 1), "Acceleration": 8, "Gravity": 20, "MaxFallSpeed": 20, "MaxRotationSpeed": 180, "MaxClimbHeight": .6}
    rolle(n, 100, MotionControllerList=[gang], Instructions=[{"BodyMotion": {"Type": "WanderInCircle", "Radius": umkreis, "MinWalkTime": 2, "MaxWalkTime": 6, "RelativeSpeed": 1} if umkreis and art != "flug" else {"Type": "Nothing"}}])
S_ = "SFX_HB_TD_"; I = "Server/Item/Interactions/HytaleBuddy/TD/"; RI = "Server/Item/RootInteractions/HytaleBuddy/TD/"
out(I + "HB_TD_Geschoss_Weg.json", {"Type": "RemoveEntity", "Entity": "User"})
for n, (_, _, _, tempo, klang) in GESCHOSSE.items():      # nur fürs Auge, den Schaden macht das Programm
    out(f"Server/ProjectileConfigs/HytaleBuddy/HB_TD_{n}.json", {"Model": f"HB_TD_{n}", "Physics": {"Type": "Standard", "Gravity": 0, "TerminalVelocityAir": 100, "TerminalVelocityWater": 100, "RotationMode": "Velocity", "Bounciness": 0.0, "SticksVertically": False, "ComputeYaw": True, "ComputePitch": True},
        "LaunchForce": tempo, "HitSphere": {"Radius": .15}, "SpawnOffset": P(0, 0, 0), "LaunchWorldSoundEventId": S_ + klang, "Interactions": {"ProjectileHit": {"Interactions": ["HB_TD_Geschoss_Weg"]}, "ProjectileMiss": {"Interactions": ["HB_TD_Geschoss_Weg"]}}})

# ---------------------------------------------------------------- Zauberkräfte: Teilchen, Farbe des Gegners, bei Eis auch das Tempo
KRAFT = {"Eis": ("#9fe8ff", "#ffffff"), "Blitz": ("#fff27a", "#b9a6ff"), "Feuer": ("#ffb53a", "#ff4a1c"), "Gift": ("#9cf04a", "#3f8f2a")}
KOMBI = {"Eissturm": ("Eis", "Blitz"), "Dampf": ("Eis", "Feuer"), "Frostgift": ("Eis", "Gift"), "Plasma": ("Blitz", "Feuer"), "Giftsturm": ("Blitz", "Gift"), "Drachenfeuer": ("Feuer", "Gift")}   # wie in Kombi.java
spanne = lambda a, b: {"Min": a, "Max": b}
def teilchen(name, hell, dunkel, zahl, gross, tempo, weit):
    w = {a: spanne(-weit, weit) for a in "XYZ"}; g = lambda a, b: {"X": spanne(a, b)}
    out(f"Server/Particles/HytaleBuddy/{name}.particlespawner", {"RenderMode": "BlendAdd", "ParticleRotationInfluence": "Billboard", "LinearFiltering": True, "LightInfluence": 0, "MaxConcurrentParticles": zahl, "ParticleLifeSpan": spanne(.35, .7), "SpawnRate": spanne(1, 1), "EmitOffset": w,
        "Particle": {"Texture": "Particles/Textures/Basic/Glow.png", "FrameSize": {"Width": 32, "Height": 32}, "ScaleRatioConstraint": "OneToOne", "Animation": {"0": {"FrameIndex": spanne(0, 0), "Opacity": 1, "Color": hell, "Scale": g(gross, gross * 1.5)}, "100": {"Opacity": 0, "Color": dunkel, "Scale": g(gross * .2, gross * .4)}},
            "InitialAnimationFrame": {"FrameIndex": spanne(0, 0), "Opacity": 1, "Color": hell, "Scale": g(gross, gross * 1.5)}},
        "InitialVelocity": {"Speed": spanne(tempo * .5, tempo), "Yaw": spanne(-180, 180), "Pitch": spanne(-20, 90)}, "SpawnBurst": True, "TotalParticles": spanne(zahl * 2 // 3, zahl)})
    out(f"Server/Particles/HytaleBuddy/{name}.particlesystem", {"Spawners": [{"SpawnerId": name, "PositionOffset": P(0, 0, 0)}], "LifeSpan": 1.5, "CullDistance": 64, "BoundingRadius": 6, "IsImportant": True})
for n, (hell, dunkel) in KRAFT.items(): teilchen(f"HB_TD_{n}", hell, dunkel, 14, .35, 2.2, .35)
for n, (a, b) in KOMBI.items(): teilchen(f"HB_TD_{n}", KRAFT[a][0], KRAFT[b][0 if n != "Dampf" else 1], 24, .45, 3, .5)
teilchen("HB_TD_Funke", *KRAFT["Blitz"], 5, .3, .3, .08)
TEMPO = {"Eis": .5, "Eissturm": .5, "Dampf": .5, "Frostgift": .3}       # wie in Element.java und Kombi.java
for n, unten, oben in (("Eis", "#3aa8ff", "#d8f6ff"), ("Feuer", "#ff5a00", "#ffb040"), ("Gift", "#2f7a1c", "#a8f060"),
        ("Eissturm", "#3aa8ff", "#fff27a"), ("Dampf", "#ff7a3a", "#d8f6ff"), ("Frostgift", "#2f9a5c", "#c8f6ff"), ("Plasma", "#ff4aa0", "#fff27a"), ("Giftsturm", "#4fae1c", "#fff27a"), ("Drachenfeuer", "#4fae1c", "#ff7a20")):
    out(f"Server/Entity/Effects/HytaleBuddy/HB_TD_{n}.json", {"Name": f"server.hb.td.element.{n.lower()}", "Duration": 3, "OverlapBehavior": "Overwrite", "Debuff": True, "ApplicationEffects": {"EntityBottomTint": unten, "EntityTopTint": oben, **({"HorizontalSpeedMultiplier": TEMPO[n]} if n in TEMPO else {})}})

# ---------------------------------------------------------------- Blöcke, Texturen mit 32 x 32 Pixeln
rng = np.random.default_rng(5)
def flaeche(farbe, streuung=4, grob=2):
    n = rng.normal(0, streuung, (32 // grob, 32 // grob, 1)).repeat(grob, 0).repeat(grob, 1); a = np.full((32, 32, 4), 255, np.uint8)
    a[..., :3] = np.clip(np.array(farbe) + n, 0, 255); return Image.fromarray(a)
def rahmen(im, dunkel, hell=None):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 31, 31), outline=dunkel)
    if hell: d.line((1, 1, 30, 1), fill=hell); d.line((1, 1, 1, 30), fill=hell)
    return d
def ziegel(farbe, fuge):
    im = flaeche(farbe, 6, 4); d = ImageDraw.Draw(im)
    for r in range(4):
        d.line((0, r * 8, 31, r * 8), fill=fuge)
        for x in ((0, 16) if r % 2 else (8, 24)): d.line((x, r * 8, x, r * 8 + 7), fill=fuge)
    return im
T = {"Feld_Hell": flaeche((134, 188, 84), 5), "Feld_Dunkel": flaeche((116, 170, 72), 5), "Hecke": flaeche((52, 112, 50), 12, 2), "Mauer": ziegel((176, 172, 164), (132, 128, 122)), "Mauer_Dunkel": ziegel((122, 120, 126), (88, 86, 92)),
     "Pflaster": ziegel((196, 184, 160), (160, 148, 126)), "Fels": flaeche((116, 112, 118), 7, 4), "Fels_Dunkel": flaeche((74, 72, 82), 6, 4), "Stamm": flaeche((112, 78, 48), 6), "Laub": flaeche((70, 142, 58), 12), "Laub_Hell": flaeche((112, 168, 62), 12)}
T["Sockel"] = flaeche((206, 202, 194), 4); rahmen(T["Sockel"], (150, 146, 138), (228, 226, 220))
s = flaeche((206, 202, 194), 4); d = rahmen(s, (150, 146, 138)); d.rectangle((0, 0, 31, 5), fill=(226, 180, 60)); d.rectangle((0, 27, 31, 31), fill=(168, 164, 156)); T["Sockel_Seite"] = s
T["Laterne"] = flaeche((255, 224, 140), 3); rahmen(T["Laterne"], (92, 66, 40)).rectangle((1, 1, 30, 30), outline=(120, 86, 50))
T["Portal"] = flaeche((92, 40, 150), 10, 4); d = ImageDraw.Draw(T["Portal"]); d.arc((4, 4, 27, 27), 20, 300, fill=(214, 140, 255), width=2); d.arc((10, 10, 21, 21), 200, 480, fill=(240, 200, 255), width=2)
def bretter(farbe):
    im = flaeche(farbe, 6, 2); d = ImageDraw.Draw(im); f = tuple(int(c * .68) for c in farbe)
    for y in (0, 8, 16, 24): d.line((0, y, 31, y), fill=f)
    for y, x in ((0, 20), (8, 9), (16, 26), (24, 14)): d.line((x, y, x, y + 7), fill=f)
    return im
T |= {"Holz": bretter((150, 104, 62)), "Holz_Dunkel": bretter((98, 66, 42)), "Dach_Rot": ziegel((184, 70, 52), (132, 44, 36)), "Dach_Blau": ziegel((70, 98, 168), (44, 64, 118)), "Dach_Lila": ziegel((126, 82, 168), (84, 50, 120)), "Putz": flaeche((236, 224, 200), 5, 4), "Wasser": flaeche((66, 150, 226), 9, 4),
      "Heu": flaeche((222, 184, 86), 14, 2), "Pilzhut": flaeche((206, 60, 54), 4), "Pilzstiel": flaeche((240, 230, 210), 5), "Weg": flaeche((190, 160, 112), 8, 2), "Statue": ziegel((104, 98, 122), (74, 68, 92)), "Stoff_Gelb": flaeche((244, 196, 70), 4), "Stoff_Rot": flaeche((206, 62, 58), 4), "Gerippe": flaeche((232, 226, 206), 6, 4)}
d = ImageDraw.Draw(T["Pilzhut"]); [d.ellipse((x, y, x + g, y + g), fill=(250, 244, 236)) for x, y, g in ((3, 4, 8), (18, 2, 6), (22, 17, 8), (8, 19, 9))]
T["Fenster"] = flaeche((255, 220, 130), 4); d = ImageDraw.Draw(T["Fenster"]); d.rectangle((0, 0, 31, 31), outline=(98, 66, 42), width=3); d.line((16, 0, 16, 31), fill=(98, 66, 42), width=2); d.line((0, 16, 31, 16), fill=(98, 66, 42), width=2)
T["Kristall"] = flaeche((150, 90, 236), 14, 4); d = ImageDraw.Draw(T["Kristall"]); d.line((4, 31, 14, 0), fill=(226, 190, 255), width=2); d.line((20, 31, 28, 6), fill=(206, 160, 255), width=2)
T["Glut"] = flaeche((226, 90, 30), 20, 4); T["Fahne_Rot"] = flaeche((180, 44, 52), 3); ImageDraw.Draw(T["Fahne_Rot"]).polygon([(16, 7), (24, 16), (16, 25), (8, 16)], fill=(40, 26, 40))
for n, f in (("Eis", (120, 210, 250)), ("Blitz", (250, 226, 90)), ("Feuer", (250, 120, 40)), ("Gift", (130, 214, 70))):
    s = flaeche((206, 202, 194), 4); d = rahmen(s, (150, 146, 138)); d.rectangle((0, 0, 31, 9), fill=f); d.rectangle((0, 27, 31, 31), fill=(168, 164, 156)); d.polygon([(16, 12), (22, 18), (16, 24), (10, 18)], fill=f); T[f"Sockel_{n}"] = s
FARBE = {"Eis": (120, 210, 250), "Blitz": (250, 226, 90), "Feuer": (250, 120, 40), "Gift": (130, 214, 70)}
for n, (a, b) in KOMBI.items():      # oben die eine Farbe, unten die andere, dazwischen ein Stern aus beiden
    s = flaeche((92, 84, 112), 4); d = rahmen(s, (56, 50, 72)); d.rectangle((0, 0, 31, 8), fill=FARBE[a]); d.rectangle((0, 23, 31, 31), fill=FARBE[b])
    d.polygon([(16, 10), (22, 16), (10, 16)], fill=FARBE[a]); d.polygon([(16, 22), (22, 16), (10, 16)], fill=FARBE[b]); T[f"Sockel_{n}"] = s
def moos(im, farbe, zahl, saat):
    r = np.random.default_rng(saat); d = ImageDraw.Draw(im)
    for _ in range(zahl): x, y = r.integers(0, 28, 2); d.rectangle((x, y, x + r.integers(1, 6), y + r.integers(0, 3)), fill=farbe)
    return im
T |= {"Moor_Hell": flaeche((128, 116, 150), 6), "Moor_Dunkel": flaeche((104, 94, 128), 6), "Ruine": moos(ziegel((92, 88, 110), (58, 54, 74)), (70, 104, 82), 9, 1), "Burgstein": ziegel((104, 98, 128), (68, 62, 90)), "Burgstein_Dunkel": ziegel((70, 64, 92), (44, 40, 62)),
      "Pfad": moos(ziegel((112, 104, 122), (76, 70, 88)), (84, 96, 86), 6, 2), "Totholz": flaeche((72, 62, 66), 7), "Laub_Lila": flaeche((92, 58, 116), 13), "Laub_Finster": flaeche((44, 74, 72), 11), "Fahne_Lila": flaeche((112, 52, 168), 3), "Grabstein": moos(flaeche((132, 130, 146), 6, 4), (86, 112, 90), 5, 3),
      "Pilzhut_Blau": flaeche((52, 150, 196), 6), "Sumpf": flaeche((96, 220, 120), 16, 4), "Seelenlicht": flaeche((130, 246, 220), 5)}
ImageDraw.Draw(T["Fahne_Lila"]).polygon([(16, 7), (24, 16), (16, 25), (8, 16)], fill=(150, 240, 220)); rahmen(T["Seelenlicht"], (40, 44, 62)).rectangle((1, 1, 30, 30), outline=(58, 64, 86))
d = ImageDraw.Draw(T["Pilzhut_Blau"]); [d.ellipse((x, y, x + g, y + g), fill=(190, 246, 255)) for x, y, g in ((3, 4, 8), (18, 2, 6), (22, 17, 8), (8, 19, 9))]
T["Fahne_Blau"] = flaeche((44, 92, 190), 3); ImageDraw.Draw(T["Fahne_Blau"]).polygon([(16, 7), (24, 16), (16, 25), (8, 16)], fill=(250, 200, 60))
T["Start"] = flaeche((60, 64, 74), 2); d = rahmen(T["Start"], (240, 180, 40)); d.ellipse((5, 5, 26, 26), fill=(52, 160, 70), outline=(24, 90, 40)); d.polygon([(12, 9), (12, 22), (23, 15.5)], fill=(255, 255, 255))
s = flaeche((40, 112, 220), 5, 4); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 31), outline=(180, 220, 255), width=2); d.polygon([(16, 5), (5, 15), (8, 15), (8, 26), (24, 26), (24, 15), (27, 15)], fill=(255, 255, 255)); d.rectangle((14, 18, 18, 26), fill=(40, 112, 220)); T["Heimreise"] = s
bauen = lambda hinweis: {"InteractionHint": f"server.interactionHints.{hinweis}", "Interactions": {"Use": "Root_HB_TD_Bauen"}}
BLOECKE = {   # Klang, Zusatz. Alle Blöcke gibt es nur in dieser Welt, darum ohne Kategorie und nicht abbaubar.
    "Feld_Hell": ("Stone", bauen("hb_td_feld")), "Feld_Dunkel": ("Stone", bauen("hb_td_feld")), "Sockel": ("Stone", bauen("hb_td_figur")), "Hecke": ("Stone", {}), "Mauer": ("Stone", {}), "Mauer_Dunkel": ("Stone", {}), "Pflaster": ("Stone", {}),
    "Fels": ("Stone", {}), "Fels_Dunkel": ("Stone", {}), "Stamm": ("Stone", {}), "Laub": ("Stone", {}), "Laub_Hell": ("Stone", {}), "Laterne": ("Glass", {"Light": {"Color": "#fc8", "Radius": 10}}), "Portal": ("Glass", {"Light": {"Color": "#a4f", "Radius": 9}}), "Fahne_Blau": ("Stone", {}),
    "Start": ("Metal", {"Light": {"Color": "#6f8", "Radius": 8}, "InteractionHint": "server.interactionHints.hb_td_start", "Interactions": {"Use": "Root_HB_TD_Welle"}}),
    "Heimreise": ("Stone", {"Light": {"Color": "#8cf", "Radius": 10}, "InteractionHint": "server.interactionHints.hb_td_heim", "Interactions": {"Use": "Root_HB_TD_Heim"}})}
BLOECKE |= {n: ("Stone", {}) for n in "Holz Holz_Dunkel Dach_Rot Dach_Blau Dach_Lila Putz Heu Pilzhut Pilzstiel Weg Statue Stoff_Gelb Stoff_Rot Gerippe Fahne_Rot Wasser".split()}
BLOECKE |= {"Fenster": ("Glass", {"Light": {"Color": "#fc8", "Radius": 7}}), "Kristall": ("Glass", {"Light": {"Color": "#a4f", "Radius": 9}}), "Glut": ("Stone", {"Light": {"Color": "#f62", "Radius": 9}})}
BLOECKE |= {n: ("Stone", bauen("hb_td_feld")) for n in ("Moor_Hell", "Moor_Dunkel")} | {n: ("Stone", {}) for n in "Ruine Burgstein Burgstein_Dunkel Pfad Totholz Laub_Lila Laub_Finster Fahne_Lila Grabstein".split()}
BLOECKE |= {"Pilzhut_Blau": ("Stone", {"Light": {"Color": "#4bf", "Radius": 8}}), "Sumpf": ("Stone", {"Light": {"Color": "#6f8", "Radius": 8}}), "Seelenlicht": ("Glass", {"Light": {"Color": "#9fe", "Radius": 13}})}
BLOECKE |= {f"Sockel_{n}": ("Stone", {**bauen("hb_td_figur"), "Light": {"Color": KRAFT[b][0], "Radius": 7}}) for n, (a, b) in KOMBI.items()}
BLOECKE |= {f"Sockel_{n}": ("Stone", {**bauen("hb_td_figur"), "Light": {"Color": f[0], "Radius": 5}}) for n, f in KRAFT.items()}
texte = {"de-DE": {}, "en-US": {}}
def text(k, de, en): texte["de-DE"][k] = texte["en-US"][k] = en  # Wunsch: im Spiel immer Englisch. Der deutsche Text bleibt nur hier stehen, als Übersetzungshilfe.
for k, im in T.items(): png(f"BlockTextures/HytaleBuddy/HB_TD_{k}.png", im)
bt = lambda k: f"BlockTextures/HytaleBuddy/HB_TD_{k}.png"
for k, (klang, mehr) in BLOECKE.items():
    i = f"HB_TD_{k}"; mitte = np.asarray(T[k].convert("RGB")).reshape(-1, 3).mean(0).astype(int); png(f"Icons/ItemsGenerated/{i}.png", T[k].resize((64, 64), Image.NEAREST))
    tex = {"UpDown": bt("Sockel"), "Sides": bt("Sockel_Seite")} if k == "Sockel" else {"UpDown": bt("Sockel"), "Sides": bt(k)} if k.startswith("Sockel_") else {"All": bt(k)}
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", "PlayerAnimationsId": "Block", "BlockType": {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{**tex, "Weight": 1}],
        "ParticleColor": "#%02x%02x%02x" % tuple(mitte), "BlockSoundSetId": klang, "BlockParticleSetId": "Stone", **mehr}})

# Kleine Deko aus eigenen Modellen, 32 Einheiten = 1 Block. Pflanzen kann man durchlaufen.
atlas_wahl("Deko")
def pflanze(farben, zahl, hoch, saat):
    r = np.random.default_rng(saat); kids = []
    for i in range(zahl):
        x, z = r.uniform(-10, 10, 2); h_ = hoch * r.uniform(.7, 1.15); f = farben[i % len(farben)]
        kids += [node(f"Stiel{i}", (x, h_ / 2, z), (2, h_, 2), (70, 140, 60)), node(f"Bluete{i}", (x, h_, z), (7, 4, 7), f), node(f"Mitte{i}", (x, h_ + 2, z), (3, 2, 3), (250, 220, 90))]
    return kids
halme = lambda: [node(f"Halm{i}", (x, h_ / 2, z), (3, h_, 3), (96 + i * 5, 168, 70), dreh=rot(x * 1.2, z * 1.2)) for i, (x, z, h_) in enumerate(((-9, 3, 14), (-4, -7, 18), (1, 5, 20), (6, -3, 16), (10, 7, 13), (3, -10, 12), (-10, -9, 11)))]
DEKO = {"Blumen_Rot": (pflanze([(226, 62, 70), (250, 130, 140)], 5, 15, 1), True, None), "Blumen_Blau": (pflanze([(80, 120, 236), (160, 120, 240)], 5, 15, 2), True, None), "Blumen_Weiss": (pflanze([(250, 250, 244), (250, 214, 90)], 6, 13, 3), True, None), "Gras": (halme(), True, None),
    "Leuchtpilze": ([n for i, (x, z, h_) in enumerate(((-6, 3, 12), (5, -5, 18), (8, 8, 8))) for n in (node(f"S{i}", (x, h_ / 2, z), (4, h_, 4), WEISS), node(f"H{i}", (x, h_ + 2, z), (12, 6, 12), (110, 230, 250), "licht"))], True, "#6ef"),
    "Fackel": ([node("Stab", (0, 11, 0), (4, 22, 4), HOLZ), node("Korb", (0, 22, 0), (8, 4, 8), DUNKEL), node("Feuer1", (0, 28, 0), (7, 9, 7), (255, 170, 50), "licht"), node("Feuer2", (0, 32, 0), (4, 7, 4), (255, 236, 130), "licht")], True, "#fa5"),
    "Fass": ([node("Fass", (0, 15, 0), (24, 30, 24), HOLZ, "falten"), node("Ring1", (0, 8, 0), (26, 3, 26), DUNKEL), node("Ring2", (0, 23, 0), (26, 3, 26), DUNKEL), node("Deckel", (0, 30.5, 0), (20, 1.5, 20), (176, 126, 76))], False, None),
    "Kiste": ([node("Kiste", (0, 13, 0), (26, 26, 26), (176, 126, 76)), *[node(f"Kante{i}", (x, 13, z), (4, 28, 4), LEDER) for i, (x, z) in enumerate(((-12, -12), (12, -12), (-12, 12), (12, 12)))], node("Obst1", (-5, 28, 4), (8, 6, 8), (214, 60, 50)), node("Obst2", (6, 28, -4), (8, 6, 8), (240, 170, 50)), node("Obst3", (5, 28, 7), (7, 6, 7), (120, 190, 70))], False, None),
    "Kristalle": ([node("K1", (0, 13, 0), (8, 26, 8), (176, 110, 250), "licht", dreh=rot(0, 6)), node("K2", (8, 8, 4), (6, 17, 6), (206, 150, 255), "licht", dreh=rot(10, -22)), node("K3", (-8, 7, -5), (6, 15, 6), (150, 90, 236), "licht", dreh=rot(-14, 20))], True, "#a4f"),
    "Schaedel": ([node("Schaedel", (0, 9, 0), (16, 14, 16), (232, 226, 206)), node("Kiefer", (0, 2, 3), (11, 4, 11), (214, 206, 184)), node("AugeL", (4, 9, 8), (4, 5, 1.5), SCHWARZ), node("AugeR", (-4, 9, 8), (4, 5, 1.5), SCHWARZ)], True, None)}
for k, (kids, frei, licht) in DEKO.items():
    i = f"HB_TD_{k}"; out(f"Common/Blocks/HytaleBuddy_TD/{k}.blockymodel", {"nodes": kids, "format": "prop", "lod": "auto"})
png("Blocks/HytaleBuddy_TD/Deko.png", bild_von("Deko"))
for k, (kids, frei, licht) in DEKO.items():
    i = f"HB_TD_{k}"; b = zeichne(str(R / f"Common/Blocks/HytaleBuddy_TD/{k}.blockymodel"), str(R / "Common/Blocks/HytaleBuddy_TD/Deko.png"), 28, 20, 120); b.thumbnail((62, 62), Image.LANCZOS); sym = Image.new("RGBA", (64, 64)); sym.paste(b, ((64 - b.width) // 2, (64 - b.height) // 2)); png(f"Icons/ItemsGenerated/{i}.png", sym)
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", "PlayerAnimationsId": "Block", "BlockType": {"Material": "Empty" if frei else "Solid", "DrawType": "Model", "Opacity": "Transparent", "CustomModel": f"Blocks/HytaleBuddy_TD/{k}.blockymodel",
        "CustomModelTexture": [{"Texture": "Blocks/HytaleBuddy_TD/Deko.png", "Weight": 1}], "ParticleColor": "#8a6a44", "BlockSoundSetId": "Stone", "BlockParticleSetId": "Stone", **({"Light": {"Color": licht, "Radius": 8}} if licht else {})}})

# ---------------------------------------------------------------- Bilder der Figuren fürs Menü, Fahrkarte
def ding(name, bild, breite, hoch, tiefe=2):     # flacher Gegenstand; der untere Teil der Textur bleibt durchsichtig für die schmalen Seiten
    b, h = bild.size; t = Image.new("RGBA", (64, 64)); t.paste(bild, (0, 0)); l = lambda x, y: {"offset": {"x": x, "y": y}, "mirror": {"x": False, "y": False}, "angle": 0}; assert h <= 60 - tiefe and b <= 40
    n = node("Scheibe", (0, h / 2 - 4, 0), (b, h, tiefe), STAHL); n["shape"]["textureLayout"] = {"front": l(0, 0), "back": l(0, 0), "top": l(0, 61), "bottom": l(0, 61), "left": l(60, 0), "right": l(60, 0)}
    png(f"Items/HytaleBuddy/{name}.png", t); out(f"Common/Items/HytaleBuddy/{name}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=[n])])], "format": "prop", "lod": "auto"})
    return {"Model": f"Items/HytaleBuddy/{name}.blockymodel", "Texture": f"Items/HytaleBuddy/{name}.png"}
def portrait(b, breite, winkel=28):
    if b.startswith("Zentaur"): winkel = 52      # sonst sieht man das Pferd nicht
    return zeichne(str(R / f"Common/NPC/HytaleBuddy/TD/{b}/Model.blockymodel"), str(R / f"Common/NPC/HytaleBuddy/TD/{MODELLE[b][5]}.png"), winkel, 12, breite)
for n in FIGUREN:
    for st in (1, 2, 3):
        b = portrait(f"{n}_{st}", 220); b.thumbnail((62, 62), Image.LANCZOS); sym = Image.new("RGBA", (64, 64)); sym.paste(b, ((64 - b.width) // 2, (64 - b.height) // 2)); i = f"HB_TD_Bild_{n}_{st}"; png(f"Icons/ItemsGenerated/{i}.png", sym)
        klein = sym.resize((32, 32), Image.LANCZOS); a = np.asarray(klein).copy(); a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
        out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"TranslationProperties": {"Name": f"server.npcRoles.HB_TD_{n}.name"}, "MaxStack": 1, "PlayerAnimationsId": "Item", "Icon": f"Icons/ItemsGenerated/{i}.png", **ding(i, Image.fromarray(a), 32, 32)})
def fahrkarte(n, grund, rand, stein, tor, reise):
    k = Image.new("RGBA", (32, 20), grund); d = ImageDraw.Draw(k); d.rectangle((0, 0, 31, 19), outline=rand); d.rectangle((4, 8, 12, 16), fill=stein); [d.rectangle((x, 5, x + 1, 8), fill=stein) for x in (4, 7, 11)]; d.rectangle((7, 12, 9, 16), fill=tor)
    d.line((16, 6, 28, 6), fill=(255, 255, 255)); d.line((16, 10, 26, 10), fill=rand); d.line((16, 14, 23, 14), fill=(255, 255, 255))
    s = Image.new("RGBA", (64, 64)); s.paste(k.resize((60, 38), Image.NEAREST), (2, 13)); png(f"Icons/ItemsGenerated/{n}.png", s.rotate(18, Image.BICUBIC))
    out(f"Server/Item/Items/HytaleBuddy/{n}.json", {"TranslationProperties": {"Name": f"server.items.{n}.name", "Description": f"server.items.{n}.description"}, "Categories": ["Items.Tools"], "Quality": "Epic", "ItemLevel": 10, "MaxStack": 1, "PlayerAnimationsId": "Item", **ding(n, k, 32, 20),
        "Icon": f"Icons/ItemsGenerated/{n}.png", "Interactions": {"Secondary": reise}, "Recipe": {"TimeSeconds": 2, "KnowledgeRequired": False, "Input": [{"ItemId": "Ingredient_Bar_Iron", "Quantity": 1}], "BenchRequirement": [{"Type": "Crafting", "Id": "Workbench", "Categories": ["Workbench_Survival"]}]}})
n = "Fahrkarte_TowerDefense"; n2 = n + "_Dark"
fahrkarte(n, (62, 128, 70), (250, 200, 60), (206, 202, 194), (60, 50, 46), "Root_HB_TD_Reise"); fahrkarte(n2, (58, 40, 88), (150, 240, 220), (150, 140, 180), (150, 240, 220), "Root_HB_TD_Reise_Dark")
def einmal(name, inter, pause=3): out(I + f"{name}.json", inter); out(RI + f"Root_{name}.json", {"RequireNewClick": True, "Cooldown": {"Id": name, "Cooldown": pause}, "Interactions": [name]})
for name, welt in (("HB_TD_Reise", WELT), ("HB_TD_Reise_Dark", DUNKEL_WELT)): einmal(name, {"Type": "TeleportInstance", "InstanceName": welt, "InstanceKey": SCHLUESSEL[welt], "PersonalReturnPoint": True, "PositionOffset": P(0, 0, 0)})
einmal("HB_TD_Heim", {"Type": "ExitInstance"})
einmal("HB_TD_Bauen", {"Type": "HB_TdBauen"}, .3); einmal("HB_TD_Welle", {"Type": "HB_TdWelle"}, 1)

# ---------------------------------------------------------------- Klänge
SR = 44100; r2 = np.random.default_rng(9)
def snd(name, x, art="Moderate", laut=-5):
    x = x / np.abs(x).max() * .8; ziel = R / f"Common/Sounds/HytaleBuddy/TD/{name}.ogg"; ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        with wave.open(f"{tmp}/t.wav", "wb") as w: w.setparams((1, 2, SR, 0, "NONE", "")); w.writeframes((x * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/t.wav", "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1", str(ziel)], check=True)
    out(f"Server/Audio/SoundEvents/SFX/HytaleBuddy/TD/{S_}{name}.json", {"Parent": f"SFX_Attn_{art}", "Layers": [{"Files": [f"Sounds/HytaleBuddy/TD/{name}.ogg"]}], "Volume": laut})
zeit = lambda s: np.arange(int(s * SR)) / SR; ton = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR); rausch = lambda n, k: np.convolve(r2.normal(size=n), np.ones(k) / math.sqrt(k), "same"); sanft = lambda t: np.minimum(1, t / .004) * np.clip((t[-1] - t) / .05, 0, 1)
def melodie(noten, lang):
    t = zeit(lang); x = 0 * t
    for start, f, dauer in noten:
        u = np.maximum(0, t - start); x += (t >= start) * (np.sin(2 * np.pi * f * u) + .5 * np.sin(4 * np.pi * f * u) + .25 * np.sin(6 * np.pi * f * u)) * np.exp(-u * 3 / dauer) * np.minimum(1, u / .006)
    return x * sanft(t)
snd("Welle", melodie([(0, 294, .5), (.22, 294, .3), (.38, 392, .9), (.38, 294, .9)], 1.4), "Loud", -5); snd("Geschafft", melodie([(0, 523, .4), (.14, 659, .4), (.28, 784, .4), (.44, 1047, 1.2), (.44, 784, 1.2)], 1.8), "Loud", -4)
snd("Sieg", melodie([(0, 392, .4), (.18, 523, .4), (.36, 659, .4), (.54, 784, .7), (.9, 659, .4), (1.08, 1047, 1.8), (1.08, 784, 1.8), (1.08, 523, 1.8)], 3.2), "Loud", -2); snd("Verloren", melodie([(0, 392, .5), (.3, 330, .5), (.6, 262, 1.2), (.6, 196, 1.2)], 1.8), "Loud", -4)
snd("Muenze", melodie([(0, 1568, .15), (.06, 2093, .3)], .4), laut=-16); snd("Leben", melodie([(0, 220, .3), (.12, 165, .6)], .7), "Loud", -5); snd("Kombi", melodie([(0, 392, .3), (.07, 523, .3), (.14, 659, .3), (.21, 784, .4), (.3, 1175, .9), (.3, 880, .9)], 1.3), laut=-6); snd("Ausbau", melodie([(0, 523, .2), (.08, 784, .2), (.16, 1047, .5)], .8), laut=-8)
t = zeit(.3); snd("Bauen", (rausch(t.size, 20) * np.exp(-t * 26) + 1.2 * ton(70 + 120 * np.exp(-t * 30)) * np.exp(-t * 12)) * sanft(t), laut=-6)
t = zeit(.22); snd("Pfeil", (rausch(t.size, 5) * np.exp(-((t - .05) / .04) ** 2) + .7 * ton(320 - 500 * t) * np.exp(-t * 26)) * sanft(t), laut=-13)
t = zeit(.5); snd("Zauber", (ton(500 + 900 * t) * (1 + .4 * ton(0 * t + 18)) * np.exp(-t * 6) + .3 * ton(1000 + 1800 * t) * np.exp(-t * 8)) * sanft(t), laut=-13)
t = zeit(.45); snd("Knall", np.tanh(1.5 * (ton(60 + 160 * np.exp(-t * 14)) * np.exp(-t * 9) + .5 * rausch(t.size, 14) * np.exp(-t * 12))) * sanft(t), laut=-10)
t = zeit(.5); snd("Kanone", np.tanh(2 * (ton(50 + 130 * np.exp(-t * 20)) * np.exp(-t * 11) + .7 * rausch(t.size, 8) * np.exp(-t * 18))) * sanft(t), laut=-9)
t = zeit(.4); snd("Fauchen", rausch(t.size, 9) * np.exp(-((t - .12) / .11) ** 2) * sanft(t), laut=-17)
t = zeit(.35); snd("Blitz", rausch(t.size, 2) * (np.sin(2 * np.pi * 31 * t) > .1) * np.exp(-t * 11) * sanft(t), laut=-15)
t = zeit(.25); snd("Schwert", (rausch(t.size, 3) * np.exp(-((t - .06) / .03) ** 2) + .35 * (ton(0 * t + 2300) + ton(0 * t + 3150)) * np.exp(-np.maximum(0, t - .08) * 22) * (t > .08)) * sanft(t), laut=-13)

# ---------------------------------------------------------------- Texte, Welt und Programm
for b, de, en in (("Ritter", "Ritter", "Knight"), ("Schuetze", "Elfenschütze", "Elf Archer"), ("Magier", "Magier", "Wizard"), ("Kobold", "Kobold", "Goblin"), ("Ork", "Ork", "Orc"), ("Troll", "Trollkönig", "Troll King"),
        ("Zwerg", "Zwergen-Bombardier", "Dwarf Bomber"), ("Drache", "Babydrache", "Baby Dragon"), ("Zentaur", "Zentaur", "Centaur"), ("Wolf", "Schattenwolf", "Shadow Wolf"), ("Golem", "Kristallgolem", "Crystal Golem"), ("Fledermaus", "Fledermaus", "Bat"), ("Gargoyle", "Gargoyle", "Gargoyle"), ("Schattendrache", "Schattendrache", "Shadow Dragon"), ("Deko", "Burgbewohner", "Castle Folk")): text(f"npcRoles.HB_TD_{b}.name", de, en)
text(f"items.{n2}.name", "Fahrkarte zur Schattenburg", "Shadow Castle Ticket"); text(f"items.{n2}.description", "Rechtsklick bringt dich zur Schattenburg, der größeren und dunkleren Karte. Zurück geht es durch das blaue Tor im Burghof.", "Right click to travel to the Shadow Castle, the bigger and darker map. The blue gate in the courtyard takes you back.")
text(f"items.{n}.name", "Fahrkarte zur Burgverteidigung", "Castle Defense Ticket"); text(f"items.{n}.description", "Rechtsklick bringt dich zur Burg. Zurück geht es durch das blaue Tor im Burghof.", "Right click to travel to the castle. The blue gate in the courtyard takes you back.")
for k, de, en in (("feld", "[{key}] drücken, um hier eine Figur aufzustellen", "Press [{key}] to place a unit here"), ("figur", "[{key}] drücken, um die Figur auszubauen", "Press [{key}] to upgrade or enchant this unit"), ("start", "[{key}] drücken, um die nächste Welle zu starten", "Press [{key}] to start the next wave"), ("heim", "[{key}] drücken, um nach Hause zu reisen", "Press [{key}] to travel home")): text(f"interactionHints.hb_td_{k}", de, en)
for k, de, en in (("titel", "Burgverteidigung", "Castle Defense"), ("titel.dunkel", "Schattenburg", "Shadow Castle"), ("untertitel.dunkel", "Verteidigt den großen Irrgarten in der Dämmerung", "Defend the big maze at dusk"), ("untertitel", "Stellt Figuren auf und haltet die Gegner auf", "Place your units and stop the enemies"), ("muenzen", "Münzen: {anzahl}", "Coins: {anzahl}"), ("leben", "Leben: {anzahl}", "Lives: {anzahl}"),
        ("welle", "Welle {nr} von {alle}", "Wave {nr} of {alle}"), ("bauzeit", "Figuren aufstellen, dann den grünen Knopf drücken", "Place units, then start the wave with any green button"), ("bauzeit.flieger", "Fliegende Gegner kommen! Nur Bögen treffen sie.", "Flying enemies are next! Only bows can hit them."), ("countdown", "Nächste Welle in {sekunden} s. Jetzt starten bringt +{anzahl} Münzen", "Next wave in {sekunden} s. Start now for +{anzahl} coins"), ("flieger", "Sie fliegen! Nur Bögen treffen sie.", "Some of them fly! Only bows can hit them."), ("boss.drache", "Der Schattendrache kommt!", "The Shadow Dragon is coming!"), ("gegner", "Noch {anzahl} Gegner", "{anzahl} enemies left"), ("ende", "Der grüne Knopf startet ein neues Spiel", "The green button starts a new game"),
        ("welle.unter", "{anzahl} Gegner kommen", "{anzahl} enemies are coming"), ("boss", "Der Trollkönig kommt!", "The Troll King is coming!"), ("geschafft", "Welle {nr} geschafft!", "Wave {nr} cleared!"), ("geschafft.unter", "Ihr bekommt {anzahl} Münzen", "You get {anzahl} coins"),
        ("sieg", "Die Burg ist gerettet!", "The castle is saved!"), ("sieg.unter", "Alle Wellen geschafft, noch {anzahl} Leben übrig", "All waves cleared, {anzahl} lives left"), ("verloren", "Die Burg ist gefallen", "The castle has fallen"), ("verloren.unter", "Der grüne Knopf startet ein neues Spiel", "The green button starts a new game"),
        ("neu", "Neues Spiel! Stellt eure Figuren auf.", "New game! Place your units."), ("laeuft", "Die Welle läuft schon.", "The wave is already running."), ("keinefigur", "Stellt zuerst mindestens eine Figur auf.", "Place at least one unit first."), ("vorbei", "Das Spiel ist vorbei. Der grüne Knopf startet ein neues.", "The game is over. The green button starts a new one."),
        ("zuteuer", "Dafür fehlen noch {anzahl} Münzen.", "You need {anzahl} more coins."), ("versperrt", "Hier geht es nicht: Ein Weg zur Burg muss frei bleiben.", "Not here: one path to the castle must stay open."), ("besetzt", "Hier läuft gerade ein Gegner. Versuch es gleich noch einmal.", "An enemy is walking here. Try again in a moment."),
        ("belegt", "Hier steht schon etwas.", "Something is already here."), ("menue.neu", "Welche Figur soll hier stehen?", "Which unit should stand here?"), ("menue.figur", "{name}, Stufe {stufe} von 3", "{name}, level {stufe} of 3"), ("menue.geld", "Ihr habt {anzahl} Münzen", "You have {anzahl} coins"),
        ("ritter", "Nahkampf. Haut kräftig zu, aber nur direkt neben sich.", "Melee. Hits hard, but only right next to it."), ("schuetze", "Fernkampf. Schießt weit, immer auf einen Gegner.", "Ranged. Shoots far, one enemy at a time."), ("magier", "Zauberkugel. Trifft mehrere Gegner auf einmal.", "Magic orb. Hits several enemies at once."),
        ("werte", "Schaden {schaden}, Reichweite {weite}, alle {pause} s", "Damage {schaden}, range {weite}, every {pause} s"), ("nachher", "Nach dem Ausbau: Schaden {schaden}, Reichweite {weite}", "After the upgrade: damage {schaden}, range {weite}"), ("fertig", "Höchste Stufe erreicht", "Highest level reached"),
        ("kaufen", "Kaufen: {preis}", "Buy: {preis}"), ("ausbauen", "Ausbauen: {preis}", "Upgrade: {preis}"), ("verkaufen", "Verkaufen: +{preis}", "Sell: +{preis}"), ("starten", "Welle starten", "Start wave"),
        ("zwerg", "Bomben. Langsam, aber mit großem Knall.", "Bombs. Slow, but with a big blast."), ("drache", "Speit Feuer auf alle, die nah beieinander sind.", "Breathes fire on enemies close together."), ("zentaur", "Langbogen. Sehr weit und sehr stark.", "Longbow. Very far and very strong."), ("luft", "Trifft auch fliegende Gegner", "Also hits flying enemies"),
        ("vonselbst.an", "Wellen von selbst: an", "Automatic waves: on"), ("vonselbst.aus", "Wellen von selbst: aus", "Automatic waves: off"), ("element.titel", "Zauberkraft dazu", "Add a magic power"), ("element.schon", "Diese Kraft hat die Figur schon.", "This unit already has that power."), ("element.kaufen", "{name}: {preis}", "{name}: {preis}"), ("element.aktiv", "{name} (aktiv)", "{name} (active)"),
        ("element.kombinieren", "Mit einer zweiten Kraft kombinieren", "Combine it with a second power"), ("element.fertig", "Kombiniert: {name}", "Combined: {name}"),
        ("element.eissturm", "Eissturm", "Ice Storm"), ("element.dampf", "Dampfstoß", "Steam Blast"), ("element.frostgift", "Frostgift", "Frostbite"), ("element.plasma", "Plasma", "Plasma"), ("element.giftsturm", "Giftsturm", "Toxic Storm"), ("element.drachenfeuer", "Drachenfeuer", "Dragonfire"),
        ("element.eissturm.text", "Eis und Blitz: springt auf vier über, alle werden langsam", "Ice + Lightning: jumps to four and slows them all"), ("element.dampf.text", "Eis und Feuer: platzt und trifft alle ringsum", "Ice + Fire: bursts and hits everyone nearby"), ("element.frostgift.text", "Eis und Gift: fast eingefroren, stärkeres Gift", "Ice + Poison: almost frozen, stronger poison"),
        ("element.plasma.text", "Blitz und Feuer: springt mit voller Kraft, alle brennen", "Lightning + Fire: strong jumps that burn"), ("element.giftsturm.text", "Blitz und Gift: Gift springt weiter, wenn einer fällt", "Lightning + Poison: jumps on when an enemy falls"), ("element.drachenfeuer.text", "Feuer und Gift: Gegner explodieren, wenn sie fallen", "Fire + Poison: enemies explode when they fall"),
        ("element.eis", "Eis", "Ice"), ("element.blitz", "Blitz", "Lightning"), ("element.feuer", "Feuer", "Fire"), ("element.gift", "Gift", "Poison"),
        ("element.eis.text", "Macht Gegner langsam", "Slows enemies down"), ("element.blitz.text", "Springt auf zwei weitere über", "Jumps to two more enemies"), ("element.feuer.text", "Brennt kurz und stark weiter", "Burns hard for a short time"), ("element.gift.text", "Wirkt lange, jeder Treffer stärker", "Lasts long, grows with every hit")): text(f"hb.td.{k}", de, en)
for sprache, x in texte.items(): out(f"Server/Languages/{sprache}/server.lang", "".join(f"{a} = {b}\n" for a, b in x.items()))
shutil.copytree(HIER / "ui", R / "Common/UI/Custom/HytaleBuddy")
out("manifest.json", {"Group": "HytaleBuddy", "Name": "TowerDefense", "Version": VER, "Description": "A tower defense world: place units, upgrade them and stop the waves of enemies.", "Authors": [{"Name": "Hytale-Buddy"}], "Main": "hytalebuddy.towerdefense.TowerDefense", "ServerVersion": "^0.8.0", "IncludesAssetPack": True})
U = "Env_Zone1_Plains"; lage = lambda a, b, n=None: {"From": a, "To": b, **({"BlockType": n} if n else {}), "Environment": U}
for welt, name, uhr, gras, zusatz in ((WELT, "Castle Defense", "10:00", "#5b9e28", ""), (DUNKEL_WELT, "Shadow Castle", "19:30", "#3f5a4c", ".dunkel")):     # um 19:12 geht die Sonne unter
    out(f"Server/Instances/{welt}/instance.bson", {"Version": 5, "DisplayName": name, "Seed": 1, "SpawnProvider": {"Id": "Global", "SpawnPoint": {"X": .5, "Y": G + 1.1, "Z": 31.5, "Pitch": 0, "Yaw": 0, "Roll": 0}},
        "WorldGen": {"Type": "Flat", "Tint": gras, "Layers": [lage(0, 1, "Rock_Bedrock"), lage(1, G - 3, "Rock_Stone"), lage(G - 3, G, "Soil_Dirt"), lage(G, G + 1, "Soil_Grass"), lage(G + 1, 320)]}, "ChunkStorage": {"Type": "Hytale"}, "IsSpawningNPC": False, "ForcedWeather": "Zone1_Sunny",
        "GameTime": f"0001-01-01T{uhr}:00Z", "IsGameTimePaused": True, "DeleteOnUniverseStart": False, "DeleteOnRemove": False, "Plugin": {"Instance": {"RemovalConditions": [], "InheritWorldSettings": True, "InstanceKey": SCHLUESSEL[welt],
        "Discovery": {"TitleKey": "server.hb.td.titel" + zusatz, "SubtitleKey": "server.hb.td.untertitel" + zusatz, "Display": True, "AlwaysDisplay": True, "Duration": 4}}}})
subprocess.run(["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "--release", "25", "-Xlint:deprecation", "-cp", os.path.expanduser("~/srv/Server-0.8.3.jar"), "-d", str(R), *map(str, sorted((HIER / "java").rglob("*.java")))], check=True)
for f in ("feld.txt", "feld_dunkel.txt"): shutil.copy(HIER / "java/hytalebuddy/towerdefense" / f, R / "hytalebuddy/towerdefense" / f)

if os.environ.get("BILDER"):       # Bilder für die Prüfung und die Vorschau
    ziel = Path(os.environ["BILDER"]); ziel.mkdir(parents=True, exist_ok=True)
    for b in MODELLE: portrait(b, {"Kobold": 420, "Troll": 700}.get(b, 420)).save(ziel / f"{b}.png")
print("Spieldateien fertig, Texturen", {n: sum(r[1] for r in a[1]) for n, a in ATLANTEN.items()}, "Knoten", nummer[0])
