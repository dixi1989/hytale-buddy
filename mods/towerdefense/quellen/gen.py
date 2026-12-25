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

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / "inhalt"; VER = "1.0.1"
sys.path.insert(0, str(MOD.parent.parent / "werkzeuge"))
from vorschau import zeichne
WELT = "HytaleBuddy_TowerDefense"; G = 80
for teil in ("Common", "hytalebuddy", "Server/Item", "Server/NPC", "Server/Models", "Server/Audio", "Server/Languages", "Server/ProjectileConfigs"):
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
atlas = np.zeros((1024, 1024, 4), np.uint8); regale = []; schon = {}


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


def schuetze(st):
    c = (GRUEN, (46, 124, 92), (34, 96, 70))[st - 1]; bogen = (HOLZ, (110, 66, 40), GOLD)[st - 1]
    waffe = [("Bogen1", (0, -28, 8), (4, 22, 5), bogen), ("Bogen2", (0, -14, 5), (4, 14, 4), bogen, "", (-25, 0)), ("Bogen3", (0, -42, 5), (4, 14, 4), bogen, "", (25, 0)), ("Sehne", (0, -28, 1), (1, 42, 1), WEISS)]
    hut = [("Kapuze", (0, 21, -2), (30, 13, 30), c), ("KapuzeH", (0, 10, -13), (30, 18, 5), c), ("KapuzeL", (13.5, 11, -4), (4, 16, 22), c), ("KapuzeR", (-13.5, 11, -4), (4, 16, 22), c), ("Zipfel", (0, 26, -14), (12, 8, 14), c), *([("Feder", (14, 30, -4), (3, 22, 6), ROT if st == 2 else GOLD, "", (-20, 0))] if st > 1 else [])]
    koecher = [("Koecher", (8, 26, -15), (12, 32, 9), LEDER, "", (0, 18)), *[(f"Pfeil{i}", (0 + i * 4 - 2, 47 + i, -15), (2, 10, 2), WEISS if st < 3 else MAGIE, "licht" if st == 3 else "") for i in range(3)]]
    return mensch(1.2, 32, c, HAUT, LEDER, (84, 54, 34), rumpf=[*koecher, ("Kragen", (0, 38, 0), (38, 6, 25), GOLD if st == 3 else LEDER), *([("Umhang", (0, 12, -12), (32, 44, 2), c, "falten")] if st > 1 else [])], kopfteile=hut, links=waffe)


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


def anim(pfad, dauer, knoten, halten=False):
    leer = lambda: {k: [] for k in ("position", "orientation", "shapeStretch", "shapeVisible", "shapeUvOffset")}; A = {}
    for n, (pos, dreh) in knoten.items():
        A[n] = leer(); A[n]["position"] = [{"time": t, "delta": V(*d), "interpolationType": "smooth"} for t, d in pos]
        A[n]["orientation"] = [{"time": t, "delta": rot(*d), "interpolationType": "smooth"} for t, d in dreh]
    out(f"Common/{pfad}.blockyanim", {"formatVersion": 1, "duration": dauer, "holdLastKeyframe": halten, "nodeAnimations": A})


def dreh(*z): return [(t, (g, 0)) for t, g in z]


def alle_anim(D, art, k, bein):
    ruhe = {"Rumpf": ([(0, (0, 0, 0)), (30, (0, 1.2 * k, 0)), (60, (0, 0, 0))], [])}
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
    if art == "ritter":
        anim(f"{D}/Angriff", 18, {"Arm-R": ([], dreh((0, 0), (5, -150), (9, -30), (12, -20), (18, 0))), "Rumpf": ([(0, (0, 0, 0)), (9, (0, 0, 5)), (18, (0, 0, 0))], dreh((0, 0), (5, -8), (9, 14), (18, 0)))})
    if art == "schuetze":
        anim(f"{D}/Angriff", 18, {"Arm-L": ([(0, (0, 0, 0)), (4, (0, 0, -4)), (18, (0, 0, 0))], dreh((0, -84), (12, -84), (18, -74))), "Arm-R": ([], dreh((0, -80), (3, -60), (18, 0)))})
    if art == "magier":
        anim(f"{D}/Angriff", 26, {"Arm-R": ([], dreh((0, -10), (7, -110), (12, -60), (26, -10))), "Arm-L": ([], dreh((0, 0), (7, -90), (14, -80), (26, 0))), "Rumpf": ([(0, (0, 0, 0)), (7, (0, 4, 0)), (26, (0, 0, 0))], [])})


