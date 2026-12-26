"""Erzeugt die Mod "BikerGang" (Biker, Schwerter, Blöcke, Klänge, Texte, Programm) in mods/bikergang/inhalt, außer den Weltdateien.

Aufruf: python3 gen.py. Alles zusammen, auch die Welt, baut bauen.sh. Die Figuren stehen in figuren.py, die Welt in welt.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
"""
import json, math, os, shutil, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / "inhalt"; VER = "1.1.0"
WELT = "HytaleBuddy_BikerGang"; G = 80
sys.path[:0] = [str(MOD.parent / "kids-vehicles/quellen"), str(MOD.parent.parent / "werkzeuge"), str(HIER)]
import baukasten as b
b.R = str(R)
for teil in ("Common", "hytalebuddy", "Server/Item", "Server/NPC", "Server/Models", "Server/Audio", "Server/Languages", "Server/Particles", "Server/Entity"):
    shutil.rmtree(R / teil, ignore_errors=True)      # die Weltdateien unter Server/Instances bleiben stehen
import figuren as f, gangrad
from baukasten import node, box, both, rotx, rotz, P
from vorschau import zeichne

TEXTE = {}
def out(p, o): b.out(p, o)
def png(p, im): b.png(f"Common/{p}", im)
S_ = "SFX_HB_Biker_"

# ---------------------------------------------------------------- Biker
FIGUREN = {}
for typ, d in f.BIKER.items():
    figur = f.bauen(typ); FIGUREN[typ] = (figur, b.atlas.copy()); D = f"NPC/HytaleBuddy/{b.NAME}"
    A = lambda n, klang=None, **m: {"Animations": [{"Animation": f"{D}/Animations/{n}.blockyanim", "BlendingDuration": .15, **({"SoundEventId": S_ + klang} if klang else {}), **m}]}
    saetze = {x: A("Stand") for x in "Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide".split()}
    saetze |= {x: A("Fahren") for x in "Fall FallFar Fly FlyFast FlyBackward Jump JumpWalk JumpRun JumpFar SwimJump WalkBackward CrouchWalk CrouchWalkBackward Swim FluidWalk FluidWalkBackward SwimBackward RunBackward".split()}
    saetze |= {"Walk": A("Fahren", "Motor")} | {x: A("Vollgas", "Motor") for x in "Run Sprint FluidRun SwimFast".split()} | {"Death": A("Aufgeben", Looping=False)}
    halb, hoch = d["kasten"]
    out(f"Server/Models/HytaleBuddy/{b.NAME}.json", {"Model": f"{D}/Model.blockymodel", "Texture": f"{D}/Texture.png", "EyeHeight": round(hoch * .8, 2), "MinScale": 1, "MaxScale": 1,
        "HitBox": {"Min": P(-halb, 0, -halb), "Max": P(halb, hoch, halb)}, "AnimationSets": saetze, "Light": {"Radius": 7 if typ == "Boss" else 4, "Color": "#ff8a30" if typ == "Boss" else "#ffe9b0"}})
    # Wohin gefahren und wann zugeschlagen wird, bestimmt das Programm (Biker.java). Die Rolle fährt nur zum Punkt "Ziel".
    out(f"Server/NPC/Roles/HytaleBuddy/{b.NAME}.json", {"Type": "Generic", "Appearance": b.NAME, "MaxHealth": d["leben"], "KnockbackScale": {"Scout": .6, "Rider": .4, "Bruiser": .15, "Boss": 0}[typ], "BreathesInWater": True,
        "DefaultPlayerAttitude": "Ignore", "DefaultNPCAttitude": "Ignore", "ApplySeparation": True, "SeparationDistance": round(halb * 2 + 1.2, 1), "SpawnLockTime": .2, "DeathAnimationTime": 2.2, "DeathParticles": "HB_Biker_Staub",
        "MotionControllerList": [{"Type": "Walk", "MaxWalkSpeed": d["tempo"], "Acceleration": 9, "Gravity": 20, "MaxFallSpeed": 20, "MaxRotationSpeed": 200, "MaxClimbHeight": 1.1}],
        "Instructions": [{"Sensor": {"Type": "ReadPosition", "Slot": "Ziel", "Range": 200}, "BodyMotion": {"Type": "Seek", "StopDistance": .8, "SlowDownDistance": 1, "UsePathfinder": True, "RecomputeDistance": 1.5, "MaxPathLength": 200, "MaxOpenNodes": 900, "MaxTotalNodes": 5000}},
                         {"BodyMotion": {"Type": "Nothing"}}], "NameTranslationKey": f"server.npcRoles.{b.NAME}.name"})
bew = lambda t: {**dict.fromkeys(("ThirdPerson", "ThirdPersonMoving"), f"NPC/HytaleBuddy/HB_Biker_{t}/Animations/Schlag.blockyanim"), "Speed": 1, "BlendingDuration": .06, "Looping": False, "KeepPreviousFirstPersonAnimation": True}
out("Server/Item/Animations/HB_Biker_Figuren.json", {"Parent": "Item", "Animations": {f"{t}_Schlag": bew(t) for t in f.BIKER}})
for t, n in (("Scout", "Biker Scout"), ("Rider", "Biker"), ("Bruiser", "Biker Bruiser"), ("Boss", "Big Rusty")): TEXTE[f"npcRoles.HB_Biker_{t}.name"] = n

# ---------------------------------------------------------------- Motorräder ohne Fahrer, auf denen Spieler fahren können
TEXTE |= gangrad.bauen()

