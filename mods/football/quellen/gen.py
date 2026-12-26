"""Erzeugt die Mod "Football" (Ball, Spieler, Blöcke, Klänge, Programm) in mods/football/inhalt, außer den Weltdateien.

Aufruf: python3 gen.py. Alles zusammen, auch die Welt, baut bauen.sh.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Wie gut die Gegner sind, steht in java/hytalebuddy/football/Stufe.java, wie schnell sie laufen, hier unter TEMPO.
Modellraum: Y oben, vorne = +Z, 64 Einheiten = 1 Block (Blockmodelle: 32), Ursprung am Boden unter der Mitte.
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

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / "inhalt"; VER = "1.0.0"
sys.path.insert(0, str(MOD.parent.parent / "werkzeuge"))
from vorschau import zeichne

WELT = "HytaleBuddy_Football"; G = 80
for teil in ("Common", "hytalebuddy", "Server/Item", "Server/NPC", "Server/Models", "Server/Audio", "Server/Entity", "Server/Languages", "Server/Particles"):
    shutil.rmtree(R / teil, ignore_errors=True)      # die Weltdateien unter Server/Instances bleiben stehen


def out(p, o):
    p = R / p; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(o if isinstance(o, str) else json.dumps(o, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def png(p, im):
    p = R / "Common" / p; p.parent.mkdir(parents=True, exist_ok=True); im.save(p)


V = lambda x, y, z: {"x": round(x, 4), "y": round(y, 4), "z": round(z, 4)}
P = lambda x, y, z: {"X": x, "Y": y, "Z": z}
Q = {"x": 0, "y": 0, "z": 0, "w": 1}
def rot(x=0, z=0):       # Drehung in Grad, zuerst um X, dann um Z. Negatives X hebt Beine und Arme nach vorne.
    a, c = math.radians(x) / 2, math.radians(z) / 2
    return {"x": round(math.cos(c) * math.sin(a), 5), "y": round(math.sin(c) * math.sin(a), 5), "z": round(math.sin(c) * math.cos(a), 5), "w": round(math.cos(c) * math.cos(a), 5)}


# ---------------------------------------------------------------- Textur und Modellbau
WEISS = (244, 244, 240); SCHWARZ = (30, 31, 36); ROT = (208, 48, 44); BLAU = (40, 98, 200); GRUEN = (40, 150, 84); GELB = (246, 196, 48); GRAU = (150, 156, 166)
atlas = np.zeros((1024, 1024, 4), np.uint8); regal = [0, 0, 0]; schon = {}


def male(w, h, farbe, seite, art):
    a = np.full((h, w, 4), 255.0); a[..., :3] = farbe; yy, xx = np.mgrid[0:h, 0:w]
    f = np.full((h, w), {"top": 1.08, "bottom": .72, "back": .95}.get(seite, 1.0)); e = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy])
    r = np.random.default_rng(w * 1000 + h + sum(farbe)); f *= .96 + .08 * np.kron(r.random((h // 3 + 1, w // 3 + 1)), np.ones((3, 3)))[:h, :w]
    if min(w, h) >= 8:
        f = np.where(e == 0, f * .84, f)
    a[..., :3] *= f[..., None]
    if art == "streifen" and seite not in ("top", "bottom"):
        a[(xx // max(3, w // 6)) % 2 == 1, :3] *= .74
    if art == "ball":        # weiß mit schwarzen Feldern
        d = np.hypot(xx - w / 2 + .5, yy - h / 2 + .5); a[d < min(w, h) * .27, :3] = SCHWARZ
        for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
            a[np.hypot(xx - cx + .5, yy - cy + .5) < min(w, h) * .2, :3] = SCHWARZ
    return a


def layout(w, h, t, farbe, art):
    lay = {}
    for s, (b, c) in {"top": (w, t), "bottom": (w, t), "front": (w, h), "back": (w, h), "left": (t, h), "right": (t, h)}.items():
        k = (b, c, farbe, "seite" if s in ("left", "right") else s, art)
        if k not in schon:
            if regal[0] + b > 1024:
                regal[:] = [0, regal[1] + regal[2], 0]
            schon[k] = (regal[0], regal[1]); assert regal[1] + c <= 1024, "Atlas voll"
            atlas[regal[1]:regal[1] + c, regal[0]:regal[0] + b] = np.clip(male(b, c, farbe, s, art), 0, 255); regal[0] += b; regal[2] = max(regal[2], c)
        lay[s] = {"offset": dict(zip("xy", schon[k])), "mirror": {"x": False, "y": False}, "angle": 0}
    return lay


nummer = [0]
def node(name, pos, gr=None, farbe=None, art="", kids=(), dreh=None):
    nummer[0] += 1
    s = {"type": "box" if gr else "none", "offset": V(0, 0, 0), "stretch": V(1, 1, 1), "settings": {"isPiece": False}, "textureLayout": {}, "unwrapMode": "custom",
         "visible": True, "doubleSided": False, "shadingMode": "flat"}
    if gr:
        gr = [max(1, round(g)) for g in gr]; s["settings"]["size"] = dict(zip("xyz", gr)); s["textureLayout"] = layout(*gr, farbe, art)
    return {"id": str(nummer[0]), "name": name, "position": V(*pos), "orientation": dreh or dict(Q), "shape": s, "children": list(kids)}


def kicker(hemd, hose, haut, haar, frisur, handschuh=None):
    """Eine Figur, etwa 1,7 Blöcke hoch. Gelenke: Bein-L/R, Arm-L/R, Rumpf, Kopfteil."""
    bein = lambda s, n: node(f"Bein-{n}", (s * 9, 32, 0), kids=[node(f"Hose-{n}", (0, -8, 0), (15, 18, 17), hose), node(f"Knie-{n}", (0, -17, 0), (11, 8, 12), haut), node(f"Stutzen-{n}", (0, -23, 0), (12, 10, 13), hemd), node(f"Schuh-{n}", (0, -29, 4), (13, 6, 21), SCHWARZ)])
    arm = lambda s, n: node(f"Arm-{n}", (s * 23, 34, 0), kids=[node(f"Aermel-{n}", (0, -4, 0), (11, 14, 14), hemd), node(f"Elle-{n}", (0, -17, 0), (9, 14, 10), hemd if handschuh else haut), node(f"Hand-{n}", (0, -26, 0), (14, 13, 15) if handschuh else (9, 8, 10), handschuh or haut)])
    kopf = [node("Kopf", (0, 13, 0), (26, 26, 26), haut), node("AugeL", (6, 14, 13), (4, 6, 2), SCHWARZ), node("AugeR", (-6, 14, 13), (4, 6, 2), SCHWARZ), node("Mund", (0, 6, 13), (8, 2, 2), (170, 80, 76))]
    kopf += {"kurz": lambda: [node("Haar", (0, 26, -1), (29, 7, 29), haar), node("HaarH", (0, 16, -13), (28, 18, 4), haar)],
             "zopf": lambda: [node("Haar", (0, 26, -1), (29, 7, 29), haar), node("HaarH", (0, 15, -13), (28, 18, 4), haar), node("Zopf", (0, 14, -20), (9, 26, 9), haar)],
             "irokese": lambda: [node("Kamm", (0, 31, -2), (7, 12, 28), haar), node("KammH", (0, 18, -14), (7, 20, 5), haar)],
             "muetze": lambda: [node("Muetze", (0, 26, 0), (28, 8, 28), hemd), node("Schirm", (0, 23, 17), (22, 3, 12), hemd)]}[frisur]()
    return node("Bot", (0, 0, 0), kids=[bein(1, "L"), bein(-1, "R"), node("Rumpf", (0, 32, 0), kids=[node("Koerper", (0, 19, 0), (34, 38, 20), hemd, "" if handschuh else "streifen"), node("Kragen", (0, 37.5, 0), (18, 3, 17), WEISS),
        node("Nummer", (0, 22, -10.5), (12, 16, 1), WEISS), node("Kopfteil", (0, 38, 0), kids=kopf), arm(1, "L"), arm(-1, "R")])])


HAUT = ((240, 196, 160), (150, 100, 70), (216, 164, 120)); HAAR = ((96, 58, 34), (40, 32, 34), (230, 178, 84))
FIGUREN = {"Red_A": kicker(ROT, WEISS, HAUT[0], HAAR[0], "kurz"), "Red_B": kicker(ROT, WEISS, HAUT[1], HAAR[1], "irokese"), "Red_C": kicker(ROT, WEISS, HAUT[2], HAAR[2], "zopf"),
           "KeeperRed": kicker(GRUEN, SCHWARZ, HAUT[2], HAAR[1], "kurz", GELB), "KeeperBlue": kicker(GELB, SCHWARZ, HAUT[0], HAAR[2], "muetze", BLAU)}
dreimal = lambda n, a, b, c, f: [node(f"{n}{i}", (0, 0, 0), g, f) for i, g in enumerate(dict.fromkeys(((a, b, c), (c, a, b), (b, c, a))))]      # dieselbe Kiste in alle drei Richtungen
ball = node("Handle", (0, 0, 0), kids=[*dreimal("Weiss", 36, 24, 24, WEISS), *dreimal("Rund", 32, 32, 18, WEISS), *dreimal("Fleck", 38, 13, 13, SCHWARZ), node("Ecken", (0, 0, 0), (27, 27, 27), SCHWARZ)])


def anim(pfad, dauer, knoten, halten=False):
    leer = lambda: {k: [] for k in ("position", "orientation", "shapeStretch", "shapeVisible", "shapeUvOffset")}; A = {}
    for n, (pos, dreh) in knoten.items():
        A[n] = leer(); A[n]["position"] = [{"time": t, "delta": V(*d), "interpolationType": "smooth"} for t, d in pos]
        A[n]["orientation"] = [{"time": t, "delta": rot(*d), "interpolationType": "smooth"} for t, d in dreh]
    out(f"Common/{pfad}.blockyanim", {"formatVersion": 1, "duration": dauer, "holdLastKeyframe": halten, "nodeAnimations": A})


def dreh(*z): return ([], [(t, (g, 0)) for t, g in z])


D = "NPC/HytaleBuddy/Football"
anim(f"{D}/Stand", 60, {"Rumpf": ([(0, (0, 0, 0)), (30, (0, 1.2, 0)), (60, (0, 0, 0))], [(0, (6, 0)), (60, (6, 0))]), "Arm-L": ([], [(0, (-14, 10)), (30, (-18, 14)), (60, (-14, 10))]), "Arm-R": ([], [(0, (-14, -10)), (30, (-18, -14)), (60, (-14, -10))])})
for name, T, w in (("Gehen", 32, 30), ("Rennen", 20, 44)):
    N = {"Rumpf": ([], [])}
    for i in range(9):
        t = T * i / 8; f = 2 * math.pi * i / 8; N["Rumpf"][0].append((t, (0, abs(math.sin(f)) * 3, 0))); N["Rumpf"][1].append((t, (8, 3 * math.sin(f))))
        for s, n in ((1, "L"), (-1, "R")):
            for g, st in (("Bein", 1), ("Arm", -.8)): N.setdefault(f"{g}-{n}", ([], [])); N[f"{g}-{n}"][1].append((t, (w * st * s * math.sin(f), 0)))
    anim(f"{D}/{name}", T, N)
anim(f"{D}/Schuss", 22, {"Bein-R": dreh((0, 0), (5, 50), (9, -80), (15, -40), (22, 0)), "Rumpf": dreh((0, 6), (5, 12), (9, -14), (22, 0)), "Arm-L": dreh((0, 0), (9, -60), (22, 0)), "Arm-R": dreh((0, 0), (9, 50), (22, 0))})
anim(f"{D}/Fangen", 26, {"Bot": ([(0, (0, 0, 0)), (7, (0, 16, 4)), (18, (0, 0, 0)), (26, (0, 0, 0))], []), "Arm-L": dreh((0, 0), (6, -150), (16, -80), (26, -40)), "Arm-R": dreh((0, 0), (6, -150), (16, -80), (26, -40))})
anim(f"{D}/Taumeln", 40, {"Bot": ([], [(0, (0, 0)), (6, (0, 14)), (14, (0, -14)), (22, (0, 10)), (30, (0, -8)), (40, (0, 0))]), "Arm-L": ([], [(0, (0, 0)), (8, (0, 95)), (30, (0, 80)), (40, (0, 0))]), "Arm-R": ([], [(0, (0, 0)), (8, (0, -95)), (30, (0, -80)), (40, (0, 0))]), "Kopfteil": dreh((0, 0), (8, 16), (18, -12), (28, 12), (40, 0))})
huepf = [(t, (0, h, 0)) for t, h in ((0, 0), (6, 16), (12, 0), (18, 16), (24, 0), (30, 16), (36, 0))]
anim(f"{D}/Jubel", 36, {"Bot": (huepf, []), "Arm-L": ([], [(0, (0, 0)), (6, (-170, 16)), (30, (-170, 16)), (36, (0, 0))]), "Arm-R": ([], [(0, (0, 0)), (6, (-170, -16)), (30, (-170, -16)), (36, (0, 0))])})
# Dieselben Bewegungen für die Figur des Spielers, mit den Gelenken des Spiels
C = "Characters/Animations/HytaleBuddy/Football"
anim(f"{C}/Schuss", 22, {"R-Thigh": dreh((0, 0), (5, 45), (9, -80), (15, -40), (22, 0)), "R-Calf": dreh((0, 0), (5, 60), (9, 5), (22, 0)), "L-Arm": dreh((0, 0), (9, -50), (22, 0)), "R-Arm": dreh((0, 0), (9, 45), (22, 0))})
anim(f"{C}/Trick", 24, {"R-Thigh": ([], [(0, (0, 0)), (6, (-40, -18)), (12, (-20, 16)), (24, (0, 0))]), "R-Calf": dreh((0, 0), (6, 45), (12, 20), (24, 0)), "L-Arm": ([], [(0, (0, 0)), (8, (0, 40)), (24, (0, 0))]), "R-Arm": ([], [(0, (0, 0)), (8, (0, -40)), (24, (0, 0))])})
bew = lambda p, tempo=1: {"ThirdPerson": f"{p}.blockyanim", "ThirdPersonMoving": f"{p}.blockyanim", "Speed": tempo, "BlendingDuration": .06, "Looping": False, "KeepPreviousFirstPersonAnimation": True}
out("Server/Item/Animations/HB_Football.json", {"Parent": "Item", "Animations": {**{n: bew(f"{D}/{n}") for n in ("Schuss", "Fangen", "Taumeln", "Jubel")}, "Spieler_Schuss": bew(f"{C}/Schuss"), "Spieler_Trick": bew(f"{C}/Trick")}})

# ---------------------------------------------------------------- Zuschauer und Pokale: Blöcke mit eigenem Modell, 32 Einheiten = 1 Block
def zuschauer(nr, blick):
    hemd, haut, haar = ((BLAU, HAUT[0], HAAR[0]), (WEISS, HAUT[1], HAAR[1]), (GELB, HAUT[2], HAAR[2]))[nr]
    def teil(n, o, g, f):        # Modell für jede Blickrichtung fertig gedreht, dann braucht der Block keine Drehung
        x, y, z = o; b, h, t = g
        o, g = {"S": ((x, y, z), (b, h, t)), "N": ((-x, y, -z), (b, h, t)), "O": ((z, y, -x), (t, h, b)), "W": ((-z, y, x), (t, h, b))}[blick]
        return node(n, o, g, f)
    arme = [teil("ArmL", (9, 17, 1), (4, 14, 5), hemd), teil("ArmR", (-9, 17, 1), (4, 14, 5), hemd)] if nr != 1 else [teil("ArmL", (9, 28, 1), (4, 14, 5), hemd), teil("ArmR", (-9, 28, 1), (4, 14, 5), hemd), teil("Schal", (0, 36, 1), (24, 4, 2), BLAU)]
    return [teil("Beine", (0, 4, 3), (13, 8, 14), (70, 76, 96)), teil("Koerper", (0, 15, 0), (14, 15, 9), hemd), teil("Kopf", (0, 28, 0), (12, 12, 12), haut), teil("Haar", (0, 35, -1), (13, 4, 13), haar), teil("AugeL", (3, 28, 6), (2, 3, 1), SCHWARZ), teil("AugeR", (-3, 28, 6), (2, 3, 1), SCHWARZ), *arme]
def pokal(f):
    return [node("Fuss", (0, 3, 0), (16, 6, 16), (92, 60, 40)), node("Schild", (0, 3, 8), (9, 3, 1), WEISS), node("Stiel", (0, 9, 0), (5, 7, 5), f), node("Kelch1", (0, 14, 0), (12, 4, 12), f), node("Kelch2", (0, 21, 0), (18, 11, 18), f), node("Rand", (0, 27, 0), (20, 2, 20), tuple(min(255, c + 30) for c in f)),
            *[n for s in (1, -1) for n in (node(f"Griff1{s}", (s * 12, 24, 0), (6, 3, 4), f), node(f"Griff2{s}", (s * 14, 20, 0), (3, 9, 4), f), node(f"Griff3{s}", (s * 12, 16, 0), (6, 3, 4), f))], node("Ball", (0, 31, 0), (9, 9, 9), WEISS, "ball")]
MODELLBLOECKE = {f"Fan_{b}{i + 1}": zuschauer(i, b) for b in "NOSW" for i in range(3)} | {"Cup_1": pokal((206, 128, 70)), "Cup_2": pokal((204, 212, 222)), "Cup_3": pokal((250, 200, 50))}

hoehe = next(h for h in (256, 512, 1024) if h >= regal[1] + regal[2]); TEX = Image.fromarray(atlas[:hoehe])
png(f"{D}/Textur.png", TEX); png("Items/Projectiles/HytaleBuddy_Football/Textur.png", TEX); png("Blocks/HytaleBuddy_Football/Textur.png", TEX)
A = lambda n: {"Animations": [{"Animation": f"{D}/{n}.blockyanim", "BlendingDuration": .12}]}
saetze = {x: A("Stand") for x in "Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide Fall FallFar Fly FlyFast FlyBackward Jump JumpWalk JumpRun JumpFar SwimJump Death".split()}
saetze |= {x: A("Gehen") for x in "Walk WalkBackward CrouchWalk CrouchWalkBackward Swim FluidWalk FluidWalkBackward SwimBackward RunBackward".split()} | {x: A("Rennen") for x in "Run Sprint FluidRun SwimFast".split()}
for n, m in FIGUREN.items():
    out(f"Common/{D}/{n}.blockymodel", {"nodes": [m], "format": "character", "lod": "auto"})
    out(f"Server/Models/HytaleBuddy/HB_Football_{n}.json", {"Model": f"{D}/{n}.blockymodel", "Texture": f"{D}/Textur.png", "EyeHeight": 1.45, "MinScale": 1, "MaxScale": 1, "HitBox": {"Min": P(-.35, 0, -.35), "Max": P(.35, 1.75, .35)}, "AnimationSets": saetze})
out("Common/Items/Projectiles/HytaleBuddy_Football/Ball.blockymodel", {"nodes": [ball], "format": "prop", "lod": "off"})
out("Server/Models/Projectiles/HytaleBuddy/HB_Football_Ball.json", {"Model": "Items/Projectiles/HytaleBuddy_Football/Ball.blockymodel", "Texture": "Items/Projectiles/HytaleBuddy_Football/Textur.png", "HitBox": {"Min": P(-.3, -.3, -.3), "Max": P(.3, .3, .3)}, "MinScale": 1, "MaxScale": 1})

# ---------------------------------------------------------------- Verhalten. Die Spielzüge macht das Programm (Spiel.java), die Figuren laufen nur zu ihrem Zielpunkt.
TEMPO = {1: 3.6, 2: 4.6, 3: 5.9}         # Feldspieler je Stufe, Blöcke je Sekunde. Der Spieler läuft ungefähr 5,5.
TEMPO_TOR = {1: 3.0, 2: 3.8, 3: 4.8}
def rolle(name, aussehen, tempo):
    out(f"Server/NPC/Roles/HytaleBuddy/HB_Football_{name}.json", {"Type": "Generic", "Appearance": f"HB_Football_{aussehen}", "MaxHealth": 100, "KnockbackScale": 0, "BreathesInWater": True, "DefaultPlayerAttitude": "Ignore", "DefaultNPCAttitude": "Ignore",
        "ApplySeparation": True, "SeparationDistance": 1.4, "SpawnLockTime": .1, "NameTranslationKey": f"server.npcRoles.HB_Football_{aussehen.split('_')[0]}.name",
        "MotionControllerList": [{"Type": "Walk", "MaxWalkSpeed": tempo, "Acceleration": 18, "Gravity": 20, "MaxFallSpeed": 20, "MaxRotationSpeed": 540, "MaxClimbHeight": .6}],
        "Instructions": [{"Sensor": {"Type": "ReadPosition", "Slot": "Ziel", "Range": 200, "MinRange": .5}, "BodyMotion": {"Type": "Seek", "StopDistance": .3, "SlowDownDistance": .8, "UsePathfinder": False}}, {"BodyMotion": {"Type": "Nothing"}}]})
for st in TEMPO:
    for a in "ABC": rolle(f"Red_{a}{st}", f"Red_{a}", TEMPO[st])
    rolle(f"KeeperRed_{st}", "KeeperRed", TEMPO_TOR[st])
rolle("KeeperBlue", "KeeperBlue", 3.8)

# ---------------------------------------------------------------- Bedienung: Schießen, Dribbeln, Startknöpfe, Reise
S_ = "SFX_HB_Football_"; I = "Server/Item/Interactions/HytaleBuddy/Football/"; RI = "Server/Item/RootInteractions/HytaleBuddy/Football/"
def wurzel(name, inter, pause): out(I + f"{name}.json", inter); out(RI + f"Root_{name}.json", {"RequireNewClick": True, "Cooldown": {"Id": name, "Cooldown": pause}, "Interactions": [name]})
out(I + "HB_Football_Pass.json", {"Type": "HB_FootballSchuss", "Kraft": 0}); out(I + "HB_Football_Hart.json", {"Type": "HB_FootballSchuss", "Kraft": 1})
wurzel("HB_Football_Schuss", {"Type": "Charging", "AllowIndefiniteHold": False, "DisplayProgress": True, "FailOnDamage": False, "Next": {"0": "HB_Football_Pass", "0.35": "HB_Football_Hart"}}, .3)
wurzel("HB_Football_Trick", {"Type": "HB_FootballTrick"}, .2)
for st in (1, 2, 3): wurzel(f"HB_Football_Start_{st}", {"Type": "HB_FootballStart", "Stufe": st}, 1)
wurzel("HB_Football_Reise", {"Type": "TeleportInstance", "InstanceName": WELT, "InstanceKey": WELT, "PersonalReturnPoint": True, "PositionOffset": P(0, 0, 0)}, 3); wurzel("HB_Football_Heim", {"Type": "ExitInstance"}, 3)
wirkung = lambda name, dauer, tempo: out(f"Server/Entity/Effects/HytaleBuddy/{name}.json", {"Name": "server.hb.football.dribble", "Duration": dauer, "OverlapBehavior": "Overwrite", "StatusEffectIcon": "Icons/ItemsGenerated/HB_Football_Boots.png", "ApplicationEffects": {"HorizontalSpeedMultiplier": tempo}})
wirkung("HB_Football_Trick", 1.3, 1.35); wirkung("HB_Football_Am_Ball", 1.5, .9)       # mit dem Ball am Fuß läuft man etwas langsamer

# ---------------------------------------------------------------- Konfetti
spanne = lambda a, b: {"Min": a, "Max": b}
g = lambda a, b: {"X": spanne(a, b)}
farben = ("#ff4d4d", "#4d8dff", "#ffd84d", "#5fe07a")
for i, f in enumerate(farben):
    out(f"Server/Particles/HytaleBuddy/HB_Football_Konfetti{i}.particlespawner", {"RenderMode": "BlendLinear", "ParticleRotationInfluence": "Billboard", "LinearFiltering": True, "LightInfluence": 0, "MaxConcurrentParticles": 26, "ParticleLifeSpan": spanne(1.6, 2.8), "SpawnRate": spanne(1, 1), "EmitOffset": {"X": spanne(-3, 3), "Y": spanne(0, 1), "Z": spanne(-1, 1)},
        "Particle": {"Texture": "Particles/Textures/Basic/Glow.png", "FrameSize": {"Width": 32, "Height": 32}, "ScaleRatioConstraint": "OneToOne", "Animation": {"0": {"FrameIndex": spanne(0, 0), "Opacity": 1, "Color": f, "Scale": g(.3, .5)}, "100": {"Opacity": 0, "Color": f, "Scale": g(.2, .3)}},
            "InitialAnimationFrame": {"FrameIndex": spanne(0, 0), "Opacity": 1, "Color": f, "Scale": g(.3, .5)}},
        "InitialVelocity": {"Speed": spanne(3, 8), "Yaw": spanne(-180, 180), "Pitch": spanne(30, 90)}, "SpawnBurst": True, "TotalParticles": spanne(20, 26)})
out("Server/Particles/HytaleBuddy/HB_Football_Konfetti.particlesystem", {"Spawners": [{"SpawnerId": f"HB_Football_Konfetti{i}", "PositionOffset": P(0, 0, 0)} for i in range(4)], "LifeSpan": 3, "CullDistance": 96, "BoundingRadius": 12, "IsImportant": True})

# ---------------------------------------------------------------- Blöcke, Texturen mit 32 x 32 Pixeln
rng = np.random.default_rng(5)
def flaeche(farbe, streuung=4, grob=2):
    n = rng.normal(0, streuung, (32 // grob, 32 // grob, 1)).repeat(grob, 0).repeat(grob, 1); a = np.full((32, 32, 4), 255, np.uint8)
    a[..., :3] = np.clip(np.array(farbe) + n, 0, 255); return Image.fromarray(a)
def rahmen(im, dunkel, hell=None):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 31, 31), outline=dunkel)
    if hell: d.line((1, 1, 30, 1), fill=hell); d.line((1, 1, 1, 30), fill=hell)
    return d
T = {"Rasen_Hell": flaeche((104, 176, 72), 6), "Rasen_Dunkel": flaeche((82, 152, 58), 6), "Linie": flaeche((240, 244, 236), 3), "Laufbahn": flaeche((176, 88, 66), 5), "Wiese": flaeche((112, 164, 74), 9), "Stamm": flaeche((112, 78, 48), 6), "Laub": flaeche((70, 142, 58), 12), "Laub_Hell": flaeche((112, 168, 62), 12)}
T["Beton"] = flaeche((190, 192, 196), 4); rahmen(T["Beton"], (164, 166, 172), (206, 208, 212)); T["Wand"] = flaeche((226, 228, 232), 3); rahmen(T["Wand"], (196, 200, 208), (240, 242, 246))
T["Sitz_Blau"] = flaeche((46, 98, 190)); rahmen(T["Sitz_Blau"], (32, 70, 146), (76, 128, 216)); T["Sitz_Rot"] = flaeche((202, 60, 54)); rahmen(T["Sitz_Rot"], (150, 40, 38), (226, 96, 88))
T["Metall"] = flaeche((150, 158, 168)); rahmen(T["Metall"], (112, 120, 130), (180, 188, 196)); T["Pfosten"] = flaeche((250, 250, 250), 2); rahmen(T["Pfosten"], (206, 210, 216))
T["Bande_Blau"] = flaeche((40, 98, 200), 3); d = rahmen(T["Bande_Blau"], (26, 66, 140)); d.polygon([(4, 24), (12, 8), (16, 8), (8, 24)], fill=WEISS); d.polygon([(16, 24), (24, 8), (28, 8), (20, 24)], fill=WEISS)
T["Bande_Rot"] = flaeche((208, 48, 44), 3); d = rahmen(T["Bande_Rot"], (146, 30, 30)); d.ellipse((7, 7, 24, 24), fill=WEISS); d.ellipse((13, 13, 18, 18), fill=SCHWARZ)
def netz(schritt, farbe):
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(0, 32, schritt): d.line((i, 0, i, 31), fill=farbe); d.line((0, i, 31, i), fill=farbe)
    return im
T["Netz"] = netz(8, (244, 246, 250, 255)); T["Zaun"] = netz(16, (176, 186, 198, 255))
T["Flutlicht"] = flaeche((255, 250, 230), 2); rahmen(T["Flutlicht"], (150, 158, 168)); T["Tafel"] = flaeche((26, 30, 40), 2); T["Ziffer_Blau"] = flaeche((110, 176, 255), 2); rahmen(T["Ziffer_Blau"], (180, 214, 255)); T["Ziffer_Rot"] = flaeche((255, 100, 84), 2); rahmen(T["Ziffer_Rot"], (255, 180, 170)); T["Ziffer_Weiss"] = flaeche((250, 250, 244), 2)
def stern(d, x, y, r, f): d.polygon([(x + math.sin(math.pi * k / 5) * (r if k % 2 == 0 else r * .45), y - math.cos(math.pi * k / 5) * (r if k % 2 == 0 else r * .45)) for k in range(10)], fill=f)
for st, f in ((1, (52, 160, 70)), (2, (236, 150, 40)), (3, (206, 50, 46))):      # ein bis drei Sterne
    im = flaeche(f, 3); d = rahmen(im, WEISS)
    for x, y in {1: [(16, 16)], 2: [(9, 16), (23, 16)], 3: [(16, 9), (8, 22), (24, 22)]}[st]: stern(d, x, y, {1: 12, 2: 7.5, 3: 7}[st], (255, 240, 120))
    T[f"Start_{st}"] = im
s = flaeche((40, 112, 220), 5, 4); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 31), outline=(180, 220, 255), width=2); d.polygon([(16, 5), (5, 15), (8, 15), (8, 26), (24, 26), (24, 15), (27, 15)], fill=(255, 255, 255)); d.rectangle((14, 18, 18, 26), fill=(40, 112, 220)); T["Heimreise"] = s
licht = lambda f, r: {"Light": {"Color": f, "Radius": r}}
BESONDERS = {"Netz": {"Opacity": "Cutout"}, "Zaun": {"Opacity": "Cutout"}, "Flutlicht": licht("#fed", 14), "Ziffer_Blau": licht("#48f", 5), "Ziffer_Rot": licht("#f54", 5), "Ziffer_Weiss": licht("#aaa", 3),
             "Heimreise": {**licht("#8cf", 10), "InteractionHint": "server.interactionHints.hb_football_heim", "Interactions": {"Use": "Root_HB_Football_Heim"}},
             **{f"Start_{st}": {**licht(("#6f8", "#fa5", "#f65")[st - 1], 8), "InteractionHint": f"server.interactionHints.hb_football_start_{st}", "Interactions": {"Use": f"Root_HB_Football_Start_{st}"}} for st in (1, 2, 3)}}
texte = {}
for k, im in T.items():       # Alle Blöcke gibt es nur in dieser Welt, darum ohne Kategorie und nicht abbaubar.
    i = f"HB_Football_{k}"; png(f"BlockTextures/HytaleBuddy/{i}.png", im); png(f"Icons/ItemsGenerated/{i}.png", im.resize((64, 64), Image.NEAREST)); mitte = np.asarray(im.convert("RGB")).reshape(-1, 3).mean(0).astype(int)
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", "PlayerAnimationsId": "Block", "BlockType": {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{"All": f"BlockTextures/HytaleBuddy/{i}.png", "Weight": 1}],
        "ParticleColor": "#%02x%02x%02x" % tuple(mitte), "BlockSoundSetId": "Metal" if k in ("Metall", "Tafel") else "Stone", "BlockParticleSetId": "Stone", **BESONDERS.get(k, {})}})
def symbol(modell, textur, winkel=28, neigung=18):
    b = zeichne(str(R / modell), str(R / textur), winkel, neigung, 160); b.thumbnail((62, 62), Image.LANCZOS); s = Image.new("RGBA", (64, 64)); s.paste(b, ((64 - b.width) // 2, (64 - b.height) // 2)); return s
POKALE = {"Cup_1": ("Bronze", "Easy"), "Cup_2": ("Silver", "Medium"), "Cup_3": ("Gold", "Hard")}
for k, kids in MODELLBLOECKE.items():
    i = f"HB_Football_{k}"; m = f"Blocks/HytaleBuddy_Football/{k}.blockymodel"; out(f"Common/{m}", {"nodes": kids, "format": "prop", "lod": "auto"}); png(f"Icons/ItemsGenerated/{i}.png", symbol(f"Common/{m}", "Common/Blocks/HytaleBuddy_Football/Textur.png")); mehr = {}
    if k in POKALE:          # Pokale muss man gewinnen, darum auch ohne Kategorie. Zu Hause kann man sie aufstellen und wieder mitnehmen.
        mehr = {"TranslationProperties": {"Name": f"server.items.{i}.name", "Description": f"server.items.{i}.description"}, "Quality": "Epic", "ItemLevel": 10 * int(k[-1])}
        texte[f"items.{i}.name"] = f"{POKALE[k][0]} Football Cup"; texte[f"items.{i}.description"] = f"You won a football match on {POKALE[k][1]}. Put it up at home!"
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {**mehr, "MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", "PlayerAnimationsId": "Block", "BlockType": {"Material": "Solid" if k in POKALE else "Empty", "DrawType": "Model", "Opacity": "Transparent", "CustomModel": m,
        "CustomModelTexture": [{"Texture": "Blocks/HytaleBuddy_Football/Textur.png", "Weight": 1}], "ParticleColor": "#c8a040", "BlockSoundSetId": "Metal" if k in POKALE else "Stone", "BlockParticleSetId": "Stone", **({"Gathering": {"Breaking": {"GatherType": "Rocks"}}} if k in POKALE else {})}})

# ---------------------------------------------------------------- Fußballschuhe (liegen nur in der Leiste, in der Hand sieht man nichts) und Fahrkarte
schuh = Image.new("RGBA", (32, 32)); d = ImageDraw.Draw(schuh); d.polygon([(4, 8), (13, 8), (15, 14), (26, 18), (29, 22), (29, 24), (4, 24)], fill=BLAU, outline=(20, 50, 120)); d.line((4, 24, 29, 24), fill=WEISS, width=2); [d.line((14 + 3 * i, 14 + i, 12 + 3 * i, 18 + i), fill=WEISS) for i in range(3)]; [d.rectangle((x, 26, x + 2, 28), fill=GRAU) for x in (6, 12, 20, 25)]
i = "HB_Football_Boots"; png(f"Icons/ItemsGenerated/{i}.png", schuh.resize((64, 64), Image.NEAREST)); leer = Image.new("RGBA", (64, 64)); png(f"Items/HytaleBuddy/{i}.png", leer)
punkt = node("Punkt", (0, 0, 0), (1, 1, 1), WEISS); punkt["shape"]["textureLayout"] = {s: {"offset": {"x": 0, "y": 0}, "mirror": {"x": False, "y": False}, "angle": 0} for s in ("front", "back", "top", "bottom", "left", "right")}
out(f"Common/Items/HytaleBuddy/{i}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=[punkt])])], "format": "prop", "lod": "auto"})
out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"TranslationProperties": {"Name": f"server.items.{i}.name", "Description": f"server.items.{i}.description"}, "Quality": "Epic", "MaxStack": 1, "PlayerAnimationsId": "Item", "Model": f"Items/HytaleBuddy/{i}.blockymodel", "Texture": f"Items/HytaleBuddy/{i}.png", "Icon": f"Icons/ItemsGenerated/{i}.png",
    "Interactions": {"Primary": "Root_HB_Football_Schuss", "Secondary": "Root_HB_Football_Trick"}})
def ding(name, bild, breite, hoch, tiefe=2):     # flacher Gegenstand; der untere Teil der Textur bleibt durchsichtig für die schmalen Seiten
    b, h = bild.size; t = Image.new("RGBA", (64, 64)); t.paste(bild, (0, 0)); l = lambda x, y: {"offset": {"x": x, "y": y}, "mirror": {"x": False, "y": False}, "angle": 0}
    n = node("Scheibe", (0, h / 2 - 4, 0), (b, h, tiefe), GRAU); n["shape"]["textureLayout"] = {"front": l(0, 0), "back": l(0, 0), "top": l(0, 61), "bottom": l(0, 61), "left": l(60, 0), "right": l(60, 0)}
    png(f"Items/HytaleBuddy/{name}.png", t); out(f"Common/Items/HytaleBuddy/{name}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=[n])])], "format": "prop", "lod": "auto"})
    return {"Model": f"Items/HytaleBuddy/{name}.blockymodel", "Texture": f"Items/HytaleBuddy/{name}.png"}
k = Image.new("RGBA", (32, 20), (70, 150, 66)); d = ImageDraw.Draw(k); d.rectangle((0, 0, 31, 19), outline=WEISS); d.line((16, 0, 16, 19), fill=WEISS); d.ellipse((3, 5, 12, 14), fill=WEISS, outline=SCHWARZ); d.rectangle((7, 9, 8, 10), fill=SCHWARZ); d.line((20, 6, 28, 6), fill=WEISS); d.line((20, 10, 27, 10), fill=GELB); d.line((20, 14, 25, 14), fill=WEISS)
n = "Fahrkarte_Football"; s = Image.new("RGBA", (64, 64)); s.paste(k.resize((60, 38), Image.NEAREST), (2, 13)); png(f"Icons/ItemsGenerated/{n}.png", s.rotate(18, Image.BICUBIC))
out(f"Server/Item/Items/HytaleBuddy/{n}.json", {"TranslationProperties": {"Name": f"server.items.{n}.name", "Description": f"server.items.{n}.description"}, "Categories": ["Items.Tools"], "Quality": "Epic", "ItemLevel": 10, "MaxStack": 1, "PlayerAnimationsId": "Item", **ding(n, k, 32, 20),
    "Icon": f"Icons/ItemsGenerated/{n}.png", "Interactions": {"Secondary": "Root_HB_Football_Reise"}, "Recipe": {"TimeSeconds": 2, "KnowledgeRequired": False, "Input": [{"ItemId": "Ingredient_Bar_Iron", "Quantity": 1}], "BenchRequirement": [{"Type": "Crafting", "Id": "Workbench", "Categories": ["Workbench_Survival"]}]}})

# ---------------------------------------------------------------- Klänge
SR = 44100; r2 = np.random.default_rng(9)
def snd(name, x, art="Moderate", laut=-5):
    x = x / np.abs(x).max() * .8; ziel = R / f"Common/Sounds/HytaleBuddy/Football/{name}.ogg"; ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        with wave.open(f"{tmp}/t.wav", "wb") as w: w.setparams((1, 2, SR, 0, "NONE", "")); w.writeframes((x * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/t.wav", "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1", str(ziel)], check=True)
    out(f"Server/Audio/SoundEvents/SFX/HytaleBuddy/Football/{S_}{name}.json", {"Parent": f"SFX_Attn_{art}", "Layers": [{"Files": [f"Sounds/HytaleBuddy/Football/{name}.ogg"]}], "Volume": laut})
zeit = lambda s: np.arange(int(s * SR)) / SR; ton = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR); rausch = lambda n, k: np.convolve(r2.normal(size=n), np.ones(k) / math.sqrt(k), "same"); sanft = lambda t: np.minimum(1, t / .004) * np.clip((t[-1] - t) / .05, 0, 1)
def pfiff(stoesse, lang):
    t = zeit(lang); triller = 2650 + 130 * np.sign(np.sin(2 * np.pi * 38 * t)); x = (ton(triller) + .4 * ton(triller * 1.02) + .12 * rausch(t.size, 2)); h = 0 * t
    for a, d in stoesse: h = np.maximum(h, np.clip((t - a) / .015, 0, 1) * np.clip((a + d - t) / .04, 0, 1))
    return x * h
def menge(lang, an, aus, hell):      # viele Stimmen: gefiltertes Rauschen mit Vokalen darüber
    t = zeit(lang); h = np.clip(t / an, 0, 1) * np.clip((lang - t) / aus, 0, 1); x = rausch(t.size, 24) * .8 + rausch(t.size, 7) * .35
    for _ in range(36):
        f = r2.uniform(220, 520) * hell; x += .16 * ton(f * (1 + .02 * np.sin(2 * np.pi * r2.uniform(3, 6) * t + r2.uniform(0, 6)))) * (.6 + .4 * np.sin(2 * np.pi * r2.uniform(.5, 2) * t + r2.uniform(0, 6)))
    return x * h
snd("Pfiff", pfiff([(0, .55)], .65), "Loud", -11); snd("Abpfiff", pfiff([(0, .25), (.4, .25), (.8, .9)], 1.8), "Loud", -11)
snd("Jubel", menge(4.0, .15, 2.2, 1.25), "Loud", -5); snd("Oh", menge(1.8, .3, 1.1, .75) * np.linspace(1.2, .7, int(1.8 * SR)), "Loud", -9)
for n, tief, laut in (("Kick", 1, -7), ("Schuss", 1.6, -3)):
    t = zeit(.28); snd(n, np.tanh(tief * (1.3 * ton(70 + 170 * np.exp(-t * 34)) * np.exp(-t * 17) + .5 * rausch(t.size, 6) * np.exp(-t * 60))) * sanft(t), laut=laut)
t = zeit(.18); snd("Prall", (ton(90 + 90 * np.exp(-t * 30)) * np.exp(-t * 24) + .3 * rausch(t.size, 12) * np.exp(-t * 50)) * sanft(t), laut=-13)
t = zeit(.9); snd("Pfosten", (ton(0 * t + 620) + .6 * ton(0 * t + 1490) + .4 * ton(0 * t + 2380)) * np.exp(-t * 7) * sanft(t), laut=-6)
t = zeit(.35); snd("Trick", rausch(t.size, 5) * np.exp(-((t - .12) / .07) ** 2) * sanft(t) + .25 * ton(420 + 1500 * t) * np.exp(-((t - .14) / .08) ** 2), laut=-8)
def melodie(noten, lang):
    t = zeit(lang); x = 0 * t
    for start, f, dauer in noten:
        u = np.maximum(0, t - start); x += (t >= start) * (np.sin(2 * np.pi * f * u) + .5 * np.sin(4 * np.pi * f * u) + .25 * np.sin(6 * np.pi * f * u)) * np.exp(-u * 3 / dauer) * np.minimum(1, u / .006)
    return x * sanft(t)
snd("Sieg", melodie([(0, 392, .4), (.18, 523, .4), (.36, 659, .4), (.54, 784, .7), (.9, 659, .4), (1.08, 1047, 1.8), (1.08, 784, 1.8), (1.08, 523, 1.8)], 3.2), "Loud", -3); snd("Verloren", melodie([(0, 392, .5), (.3, 330, .5), (.6, 262, 1.2), (.6, 196, 1.2)], 1.8), "Loud", -5)

# ---------------------------------------------------------------- Texte (immer Englisch, auch bei deutschem Spiel), Welt und Programm
texte |= {"npcRoles.HB_Football_Red.name": "Red Team", "npcRoles.HB_Football_KeeperRed.name": "Red Goalkeeper", "npcRoles.HB_Football_KeeperBlue.name": "Your Goalkeeper",
    "items.Fahrkarte_Football.name": "Football Stadium Ticket", "items.Fahrkarte_Football.description": "Right click to travel to the football stadium. The blue gate takes you back.",
    "items.HB_Football_Boots.name": "Football Boots", "items.HB_Football_Boots.description": "Left click: shoot. Hold it for a hard shot. Right click: dribble past an opponent or win the ball.",
    "interactionHints.hb_football_heim": "Press [{key}] to travel home", "interactionHints.hb_football_start_1": "Press [{key}] to play: Easy", "interactionHints.hb_football_start_2": "Press [{key}] to play: Medium", "interactionHints.hb_football_start_3": "Press [{key}] to play: Hard"}
texte |= {f"hb.football.{k}": t for k, t in {"titel": "Football Stadium", "untertitel": "Press a star button to start a match", "dribble": "Dribbling", "blau": "Blue {tore}", "rot": "{tore} Red", "uhr": "{zeit}", "training": "Practice",
    "hinweis.training": "Practice your shots, or press a star button to start a match", "hinweis.bereit": "Dribble ready: right click", "hinweis.laden": "Dribble again in {sekunden}", "hinweis.jagen": "Run to the ball. Right click wins it back", "hinweis.schuhe": "Take the football boots in your hand to play", "hinweis.anstoss": "Kick-off in {sekunden}",
    "anstoss": "Get ready!", "anstoss.unter": "Score in the red goal. First to {tore} goals wins", "tor": "GOAL!", "tor.unter": "{name} scores! {blau} : {rot}", "gegentor": "Goal for Red", "gegentor.unter": "{blau} : {rot} - you can do it!", "eigentor.unter": "Own goal! {blau} : {rot}",
    "sieg": "You win!", "sieg.unter": "{blau} : {rot} - here is your cup", "verloren": "Red wins", "verloren.unter": "{blau} : {rot} - try again!", "remis": "Draw", "remis.unter": "{blau} : {rot} - what a match!",
    "pokal": "New cup", "gehalten": "Saved!", "laeuft": "A match is running. Press again to stop it.", "abbruch": "Match stopped.", "voll": "Your bag is full. Make room for the football boots.", "blaueteam": "Blue"}.items()}
for sprache in ("en-US", "de-DE"): out(f"Server/Languages/{sprache}/server.lang", "".join(f"{a} = {b}\n" for a, b in texte.items()))
shutil.copytree(HIER / "ui", R / "Common/UI/Custom/HytaleBuddy")
out("manifest.json", {"Group": "HytaleBuddy", "Name": "Football", "Version": VER, "Description": "A football stadium with a real ball, two goals and a team to play against.", "Authors": [{"Name": "Hytale-Buddy"}], "Main": "hytalebuddy.football.Football", "ServerVersion": "^0.8.0", "IncludesAssetPack": True})
U = "Env_Zone1_Plains"; lage = lambda a, b, n=None: {"From": a, "To": b, **({"BlockType": n} if n else {}), "Environment": U}
out(f"Server/Instances/{WELT}/instance.bson", {"Version": 5, "DisplayName": "Football Stadium", "Seed": 1, "SpawnProvider": {"Id": "Global", "SpawnPoint": {"X": 14.5, "Y": G + 1.1, "Z": 49.5, "Pitch": 0, "Yaw": 0, "Roll": 0}},
    "WorldGen": {"Type": "Flat", "Tint": "#70a44a", "Layers": [lage(0, 1, "Rock_Bedrock"), lage(1, G, "Rock_Stone"), lage(G, G + 1, "HB_Football_Wiese"), lage(G + 1, 320)]}, "ChunkStorage": {"Type": "Hytale"}, "IsSpawningNPC": False, "ForcedWeather": "Zone1_Sunny",
    "GameTime": "0001-01-01T09:30:00Z", "IsGameTimePaused": True, "DeleteOnUniverseStart": False, "DeleteOnRemove": False, "Plugin": {"Instance": {"RemovalConditions": [], "InheritWorldSettings": True, "InstanceKey": WELT,
    "Discovery": {"TitleKey": "server.hb.football.titel", "SubtitleKey": "server.hb.football.untertitel", "Display": True, "AlwaysDisplay": True, "Duration": 4}}}})
if not os.environ.get("OHNE_JAVA"):
    subprocess.run(["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "--release", "25", "-Xlint:deprecation", "-cp", os.path.expanduser("~/srv/Server-0.8.3.jar"), "-d", str(R), *map(str, sorted((HIER / "java").rglob("*.java")))], check=True)

# ---------------------------------------------------------------- Bilder für die Prüfung und die Vorschau
if os.environ.get("BILDER"):
    ziel = Path(os.environ["BILDER"]); ziel.mkdir(parents=True, exist_ok=True)
    for b in FIGUREN: zeichne(str(R / f"Common/{D}/{b}.blockymodel"), str(R / f"Common/{D}/Textur.png"), 32, 14, 420).save(ziel / f"{b}.png")
    zeichne(str(R / "Common/Items/Projectiles/HytaleBuddy_Football/Ball.blockymodel"), str(R / f"Common/{D}/Textur.png"), 28, 20, 260).save(ziel / "Ball.png")
    for b in ("Cup_1", "Cup_2", "Cup_3", "Fan_S1", "Fan_S2", "Fan_O3"): zeichne(str(R / f"Common/Blocks/HytaleBuddy_Football/{b}.blockymodel"), str(R / f"Common/{D}/Textur.png"), 24, 14, 300).save(ziel / f"{b}.png")
print("Spieldateien fertig, Atlas", regal[1] + regal[2], "Knoten", nummer[0])