# ---------------------------------------------------------------- Modelle
# Gegner: Modell, Leben, Tempo (Blöcke je Sekunde), halbe Breite des Trefferkastens (unter 0.5, damit alle durch die Gänge passen), Höhe
GEGNER = {"Kobold": (kobold(), .72, 40, 3.2, .35, 1.2), "Ork": (ork(), 1, 130, 2.3, .42, 1.8), "Troll": (troll(), 1.75, 900, 1.7, .45, 3.0)}
FIGUREN = {"Ritter": ritter, "Schuetze": schuetze, "Magier": magier}
MODELLE = {n: (m, "gegner", k, halb, hoch) for n, (m, k, _, _, halb, hoch) in GEGNER.items()}
MODELLE |= {f"{n}_{st}": (f(st), n.lower(), 1.1, .5, 2.1) for n, f in FIGUREN.items() for st in (1, 2, 3)}
pfeil = node("Handle", (0, 0, 0), kids=[node("Schaft", (0, 0, 0), (3, 3, 44), HOLZ), node("Spitze", (0, 0, 24), (6, 6, 7), WEISS), node("Feder1", (0, 0, -18), (12, 2, 10), ROT), node("Feder2", (0, 0, -18), (2, 12, 10), ROT)])
kugel = node("Handle", (0, 0, 0), kids=[node("Kern", (0, 0, 0), (12, 12, 12), WEISS, "licht"), node("Huelle1", (0, 0, 0), (20, 10, 10), (200, 130, 255), "licht"), node("Huelle2", (0, 0, 0), (10, 20, 10), (200, 130, 255), "licht"), node("Schweif", (0, 0, -16), (8, 8, 20), MAGIE, "licht")])
TEX = Image.fromarray(atlas[:next(h for h in (256, 512, 1024) if h >= sum(r[1] for r in regale))]); png("NPC/HytaleBuddy/TD/Textur.png", TEX); png("Items/Projectiles/HytaleBuddy_TD/Textur.png", TEX)
for b, (modell, art, k, halb, hoch) in MODELLE.items():
    D = f"NPC/HytaleBuddy/TD/{b}"; out(f"Common/{D}/Model.blockymodel", {"nodes": [modell], "format": "character", "lod": "auto"}); alle_anim(D, art, k, 30)
    A = lambda n, **m: {"Animations": [{"Animation": f"{D}/{n}.blockyanim", "BlendingDuration": .12, **m}]}
    saetze = {x: A("Stand") for x in "Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide Fall FallFar Fly FlyFast FlyBackward Jump JumpWalk JumpRun JumpFar SwimJump".split()}
    saetze |= {x: A("Gehen") for x in "Walk WalkBackward CrouchWalk CrouchWalkBackward Swim FluidWalk FluidWalkBackward SwimBackward RunBackward".split()} | {x: A("Rennen") for x in "Run Sprint FluidRun SwimFast".split()}
    saetze["Death"] = A("Tod", Looping=False)
    out(f"Server/Models/HytaleBuddy/HB_TD_{b}.json", {"Model": f"{D}/Model.blockymodel", "Texture": "NPC/HytaleBuddy/TD/Textur.png", "EyeHeight": round(hoch * .8, 2), "MinScale": 1, "MaxScale": 1,
        "HitBox": {"Min": P(-halb, 0, -halb), "Max": P(halb, hoch, halb)}, "AnimationSets": saetze})
for n, m in (("Pfeil", pfeil), ("Kugel", kugel)):
    out(f"Common/Items/Projectiles/HytaleBuddy_TD/{n}.blockymodel", {"nodes": [m], "format": "prop", "lod": "off"})
    out(f"Server/Models/Projectiles/HytaleBuddy/HB_TD_{n}.json", {"Model": f"Items/Projectiles/HytaleBuddy_TD/{n}.blockymodel", "Texture": "Items/Projectiles/HytaleBuddy_TD/Textur.png",
        "HitBox": {"Min": P(-.1, -.1, -.1), "Max": P(.1, .1, .1)}, "MinScale": 1, "MaxScale": 1, **({"Light": {"Radius": 4, "Color": "#a6f"}} if n == "Kugel" else {})})