# ---------------------------------------------------------------- Teilchen: Staubwolke, Funken, Konfetti
spanne = lambda a, c: {"Min": a, "Max": c}
def teilchen(name, hell, dunkel, zahl, gross, tempo, weit, dauer=(.35, .7), art="BlendAdd"):
    g = lambda a, c: {"X": spanne(a, c)}
    out(f"Server/Particles/HytaleBuddy/{name}.particlespawner", {"RenderMode": art, "ParticleRotationInfluence": "Billboard", "LinearFiltering": True, "LightInfluence": 0, "MaxConcurrentParticles": zahl, "ParticleLifeSpan": spanne(*dauer), "SpawnRate": spanne(1, 1), "EmitOffset": {a: spanne(-weit, weit) for a in "XYZ"},
        "Particle": {"Texture": "Particles/Textures/Basic/Glow.png", "FrameSize": {"Width": 32, "Height": 32}, "ScaleRatioConstraint": "OneToOne", "Animation": {"0": {"FrameIndex": spanne(0, 0), "Opacity": 1, "Color": hell, "Scale": g(gross, gross * 1.5)}, "100": {"Opacity": 0, "Color": dunkel, "Scale": g(gross * .3, gross * .6)}},
            "InitialAnimationFrame": {"FrameIndex": spanne(0, 0), "Opacity": 1, "Color": hell, "Scale": g(gross, gross * 1.5)}},
        "InitialVelocity": {"Speed": spanne(tempo * .5, tempo), "Yaw": spanne(-180, 180), "Pitch": spanne(-10, 90)}, "SpawnBurst": True, "TotalParticles": spanne(zahl * 2 // 3, zahl)})
def system(name, *teile): out(f"Server/Particles/HytaleBuddy/{name}.particlesystem", {"Spawners": [{"SpawnerId": t, "PositionOffset": P(0, 0, 0)} for t in teile], "LifeSpan": 2.5, "CullDistance": 90, "BoundingRadius": 8, "IsImportant": True})
teilchen("HB_Biker_Staub", "#e8c89a", "#8a6a48", 18, 1.0, 2.6, .6, (.6, 1.1)); system("HB_Biker_Staub", "HB_Biker_Staub")
teilchen("HB_Biker_Funken", "#fff2b0", "#ff7a1c", 12, .28, 3.4, .15); system("HB_Biker_Funken", "HB_Biker_Funken")
for i, (h, d) in enumerate((("#ff5a5a", "#b01c1c"), ("#ffe05a", "#c08a10"), ("#6ab8ff", "#1c50b0"), ("#7af07a", "#1c8030"))): teilchen(f"HB_Biker_Konfetti{i}", h, d, 14, .35, 7, .5, (1.0, 1.9))
system("HB_Biker_Konfetti", *[f"HB_Biker_Konfetti{i}" for i in range(4)])

# ---------------------------------------------------------------- Blöcke, Texturen mit 32 x 32 Pixeln
rng = np.random.default_rng(5); yy, xx = np.mgrid[0:32, 0:32]
def flaeche(farbe, streuung=5, grob=2):
    n = rng.normal(0, streuung, (32 // grob, 32 // grob, 1)).repeat(grob, 0).repeat(grob, 1); a = np.full((32, 32, 4), 255, np.uint8)
    a[..., :3] = np.clip(np.array(farbe) + n, 0, 255); return Image.fromarray(a)
def muster(im, maske, faktor):
    a = np.asarray(im).astype(float); a[maske, :3] *= faktor; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def rahmen(im, dunkel=.72, hell=1.14):
    im = muster(im, (yy == 1) | (xx == 1), hell); return muster(im, (yy == 0) | (xx == 0) | (yy == 31) | (xx == 31), dunkel)
T = {"Weg": flaeche((176, 134, 92), 7), "Kies": muster(flaeche((150, 122, 94), 8, 4), rng.random((32, 32)) < .1, 1.25), "Asphalt": flaeche((74, 74, 82), 5), "Fels": flaeche((190, 100, 60), 7, 4), "Fels_Hell": flaeche((220, 146, 94), 7, 4), "Fels_Dunkel": flaeche((146, 70, 46), 7, 4)}
a = np.asarray(T["Asphalt"]).copy(); a[:, 9:23, :3] = np.asarray(flaeche((240, 196, 60), 8))[:, 9:23, :3]; T["Asphalt_Gelb"] = Image.fromarray(a)
T["Stamm"] = muster(muster(flaeche((104, 70, 46), 5), xx % 8 == 0, .6), xx % 8 == 3, 1.14)
r = np.hypot(xx - 15.5, yy - 15.5); T["Stamm_Oben"] = muster(muster(flaeche((176, 134, 86), 4), r % 5 < 1.3, .8), r > 14.5, .55)
T["Brett"] = muster(muster(flaeche((160, 112, 68), 5), yy % 8 == 0, .62), (yy % 8 != 0) & ((xx + yy // 8 * 13) % 32 == 0), .62)
T["Rost"] = rahmen(muster(muster(flaeche((146, 82, 52), 9, 4), xx % 6 < 2, .8), rng.random((8, 8)).repeat(4, 0).repeat(4, 1) < .16, 1.25))
T["Knochen"] = rahmen(flaeche((238, 232, 214), 4), .84, 1.03); T["Glut"] = muster(flaeche((255, 120, 40), 16, 4), rng.random((16, 16)).repeat(2, 0).repeat(2, 1) < .2, .55)
T["Lampe"] = rahmen(flaeche((255, 224, 150), 3), .6, 1.05); T["Himmelblau"] = rahmen(flaeche((120, 200, 255), 8, 4), 1.2, 1.1)
w = flaeche((240, 180, 40), 3); T["Warnung"] = muster(w, (xx + yy) % 16 < 8, .13)
for n, c in (("Rot", (196, 42, 40)), ("Schwarz", (42, 42, 50)), ("Blau", (48, 106, 196)), ("Gelb", (246, 198, 62))): T["Stoff_" + n] = muster(muster(flaeche(c, 3), (xx + yy) % 2 == 0, .95), (yy == 31) | (yy == 0), .82)
T["Tor"] = muster(muster(flaeche((92, 54, 36), 5), xx % 8 == 0, .55), (yy > 11) & (yy < 20), .62); d = ImageDraw.Draw(T["Tor"]); [d.ellipse((x, 13, x + 4, 17), fill=(206, 210, 220)) for x in (4, 20)]
T["Kaktus"] = muster(muster(flaeche((74, 140, 62), 5), xx % 8 < 2, .76), (xx % 8 == 5) & (yy % 6 == 2), 1.7)
s = flaeche((40, 112, 220), 5, 4); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 31), outline=(180, 220, 255), width=2); d.polygon([(16, 5), (5, 15), (8, 15), (8, 26), (24, 26), (24, 15), (27, 15)], fill=(255, 255, 255)); d.rectangle((14, 18, 18, 26), fill=(40, 112, 220)); T["Heimreise"] = s
BLOECKE = {   # Name, Klang, Zusatz
    "Weg": ("Dirt Road", "Stone", {}), "Kies": ("Camp Gravel", "Stone", {}), "Asphalt": ("Asphalt", "Stone", {}), "Asphalt_Gelb": ("Asphalt with Yellow Line", "Stone", {}), "Fels": ("Canyon Rock", "Stone", {}), "Fels_Hell": ("Light Canyon Rock", "Stone", {}), "Fels_Dunkel": ("Dark Canyon Rock", "Stone", {}),
    "Stamm": ("Palisade Log", "Wood", {}), "Brett": ("Camp Planks", "Wood", {}), "Rost": ("Rusty Metal", "Metal", {}), "Knochen": ("White Bone Block", "Stone", {}), "Glut": ("Glowing Embers", "Stone", {"Light": {"Color": "#f83", "Radius": 9}}), "Lampe": ("Camp Lamp", "Glass", {"Light": {"Color": "#fd9", "Radius": 11}}),
    "Himmelblau": ("Sky Light", "Glass", {"Light": {"Color": "#8cf", "Radius": 8}}), "Warnung": ("Hazard Stripes", "Metal", {}), "Stoff_Rot": ("Red Cloth", "Wood", {}), "Stoff_Schwarz": ("Black Cloth", "Wood", {}), "Stoff_Blau": ("Blue Cloth", "Wood", {}), "Stoff_Gelb": ("Yellow Cloth", "Wood", {}),
    "Kaktus": ("Canyon Cactus", "Wood", {}), "Tor": ("Camp Gate", "Wood", {}), "Heimreise": ("Way Home", "Stone", {"Light": {"Color": "#8cf", "Radius": 10}, "InteractionHint": "server.interactionHints.hb_biker_heim", "Interactions": {"Use": "Root_HB_Biker_Heim"}})}
FEST = {"Tor", "Heimreise", "Waffen", "Hupe", "Truhe", "Truhe_Offen"}       # nur in dieser Welt, nicht abbaubar und nicht im Kreativmodus
def wuerfel(o, seite):
    aus = Image.new("RGBA", (128, 128)); o, q = (np.asarray(i.convert("RGBA")).astype(float) for i in (o, seite)); p = aus.load()
    for y in range(128):
        for x in range(128):
            u, v = (x - 64) / 56, (y - 8) / 28; c, e = (v + u) / 2, (v - u) / 2
            if 0 <= c < 1 and 0 <= e < 1: z, h = o[int(e * 32), int(c * 32)], 1.0
            elif abs(u) < 1 and 0 <= (w := (y - 8 - 28 * (2 - abs(u))) / 56) < 1: z, h = q[int(w * 32), int((u + 1 if u < 0 else u) * 32)], .82 if u < 0 else .66
            else: continue
            p[x, y] = (*(int(k * h) for k in z[:3]), int(z[3]))
    return aus.resize((64, 64), Image.LANCZOS)
bt = lambda k: f"BlockTextures/HytaleBuddy/HB_Biker_{k}.png"
for k, im in T.items(): png(bt(k), im)
def blockdatei(k, name, block):
    i = f"HB_Biker_{k}"; TEXTE[f"items.{i}.name"] = name
    out(f"Server/Item/Items/HytaleBuddy/{i}.json", {"TranslationProperties": {"Name": f"server.items.{i}.name"}, "MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png", **({} if k in FEST else {"Categories": ["Blocks.Rocks"]}), "PlayerAnimationsId": "Block",
        "BlockType": {**block, **({} if k in FEST else {"Gathering": {"Breaking": {"GatherType": "Rocks"}}})}})
for k, (name, klang, mehr) in BLOECKE.items():
    oben = T["Stamm_Oben"] if k == "Stamm" else T[k]; png(f"Icons/ItemsGenerated/HB_Biker_{k}.png", wuerfel(oben, T[k])); mitte = np.asarray(T[k].convert("RGB")).reshape(-1, 3).mean(0).astype(int)
    blockdatei(k, name, {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{**({"UpDown": bt("Stamm_Oben"), "Sides": bt("Stamm")} if k == "Stamm" else {"All": bt(k)}), "Weight": 1}], "ParticleColor": "#%02x%02x%02x" % tuple(mitte), "BlockSoundSetId": klang, "BlockParticleSetId": "Stone", **mehr})

# ---------------------------------------------------------------- Kleine Modelle als Block, 32 Einheiten = 1 Block, vorne = Süden
def modell(k, name, teile, textur=None, frei=False, licht=None, klang="Wood", benutzen=None):
    B = f"Blocks/HytaleBuddy_Biker/{k}"; out(f"Common/{B}.blockymodel", {"nodes": teile, "format": "prop", "lod": "auto"})
    png(f"{B}.png", textur or b.Image.fromarray(b.atlas[:next(h for h in (64, 128, 256, 512, 1024) if h >= b.shelf[1] + b.shelf[2]), :1024]))
    bild = zeichne(str(R / f"Common/{B}.blockymodel"), str(R / f"Common/{B}.png"), 28, 20, 120); bild.thumbnail((62, 62), Image.LANCZOS); sym = Image.new("RGBA", (64, 64)); sym.paste(bild, ((64 - bild.width) // 2, (64 - bild.height) // 2)); png(f"Icons/ItemsGenerated/HB_Biker_{k}.png", sym)
    blockdatei(k, name, {"Material": "Empty" if frei else "Solid", "DrawType": "Model", "Opacity": "Transparent", "CustomModel": f"{B}.blockymodel", "CustomModelTexture": [{"Texture": f"{B}.png", "Weight": 1}], "ParticleColor": "#8a6a44", "BlockSoundSetId": klang, "BlockParticleSetId": "Stone",
        **({"Light": {"Color": licht, "Radius": 10}} if licht else {}), **({"InteractionHint": f"server.interactionHints.hb_biker_{benutzen.lower()}", "Interactions": {"Use": f"Root_HB_Biker_{benutzen}"}} if benutzen else {})})
HOLZ, HOLZ2, EISEN, DUNKEL, ROT, GOLD, KNOCHEN = (160, 112, 68), (104, 70, 46), (176, 182, 194), (44, 44, 52), (196, 42, 40), (244, 192, 60), (238, 232, 214)
def neu(k): b.neu(f"Block_{k}")
neu("Flammen"); modell("Flammen", "Campfire Flames", [box("Holz1", -14, 14, 0, 5, -3, 3, HOLZ2), box("Holz2", -3, 3, 0, 5, -14, 14, HOLZ2), *[node(f"F{i}", (x, h / 2 + 3, z), (w, h, w), c, "glow", rotx(n)) for i, (x, z, w, h, c, n) in enumerate(((0, 0, 14, 24, (255, 110, 30), 0), (0, 1, 9, 32, (255, 170, 50), 4), (1, -1, 5, 22, (255, 238, 140), 0), (8, 5, 7, 15, (255, 120, 36), 8), (-8, -4, 7, 18, (255, 120, 36), -8), (-6, 8, 5, 11, (255, 190, 70), 6), (6, -8, 5, 13, (255, 190, 70), -6)))]], frei=True, licht="#fa4")
neu("Laterne"); modell("Laterne", "Camp Lantern", [box("Fuss", -7, 7, 0, 3, -7, 7, DUNKEL), box("Licht", -5, 5, 3, 15, -5, 5, (255, 226, 130), "glow"), *[box(f"Stab{i}", x - 1, x + 1, 3, 15, z - 1, z + 1, DUNKEL) for i, (x, z) in enumerate(((-6, -6), (6, -6), (-6, 6), (6, 6)))], box("Dach", -8, 8, 15, 18, -8, 8, DUNKEL), box("Kappe", -4, 4, 18, 21, -4, 4, DUNKEL)], licht="#fd8", klang="Metal")
neu("Fass"); modell("Fass", "Oil Barrel", [box("Fass", -12, 12, 0, 31, -12, 12, ROT), *[box(f"Ring{i}", -13, 13, y, y + 3, -13, 13, DUNKEL) for i, y in enumerate((3, 14, 26))], box("Deckel", -10, 10, 31, 32, -10, 10, EISEN), box("Schild", -6, 6, 17, 26, 12, 13, GOLD)], klang="Metal")
neu("Kiste"); modell("Kiste", "Camp Crate", [box("Kiste", -14, 14, 0, 28, -14, 14, HOLZ), *[box(f"Kante{i}", x - 2, x + 2, 0, 30, z - 2, z + 2, HOLZ2) for i, (x, z) in enumerate(((-13, -13), (13, -13), (-13, 13), (13, 13)))], box("RandV", -15, 15, 12, 16, 14, 15, HOLZ2), box("RandH", -15, 15, 12, 16, -15, -14, HOLZ2)])
neu("Reifen"); modell("Reifen", "Stack of Tires", [n for i in range(3) for n in (box(f"R{i}a", -15, 15, i * 10 + 1, i * 10 + 10, -7, 7, (34, 34, 38), "tire"), box(f"R{i}b", -7, 7, i * 10 + 1, i * 10 + 10, -15, 15, (34, 34, 38), "tire"), box(f"R{i}c", -12, 12, i * 10 + 2, i * 10 + 9, -12, 12, (40, 40, 46), "tire"))] + [box("Loch", -6, 6, 31, 32, -6, 6, (18, 18, 20))])
neu("Schaedel"); modell("Schaedel_Deko", "Desert Skull", [box("Kopf", -9, 9, 5, 17, -9, 8, KNOCHEN), box("Kiefer", -6, 6, 0, 5, -4, 8, (220, 212, 190)), *both("Auge", 2, 7, 8, 13, 8, 9, DUNKEL), box("Nase", -1, 1, 5, 8, 8, 9, DUNKEL), *[node(f"Horn{s}", (s * 13, 15, -1), (12, 4, 4), KNOCHEN, "", rotz(s * 28)) for s in (1, -1)]], frei=True, klang="Stone")
neu("Gras"); modell("Grasbueschel", "Dry Grass", [node(f"H{i}", (x, h / 2, z), (3, h, 3), (186 + i * 6, 160 + i * 3, 84), "", rotx(z * 1.6)) for i, (x, z, h) in enumerate(((-9, 3, 12), (-4, -7, 16), (1, 5, 18), (6, -3, 14), (10, 7, 11), (3, -10, 10)))], frei=True, klang="Wood")
teile, textur = f.geparkt(); modell("Motorrad", "Parked Motorcycle", [teile], textur, klang="Metal")
def truhe(offen):
    k = [box("Kasten", -15, 15, 0, 15, -10, 10, HOLZ), *[box(f"Band{x}", x - 2, x + 2, 0, 16, -11, 11, GOLD) for x in (-11, 11)], box("Schloss", -3, 3, 9, 16, 10, 12, GOLD)]
    deckel = [box("Deckel", -15, 15, 0, 8, 0, 20, HOLZ2), *[box(f"DBand{x}", x - 2, x + 2, 0, 9, -1, 21, GOLD) for x in (-11, 11)]]
    if offen: k += [box("Schatz", -13, 13, 14, 18, -8, 8, (255, 214, 90), "glow"), *[box(f"Muenze{i}", x, x + 4, 18, 20, z, z + 4, (255, 232, 140), "glow") for i, (x, z) in enumerate(((-9, -3), (-2, 2), (4, -5), (7, 3)))], box("Rubin", -4, 0, 18, 22, -5, -1, (255, 60, 70), "glow")]
    return [*k, node("Klappe", (0, 15, -10), rot=rotx(-68 if offen else 0), kids=deckel), schaedelchen(16 if not offen else 5, 11)]
def schaedelchen(y, z): return node("Zeichen", (0, y, z), kids=[box("ZKopf", -4, 4, 0, 6, 0, 1, KNOCHEN), box("ZKiefer", -2, 2, -2, 0, 0, 1, KNOCHEN), *both("ZAuge", 1, 3, 2, 4, 1, 2, DUNKEL)])
neu("Truhe"); modell("Truhe", "Gang Treasure", truhe(False), klang="Wood", benutzen="Truhe"); neu("TruheO"); modell("Truhe_Offen", "Open Gang Treasure", truhe(True), licht="#fc4", benutzen="Truhe")
neu("Hupe"); modell("Hupe", "Challenge Horn", [box("Fuss", -8, 8, 0, 3, -8, 8, DUNKEL), box("Staender", -2, 2, 3, 16, -2, 2, EISEN), node("Horn", (0, 20, 0), rot=rotx(-12), kids=[box("Ball", -6, 6, -6, 6, -20, -9, ROT), box("Rohr", -3, 3, -3, 3, -9, 6, GOLD), box("Trichter1", -6, 6, -6, 6, 6, 11, GOLD), box("Trichter2", -10, 10, -10, 10, 11, 15, GOLD), box("Innen", -7, 7, -7, 7, 15, 16, DUNKEL)])], klang="Metal", licht="#fb6", benutzen="Hupe")

# ---------------------------------------------------------------- Schwerter
GLUT, KERN = (255, 140, 40), (255, 234, 150)
def held():
    BL = (150, 214, 255); return [box("Griff", -2, 2, -6, 6, -2, 2, (46, 82, 150)), box("Knauf", -3, 3, -10, -6, -3, 3, GOLD), box("Parier", -11, 11, 6, 10, -3, 3, GOLD), *both("ParierEnde", 9, 13, 7, 13, -2, 2, GOLD), box("Stein", -2, 2, 6, 10, 3, 4, (90, 220, 255), "glow"),
                              box("Klinge", -4, 4, 10, 52, -1, 1, (214, 226, 240)), box("Rinne", -1, 1, 11, 48, -2, 2, BL, "glow"), box("Spitze1", -3, 3, 52, 56, -1, 1, (214, 226, 240)), box("Spitze2", -1, 1, 56, 60, -1, 1, (214, 226, 240))]
def flamme():
    return [box("Griff", -2, 2, -7, 7, -2, 2, (70, 44, 34)), box("Knauf", -4, 4, -12, -7, -3, 3, GOLD), box("Parier", -13, 13, 7, 11, -3, 3, GOLD), node("Zeichen", (0, 8, 3), kids=[box("ZKopf", -4, 4, 0, 6, 0, 2, KNOCHEN), box("ZKiefer", -2, 2, -2, 0, 0, 2, KNOCHEN), *both("ZAuge", 1, 3, 2, 4, 2, 3, DUNKEL)]),
            box("Klinge", -6, 6, 11, 60, -1, 1, GLUT, "glow"), box("Kern", -2, 2, 11, 56, -2, 2, KERN, "glow"), box("Spitze", -3, 3, 60, 67, -1, 1, GLUT, "glow"), *[box(f"Zunge{i}", *((6, 10) if i % 2 else (-10, -6)), 16 + i * 8, 24 + i * 8, -1, 1, (255, 70, 40), "glow") for i in range(5)]]
def ding(name, teile, titel, text, neigung=0, **mehr):
    B = f"Items/HytaleBuddy/{name}"; out(f"Common/{B}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=teile)])], "format": "prop", "lod": "auto"})
    png(f"{B}.png", b.Image.fromarray(b.atlas[:next(h for h in (64, 128, 256, 512) if h >= b.shelf[1] + b.shelf[2])]))
    bild = zeichne(str(R / f"Common/{B}.blockymodel"), str(R / f"Common/{B}.png"), 20, 8, 300 if neigung else 400); bild = bild.rotate(neigung, Image.BICUBIC, expand=True); bild = bild.crop(bild.getbbox()); bild.thumbnail((62, 62), Image.LANCZOS)
    sym = Image.new("RGBA", (64, 64)); sym.paste(bild, ((64 - bild.width) // 2, (64 - bild.height) // 2)); png(f"Icons/ItemsGenerated/{name}.png", sym); TEXTE[f"items.{name}.name"] = titel; TEXTE[f"items.{name}.description"] = text
    out(f"Server/Item/Items/HytaleBuddy/{name}.json", {"TranslationProperties": {"Name": f"server.items.{name}.name", "Description": f"server.items.{name}.description"}, "Quality": "Epic", "MaxStack": 1, "PlayerAnimationsId": "Item", "Model": f"{B}.blockymodel", "Texture": f"{B}.png", "Icon": f"Icons/ItemsGenerated/{name}.png", **mehr})
rezept = lambda eisen, bank, art: {"TimeSeconds": 2, "KnowledgeRequired": False, "Input": [{"ItemId": "Ingredient_Bar_Iron", "Quantity": eisen}], "BenchRequirement": [{"Type": "Crafting", "Id": bank, "Categories": [art]}]}
I = "Server/Item/Interactions/HytaleBuddy/Biker/"; RI = "Server/Item/RootInteractions/HytaleBuddy/Biker/"
def wurzel(name, inter, pause, klick=True): out(I + f"{name}.json", inter); out(RI + f"Root_{name}.json", {"RequireNewClick": klick, "Cooldown": {"Id": name, "Cooldown": pause}, "Interactions": [name]})
def schwert(n, schaden, wirbel, teilchen_):
    treffer = lambda menge, stoss, hoch: {"Type": "DamageEntity", "DamageCalculator": {"BaseDamage": {"Physical": menge}}, "DamageEffects": {"Knockback": {"Type": "Point", "Force": stoss, "VelocityY": hoch}, "WorldParticles": [{"SystemId": teilchen_, "Scale": 1}], "WorldSoundEventId": S_ + "Treffer", "LocalSoundEventId": S_ + "Treffer"}}
    out(I + f"{n}_Treffer.json", treffer(schaden, 3, 1.5)); out(I + f"{n}_Wirbeltreffer.json", treffer(wirbel, 9, 5))
    klang = {"WorldSoundEventId": S_ + "Schwung", "LocalSoundEventId": S_ + "Schwung"}
    def hieb(richtung, bild): return {"Type": "Serial", "Interactions": [{"Type": "Simple", "RunTime": .1, "Effects": {"ItemAnimationId": bild, **klang}},
        {"Type": "Selector", "RunTime": .14, "Selector": {"Id": "Horizontal", "Direction": richtung, "Length": 150, "YawStartOffset": -75, "StartDistance": .1, "EndDistance": 3.8, "ExtendTop": 1.5, "ExtendBottom": 1.5, "TestLineOfSight": True}, "HitEntity": {"Interactions": [f"{n}_Treffer"]}}, {"Type": "Simple", "RunTime": .12}]}
    out(I + f"{n}_Links.json", hieb("ToLeft", "SwingLeft")); out(I + f"{n}_Rechts.json", hieb("ToRight", "SwingRight"))
    # Ein Klick = Schlag nach links und zurück. "Chaining" (abwechselnd je Klick) warf in der Prüfung die Spieler-Attrappe aus der Welt, darum nicht benutzt.
    wurzel(f"{n}_Hieb", {"Type": "Serial", "Interactions": [f"{n}_Links", f"{n}_Rechts"]}, .1, False)
    wurzel(f"{n}_Wirbel", {"Type": "Serial", "Interactions": [{"Type": "Simple", "RunTime": .12, "Effects": {"ItemAnimationId": "SwingLeft", "WorldSoundEventId": S_ + "Wirbel", "LocalSoundEventId": S_ + "Wirbel", "Particles": [{"SystemId": teilchen_, "Scale": 2}]}},
        {"Type": "Selector", "RunTime": .1, "Selector": {"Id": "AOECircle", "Range": 5}, "HitEntity": {"Interactions": [f"{n}_Wirbeltreffer"]}}, {"Type": "Simple", "RunTime": .3}]}, 3)
    return dict(PlayerAnimationsId="Sword", Tags={"Type": ["Weapon"]}, Weapon={}, ItemSoundSetId="ISS_Weapons_Wood", Interactions={"Primary": f"Root_{n}_Hieb", "Secondary": f"Root_{n}_Wirbel"})
neu("Held"); klinge = held(); ding("HB_HeroSword", klinge, "Hero Sword", "Left click: swing. Right click: whirl attack that hits everyone around you.", -45, Categories=["Items.Weapons"], ItemLevel=30, Light={"Radius": 2, "Color": "#6cf"}, Recipe=rezept(5, "Weapon_Bench", "Weapon_Sword"), **schwert("HB_HeroSword", 24, 30, "HB_Biker_Funken"))
# Ohne Kategorie: Flammenschwert und Pokal soll man sich verdienen, darum stehen sie weder im Kreativmodus noch im Mod-Spawner.
neu("Flamme"); ding("HB_FlameSword", flamme(), "Big Rusty's Flame Sword", "You won it from the biker boss. Left click: swing. Right click: fire whirl.", -45, ItemLevel=60, Light={"Radius": 6, "Color": "#f94"}, **schwert("HB_FlameSword", 42, 70, "HB_Biker_Funken"))
neu("Pokal"); ding("HB_Biker_Pokal", [box("Sockel", -9, 9, -4, 2, -9, 9, HOLZ2), box("Schild", -5, 5, -3, 1, 9, 10, GOLD), box("Fuss", -3, 3, 2, 8, -3, 3, GOLD), node("Rad", (0, 21, 0), kids=[*[node(f"R{i}", (0, 0, .1 * i), (26, 11, 7), GOLD, "", rotz(45 * i)) for i in range(4)], box("Mitte", -7, 7, -7, 7, -5, 5, (255, 232, 140), "glow")]), node("Kopf", (0, 21, 5), kids=[schaedelchen(-1, 0)])],
    "Biker Gang Trophy", "You beat the whole gang and took their camp!", MaxStack=100, ItemLevel=50, Light={"Radius": 3, "Color": "#fc6"})
neu("Karte"); ROTK = (150, 34, 34); ding("Fahrkarte_BikerGang", [box("Karte", -15, 15, -4, 15, -1, 1, ROTK), box("Rand", -16, 16, -5, -3, -1, 1, GOLD), box("RandO", -16, 16, 14, 16, -1, 1, GOLD), node("Bild", (-7, 4, 1), kids=[schaedelchen(0, 0)]), *[box(f"Zeile{i}", 1, 12 - 3 * i, 9 - 4 * i, 11 - 4 * i, 1, 2, KNOCHEN if i else GOLD) for i in range(3)]],
    "Biker Gang Ticket", "Right click to travel to the biker gang's canyon. The blue gate takes you back.", 0, Categories=["Items.Tools"], ItemLevel=10, Interactions={"Secondary": "Root_HB_Biker_Reise"}, Recipe=rezept(1, "Workbench", "Workbench_Survival"))
wurzel("HB_Biker_Reise", {"Type": "TeleportInstance", "InstanceName": WELT, "InstanceKey": WELT, "PersonalReturnPoint": True, "PositionOffset": P(0, 0, 0)}, 3); wurzel("HB_Biker_Heim", {"Type": "ExitInstance"}, 3)
for k in ("Hupe", "Waffen", "Truhe"): wurzel(f"HB_Biker_{k}", {"Type": "HB_BikerKnopf", "Action": k}, 1)
# Waffenständer mit zwei Heldenschwertern
neu("Waffen"); kl = lambda x, w: node(f"Schwert{x}", (x, 20, 3), rot=rotz(w), kids=[b.shrink(n, .5) for n in held()])
modell("Waffen", "Sword Rack", [box("Fuss", -15, 15, 0, 4, -6, 6, HOLZ2), *both("Pfosten", 12, 15, 4, 32, -3, 1, HOLZ2), box("Wand", -13, 13, 6, 30, -3, -1, HOLZ), kl(-5, 180), kl(5, 180), box("Leiste", -13, 13, 14, 17, -1, 2, HOLZ2)], benutzen="Waffen")

# ---------------------------------------------------------------- Klänge
SR = 44100; r2 = np.random.default_rng(9); b.NAME = "BikerGang"
def snd(name, x, art="Moderate", laut=-5): b.snd(name, x); out(f"Server/Audio/SoundEvents/SFX/HytaleBuddy/Biker/{S_}{name}.json", {"Parent": f"SFX_Attn_{art}", "Layers": [{"Files": [f"Sounds/HytaleBuddy/BikerGang/{name}.ogg"]}], "Volume": laut})
zeit = lambda s: np.arange(int(s * SR)) / SR; ton = lambda f_: np.sin(2 * np.pi * np.cumsum(f_) / SR); rausch = lambda n, k: np.convolve(r2.normal(size=n), np.ones(k) / math.sqrt(k), "same"); sanft = lambda t: np.minimum(1, t / .004) * np.clip((t[-1] - t) / .05, 0, 1)
def melodie(noten, lang):
    t = zeit(lang); x = 0 * t
    for start, h, dauer in noten:
        u = np.maximum(0, t - start); x += (t >= start) * (np.sin(2 * np.pi * h * u) + .5 * np.sin(4 * np.pi * h * u) + .25 * np.sin(6 * np.pi * h * u)) * np.exp(-u * 3 / dauer) * np.minimum(1, u / .006)
    return x * sanft(t)
t = zeit(1.0); ph = np.cumsum(0 * t + 46) / SR; x = 0 * t       # tiefes Blubbern eines großen Zweizylinders
for versatz, kraft in ((0, 1), (.39, .85)): p = (ph + versatz) % 1; x += kraft * np.exp(-p * 6) * np.sin(2 * np.pi * p * 3.2)
snd("Motor", np.tanh(2 * (x + .25 * rausch(t.size, 26) * .4)) * np.minimum(1, t / .02) * np.minimum(1, (1 - t) / .06), laut=-14)
t = zeit(1.3); hup = sum(np.sign(ton(0 * t + h)) * .4 + ton(0 * t + h) for h in (233, 294)); snd("Hupe", hup * np.where((t < .28) | (t > .4), 1, 0) * sanft(t), "Loud", -8)
t = zeit(.28); snd("Schwung", rausch(t.size, 5) * np.exp(-((t - .1) / .05) ** 2), laut=-10); t = zeit(.6); snd("Wirbel", rausch(t.size, 6) * (np.exp(-((t - .13) / .07) ** 2) + .7 * np.exp(-((t - .33) / .09) ** 2)), laut=-7)
t = zeit(.4); snd("Treffer", (sum(ton(0 * t + h) * g for h, g in ((1210, 1), (1870, .7), (2790, .5))) * np.exp(-t * 14) + .8 * rausch(t.size, 3) * np.exp(-t * 60)) * sanft(t), laut=-10)
t = zeit(1.8); snd("Tor", (rausch(t.size, 60) * (.5 + .5 * np.sin(2 * np.pi * 9 * t)) * np.minimum(1, t * 4) * np.exp(-t) + .5 * ton(90 + 40 * np.sin(2 * np.pi * 1.3 * t)) * np.exp(-t * 1.5)) * sanft(t), "Loud", -4)
snd("Etappe", melodie([(0, 523, .4), (.14, 659, .4), (.28, 784, .4), (.44, 1047, 1.2), (.44, 784, 1.2)], 1.8), "Loud", -3); snd("Sieg", melodie([(0, 392, .4), (.18, 523, .4), (.36, 659, .4), (.54, 784, .7), (.9, 659, .4), (1.08, 1047, 1.8), (1.08, 784, 1.8), (1.08, 523, 1.8)], 3.2), "Loud", -2)
snd("Verloren", melodie([(0, 392, .5), (.3, 330, .5), (.6, 262, 1.2), (.6, 196, 1.2)], 1.8), "Loud", -4); snd("Boss", melodie([(0, 98, .8), (.35, 98, .8), (.7, 117, .8), (1.05, 92, 2), (1.05, 139, 2)], 2.6), "Loud", -2)

# ---------------------------------------------------------------- Texte, Welt und Programm. Alles Englisch, auch im deutschen Spiel: Die Kinder lernen es.
TEXTE |= {"interactionHints.hb_biker_heim": "Press [{key}] to travel home", "interactionHints.hb_biker_hupe": "Press [{key}] to honk the horn", "interactionHints.hb_biker_waffen": "Press [{key}] to take a Hero Sword", "interactionHints.hb_biker_truhe": "Press [{key}] to open the treasure",
    **{f"hb.biker.{k}": v for k, v in {"titel": "Biker Gang Camp", "untertitel": "Beat the bikers and take over their camp",
    "ziel.1": "Stop the scouts on the road", "ziel.2": "Go through the gate and beat the bikers", "ziel.3": "Watch out for the bruisers", "ziel.4": "Defeat Big Rusty, the boss", "ziel.5": "The camp is yours! Open the treasure",
    "rest": "Bikers left: {anzahl}", "rest.boss": "Big Rusty: {prozent} %", "fertig": "Honk the horn at the outpost to play again",
    "etappe.1": "Biker scouts!", "etappe.1.unter": "Follow the road and stop them", "etappe.2": "The gate is open!", "etappe.2.unter": "The gang is waiting in the camp", "etappe.3": "The bruisers are coming!", "etappe.3.unter": "They are slow but strong", "etappe.4": "Big Rusty is here!", "etappe.4.unter": "Beat the boss of the gang",
    "sieg": "You beat the biker gang!", "sieg.unter": "The camp is yours. Open the treasure on the stage.", "besiegt": "Take a breath", "besiegt.unter": "You are healed. The bikers you beat stay beaten.", "schwert": "Here is a Hero Sword. Left click: swing. Right click: whirl attack.", "schwert.da": "You already have a Hero Sword.",
    "voll": "Your inventory is full.", "truhe.zu": "The treasure is locked. Beat the whole gang first.", "truhe.leer": "You already took your treasure.", "truhe": "You found treasure!", "hupe.laeuft": "The gang heard you! They are still in the canyon.", "neu": "The gang is back!", "neu.unter": "Can you beat them again?", "hilfe": "Big Rusty calls for help!",
    "rad": "His motorcycle is yours now! Get on and ride it.", "rad.fahren": "Drive into the bikers at full speed to knock them down!"}.items()}}
for l in ("en-US", "de-DE"): out(f"Server/Languages/{l}/server.lang", "".join(f"{k} = {v}\n" for k, v in TEXTE.items()))
shutil.copytree(HIER / "ui", R / "Common/UI/Custom/HytaleBuddy")
out("manifest.json", {"Group": "HytaleBuddy", "Name": "BikerGang", "Version": VER, "Description": "A canyon world with a biker gang and their camp. Beat them with your sword and win the treasure.", "Authors": [{"Name": "Hytale-Buddy"}], "Main": "hytalebuddy.bikergang.BikerGang", "ServerVersion": "^0.8.0", "IncludesAssetPack": True})
U = "Env_Zone1_Plains"; lage = lambda a, c, n=None: {"From": a, "To": c, **({"BlockType": n} if n else {}), "Environment": U}
out(f"Server/Instances/{WELT}/instance.bson", {"Version": 5, "DisplayName": "Biker Gang Camp", "Seed": 1, "SpawnProvider": {"Id": "Global", "SpawnPoint": {"X": .5, "Y": G + 1.1, "Z": 92.5, "Pitch": 0, "Yaw": 0, "Roll": 0}},
    "WorldGen": {"Type": "Flat", "Tint": "#c8a05a", "Layers": [lage(0, 1, "Rock_Bedrock"), lage(1, G - 3, "Rock_Stone"), lage(G - 3, G + 1, "Soil_Sand"), lage(G + 1, 320)]}, "ChunkStorage": {"Type": "Hytale"}, "IsSpawningNPC": False, "ForcedWeather": "Zone1_Sunny",
    "GameTime": "0001-01-01T09:30:00Z", "IsGameTimePaused": True, "DeleteOnUniverseStart": False, "DeleteOnRemove": False, "Plugin": {"Instance": {"RemovalConditions": [], "InheritWorldSettings": True, "InstanceKey": WELT,
    "Discovery": {"TitleKey": "server.hb.biker.titel", "SubtitleKey": "server.hb.biker.untertitel", "Display": True, "AlwaysDisplay": True, "Duration": 4}}}})
subprocess.run(["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "--release", "25", "-Xlint:deprecation", "-cp", os.path.expanduser("~/srv/Server-0.8.3.jar"), "-d", str(R), *map(str, sorted((HIER / "java").rglob("*.java")))], check=True)
shutil.copy(HIER / "java/hytalebuddy/bikergang/lager.txt", R / "hytalebuddy/bikergang/lager.txt")

# ---------------------------------------------------------------- Vorschaubild: die Welt aus bauen.sh, davor die Gang
if os.environ.get("BILD"):
    from PIL import ImageFilter
    bild = Image.open(os.environ["BILD"]).convert("RGBA")
    for typ, x, y, mass, dreh in (("Bruiser", 985, 640, 2.0, -28), ("Rider", 245, 650, 1.9, 34), ("Boss", 610, 760, 2.75, 24), ("Scout", 165, 850, 1.75, 42), ("Rider", 1010, 865, 2.0, -36)):
        im = b.render([FIGUREN[typ]], 900, 900, mass, dreh, 12, 0, 80); q = im.getbbox(); im = im.crop(q); schatten = Image.new("RGBA", bild.size)
        ImageDraw.Draw(schatten).ellipse((x - im.width * .5, y - im.height * .16, x + im.width * .5, y + im.height * .03), fill=(0, 0, 0, 120)); bild.alpha_composite(schatten.filter(ImageFilter.GaussianBlur(8)))
        bild.alpha_composite(im, (max(0, x - im.width // 2), max(0, y - im.height)))
    bild.convert("RGB").save(MOD / "vorschau.png")
print("Spieldateien fertig")
