"""Erzeugt die Mod "MechArena" (Gegner, Abzeichen, Blöcke, Klänge, Programm) in mods/mecharena/inhalt, außer den Weltdateien.

Aufruf: python3 gen.py. Alles zusammen, auch die Welt, baut bauen.sh.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Modellraum der Gegner: Y oben, vorne = +Z, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte.
"""
import json
import math
import os
import random
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / "inhalt"; VER = "1.0.1"
WELT = "HytaleBuddy_Mecharena"; G = 80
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
ROST = (156, 84, 44); STAHL = (112, 118, 130); DUNKEL = (44, 46, 54); SCHWARZ = (24, 25, 30); GELB = (232, 178, 40); ROT = (255, 52, 36); LILA = (112, 60, 150); GLUT = (255, 140, 40)
atlas = np.zeros((1024, 1024, 4), np.uint8); regal = [0, 0, 0]; schon = {}


def male(w, h, farbe, seite, art):
    a = np.full((h, w, 4), 255.0); a[..., :3] = farbe; yy, xx = np.mgrid[0:h, 0:w]
    if art == "licht":
        return a
    f = np.full((h, w), {"top": 1.12, "bottom": .6, "back": .9}.get(seite, 1.0)); e = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy])
    r = np.random.default_rng(w * 1000 + h + sum(farbe)); f *= .92 + .16 * np.kron(r.random((h // 3 + 1, w // 3 + 1)), np.ones((3, 3)))[:h, :w]
    if min(w, h) >= 6:
        f = np.where(e == 0, f * .7, np.where(e == 1, f * 1.14, f))
    if art == "platte" and min(w, h) >= 16:
        for cx in (4, w - 5):
            for cy in (4, h - 5):
                f = np.where((abs(xx - cx) < 1) & (abs(yy - cy) < 1), f * .55, f)
    if art == "gitter":
        f = np.where(yy % 5 < 2, f * .5, f)
    a[..., :3] *= f[..., None]
    if art == "warn":
        a[((xx + yy) % 14) < 7, :3] = (30, 30, 34)
    return a


def layout(w, h, t, farbe, art):
    lay = {}
    for s, (b, c) in {"top": (w, t), "bottom": (w, t), "front": (w, h), "back": (w, h), "left": (t, h), "right": (t, h)}.items():
        k = (b, c, farbe, "seite" if s in ("left", "right") else s, art)
        if k not in schon:
            if regal[0] + b > 1024:
                regal[:] = [0, regal[1] + regal[2], 0]
            schon[k] = (regal[0], regal[1]); atlas[regal[1]:regal[1] + c, regal[0]:regal[0] + b] = np.clip(male(b, c, farbe, s, art), 0, 255)
            regal[0] += b; regal[2] = max(regal[2], c); assert regal[1] + regal[2] <= 1024, "Atlas voll"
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


def krabbler():
    beine = []
    for sx, n in ((1, "L"), (-1, "R")):
        for i, z in enumerate((20, 0, -20)):
            beine.append(node(f"Bein{i}-{n}", (sx * 18, 0, z), kids=[node(f"Schenkel{i}-{n}", (sx * 11, 5, 0), (24, 7, 7), STAHL), node(f"Spitze{i}-{n}", (sx * 23, -9, 0), (6, 28, 6), DUNKEL)]))
    zangen = [node(f"Zange-{n}", (s * 13, -2, 26), kids=[node(f"ZangeArm-{n}", (0, 0, 8), (6, 7, 18), STAHL), node(f"ZangeKralle-{n}", (-s * 4, 0, 18), (12, 5, 5), GELB)]) for s, n in ((1, "L"), (-1, "R"))]
    return node("Bot", (0, 0, 0), kids=[node("Rumpf", (0, 24, 0), kids=[node("Panzer", (0, 6, -2), (38, 20, 50), ROST, "platte"), node("Bauch", (0, -6, 0), (30, 8, 42), DUNKEL), node("Streifen", (0, 17, -6), (14, 3, 40), GELB, "warn"),
        node("Maul", (0, 2, 24), (28, 12, 6), SCHWARZ), node("AugeL", (8, 9, 25), (8, 7, 4), ROT, "licht"), node("AugeR", (-8, 9, 25), (8, 7, 4), ROT, "licht"), *zangen, *beine])])


def beinpaar(h, dick, fuss, farbe, x, k=1.0):
    aus = []
    for s, n in ((1, "L"), (-1, "R")):
        aus.append(node(f"Bein-{n}", (s * x, h, 0), kids=[node(f"Oben-{n}", (0, -h * .25, 0), (dick, h * .5, dick), STAHL), node(f"Unten-{n}", (0, -h * .66, 2), (dick * 1.3, h * .46, dick * 1.3), farbe, "platte"),
                        node(f"Fuss-{n}", (0, -h + fuss / 2, 4 * k), (dick * 1.6, fuss, dick * 2.4), DUNKEL)]))
    return aus


def schuetze():
    arm = lambda s, n, *mehr: node(f"Arm-{n}", (s * 25, 34, 0), kids=[node(f"Schulter-{n}", (0, 0, 0), (16, 16, 18), GELB), node(f"Elle-{n}", (0, -14, 4), (10, 22, 12), STAHL), *mehr])
    return node("Bot", (0, 0, 0), kids=[*beinpaar(42, 10, 8, ROST, 11), node("Rumpf", (0, 42, 0), kids=[node("Huefte", (0, 3, 0), (30, 8, 18), DUNKEL), node("Brust", (0, 24, 0), (36, 32, 26), ROST, "platte"),
        node("Grill", (0, 20, 14), (22, 14, 3), SCHWARZ, "gitter"), node("Rucksack", (0, 24, -18), (24, 26, 12), DUNKEL, "gitter"),
        node("Kopfteil", (0, 42, 2), kids=[node("Kopf", (0, 8, 0), (26, 16, 24), STAHL, "platte"), node("Auge", (0, 9, 12), (18, 6, 4), ROT, "licht"), node("Antenne", (9, 24, -6), (2, 18, 2), DUNKEL), node("AntenneSpitze", (9, 34, -6), (4, 4, 4), ROT, "licht")]),
        arm(1, "L", node("Schild", (8, -14, 6), (5, 30, 24), GELB, "warn")),
        arm(-1, "R", node("Kanone", (0, -22, 18), (12, 12, 34), DUNKEL), node("KanoneRing", (0, -22, 30), (15, 15, 4), ROT, "licht"), node("KanoneLicht", (0, -22, 36), (7, 7, 3), ROT, "licht"))])])


def brocken(k, haupt, zweit, titan=False):      # k: Größe, 1 = drei Blöcke hoch
    m = lambda *w: tuple(x * k for x in w)
    fern = lambda s, n: [node(f"Faust-{n}", m(0, -64, 8), m(34, 32, 38), DUNKEL, "platte"), node(f"FaustRing-{n}", m(0, -46, 6), m(30, 6, 30), GLUT, "licht")]
    arme = [node(f"Arm-{n}", m(s * 62, 74, 0), kids=[node(f"Schulter-{n}", m(s * 2, 2, 0), m(40, 34, 44), haupt, "platte"), node(f"Kante-{n}", m(s * 2, 20, 0), m(42, 4, 46), zweit, "warn"),
                node(f"Elle-{n}", m(0, -28, 4), m(22, 40, 24), STAHL), *fern(s, n)]) for s, n in ((1, "L"), (-1, "R"))]
    extra = []
    if titan:
        for s, n in ((1, "L"), (-1, "R")):
            extra.append(node(f"Werfer-{n}", m(s * 34, 118, -14), kids=[node(f"Rohr-{n}", (0, 0, 0), m(26, 22, 48), DUNKEL, "platte"), node(f"Muendung-{n}", m(0, 0, 25), m(18, 14, 3), GLUT, "licht")]))
        extra += [node(f"Zacke{i}", m(x, 134 if x else 140, 6), m(7, 14 if x else 20, 7), GELB) for i, x in enumerate((-14, 0, 14))]
    return node("Bot", (0, 0, 0), kids=[*[n for n in beinpaar(58 * k, 26 * k, 14 * k, haupt, 27 * k, k)], node("Rumpf", m(0, 58, 0), kids=[node("Huefte", m(0, 6, 0), m(62, 18, 40), DUNKEL), node("Bauch", m(0, 24, 2), m(54, 20, 40), STAHL, "gitter"),
        node("Brust", m(0, 62, 0), m(92, 58, 62), haupt, "platte"), node("Brustkante", m(0, 90, 0), m(94, 6, 64), zweit, "warn"), node("Ofen", m(0, 54, 31), m(34, 26, 4), GLUT, "licht"),
        node("Gitter1", m(0, 60, 33.5), m(36, 4, 4), SCHWARZ), node("Gitter2", m(0, 50, 33.5), m(36, 4, 4), SCHWARZ), node("SchlotL", m(24, 104, -24), m(12, 30, 12), DUNKEL), node("SchlotR", m(-24, 104, -24), m(12, 30, 12), DUNKEL),
        node("Kopfteil", m(0, 94, 14), kids=[node("Kopf", m(0, 10, 0), m(36, 24, 34), STAHL, "platte"), node("Auge", m(0, 13, 17), m(26, 7, 4), ROT, "licht"), node("Kiefer", m(0, 0, 6), m(30, 8, 30), DUNKEL)]), *arme, *extra])])


def anim(pfad, dauer, knoten, halten=False):
    leer = lambda: {k: [] for k in ("position", "orientation", "shapeStretch", "shapeVisible", "shapeUvOffset")}; A = {}
    for n, (pos, dreh) in knoten.items():
        A[n] = leer(); A[n]["position"] = [{"time": t, "delta": V(*d), "interpolationType": "smooth"} for t, d in pos]
        A[n]["orientation"] = [{"time": t, "delta": rot(*d), "interpolationType": "smooth"} for t, d in dreh]
    out(f"Common/{pfad}.blockyanim", {"formatVersion": 1, "duration": dauer, "holdLastKeyframe": halten, "nodeAnimations": A})


def alle_anim(b, art, k):
    D = f"NPC/HytaleBuddy/Arena/{b}"; ruhe = lambda h: ([(0, (0, 0, 0)), (30, (0, h, 0)), (60, (0, 0, 0))], [])
    anim(f"{D}/Stand", 60, {"Rumpf": ruhe(1.5 * k)})
    for name, T, w in (("Gehen", 40, 26 if art != "gross" else 20), ("Rennen", 24, 36 if art != "gross" else 26)):
        N = {"Rumpf": ([], [])}; zeiten = [T * i // 8 for i in range(9)]
        for t in zeiten:
            f = 2 * math.pi * t / T; N["Rumpf"][0].append((t, (0, abs(math.sin(f)) * 3 * k, 0))); N["Rumpf"][1].append((t, (3, 0)))
            if art == "krabbler":
                for s, n in ((1, "L"), (-1, "R")):
                    for i in range(3):
                        g = f + math.pi * ((i + (s > 0)) % 2); N.setdefault(f"Bein{i}-{n}", ([], [])); N[f"Bein{i}-{n}"][0].append((t, (0, max(0, math.cos(g)) * 6, math.sin(g) * 9)))
            else:
                for s, n in ((1, "L"), (-1, "R")):
                    for g_, st in (("Bein", 1), ("Arm", -.6)):
                        N.setdefault(f"{g_}-{n}", ([], [])); N[f"{g_}-{n}"][1].append((t, (w * st * s * math.sin(f), 0)))
        anim(f"{D}/{name}", T, N)
    fall = -16 if art == "krabbler" else (-20 if art == "mittel" else -34 * k)
    anim(f"{D}/Tod", 40, {"Rumpf": ([(0, (0, 0, 0)), (10, (0, 3 * k, 0)), (34, (0, fall, 0)), (40, (0, fall, 0))], [(0, (0, 0)), (10, (-14, 6)), (34, (30, 14)), (40, (28, 14))])}, True)
    if art == "krabbler":
        anim(f"{D}/Angriff", 30, {"Rumpf": ([(0, (0, 0, 0)), (12, (0, 4, -8)), (18, (0, 6, 16)), (30, (0, 0, 0))], [(0, (0, 0)), (12, (-18, 0)), (18, (10, 0)), (30, (0, 0))])})
    elif art == "mittel":
        anim(f"{D}/Angriff", 30, {"Arm-R": ([(0, (0, 0, 0)), (20, (0, 0, 0)), (22, (0, 0, -8)), (30, (0, 0, 0))], [(0, (0, 0)), (8, (-10, 0)), (22, (-16, 0)), (30, (0, 0))])})
    else:
        arm = ([], [(0, (0, 0)), (28, (-150, 0)), (36, (-150, 0)), (42, (-20, 0)), (54, (-20, 0)), (66, (0, 0))])
        anim(f"{D}/Angriff", 66, {"Arm-L": arm, "Arm-R": arm, "Rumpf": ([(0, (0, 0, 0)), (30, (0, 4 * k, 0)), (42, (0, -7 * k, 0)), (66, (0, 0, 0))], [(0, (0, 0)), (30, (-10, 0)), (42, (20, 0)), (66, (0, 0))])})
        if art == "gross" and b == "Titan":
            anim(f"{D}/Raketen", 40, {"Rumpf": ([], [(0, (0, 0)), (14, (-6, 0)), (30, (-6, 0)), (40, (0, 0))]), **{f"Werfer-{n}": ([(0, (0, 0, 0)), (a, (0, 0, 0)), (a + 3, (0, 0, -14)), (a + 12, (0, 0, 0))], []) for n, a in (("L", 14), ("R", 24))}})


# ---------------------------------------------------------------- Gegner: Name, Modell, Leben, Tempo, Trefferkasten (halbe Breite, Höhe)
BOTS = {"Krabbler": (krabbler(), "krabbler", 1, 75, 7.0, .55, 1.0), "Schuetze": (schuetze(), "mittel", 1, 150, 4.5, .45, 1.75),
        "Brocken": (brocken(1, ROST, GELB), "gross", 1, 900, 3.6, .95, 2.9), "Titan": (brocken(1.75, LILA, GLUT, True), "gross", 1.75, 5000, 3.4, 1.5, 5.2)}
laser = node("Handle", (0, 0, 0), kids=[node("Strahl", (0, 0, 0), (6, 6, 46), ROT, "licht"), node("Kern", (0, 0, 2), (3, 3, 50), (255, 220, 200), "licht")])
rakete = node("Handle", (0, 0, 0), kids=[node("RKoerper", (0, 0, 0), (14, 14, 44), DUNKEL), node("RSpitze", (0, 0, 25), (10, 10, 8), ROT, "licht"), node("RFluegel1", (0, 0, -16), (30, 3, 12), GELB), node("RFluegel2", (0, 0, -16), (3, 30, 12), GELB),
                                        node("RFeuer", (0, 0, -30), (9, 9, 18), GLUT, "licht")])
hoehe = next(h for h in (256, 512, 1024) if h >= regal[1] + regal[2]); TEX = Image.fromarray(atlas[:hoehe]); png("NPC/HytaleBuddy/Arena/Textur.png", TEX); png("Items/Projectiles/HytaleBuddy_Arena/Textur.png", TEX)
S_ = "SFX_HB_Arena_"
for b, (modell, art, k, leben, tempo, halb, hoch) in BOTS.items():
    D = f"NPC/HytaleBuddy/Arena/{b}"; out(f"Common/{D}/Model.blockymodel", {"nodes": [modell], "format": "character", "lod": "auto"}); alle_anim(b, art, k)
    A = lambda n, **m: {"Animations": [{"Animation": f"{D}/{n}.blockyanim", "BlendingDuration": .15, **m}]}
    saetze = {x: A("Stand") for x in "Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide Fall FallFar Fly FlyFast FlyBackward Jump JumpWalk JumpRun JumpFar SwimJump".split()}
    schritt = {"SoundEventId": S_ + "Stampfen"} if art == "gross" else {}
    saetze |= {x: A("Gehen", **schritt) for x in "Walk WalkBackward CrouchWalk CrouchWalkBackward Swim FluidWalk FluidWalkBackward SwimBackward RunBackward".split()} | {x: A("Rennen", **schritt) for x in "Run Sprint FluidRun SwimFast".split()}
    saetze["Death"] = A("Tod", Looping=False)
    out(f"Server/Models/HytaleBuddy/HB_Arena_{b}.json", {"Model": f"{D}/Model.blockymodel", "Texture": "NPC/HytaleBuddy/Arena/Textur.png", "EyeHeight": round(hoch * .8, 2), "MinScale": 1, "MaxScale": 1,
        "HitBox": {"Min": P(-halb, 0, -halb), "Max": P(halb, hoch, halb)}, "AnimationSets": saetze, "Light": {"Radius": 3 if k == 1 else 6, "Color": "#ff5030"}})
for n, m, h, l in (("Laser", laser, .1, 3), ("Rakete", rakete, .2, 5)):
    out(f"Common/Items/Projectiles/HytaleBuddy_Arena/{n}.blockymodel", {"nodes": [m], "format": "prop", "lod": "off"})
    out(f"Server/Models/Projectiles/HytaleBuddy/HB_Arena_{n}.json", {"Model": f"Items/Projectiles/HytaleBuddy_Arena/{n}.blockymodel", "Texture": "Items/Projectiles/HytaleBuddy_Arena/Textur.png",
        "HitBox": {"Min": P(-h, -h, -h), "Max": P(h, h, h)}, "MinScale": 1, "MaxScale": 1, "Light": {"Radius": l, "Color": "#ff4020"}})
bew = lambda b, n: {"ThirdPerson": f"NPC/HytaleBuddy/Arena/{b}/{n}.blockyanim", "ThirdPersonMoving": f"NPC/HytaleBuddy/Arena/{b}/{n}.blockyanim", "Speed": 1, "BlendingDuration": .06, "Looping": False, "KeepPreviousFirstPersonAnimation": True}
out("Server/Item/Animations/HB_Arena_Bots.json", {"Parent": "Item", "Animations": {**{f"{b}_Angriff": bew(b, "Angriff") for b in BOTS}, "Titan_Raketen": bew("Titan", "Raketen")}})

# ---------------------------------------------------------------- Angriffe
I = "Server/Item/Interactions/HytaleBuddy/Arena/"; RI = "Server/Item/RootInteractions/HytaleBuddy/Arena/"
warte = lambda t, a=None, s=None: {"Type": "Simple", "RunTime": t, **({"Effects": {**({"ItemPlayerAnimationsId": "HB_Arena_Bots", "ItemAnimationId": a} if a else {}), **({"WorldSoundEventId": S_ + s} if s else {})}} if a or s else {})}
reihe = lambda *x: {"Type": "Serial", "Interactions": list(x)}
def schaden(name, art, menge, stoss=0, hoch=0):
    out(I + f"{name}.json", {"Type": "DamageEntity", "DamageCalculator": {"BaseDamage": {art: menge}}, "DamageEffects": {**({"Knockback": {"Type": "Point", "Force": stoss, "VelocityY": hoch}} if stoss else {}), "WorldParticles": [{"SystemId": "Impact_Critical", "Scale": 1}]}})
def wurzel(name, art, inter):
    out(I + f"{name}.json", inter); out(RI + f"Root_{name}.json", {"Tags": {"Attack": [art]}, "Interactions": [name]})
rund = lambda weit, treffer: {"Type": "Selector", "RunTime": .1, "Selector": {"Id": "AOECircle", "Range": weit}, "HitEntity": {"Interactions": [treffer]}}
schaden("HB_Arena_Biss", "Physical", 14); schaden("HB_Arena_Hieb", "Physical", 48, 7, 4); schaden("HB_Arena_Titanhieb", "Physical", 72, 11, 7); schaden("HB_Arena_Lasertreffer", "Projectile", 12); schaden("HB_Arena_Raketentreffer", "Projectile", 40, 6, 4)
wurzel("HB_Arena_Krabbler_Angriff", "Melee", reihe(warte(.28, "Krabbler_Angriff", "Biss"), rund(2.6, "HB_Arena_Biss"), warte(.2)))
def hieb(b, weit, treffer): wurzel(f"HB_Arena_{b}_Angriff", "Melee", reihe(warte(.68, f"{b}_Angriff"), warte(.02, None, "Hieb"), rund(weit, treffer), warte(.4)))
hieb("Brocken", 4.2, "HB_Arena_Hieb"); hieb("Titan", 6.2, "HB_Arena_Titanhieb")
out(I + "HB_Arena_Geschoss_Weg.json", {"Type": "RemoveEntity", "Entity": "User"})
out(I + "HB_Arena_Knall.json", {"Type": "Explode", "Config": {"DamageEntities": False, "DamageBlocks": False, "DetonateExplosiveBlocks": False, "Particles": [{"SystemId": "Explosion_Medium", "Scale": .8}], "SoundEventId": S_ + "Hieb"}})
def geschoss(name, modell, tempo, versatz, radius, klang, treffer, daneben, dreh=(0, 0)):
    out(f"Server/ProjectileConfigs/HytaleBuddy/{name}.json", {"Model": modell, "Physics": {"Type": "Standard", "Gravity": 0, "TerminalVelocityAir": 100, "TerminalVelocityWater": 100, "RotationMode": "Velocity", "Bounciness": 0.0, "SticksVertically": False, "ComputeYaw": True, "ComputePitch": True},
        "LaunchForce": tempo, "HitSphere": {"Radius": radius}, "SpawnOffset": P(*versatz), "SpawnRotationOffset": {"Yaw": dreh[0], "Pitch": dreh[1], "Roll": 0}, "LaunchWorldSoundEventId": S_ + klang,
        "Interactions": {"ProjectileHit": {"Interactions": [*treffer, "HB_Arena_Geschoss_Weg"]}, "ProjectileMiss": {"Interactions": [*daneben, "HB_Arena_Geschoss_Weg"]}}})
geschoss("HB_Arena_Laser", "HB_Arena_Laser", 32, (.35, -.35, -.7), .25, "Laser", ["HB_Arena_Lasertreffer"], [])
for n, s in (("L", -1), ("R", 1)):
    geschoss(f"HB_Arena_Rakete_{n}", "HB_Arena_Rakete", 18, (s * .9, .7, -1.6), .5, "Rakete", ["HB_Arena_Raketentreffer", "HB_Arena_Knall"], ["HB_Arena_Knall"], (s * 2.9, -6))     # die Werfer sitzen hoch auf den Schultern, darum leicht nach innen und unten
schuss = lambda c, t: {"Type": "Projectile", "Config": c, "Lifetime": t}
wurzel("HB_Arena_Schuetze_Angriff", "Ranged", reihe(warte(.35, "Schuetze_Angriff"), schuss("HB_Arena_Laser", 3), warte(.2)))
wurzel("HB_Arena_Titan_Raketen", "Ranged", reihe(warte(.28, "Titan_Raketen"), schuss("HB_Arena_Rakete_L", 5), warte(.17), schuss("HB_Arena_Rakete_R", 5), warte(.3)))

# ---------------------------------------------------------------- Verhalten der Gegner
def rolle(b, regeln):
    _, _, k, leben, tempo, halb, hoch = BOTS[b]; sieht = lambda w: {"Type": "Player", "Range": w}
    out(f"Server/NPC/Roles/HytaleBuddy/HB_Arena_{b}.json", {"Type": "Generic", "Appearance": f"HB_Arena_{b}", "MaxHealth": leben, "KnockbackScale": {"Krabbler": .8, "Schuetze": .6, "Brocken": .15, "Titan": 0}[b], "BreathesInWater": True,
        "DefaultPlayerAttitude": "Hostile", "DefaultNPCAttitude": "Ignore", "ApplySeparation": True, "SeparationDistance": round(halb * 2 + .8, 1), "SpawnLockTime": .3, "DeathAnimationTime": 1.0, "DeathParticles": "Explosion_Medium",
        "MotionControllerList": [{"Type": "Walk", "MaxWalkSpeed": tempo, "Acceleration": 14, "Gravity": 20, "MaxFallSpeed": 20, "MaxRotationSpeed": 300 if k == 1 else 160}],
        "Instructions": [*regeln(sieht), {"Sensor": {"Type": "Any"}, "BodyMotion": {"Type": "Nothing"}}], "NameTranslationKey": f"server.npcRoles.HB_Arena_{b}.name"})
def angriff(name, pause, **m): return {"Type": "Attack", "Attack": f"Root_HB_Arena_{name}", "AttackPauseRange": pause, "AimingTimeRange": [.3, .6], **m}
zu = lambda stopp: {"Type": "Seek", "StopDistance": stopp, "SlowDownDistance": stopp + 1.5, "AbortDistance": 120, "MaxPathLength": 300, "MaxTotalNodes": 3000, "MaxOpenNodes": 800}
def nahkampf(b, weit, stopp, pause, vorher=()): rolle(b, lambda sieht: [{"Sensor": sieht(weit), "HeadMotion": {"Type": "Aim"}, "BodyMotion": zu(stopp), "Actions": [angriff(f"{b}_Angriff", pause, MeleeConeAngle=90)]}, *[f(sieht) for f in vorher],
                                                                               {"Sensor": sieht(120), "HeadMotion": {"Type": "Watch"}, "BodyMotion": zu(stopp)}])
nahkampf("Krabbler", 2.4, 1.3, [.8, 1.4]); nahkampf("Brocken", 3.6, 2.2, [1.2, 2.0])
nahkampf("Titan", 5.2, 3.4, [1.2, 1.8], [lambda sieht: {"Sensor": sieht(40), "HeadMotion": {"Type": "Aim", "Spread": 1.5, "HitProbability": .5}, "BodyMotion": zu(3.4), "Actions": [angriff("Titan_Raketen", [3.5, 5.0], LineOfSight=True, MeleeConeAngle=25)]}])
rolle("Schuetze", lambda sieht: [{"Sensor": sieht(20), "HeadMotion": {"Type": "Aim", "Spread": 1.5, "HitProbability": .5}, "BodyMotion": {"Type": "MaintainDistance", "DesiredDistanceRange": [9, 15], "StrafingDurationRange": [1, 2], "StrafingFrequencyRange": [2, 4]},
                                  "Actions": [angriff("Schuetze_Angriff", [1.4, 2.4], LineOfSight=True, MeleeConeAngle=20)]}, {"Sensor": sieht(120), "HeadMotion": {"Type": "Watch"}, "BodyMotion": zu(14)}])

# ---------------------------------------------------------------- Blöcke, Texturen mit 32 x 32 Pixeln
rng = np.random.default_rng(5)
def flaeche(farbe, streuung=4, grob=2):
    n = rng.normal(0, streuung, (32 // grob, 32 // grob, 1)).repeat(grob, 0).repeat(grob, 1); a = np.full((32, 32, 4), 255, np.uint8)
    a[..., :3] = np.clip(np.array(farbe) + n, 0, 255); return Image.fromarray(a)
def rahmen(im, dunkel, hell=None):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 31, 31), outline=dunkel)
    if hell: d.line((1, 1, 30, 1), fill=hell); d.line((1, 1, 1, 30), fill=hell)
    return d
T = {}
T["Boden"] = flaeche((84, 90, 102)); d = rahmen(T["Boden"], (60, 64, 74), (102, 108, 122)); [d.point(p, fill=(50, 54, 62)) for p in ((4, 4), (27, 4), (4, 27), (27, 27))]
T["Boden_Dunkel"] = flaeche((58, 62, 72)); rahmen(T["Boden_Dunkel"], (42, 45, 53), (72, 77, 88))
T["Wand"] = flaeche((62, 72, 96)); d = rahmen(T["Wand"], (40, 46, 62), (84, 96, 124)); d.line((0, 16, 31, 16), fill=(44, 50, 68)); d.line((0, 17, 31, 17), fill=(80, 92, 118))
T["Warnung"] = flaeche((240, 180, 40), 3); a = np.asarray(T["Warnung"]).copy(); yy, xx = np.mgrid[0:32, 0:32]; a[(xx + yy) % 16 < 8, :3] = (30, 30, 34); T["Warnung"] = Image.fromarray(a)
T["Metall"] = flaeche((150, 158, 168)); rahmen(T["Metall"], (112, 120, 130), (180, 188, 196))
T["Neon"] = flaeche((90, 232, 255), 2); rahmen(T["Neon"], (200, 250, 255)); T["Neon_Rot"] = flaeche((255, 70, 50), 2); rahmen(T["Neon_Rot"], (255, 170, 150))
T["Strahler"] = flaeche((255, 248, 224), 2); rahmen(T["Strahler"], (150, 158, 168))
g = Image.new("RGBA", (32, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(g); d.rectangle((0, 0, 31, 31), outline=(90, 232, 255, 255))
for x, y in ((8, 8), (24, 24), (8, 24), (24, 8), (16, 16)): d.rectangle((x - 1, y - 1, x, y), fill=(90, 232, 255, 255))
T["Schutzfeld"] = g
T["Sitz"] = flaeche((196, 192, 184)); rahmen(T["Sitz"], (164, 160, 152), (214, 210, 202)); T["Sitz_Blau"] = flaeche((52, 96, 176)); rahmen(T["Sitz_Blau"], (36, 70, 134), (80, 124, 204)); T["Sitz_Orange"] = flaeche((236, 128, 40)); rahmen(T["Sitz_Orange"], (190, 96, 24), (250, 156, 76))
T["Fels"] = flaeche((184, 98, 62), 7, 4); T["Fels_Hell"] = flaeche((214, 142, 92), 7, 4); T["Fels_Dunkel"] = flaeche((142, 70, 48), 7, 4)
T["Tor"] = flaeche((26, 26, 32), 2); d = ImageDraw.Draw(T["Tor"]); [d.rectangle((0, y, 31, y + 1), fill=(150, 24, 20)) for y in (6, 22)]
T["Start"] = flaeche((60, 64, 74), 2); d = rahmen(T["Start"], (240, 180, 40)); d.ellipse((5, 5, 26, 26), fill=(214, 32, 26), outline=(120, 10, 10)); d.ellipse((9, 8, 18, 14), fill=(255, 130, 110)); d.polygon([(13, 11), (13, 21), (22, 16)], fill=(255, 255, 255))
s = flaeche((40, 112, 220), 5, 4); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 31), outline=(180, 220, 255), width=2); d.polygon([(16, 5), (5, 15), (8, 15), (8, 26), (24, 26), (24, 15), (27, 15)], fill=(255, 255, 255)); d.rectangle((14, 18, 18, 26), fill=(40, 112, 220)); T["Heimreise"] = s
BLOECKE = {   # deutsch, englisch, Klang, Zusatz
    "Boden": ("Arenaboden", "Arena Floor", "Metal", {}), "Boden_Dunkel": ("Dunkler Arenaboden", "Dark Arena Floor", "Metal", {}), "Wand": ("Arenawand", "Arena Wall", "Metal", {}), "Warnung": ("Warnstreifen", "Warning Stripes", "Metal", {}),
    "Metall": ("Arenametall", "Arena Metal", "Metal", {}), "Neon": ("Neonlicht", "Neon Light", "Glass", {"Light": {"Color": "#6ef", "Radius": 8}}), "Neon_Rot": ("Rotes Neonlicht", "Red Neon Light", "Glass", {"Light": {"Color": "#f54", "Radius": 7}}),
    "Strahler": ("Flutlicht", "Floodlight", "Glass", {"Light": {"Color": "#fed", "Radius": 14}}), "Schutzfeld": ("Schutzfeld", "Force Field", "Glass", {"Opacity": "Cutout", "Light": {"Color": "#255", "Radius": 2}}),
    "Sitz": ("Tribünenstufe", "Stand Step", "Stone", {}), "Sitz_Blau": ("Blauer Sitzplatz", "Blue Seat", "Stone", {}), "Sitz_Orange": ("Oranger Sitzplatz", "Orange Seat", "Stone", {}),
    "Fels": ("Roter Fels", "Red Rock", "Stone", {}), "Fels_Hell": ("Heller Wüstenfels", "Light Desert Rock", "Stone", {}), "Fels_Dunkel": ("Dunkler Wüstenfels", "Dark Desert Rock", "Stone", {}), "Tor": ("Robotertor", "Robot Gate", "Metal", {}),
    "Start": ("Startknopf", "Start Button", "Metal", {"Light": {"Color": "#f66", "Radius": 8}, "InteractionHint": "server.interactionHints.hb_arena_start", "Interactions": {"Use": "Root_HB_Arena_Start"}}),
    "Heimreise": ("Tor nach Hause", "Way Home", "Stone", {"Light": {"Color": "#8cf", "Radius": 10}, "InteractionHint": "server.interactionHints.hb_arena_heim", "Interactions": {"Use": "Root_HB_Arena_Heim"}})}
FEST = ("Start", "Heimreise", "Tor", "Schutzfeld")       # nur in der Arena, nicht abbaubar und nicht im Kreativmodus
texte = {"de-DE": {}, "en-US": {}}
def text(k, de, en): texte["de-DE"][k] = de; texte["en-US"][k] = en
def wuerfel(b):
    a = Image.new("RGBA", (128, 128)); o = np.asarray(b.convert("RGBA")).astype(float); p = a.load()
    for y in range(128):
        for x in range(128):
            u, v = (x - 64) / 56, (y - 8) / 28; c, e = (v + u) / 2, (v - u) / 2
            if 0 <= c < 1 and 0 <= e < 1: f, h = o[int(e * 32), int(c * 32)], 1.0
            elif abs(u) < 1 and 0 <= (w := (y - 8 - 28 * (2 - abs(u))) / 56) < 1: f, h = o[int(w * 32), int((u + 1 if u < 0 else u) * 32)], .82 if u < 0 else .66
            else: continue
            p[x, y] = (*(int(q * h) for q in f[:3]), int(f[3]))
    return a.resize((64, 64), Image.LANCZOS)
for k, (de, en, klang, mehr) in BLOECKE.items():
    i = f"HB_Arena_{k}"; png(f"BlockTextures/HytaleBuddy/{i}.png", T[k]); png(f"Icons/ItemsGenerated/{i}.png", wuerfel(T[k])); text(f"items.{i}.name", de, en)
    mitte = np.asarray(T[k].convert("RGB")).reshape(-1, 3).mean(0).astype(int)
    block = {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{"All": f"BlockTextures/HytaleBuddy/{i}.png", "Weight": 1}], "ParticleColor": "#%02x%02x%02x" % tuple(mitte), "BlockSoundSetId": klang, "BlockParticleSetId": "Stone",
             **({} if k in FEST else {"Gathering": {"Breaking": {"GatherType": "Rocks"}}}), **mehr}
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"TranslationProperties": {"Name": f"server.items.{i}.name"}, "MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", **({} if k in FEST else {"Categories": ["Blocks.Rocks"]}), "PlayerAnimationsId": "Block", "BlockType": block})

# ---------------------------------------------------------------- Abzeichen und Fahrkarte
def ding(name, bild, breite, hoch, tiefe=2):     # flacher Gegenstand; der untere Teil der Textur bleibt durchsichtig für die schmalen Seiten
    b, h = bild.size; t = Image.new("RGBA", (64, 64)); t.paste(bild, (0, 0)); l = lambda x, y: {"offset": {"x": x, "y": y}, "mirror": {"x": False, "y": False}, "angle": 0}; assert h <= 60 - tiefe and b <= 40
    n = node("Scheibe", (0, h / 2 - 4, 0), (b, h, tiefe), STAHL); n["shape"]["textureLayout"] = {"front": l(0, 0), "back": l(0, 0), "top": l(0, 61), "bottom": l(0, 61), "left": l(60, 0), "right": l(60, 0)}
    png(f"Items/HytaleBuddy/{name}.png", t); out(f"Common/Items/HytaleBuddy/{name}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=[n])])], "format": "prop", "lod": "auto"})
    return {"Model": f"Items/HytaleBuddy/{name}.blockymodel", "Texture": f"Items/HytaleBuddy/{name}.png"}
STUFEN = [((206, 128, 70), "Bronze", "Bronze")] * 3 + [((198, 206, 216), "Silber", "Silver")] * 3 + [((250, 200, 50), "Gold", "Gold")] * 3 + [((120, 236, 255), "Diamant", "Diamond")]
schrift = ImageFont.load_default(size=96); BILDER = []
for i, (c, de, en) in enumerate(STUFEN, 1):
    gross = Image.new("RGBA", (256, 320)); d = ImageDraw.Draw(gross); band = (52, 96, 176) if i % 2 else (214, 60, 44); dunkel = tuple(int(x * .62) for x in c); hell = tuple(min(255, int(x * 1.25 + 20)) for x in c)
    d.polygon([(56, 0), (120, 0), (160, 130), (96, 130)], fill=band); d.polygon([(200, 0), (136, 0), (96, 130), (160, 130)], fill=tuple(int(x * .8) for x in band))
    ecken = [(128 + math.cos(math.pi * q / 12) * (r := 96 if q % 2 else 84) * (1.06 if i == 10 else 1), 212 + math.sin(math.pi * q / 12) * r * (1.06 if i == 10 else 1)) for q in range(24)]
    d.polygon(ecken, fill=dunkel); d.ellipse((52, 136, 204, 288), fill=c, outline=hell, width=8); d.text((128, 210), str(i), font=schrift, fill=(40, 34, 40), anchor="mm")
    klein = gross.resize((32, 40), Image.LANCZOS); a = np.asarray(klein).copy(); a[..., 3] = np.where(a[..., 3] > 110, 255, 0); klein = Image.fromarray(a); BILDER.append(gross)
    n = f"HB_Abzeichen_{i:02}"; teile = ding(n, klein, 32, 40); sym = Image.new("RGBA", (64, 64)); sym.paste(gross.resize((50, 62), Image.LANCZOS), (7, 1)); png(f"Icons/ItemsGenerated/{n}.png", sym)
    # Ohne Kategorie: Abzeichen soll man sich verdienen, darum stehen sie weder im Kreativmodus noch im Mod-Spawner.
    out(f"Server/Item/Items/HytaleBuddy/{n}.json", {"TranslationProperties": {"Name": f"server.items.{n}.name", "Description": f"server.items.{n}.description"}, "Quality": "Epic", "ItemLevel": i * 5, "MaxStack": 100, "PlayerAnimationsId": "Item", **teile, "Icon": f"Icons/ItemsGenerated/{n}.png"})
    text(f"items.{n}.name", f"{de}-Abzeichen Welle {i}", f"{en} Badge Wave {i}"); text(f"items.{n}.description", f"Verdient in der Mech-Arena: Welle {i} von 10 geschafft.", f"Earned in the mech arena: wave {i} of 10 cleared.")
k = Image.new("RGBA", (32, 20), (46, 58, 88)); d = ImageDraw.Draw(k); d.rectangle((0, 0, 31, 19), outline=(90, 232, 255)); d.rectangle((3, 3, 11, 16), fill=(245, 132, 32)); d.rectangle((5, 6, 9, 8), fill=(120, 240, 255)); d.rectangle((4, 11, 5, 16), fill=(46, 58, 88)); d.rectangle((9, 11, 10, 16), fill=(46, 58, 88)); d.line((14, 6, 28, 6), fill=(255, 255, 255)); d.line((14, 10, 26, 10), fill=(90, 232, 255)); d.line((14, 14, 22, 14), fill=(240, 180, 40))
n = "Fahrkarte_Mecharena"; s = Image.new("RGBA", (64, 64)); s.paste(k.resize((60, 38), Image.NEAREST), (2, 13)); png(f"Icons/ItemsGenerated/{n}.png", s.rotate(18, Image.BICUBIC))
out(f"Server/Item/Items/HytaleBuddy/{n}.json", {"TranslationProperties": {"Name": f"server.items.{n}.name", "Description": f"server.items.{n}.description"}, "Categories": ["Items.Tools"], "Quality": "Epic", "ItemLevel": 10, "MaxStack": 1, "PlayerAnimationsId": "Item", **ding(n, k, 32, 20),
    "Icon": f"Icons/ItemsGenerated/{n}.png", "Interactions": {"Secondary": "Root_HB_Arena_Reise"}, "Recipe": {"TimeSeconds": 2, "KnowledgeRequired": False, "Input": [{"ItemId": "Ingredient_Bar_Iron", "Quantity": 1}], "BenchRequirement": [{"Type": "Crafting", "Id": "Workbench", "Categories": ["Workbench_Survival"]}]}})
def einmal(name, inter): out(I + f"{name}.json", inter); out(RI + f"Root_{name}.json", {"RequireNewClick": True, "Cooldown": {"Id": name, "Cooldown": 3 if name != "HB_Arena_Start" else 1}, "Interactions": [name]})
einmal("HB_Arena_Reise", {"Type": "TeleportInstance", "InstanceName": WELT, "InstanceKey": WELT, "PersonalReturnPoint": True, "PositionOffset": P(0, 0, 0)}); einmal("HB_Arena_Heim", {"Type": "ExitInstance"}); einmal("HB_Arena_Start", {"Type": "HB_ArenaStart"})

# ---------------------------------------------------------------- Klänge
SR = 44100; r2 = np.random.default_rng(9)
def snd(name, x, art="Moderate", laut=-5):
    x = x / np.abs(x).max() * .8; ziel = R / f"Common/Sounds/HytaleBuddy/Arena/{name}.ogg"; ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        with wave.open(f"{tmp}/t.wav", "wb") as w: w.setparams((1, 2, SR, 0, "NONE", "")); w.writeframes((x * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/t.wav", "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1", str(ziel)], check=True)
    out(f"Server/Audio/SoundEvents/SFX/HytaleBuddy/Arena/{S_}{name}.json", {"Parent": f"SFX_Attn_{art}", "Layers": [{"Files": [f"Sounds/HytaleBuddy/Arena/{name}.ogg"]}], "Volume": laut})
zeit = lambda s: np.arange(int(s * SR)) / SR; ton = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR); rausch = lambda n, k: np.convolve(r2.normal(size=n), np.ones(k) / math.sqrt(k), "same"); sanft = lambda t: np.minimum(1, t / .004) * np.clip((t[-1] - t) / .05, 0, 1)
def melodie(noten, lang):
    t = zeit(lang); x = 0 * t
    for start, f, dauer in noten:
        u = np.maximum(0, t - start); x += (t >= start) * (np.sin(2 * np.pi * f * u) + .5 * np.sin(4 * np.pi * f * u) + .25 * np.sin(6 * np.pi * f * u)) * np.exp(-u * 3 / dauer) * np.minimum(1, u / .006)
    return x * sanft(t)
snd("Welle", (lambda t: (ton(0 * t + 196) + .7 * np.sign(ton(0 * t + 98)) + .5 * ton(0 * t + 294)) * np.where(t % .5 < .36, 1, 0) * sanft(t))(zeit(1.4)), "Loud", -7)
snd("Geschafft", melodie([(0, 523, .4), (.14, 659, .4), (.28, 784, .4), (.44, 1047, 1.2), (.44, 784, 1.2)], 1.8), "Loud", -3); snd("Sieg", melodie([(0, 392, .4), (.18, 523, .4), (.36, 659, .4), (.54, 784, .7), (.9, 659, .4), (1.08, 1047, 1.8), (1.08, 784, 1.8), (1.08, 523, 1.8)], 3.2), "Loud", -2)
snd("Verloren", melodie([(0, 392, .5), (.3, 330, .5), (.6, 262, 1.2), (.6, 196, 1.2)], 1.8), "Loud", -4)
t = zeit(.25); snd("Laser", (ton(220 + 1100 * np.exp(-t * 14)) + .5 * np.sign(ton(220 + 1100 * np.exp(-t * 14)))) * np.exp(-t * 11) * sanft(t), laut=-10); t = zeit(.8); snd("Rakete", (rausch(t.size, 12) * np.exp(-t * 4) + .5 * ton(60 + 140 * np.exp(-t * 8)) * np.exp(-t * 6)) * sanft(t))
t = zeit(.25); snd("Biss", (rausch(t.size, 3) * np.exp(-((t - .12) / .02) ** 2) + .5 * ton(700 - 1400 * t) * np.exp(-t * 14)) * sanft(t), laut=-9); t = zeit(.9); snd("Hieb", np.tanh(1.7 * (1.4 * ton(34 + 100 * np.exp(-t * 12)) * np.exp(-t * 5) + .6 * rausch(t.size, 40) * np.exp(-t * 7))) * sanft(t), "Loud", -5)
t = zeit(.66); x = 0 * t
for a in (.02, .35): u = np.maximum(0, t - a); x += (t >= a) * (ton(0 * t + 52) + .4 * rausch(t.size, 30)) * np.exp(-u * 16)
snd("Stampfen", x * sanft(t), laut=-11)

# ---------------------------------------------------------------- Texte, Welt und Programm
for b, de, en in (("Krabbler", "Schrott-Krabbler", "Scrap Crawler"), ("Schuetze", "Laser-Schütze", "Laser Gunner"), ("Brocken", "Stahlbrocken", "Steel Bruiser"), ("Titan", "Titan", "Titan")): text(f"npcRoles.HB_Arena_{b}.name", de, en)
text(f"items.{n}.name", "Fahrkarte zur Mech-Arena", "Mech Arena Ticket"); text(f"items.{n}.description", "Rechtsklick bringt dich zur Mech-Arena. Zurück geht es durch das blaue Tor.", "Right click to travel to the mech arena. The blue gate takes you back.")
text("interactionHints.hb_arena_start", "[{key}] drücken, um den Kampf zu starten", "Press [{key}] to start the fight"); text("interactionHints.hb_arena_heim", "[{key}] drücken, um nach Hause zu reisen", "Press [{key}] to travel home")
text("hb.arena.titel", "Mech-Arena", "Mech Arena"); text("hb.arena.untertitel", "Drück den roten Startknopf", "Press the red start button")
for k, de, en in (("bereit", "Mach dich bereit!", "Get ready!"), ("welle", "Welle {nr} von {alle}", "Wave {nr} of {alle}"), ("welle.unter", "{anzahl} Roboter greifen an", "{anzahl} robots attack"), ("boss", "Der Titan kommt!", "The Titan is coming!"),
        ("geschafft", "Welle {nr} geschafft!", "Wave {nr} cleared!"), ("geschafft.unter", "Du bekommst ein Abzeichen. Gleich geht es weiter.", "You earned a badge. The next wave is coming."), ("abzeichen", "Neues Abzeichen", "New badge"), ("sieg", "Arena gewonnen!", "Arena champion!"), ("sieg.unter", "Alle zehn Wellen geschafft", "All ten waves cleared"),
        ("verloren", "Dein Mech braucht eine Pause", "Your mech needs a break"), ("verloren.unter", "Der Startknopf startet Welle {nr} noch einmal", "The start button restarts wave {nr}"), ("raus", "Du bist für diese Welle raus. Dein Team kämpft weiter.", "You are out for this wave. Your team fights on."),
        ("rest", "Noch {anzahl} Roboter", "{anzahl} robots left"), ("laeuft", "Der Kampf läuft schon.", "The fight is already running."), ("ohnemech", "Für die Arena brauchst du auch die Mod „Mech“. Hake sie in dieser Welt an.", "The arena also needs the mod \"Mech\". Enable it for this world."),
        ("flugmech", "Fliegende Mechs dürfen nicht in die Arena. Du bekommst den normalen Mech.", "Flying mechs are not allowed in the arena. You get the normal mech."), ("hand", "Nimm den kleinen Mech in die Hand, dann kannst du schießen.", "Hold the small mech in your hand to shoot."),
        ("kreativ", "Im Kreativmodus greifen dich die Roboter nicht an. Mit /gamemode adventure wird es spannend.", "Robots ignore you in creative mode. Use /gamemode adventure for a real fight.")): text(f"hb.arena.{k}", de, en)
texte["de-DE"] = texte["en-US"]  # English even if the game is set to German
for sprache, x in texte.items(): out(f"Server/Languages/{sprache}/server.lang", "".join(f"{a} = {b}\n" for a, b in x.items()))
out("manifest.json", {"Group": "HytaleBuddy", "Name": "MechArena", "Version": VER, "Description": "An arena world where robots fight your Mech in ten waves.", "Authors": [{"Name": "Hytale-Buddy"}], "Main": "hytalebuddy.mecharena.MechArena", "ServerVersion": "^0.8.0", "IncludesAssetPack": True})
U = "Env_Zone1_Plains"; lage = lambda a, b, n=None: {"From": a, "To": b, **({"BlockType": n} if n else {}), "Environment": U}
out(f"Server/Instances/{WELT}/instance.bson", {"Version": 5, "DisplayName": "Mech Arena", "Seed": 1, "SpawnProvider": {"Id": "Global", "SpawnPoint": {"X": .5, "Y": G + 1.1, "Z": 48.5, "Pitch": 0, "Yaw": 0, "Roll": 0}},
    "WorldGen": {"Type": "Flat", "Tint": "#c8a05a", "Layers": [lage(0, 1, "Rock_Bedrock"), lage(1, G - 3, "Rock_Stone"), lage(G - 3, G + 1, "Soil_Sand"), lage(G + 1, 320)]}, "ChunkStorage": {"Type": "Hytale"}, "IsSpawningNPC": False, "ForcedWeather": "Zone1_Sunny",
    "GameTime": "0001-01-01T09:30:00Z", "IsGameTimePaused": True, "DeleteOnUniverseStart": False, "DeleteOnRemove": False, "Plugin": {"Instance": {"RemovalConditions": [], "InheritWorldSettings": True, "InstanceKey": WELT,
    "Discovery": {"TitleKey": "server.hb.arena.titel", "SubtitleKey": "server.hb.arena.untertitel", "Display": True, "AlwaysDisplay": True, "Duration": 4}}}})
subprocess.run(["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "--release", "25", "-Xlint:deprecation", "-cp", os.path.expanduser("~/srv/Server-0.8.3.jar"), "-d", str(R), *map(str, sorted((HIER / "java").rglob("*.java")))], check=True)

# ---------------------------------------------------------------- Bilder für die Prüfung und die Vorschau
if os.environ.get("BILDER"):
    import sys
    sys.path.insert(0, str(MOD.parent.parent / "werkzeuge")); from vorschau import zeichne
    ziel = Path(os.environ["BILDER"]); ziel.mkdir(parents=True, exist_ok=True)
    for b, (_, _, k, *_r) in BOTS.items(): zeichne(str(R / f"Common/NPC/HytaleBuddy/Arena/{b}/Model.blockymodel"), str(R / "Common/NPC/HytaleBuddy/Arena/Textur.png"), 32, 14, {"Krabbler": 380, "Schuetze": 300, "Brocken": 600, "Titan": 900}[b]).save(ziel / f"{b}.png")
    for i, b in enumerate(BILDER, 1): b.save(ziel / f"Abzeichen_{i:02}.png")
print("Spieldateien fertig, Atlas", regal[1] + regal[2], "Knoten", nummer[0])