bew = lambda b: {"ThirdPerson": f"NPC/HytaleBuddy/TD/{b}/Angriff.blockyanim", "ThirdPersonMoving": f"NPC/HytaleBuddy/TD/{b}/Angriff.blockyanim", "Speed": 1, "BlendingDuration": .05, "Looping": False, "KeepPreviousFirstPersonAnimation": True}
out("Server/Item/Animations/HB_TD_Figuren.json", {"Parent": "Item", "Animations": {f"{n}_Angriff": bew(f"{n}_1") for n in FIGUREN}})

# ---------------------------------------------------------------- Verhalten. Schießen, Schaden und Geld macht das Programm (Spiel.java)
rolle = lambda b, leben, **m: out(f"Server/NPC/Roles/HytaleBuddy/HB_TD_{b}.json", {"Type": "Generic", "Appearance": f"HB_TD_{b}", "MaxHealth": leben, "KnockbackScale": 0, "BreathesInWater": True, "DefaultPlayerAttitude": "Ignore", "DefaultNPCAttitude": "Ignore",
                                                                                                     "SpawnLockTime": .2, "NameTranslationKey": f"server.npcRoles.HB_TD_{b.split('_')[0]}.name", **m})
for b, (_, _, leben, tempo, _, _) in GEGNER.items():
    rolle(b, leben, DeathAnimationTime=.9, MotionControllerList=[{"Type": "Walk", "MaxWalkSpeed": tempo, "Acceleration": 12, "Gravity": 20, "MaxFallSpeed": 20, "MaxRotationSpeed": 360, "MaxClimbHeight": .6}],
          Instructions=[{"Sensor": {"Type": "ReadPosition", "Slot": "Ziel", "Range": 200}, "BodyMotion": {"Type": "Seek", "StopDistance": .3, "SlowDownDistance": .4, "UsePathfinder": True, "RecomputeDistance": .5, "MaxPathLength": 400, "MaxOpenNodes": 900, "MaxTotalNodes": 5000}}, {"BodyMotion": {"Type": "Nothing"}}])
for n in FIGUREN:
    for st in (1, 2, 3): rolle(f"{n}_{st}", 100, MotionControllerList=[{"Type": "Walk"}], Instructions=[{"BodyMotion": {"Type": "Nothing"}}])
S_ = "SFX_HB_TD_"; I = "Server/Item/Interactions/HytaleBuddy/TD/"; RI = "Server/Item/RootInteractions/HytaleBuddy/TD/"
out(I + "HB_TD_Geschoss_Weg.json", {"Type": "RemoveEntity", "Entity": "User"})
for n, klang in (("Pfeil", "Pfeil"), ("Kugel", "Zauber")):      # nur fürs Auge, den Schaden macht das Programm
    out(f"Server/ProjectileConfigs/HytaleBuddy/HB_TD_{n}.json", {"Model": f"HB_TD_{n}", "Physics": {"Type": "Standard", "Gravity": 0, "TerminalVelocityAir": 100, "TerminalVelocityWater": 100, "RotationMode": "Velocity", "Bounciness": 0.0, "SticksVertically": False, "ComputeYaw": True, "ComputePitch": True},
        "LaunchForce": 40 if n == "Pfeil" else 22, "HitSphere": {"Radius": .15}, "SpawnOffset": P(0, 0, 0), "LaunchWorldSoundEventId": S_ + klang, "Interactions": {"ProjectileHit": {"Interactions": ["HB_TD_Geschoss_Weg"]}, "ProjectileMiss": {"Interactions": ["HB_TD_Geschoss_Weg"]}}})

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
T["Fahne_Blau"] = flaeche((44, 92, 190), 3); ImageDraw.Draw(T["Fahne_Blau"]).polygon([(16, 7), (24, 16), (16, 25), (8, 16)], fill=(250, 200, 60))
T["Start"] = flaeche((60, 64, 74), 2); d = rahmen(T["Start"], (240, 180, 40)); d.ellipse((5, 5, 26, 26), fill=(52, 160, 70), outline=(24, 90, 40)); d.polygon([(12, 9), (12, 22), (23, 15.5)], fill=(255, 255, 255))
s = flaeche((40, 112, 220), 5, 4); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 31), outline=(180, 220, 255), width=2); d.polygon([(16, 5), (5, 15), (8, 15), (8, 26), (24, 26), (24, 15), (27, 15)], fill=(255, 255, 255)); d.rectangle((14, 18, 18, 26), fill=(40, 112, 220)); T["Heimreise"] = s
bauen = lambda hinweis: {"InteractionHint": f"server.interactionHints.{hinweis}", "Interactions": {"Use": "Root_HB_TD_Bauen"}}
BLOECKE = {   # Klang, Zusatz. Alle Blöcke gibt es nur in dieser Welt, darum ohne Kategorie und nicht abbaubar.
    "Feld_Hell": ("Stone", bauen("hb_td_feld")), "Feld_Dunkel": ("Stone", bauen("hb_td_feld")), "Sockel": ("Stone", bauen("hb_td_figur")), "Hecke": ("Stone", {}), "Mauer": ("Stone", {}), "Mauer_Dunkel": ("Stone", {}), "Pflaster": ("Stone", {}),
    "Fels": ("Stone", {}), "Fels_Dunkel": ("Stone", {}), "Stamm": ("Stone", {}), "Laub": ("Stone", {}), "Laub_Hell": ("Stone", {}), "Laterne": ("Glass", {"Light": {"Color": "#fc8", "Radius": 10}}), "Portal": ("Glass", {"Light": {"Color": "#a4f", "Radius": 9}}), "Fahne_Blau": ("Stone", {}),
    "Start": ("Metal", {"Light": {"Color": "#6f8", "Radius": 8}, "InteractionHint": "server.interactionHints.hb_td_start", "Interactions": {"Use": "Root_HB_TD_Welle"}}),
    "Heimreise": ("Stone", {"Light": {"Color": "#8cf", "Radius": 10}, "InteractionHint": "server.interactionHints.hb_td_heim", "Interactions": {"Use": "Root_HB_TD_Heim"}})}
texte = {"de-DE": {}, "en-US": {}}
def text(k, de, en): texte["de-DE"][k] = texte["en-US"][k] = en  # Wunsch: im Spiel immer Englisch. Der deutsche Text bleibt nur hier stehen, als Übersetzungshilfe.
for k, im in T.items(): png(f"BlockTextures/HytaleBuddy/HB_TD_{k}.png", im)
bt = lambda k: f"BlockTextures/HytaleBuddy/HB_TD_{k}.png"
for k, (klang, mehr) in BLOECKE.items():
    i = f"HB_TD_{k}"; mitte = np.asarray(T[k].convert("RGB")).reshape(-1, 3).mean(0).astype(int); png(f"Icons/ItemsGenerated/{i}.png", T[k].resize((64, 64), Image.NEAREST))
    tex = {"UpDown": bt("Sockel"), "Sides": bt("Sockel_Seite")} if k == "Sockel" else {"All": bt(k)}
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", "PlayerAnimationsId": "Block", "BlockType": {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{**tex, "Weight": 1}],
        "ParticleColor": "#%02x%02x%02x" % tuple(mitte), "BlockSoundSetId": klang, "BlockParticleSetId": "Stone", **mehr}})

# ---------------------------------------------------------------- Bilder der Figuren fürs Menü, Fahrkarte
def ding(name, bild, breite, hoch, tiefe=2):     # flacher Gegenstand; der untere Teil der Textur bleibt durchsichtig für die schmalen Seiten
    b, h = bild.size; t = Image.new("RGBA", (64, 64)); t.paste(bild, (0, 0)); l = lambda x, y: {"offset": {"x": x, "y": y}, "mirror": {"x": False, "y": False}, "angle": 0}; assert h <= 60 - tiefe and b <= 40
    n = node("Scheibe", (0, h / 2 - 4, 0), (b, h, tiefe), STAHL); n["shape"]["textureLayout"] = {"front": l(0, 0), "back": l(0, 0), "top": l(0, 61), "bottom": l(0, 61), "left": l(60, 0), "right": l(60, 0)}
    png(f"Items/HytaleBuddy/{name}.png", t); out(f"Common/Items/HytaleBuddy/{name}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=[n])])], "format": "prop", "lod": "auto"})
    return {"Model": f"Items/HytaleBuddy/{name}.blockymodel", "Texture": f"Items/HytaleBuddy/{name}.png"}
def portrait(b, breite, winkel=28): return zeichne(str(R / f"Common/NPC/HytaleBuddy/TD/{b}/Model.blockymodel"), str(R / "Common/NPC/HytaleBuddy/TD/Textur.png"), winkel, 12, breite)
for n in FIGUREN:
    for st in (1, 2, 3):
        b = portrait(f"{n}_{st}", 220); b.thumbnail((62, 62), Image.LANCZOS); sym = Image.new("RGBA", (64, 64)); sym.paste(b, ((64 - b.width) // 2, (64 - b.height) // 2)); i = f"HB_TD_Bild_{n}_{st}"; png(f"Icons/ItemsGenerated/{i}.png", sym)
        klein = sym.resize((32, 32), Image.LANCZOS); a = np.asarray(klein).copy(); a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
        out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"TranslationProperties": {"Name": f"server.npcRoles.HB_TD_{n}.name"}, "MaxStack": 1, "PlayerAnimationsId": "Item", "Icon": f"Icons/ItemsGenerated/{i}.png", **ding(i, Image.fromarray(a), 32, 32)})
k = Image.new("RGBA", (32, 20), (62, 128, 70)); d = ImageDraw.Draw(k); d.rectangle((0, 0, 31, 19), outline=(250, 200, 60)); d.rectangle((4, 8, 12, 16), fill=(206, 202, 194)); [d.rectangle((x, 5, x + 1, 8), fill=(206, 202, 194)) for x in (4, 7, 11)]; d.rectangle((7, 12, 9, 16), fill=(60, 50, 46)); d.line((16, 6, 28, 6), fill=(255, 255, 255)); d.line((16, 10, 26, 10), fill=(250, 200, 60)); d.line((16, 14, 23, 14), fill=(255, 255, 255))
n = "Fahrkarte_TowerDefense"; s = Image.new("RGBA", (64, 64)); s.paste(k.resize((60, 38), Image.NEAREST), (2, 13)); png(f"Icons/ItemsGenerated/{n}.png", s.rotate(18, Image.BICUBIC))
out(f"Server/Item/Items/HytaleBuddy/{n}.json", {"TranslationProperties": {"Name": f"server.items.{n}.name", "Description": f"server.items.{n}.description"}, "Categories": ["Items.Tools"], "Quality": "Epic", "ItemLevel": 10, "MaxStack": 1, "PlayerAnimationsId": "Item", **ding(n, k, 32, 20),
    "Icon": f"Icons/ItemsGenerated/{n}.png", "Interactions": {"Secondary": "Root_HB_TD_Reise"}, "Recipe": {"TimeSeconds": 2, "KnowledgeRequired": False, "Input": [{"ItemId": "Ingredient_Bar_Iron", "Quantity": 1}], "BenchRequirement": [{"Type": "Crafting", "Id": "Workbench", "Categories": ["Workbench_Survival"]}]}})
def einmal(name, inter, pause=3): out(I + f"{name}.json", inter); out(RI + f"Root_{name}.json", {"RequireNewClick": True, "Cooldown": {"Id": name, "Cooldown": pause}, "Interactions": [name]})
einmal("HB_TD_Reise", {"Type": "TeleportInstance", "InstanceName": WELT, "InstanceKey": WELT, "PersonalReturnPoint": True, "PositionOffset": P(0, 0, 0)}); einmal("HB_TD_Heim", {"Type": "ExitInstance"})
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
snd("Muenze", melodie([(0, 1568, .15), (.06, 2093, .3)], .4), laut=-16); snd("Leben", melodie([(0, 220, .3), (.12, 165, .6)], .7), "Loud", -5); snd("Ausbau", melodie([(0, 523, .2), (.08, 784, .2), (.16, 1047, .5)], .8), laut=-8)
t = zeit(.3); snd("Bauen", (rausch(t.size, 20) * np.exp(-t * 26) + 1.2 * ton(70 + 120 * np.exp(-t * 30)) * np.exp(-t * 12)) * sanft(t), laut=-6)
t = zeit(.22); snd("Pfeil", (rausch(t.size, 5) * np.exp(-((t - .05) / .04) ** 2) + .7 * ton(320 - 500 * t) * np.exp(-t * 26)) * sanft(t), laut=-13)
t = zeit(.5); snd("Zauber", (ton(500 + 900 * t) * (1 + .4 * ton(0 * t + 18)) * np.exp(-t * 6) + .3 * ton(1000 + 1800 * t) * np.exp(-t * 8)) * sanft(t), laut=-13)
t = zeit(.45); snd("Knall", np.tanh(1.5 * (ton(60 + 160 * np.exp(-t * 14)) * np.exp(-t * 9) + .5 * rausch(t.size, 14) * np.exp(-t * 12))) * sanft(t), laut=-10)
t = zeit(.25); snd("Schwert", (rausch(t.size, 3) * np.exp(-((t - .06) / .03) ** 2) + .35 * (ton(0 * t + 2300) + ton(0 * t + 3150)) * np.exp(-np.maximum(0, t - .08) * 22) * (t > .08)) * sanft(t), laut=-13)

# ---------------------------------------------------------------- Texte, Welt und Programm
for b, de, en in (("Ritter", "Ritter", "Knight"), ("Schuetze", "Bogenschütze", "Archer"), ("Magier", "Magier", "Wizard"), ("Kobold", "Kobold", "Goblin"), ("Ork", "Ork", "Orc"), ("Troll", "Trollkönig", "Troll King")): text(f"npcRoles.HB_TD_{b}.name", de, en)
text(f"items.{n}.name", "Fahrkarte zur Burgverteidigung", "Castle Defense Ticket"); text(f"items.{n}.description", "Rechtsklick bringt dich zur Burg. Zurück geht es durch das blaue Tor im Burghof.", "Right click to travel to the castle. The blue gate in the courtyard takes you back.")
for k, de, en in (("feld", "[{key}] drücken, um hier eine Figur aufzustellen", "Press [{key}] to place a unit here"), ("figur", "[{key}] drücken, um die Figur auszubauen", "Press [{key}] to upgrade this unit"), ("start", "[{key}] drücken, um die nächste Welle zu starten", "Press [{key}] to start the next wave"), ("heim", "[{key}] drücken, um nach Hause zu reisen", "Press [{key}] to travel home")): text(f"interactionHints.hb_td_{k}", de, en)
for k, de, en in (("titel", "Burgverteidigung", "Castle Defense"), ("untertitel", "Stellt Figuren auf und haltet die Gegner auf", "Place your units and stop the enemies"), ("muenzen", "Münzen: {anzahl}", "Coins: {anzahl}"), ("leben", "Leben: {anzahl}", "Lives: {anzahl}"),
        ("welle", "Welle {nr} von {alle}", "Wave {nr} of {alle}"), ("bauzeit", "Figuren aufstellen, dann den grünen Knopf drücken", "Place units, then press the green button"), ("gegner", "Noch {anzahl} Gegner", "{anzahl} enemies left"), ("ende", "Der grüne Knopf startet ein neues Spiel", "The green button starts a new game"),
        ("welle.unter", "{anzahl} Gegner kommen", "{anzahl} enemies are coming"), ("boss", "Der Trollkönig kommt!", "The Troll King is coming!"), ("geschafft", "Welle {nr} geschafft!", "Wave {nr} cleared!"), ("geschafft.unter", "Ihr bekommt {anzahl} Münzen", "You get {anzahl} coins"),
        ("sieg", "Die Burg ist gerettet!", "The castle is saved!"), ("sieg.unter", "Alle Wellen geschafft, noch {anzahl} Leben übrig", "All waves cleared, {anzahl} lives left"), ("verloren", "Die Burg ist gefallen", "The castle has fallen"), ("verloren.unter", "Der grüne Knopf startet ein neues Spiel", "The green button starts a new game"),
        ("neu", "Neues Spiel! Stellt eure Figuren auf.", "New game! Place your units."), ("laeuft", "Die Welle läuft schon.", "The wave is already running."), ("keinefigur", "Stellt zuerst mindestens eine Figur auf.", "Place at least one unit first."), ("vorbei", "Das Spiel ist vorbei. Der grüne Knopf startet ein neues.", "The game is over. The green button starts a new one."),
        ("zuteuer", "Dafür fehlen noch {anzahl} Münzen.", "You need {anzahl} more coins."), ("versperrt", "Hier geht es nicht: Ein Weg zur Burg muss frei bleiben.", "Not here: one path to the castle must stay open."), ("besetzt", "Hier läuft gerade ein Gegner. Versuch es gleich noch einmal.", "An enemy is walking here. Try again in a moment."),
        ("belegt", "Hier steht schon etwas.", "Something is already here."), ("menue.neu", "Welche Figur soll hier stehen?", "Which unit should stand here?"), ("menue.figur", "{name}, Stufe {stufe} von 3", "{name}, level {stufe} of 3"), ("menue.geld", "Ihr habt {anzahl} Münzen", "You have {anzahl} coins"),
        ("ritter", "Nahkampf. Haut kräftig zu, aber nur direkt neben sich.", "Melee. Hits hard, but only right next to it."), ("schuetze", "Fernkampf. Schießt weit, immer auf einen Gegner.", "Ranged. Shoots far, one enemy at a time."), ("magier", "Zauberkugel. Trifft mehrere Gegner auf einmal.", "Magic orb. Hits several enemies at once."),
        ("werte", "Schaden {schaden}, Reichweite {weite}, alle {pause} s", "Damage {schaden}, range {weite}, every {pause} s"), ("nachher", "Nach dem Ausbau: Schaden {schaden}, Reichweite {weite}", "After the upgrade: damage {schaden}, range {weite}"), ("fertig", "Höchste Stufe erreicht", "Highest level reached"),
        ("kaufen", "Kaufen: {preis}", "Buy: {preis}"), ("ausbauen", "Ausbauen: {preis}", "Upgrade: {preis}"), ("verkaufen", "Verkaufen: +{preis}", "Sell: +{preis}"), ("starten", "Welle starten", "Start wave")): text(f"hb.td.{k}", de, en)
for sprache, x in texte.items(): out(f"Server/Languages/{sprache}/server.lang", "".join(f"{a} = {b}\n" for a, b in x.items()))
shutil.copytree(HIER / "ui", R / "Common/UI/Custom/HytaleBuddy")
out("manifest.json", {"Group": "HytaleBuddy", "Name": "TowerDefense", "Version": VER, "Description": "A tower defense world: place units, upgrade them and stop the waves of enemies.", "Authors": [{"Name": "Hytale-Buddy"}], "Main": "hytalebuddy.towerdefense.TowerDefense", "ServerVersion": "^0.8.0", "IncludesAssetPack": True})
U = "Env_Zone1_Plains"; lage = lambda a, b, n=None: {"From": a, "To": b, **({"BlockType": n} if n else {}), "Environment": U}
out(f"Server/Instances/{WELT}/instance.bson", {"Version": 5, "DisplayName": "Castle Defense", "Seed": 1, "SpawnProvider": {"Id": "Global", "SpawnPoint": {"X": .5, "Y": G + 1.1, "Z": 31.5, "Pitch": 0, "Yaw": 0, "Roll": 0}},
    "WorldGen": {"Type": "Flat", "Tint": "#5b9e28", "Layers": [lage(0, 1, "Rock_Bedrock"), lage(1, G - 3, "Rock_Stone"), lage(G - 3, G, "Soil_Dirt"), lage(G, G + 1, "Soil_Grass"), lage(G + 1, 320)]}, "ChunkStorage": {"Type": "Hytale"}, "IsSpawningNPC": False, "ForcedWeather": "Zone1_Sunny",
    "GameTime": "0001-01-01T10:00:00Z", "IsGameTimePaused": True, "DeleteOnUniverseStart": False, "DeleteOnRemove": False, "Plugin": {"Instance": {"RemovalConditions": [], "InheritWorldSettings": True, "InstanceKey": WELT,
    "Discovery": {"TitleKey": "server.hb.td.titel", "SubtitleKey": "server.hb.td.untertitel", "Display": True, "AlwaysDisplay": True, "Duration": 4}}}})
subprocess.run(["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "--release", "25", "-Xlint:deprecation", "-cp", os.path.expanduser("~/srv/Server-0.8.3.jar"), "-d", str(R), *map(str, sorted((HIER / "java").rglob("*.java")))], check=True)
shutil.copy(HIER / "java/hytalebuddy/towerdefense/feld.txt", R / "hytalebuddy/towerdefense/feld.txt")

if os.environ.get("BILDER"):       # Bilder für die Prüfung und die Vorschau
    ziel = Path(os.environ["BILDER"]); ziel.mkdir(parents=True, exist_ok=True)
    for b in MODELLE: portrait(b, {"Kobold": 420, "Troll": 700}.get(b, 420)).save(ziel / f"{b}.png")
print("Spieldateien fertig, Atlas", sum(r[1] for r in regale), "Knoten", nummer[0])
