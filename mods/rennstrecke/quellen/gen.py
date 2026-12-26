"""Baut alle Spieldateien der Rennstrecken-Mod ausser den Weltdateien (die kommen von Weltbau.java).

Aufruf: python3 gen.py ZIELORDNER      (zum Beispiel ../inhalt)
Braucht numpy, Pillow, ffmpeg, Java 25 und den Hytale-Server (SRV zeigt auf den Ordner mit Server-0.8.3.jar, sonst ~/srv).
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

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parents[2] / "werkzeuge"))
from vorschau import zeichne  # noqa: E402

ZIEL = Path(sys.argv[1])
VERSION = "1.1.0"
WELT = "HytaleBuddy_Rennstrecke"
G = 80
rng = np.random.default_rng(3)


def schreibe(pfad, inhalt):
    p = ZIEL / pfad; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(inhalt if isinstance(inhalt, str) else json.dumps(inhalt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def bild(pfad, b):
    p = ZIEL / "Common" / pfad; p.parent.mkdir(parents=True, exist_ok=True); b.save(p)


# ---------------------------------------------------------------- Texturen, 32 x 32 Pixel
def flaeche(farbe, streuung=5, grob=2):
    n = rng.normal(0, streuung, (32 // grob, 32 // grob, 1)).repeat(grob, 0).repeat(grob, 1)
    a = np.zeros((32, 32, 4), np.uint8); a[..., :3] = np.clip(np.array(farbe) + n, 0, 255); a[..., 3] = 255
    return Image.fromarray(a)


T = {}
T["Asphalt"] = flaeche((62, 64, 70), 5, 1); T["Asphalt_2"] = flaeche((60, 62, 68), 6, 1)
T["Asphalt_Weiss"] = flaeche((228, 228, 226), 5, 1)
T["Randstein_Rot"] = flaeche((204, 38, 34), 5); T["Randstein_Weiss"] = flaeche((238, 238, 236), 4)
z = np.asarray(flaeche((236, 236, 236), 4)).copy(); q = (np.add.outer(np.arange(32) // 16, np.arange(32) // 16) % 2) == 1
z[q, :3] = np.clip(z[q, :3].astype(int) - 206, 0, 255); T["Ziel"] = Image.fromarray(z)
for name, streif in (("Reifen", (52, 52, 58)), ("Reifen_Rot", (214, 48, 42))):
    s = flaeche((30, 30, 34), 3); d = ImageDraw.Draw(s)
    for i in range(3):
        y = i * 11 - (i == 2)
        d.line((0, y, 31, y), fill=(12, 12, 14, 255)); d.rectangle((0, y + 4, 31, y + 6), fill=(*streif, 255))
        for x in range(1, 32, 4):
            d.line((x, y + 2, x, y + 3), fill=(16, 16, 18, 255)); d.line((x, y + 8, x, y + 9), fill=(16, 16, 18, 255))
    T[name] = s
    o = flaeche((30, 30, 34), 3); d = ImageDraw.Draw(o)
    d.ellipse((1, 1, 30, 30), outline=(*streif, 255), width=2); d.ellipse((9, 9, 22, 22), fill=(10, 10, 12, 255), outline=(60, 60, 66, 255)); T[name + "_Oben"] = o
T["Metall"] = flaeche((150, 158, 168), 4); d = ImageDraw.Draw(T["Metall"])
d.rectangle((0, 0, 31, 31), outline=(118, 126, 136, 255)); [d.point(p, fill=(90, 96, 104, 255)) for p in ((3, 3), (28, 3), (3, 28), (28, 28))]
T["Leuchte"] = flaeche((255, 244, 210), 2); ImageDraw.Draw(T["Leuchte"]).rectangle((0, 0, 31, 31), outline=(236, 214, 160, 255))
T["Putz"] = flaeche((243, 241, 235), 3, 1)
g = Image.new("RGBA", (32, 32), (214, 238, 246, 0)); d = ImageDraw.Draw(g); d.rectangle((0, 0, 31, 31), outline=(206, 226, 234, 255))
[d.line(l, fill=(236, 248, 252, 255)) for l in ((5, 12, 12, 5), (6, 14, 14, 6), (20, 27, 27, 20))]; T["Glas"] = g
T["Pool"] = flaeche((92, 198, 220), 5, 8); d = ImageDraw.Draw(T["Pool"])
for i in range(0, 32, 8):
    d.line((i, 0, i, 31), fill=(190, 234, 240, 255)); d.line((0, i, 31, i), fill=(190, 234, 240, 255))
T["Bildschirm"] = flaeche((22, 28, 46), 2, 4); T["Bildschirm_Seite"] = flaeche((34, 34, 38), 3)
s = flaeche((40, 112, 220), 5, 4); d = ImageDraw.Draw(s); d.rectangle((0, 0, 31, 31), outline=(180, 220, 255, 255), width=2)
d.polygon([(16, 5), (5, 15), (8, 15), (8, 26), (24, 26), (24, 15), (27, 15)], fill=(255, 255, 255, 255)); d.rectangle((14, 18, 18, 26), fill=(40, 112, 220, 255)); T["Heimreise"] = s
for n, b in T.items():
    bild(f"BlockTextures/HytaleBuddy/HB_{n}.png", b)


def wuerfelbild(oben, seite):
    """Kleines Inventarbild: Wuerfel von schraeg oben."""
    a = Image.new("RGBA", (128, 128)); o, s = (np.asarray(t.convert("RGBA")).astype(float) for t in (oben, seite)); p = a.load()
    for y in range(128):
        for x in range(128):
            u, v = (x - 64) / 56, (y - 8) / 28
            c, e = (v + u) / 2, (v - u) / 2
            if 0 <= c < 1 and 0 <= e < 1:
                f, h = o[int(e * 32), int(c * 32)], 1.0
            elif 0 <= abs(u) < 1:
                w = (y - 8 - 28 * (2 - abs(u))) / 56
                if not 0 <= w < 1:
                    continue
                f, h = s[int(w * 32), int((u + 1 if u < 0 else u) * 32)], .82 if u < 0 else .66
            else:
                continue
            p[x, y] = (*(int(k * h) for k in f[:3]), int(f[3]))
    return a.resize((64, 64), Image.LANCZOS)


# ---------------------------------------------------------------- Bloecke
def t(n):
    return f"BlockTextures/HytaleBuddy/HB_{n}.png"


BLOECKE = {   # Schluessel: (deutsch, englisch, Texturen, Klang, Farbe, Zusatz)
    "Asphalt": ("Asphalt", "Asphalt", [{"All": t("Asphalt"), "Weight": 1}, {"All": t("Asphalt_2"), "Weight": 1}], "Stone", "#3e4046", {}),
    "Asphalt_Weiss": ("Asphalt mit weißer Farbe", "White Painted Asphalt", None, "Stone", "#e4e4e2", {}),
    "Randstein_Rot": ("Roter Randstein", "Red Curb", None, "Stone", "#cc2622", {}),
    "Randstein_Weiss": ("Weißer Randstein", "White Curb", None, "Stone", "#eeeeec", {}),
    "Ziel": ("Zielflaggen-Block", "Checkered Block", None, "Stone", "#808080", {}),
    "Reifen": ("Reifenstapel", "Tire Stack", [{"UpDown": t("Reifen_Oben"), "Sides": t("Reifen"), "Weight": 1}], "Stone", "#1e1e22", {}),
    "Reifen_Rot": ("Roter Reifenstapel", "Red Tire Stack", [{"UpDown": t("Reifen_Rot_Oben"), "Sides": t("Reifen_Rot"), "Weight": 1}], "Stone", "#c83028", {}),
    "Metall": ("Metallpfosten", "Metal Post", None, "Metal", "#969ea8", {}),
    "Leuchte": ("Deckenleuchte", "Ceiling Light", None, "Glass", "#fff4d2", {"Light": {"Color": "#fec", "Radius": 12}}),
    "Putz": ("Weiße Villenwand", "White Villa Wall", None, "Stone", "#f3f1eb", {}),
    "Glas": ("Fensterglas", "Window Glass", None, "Glass", "#d6eef6", {"Opacity": "Cutout"}),
    "Pool": ("Poolfliese", "Pool Tile", None, "Stone", "#5cc6dc", {}),
    "Bildschirm": ("Großer Fernseher", "Big Screen", [{"UpDown": t("Bildschirm_Seite"), "Sides": t("Bildschirm"), "Weight": 1}], "Glass", "#161c2e", {}),
    "Heimreise": ("Tor nach Hause", "Way Home", None, "Stone", "#2870dc", {
        "Light": {"Color": "#8cf", "Radius": 10}, "InteractionHint": "server.interactionHints.hb_heimreise", "Interactions": {"Use": "Root_HB_Heimreise"}}),
}
texte = {"de-DE": [], "en-US": []}
for k, (de, en, tex, klang, farbe, mehr) in BLOECKE.items():
    i = f"HB_{k}"; tex = tex or [{"All": t(k), "Weight": 1}]
    block = {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": tex, "ParticleColor": farbe, "BlockSoundSetId": klang,
             "BlockParticleSetId": "Stone", "Gathering": {"Breaking": {"GatherType": "Rocks"}}, **mehr}
    ding = {"TranslationProperties": {"Name": f"server.items.{i}.name"}, "MaxStack": 100, "Icon": f"Icons/ItemsGenerated/{i}.png",
            "Categories": ["Blocks.Rocks"], "PlayerAnimationsId": "Block", "BlockType": block}
    if k == "Heimreise":      # steht nur in der Rennwelt; ausserhalb gibt es kein Zuhause, zu dem es fuehren koennte
        del ding["Categories"], block["Gathering"]
    schreibe(f"Server/Item/Items/HytaleBuddy/{i}.json", ding)
    oben = T[Path(tex[0].get("All") or tex[0]["UpDown"]).stem[3:]]; seite = T[Path(tex[0].get("All") or tex[0]["Sides"]).stem[3:]]
    bild(f"Icons/ItemsGenerated/{i}.png", wuerfelbild(oben, seite))
    texte["de-DE"].append(f"items.{i}.name = {de}"); texte["en-US"].append(f"items.{i}.name = {en}")

# ---------------------------------------------------------------- Fahrkarte
karte = Image.new("RGBA", (96, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(karte)
d.rectangle((0, 0, 31, 19), fill=(250, 214, 64, 255)); d.rectangle((0, 0, 31, 19), outline=(196, 150, 30, 255))
for y in range(3):
    for x in range(8):
        d.rectangle((x * 4, 1 + y * 2, x * 4 + 3, 2 + y * 2), fill=(24, 24, 24, 255) if (x + y) % 2 else (246, 246, 246, 255))
d.line((4, 11, 27, 11), fill=(204, 38, 34, 255)); d.line((4, 12, 27, 12), fill=(204, 38, 34, 255)); d.line((4, 15, 20, 15), fill=(120, 90, 20, 255))
karte.paste(karte.crop((0, 0, 32, 20)), (32, 0)); d.rectangle((0, 24, 40, 30), fill=(196, 150, 30, 255))
bild("Items/HytaleBuddy/Fahrkarte_Texture.png", karte)
null = {"x": 0, "y": 0, "z": 0}; eins = {"x": 0, "y": 0, "z": 0, "w": 1}


def knoten(nr, name, kinder=(), groesse=None, layout=None, pos=null, dreh=eins):
    f = {"type": "box" if groesse else "none", "offset": null, "stretch": {"x": 1, "y": 1, "z": 1}, "settings": {"isPiece": False, **({"size": groesse} if groesse else {})},
         "textureLayout": layout or {}, "unwrapMode": "custom", "visible": True, "doubleSided": False, "shadingMode": "flat"}
    return {"id": str(nr), "name": name, "position": pos, "orientation": dreh, "shape": f, "children": list(kinder)}


l = lambda x, y: {"offset": {"x": x, "y": y}, "mirror": {"x": False, "y": False}, "angle": 0}
blatt = knoten(3, "Karte", groesse={"x": 32, "y": 20, "z": 1}, pos={"x": 0, "y": 8, "z": 0},
               layout={"front": l(0, 0), "back": l(32, 0), "top": l(0, 24), "bottom": l(0, 24), "left": l(0, 24), "right": l(0, 24)})
schreibe("Common/Items/HytaleBuddy/Fahrkarte.blockymodel", {"nodes": [knoten(1, "R-Attachment", [knoten(2, "Handle", [blatt])])], "format": "prop", "lod": "auto"})
s = Image.new("RGBA", (64, 64)); s.paste(karte.crop((0, 0, 32, 20)).resize((60, 38), Image.NEAREST), (2, 13)); s = s.rotate(18, Image.BICUBIC); bild("Icons/ItemsGenerated/Fahrkarte_Rennstrecke.png", s)
schreibe("Server/Item/Items/HytaleBuddy/Fahrkarte_Rennstrecke.json", {
    "TranslationProperties": {"Name": "server.items.Fahrkarte_Rennstrecke.name", "Description": "server.items.Fahrkarte_Rennstrecke.description"},
    "Categories": ["Items.Tools"], "Quality": "Epic", "ItemLevel": 10, "MaxStack": 1, "PlayerAnimationsId": "Item",
    "Model": "Items/HytaleBuddy/Fahrkarte.blockymodel", "Texture": "Items/HytaleBuddy/Fahrkarte_Texture.png", "Icon": "Icons/ItemsGenerated/Fahrkarte_Rennstrecke.png",
    "Interactions": {"Secondary": "Root_HB_Rennstrecke_Reise"},
    "Recipe": {"TimeSeconds": 2, "KnowledgeRequired": False, "Input": [{"ItemId": "Ingredient_Bar_Iron", "Quantity": 1}],
               "BenchRequirement": [{"Type": "Crafting", "Id": "Workbench", "Categories": ["Workbench_Survival"]}]}})
# Ein fester InstanceKey: es gibt genau eine Rennwelt je Spielstand, und Gebautes bleibt dort erhalten.
schreibe("Server/Item/Interactions/HytaleBuddy/HB_Rennstrecke_Reise.json", {"Type": "TeleportInstance", "InstanceName": WELT, "InstanceKey": WELT, "PersonalReturnPoint": True,
                                                                          "PositionOffset": {"X": 0, "Y": 0, "Z": 0}})
schreibe("Server/Item/RootInteractions/HytaleBuddy/Root_HB_Rennstrecke_Reise.json", {"RequireNewClick": True, "Cooldown": {"Id": "HB_Reise", "Cooldown": 3}, "Interactions": ["HB_Rennstrecke_Reise"]})
schreibe("Server/Item/Interactions/HytaleBuddy/HB_Heimreise_Los.json", {"Type": "ExitInstance"})
schreibe("Server/Item/RootInteractions/HytaleBuddy/Root_HB_Heimreise.json", {"RequireNewClick": True, "Cooldown": {"Id": "HB_Reise", "Cooldown": 3}, "Interactions": ["HB_Heimreise_Los"]})
texte["de-DE"] += ["items.Fahrkarte_Rennstrecke.name = Fahrkarte zur Rennstrecke",
                   "items.Fahrkarte_Rennstrecke.description = Rechtsklick bringt dich zur Rennstrecke. Zurück geht es durch das blaue Tor neben den Boxen.",
                   "interactionHints.hb_heimreise = [{key}] drücken, um nach Hause zu reisen", "hb.rennstrecke.titel = Rennstrecke", "hb.rennstrecke.untertitel = Berge, Wasserfälle und deine Villa"]
texte["en-US"] += ["items.Fahrkarte_Rennstrecke.name = Race Track Ticket",
                   "items.Fahrkarte_Rennstrecke.description = Right click to travel to the race track. The blue gate next to the pits takes you back.",
                   "interactionHints.hb_heimreise = Press [{key}] to travel home", "hb.rennstrecke.titel = Race Track", "hb.rennstrecke.untertitel = Mountains, waterfalls and your villa"]
# ---------------------------------------------------------------- Fahrzeug-Automat (Block, Menue, Klang)
# Aufsteller.java stellt ihn neben den Ankunftspunkt. Modellraum bei Bloecken: 32 Einheiten = 1 Block, Ursprung unten in der Mitte.
ROT, HELL, DUNKEL, GELB = (204, 38, 34), (238, 238, 236), (40, 44, 52), (255, 206, 60)
atlas = Image.new("RGBA", (256, 256)); platz = [0, 0, 0]


def seitenbild(w, h, farbe, art):
    """Malt eine Flaeche in den Atlas. Jede bekommt ihren eigenen Platz."""
    if platz[0] + w > 256:
        platz[:] = [0, platz[1] + platz[2], 0]
    x, y = platz[0], platz[1]; platz[0] += w; platz[2] = max(platz[2], h)
    assert y + h <= 256, "Atlas voll"
    im = Image.new("RGBA", (w, h), (*farbe, 255)); d = ImageDraw.Draw(im)
    if art == "karo":
        for a in range(0, w, 3):
            for b in range(0, h, 3):
                d.rectangle((a, b, a + 2, b + 2), fill=(26, 26, 28, 255) if (a + b) // 3 % 2 else (246, 246, 246, 255))
    elif art == "schirm" and min(w, h) > 10:       # Bildschirm mit einem kleinen roten Auto auf der Strasse
        d.rectangle((0, 0, w, h), fill=(28, 74, 120, 255)); d.rectangle((0, h - 4, w, h), fill=(70, 74, 82, 255))
        d.rectangle((3, h - 7, w - 4, h - 4), fill=(238, 60, 50, 255)); d.rectangle((6, h - 10, w - 8, h - 8), fill=(190, 232, 250, 255))
        for a in (5, w - 8):
            d.rectangle((a, h - 4, a + 2, h - 2), fill=(14, 14, 16, 255))
    elif min(w, h) > 5:
        d.rectangle((0, 0, w - 1, h - 1), outline=(*(int(c * .78) for c in farbe), 255))
    atlas.paste(im, (x, y)); return l(x, y)


def kasten(nr, name, x0, x1, y0, y1, z0, z1, farbe, art=""):
    w, h, t = x1 - x0, y1 - y0, z1 - z0
    k = knoten(nr, name, groesse={"x": w, "y": h, "z": t}, pos={"x": (x0 + x1) / 2, "y": (y0 + y1) / 2, "z": (z0 + z1) / 2},
               layout={s: seitenbild(*g, farbe, art) for s, g in {"top": (w, t), "bottom": (w, t), "front": (w, h), "back": (w, h), "left": (t, h), "right": (t, h)}.items()})
    if art in ("licht", "schirm"):
        k["shape"]["shadingMode"] = "fullbright"
    return k


teile = [("Sockel", -16, 16, 0, 3, -16, 16, DUNKEL), ("Koerper", -12, 12, 3, 27, -12, 12, ROT), ("Streifen", -13, 13, 4, 10, -13, 13, HELL, "karo"),
         ("Dach", -15, 15, 27, 30, -15, 15, HELL), ("Leuchte", -6, 6, 30, 33, -6, 6, GELB, "licht")]
teile += [(f"Pfosten{i}", *sorted((x * 11, x * 14)), 3, 27, *sorted((z * 11, z * 14)), HELL) for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]
teile += [(f"Schirm{i}", *b, DUNKEL, "schirm") for i, b in enumerate(((-9, 9, 12, 25, 11, 13), (-9, 9, 12, 25, -13, -11), (11, 13, 12, 25, -9, 9), (-13, -11, 12, 25, -9, 9)))]
modell = "Blocks/HytaleBuddy/VehicleStation"      # alle vier Seiten sind gleich, darum ist egal, wo man ankommt
schreibe(f"Common/{modell}.blockymodel", {"nodes": [kasten(i + 1, *te) for i, te in enumerate(teile)], "format": "prop", "lod": "auto"})
bild(f"{modell}.png", atlas)
s = zeichne(str(ZIEL / f"Common/{modell}.blockymodel"), str(ZIEL / f"Common/{modell}.png"), 35, 24, 240); s.thumbnail((60, 60), Image.LANCZOS)
symbol = Image.new("RGBA", (64, 64)); symbol.paste(s, ((64 - s.width) // 2, (64 - s.height) // 2)); bild("Icons/ItemsGenerated/HB_VehicleStation.png", symbol)
# Ohne Kategorie und ohne Gathering: Der Automat gehoert fest zur Rennwelt und laesst sich nicht abbauen.
schreibe("Server/Item/Items/HytaleBuddy/HB_VehicleStation.json", {
    "TranslationProperties": {"Name": "server.items.HB_VehicleStation.name"}, "MaxStack": 1, "Icon": "Icons/ItemsGenerated/HB_VehicleStation.png", "PlayerAnimationsId": "Block",
    "BlockType": {"Material": "Solid", "DrawType": "Model", "Opacity": "Transparent", "CustomModel": f"{modell}.blockymodel", "CustomModelTexture": [{"Texture": f"{modell}.png", "Weight": 1}],
                  "ParticleColor": "#cc2622", "BlockSoundSetId": "Metal", "BlockParticleSetId": "Stone", "Light": {"Color": "#fd8", "Radius": 8},
                  "InteractionHint": "server.interactionHints.hb_vehiclestation", "Interactions": {"Use": {"Interactions": [{"Type": "OpenCustomUI", "Page": {"Id": "HB_VehicleStation"}}]}}}})
shutil.rmtree(ZIEL / "Common/UI", ignore_errors=True); shutil.copytree(HIER / "ui", ZIEL / "Common/UI/Custom/HytaleBuddy")
z = np.arange(int(.5 * 44100)) / 44100; ton = np.zeros_like(z)      # zwei helle Hupentoene
for ab, hz in ((0, 440), (.2, 587)):
    u = np.clip(z - ab, 0, None); ton += (z >= ab) * (z < ab + (.16 if not ab else .3)) * np.minimum(1, u / .008) * np.exp(-u * 7) * sum(np.sin(2 * np.pi * hz * k * u) / k for k in (1, 2, 3, 5))
klang = ZIEL / "Common/Sounds/HytaleBuddy/VehicleStation/Hupe.ogg"; klang.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    with wave.open(f"{tmp}/t.wav", "wb") as w:
        w.setparams((1, 2, 44100, 0, "NONE", "")); w.writeframes((ton / np.abs(ton).max() * .7 * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/t.wav", "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(klang)], check=True)
schreibe("Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_HB_VehicleStation.json", {"Parent": "SFX_Attn_Moderate", "Layers": [{"Files": ["Sounds/HytaleBuddy/VehicleStation/Hupe.ogg"]}], "Volume": -6})
texte["en-US"] += ["items.HB_VehicleStation.name = Vehicle Station", "interactionHints.hb_vehiclestation = Press [{key}] to get a vehicle", "hb.vehiclestation.titel = Vehicle Station",
                   "hb.vehiclestation.hinweis = Click a vehicle to get it.", "hb.vehiclestation.ausgegeben = Here you go: {name}. Hold it in your hand and right click the ground to park it.",
                   "hb.vehiclestation.leer = No vehicles here yet. Install the mod Kids-Vehicles and tick it for your world."]

texte["de-DE"] = texte["en-US"]  # English even if the game is set to German
for sprache, zeilen in texte.items():
    schreibe(f"Server/Languages/{sprache}/server.lang", "\n".join(zeilen) + "\n")

schreibe("manifest.json", {"Group": "HytaleBuddy", "Name": "Rennstrecke", "Version": VERSION, "Description": "A world of its own with a race track, mountains, waterfalls, fields and a villa.",
                           "Authors": [{"Name": "Hytale-Buddy"}], "Main": "hytalebuddy.rennstrecke.Rennstrecke", "ServerVersion": "^0.8.0", "IncludesAssetPack": True})
U = "Env_Zone1_Plains"
schreibe(f"Server/Instances/{WELT}/instance.bson", {
    "Version": 5, "DisplayName": "Race Track", "Seed": 1,
    "SpawnProvider": {"Id": "Global", "SpawnPoint": {"X": -29.5, "Y": G + 1.1, "Z": -13.5, "Pitch": 0, "Yaw": 0, "Roll": 0}},
    # Ausserhalb der gebauten Welt geht es als flache Wiese weiter
    "WorldGen": {"Type": "Flat", "Tint": "#5b9e28", "Layers": [
        {"From": 0, "To": 1, "BlockType": "Rock_Bedrock", "Environment": U}, {"From": 1, "To": G - 3, "BlockType": "Rock_Stone", "Environment": U},
        {"From": G - 3, "To": G, "BlockType": "Soil_Dirt", "Environment": U}, {"From": G, "To": G + 1, "BlockType": "Soil_Grass", "Environment": U}, {"From": G + 1, "To": 320, "Environment": U}]},
    "ChunkStorage": {"Type": "Hytale"}, "IsSpawningNPC": False, "ForcedWeather": "Zone1_Sunny", "DaytimeDurationSeconds": 2400, "NighttimeDurationSeconds": 300,
    "GameTime": "0001-01-01T08:30:00Z", "DisabledFluidTickers": ["Fluid=Water"],     # das Wasser bleibt genau so stehen, wie es gebaut ist
    "DeleteOnUniverseStart": False, "DeleteOnRemove": False,
    "Plugin": {"Instance": {"RemovalConditions": [], "InheritWorldSettings": True, "InstanceKey": WELT,
                            "Discovery": {"TitleKey": "server.hb.rennstrecke.titel", "SubtitleKey": "server.hb.rennstrecke.untertitel", "Display": True, "AlwaysDisplay": True, "Duration": 4}}}})
# ---------------------------------------------------------------- Programm
shutil.rmtree(ZIEL / "hytalebuddy", ignore_errors=True)
subprocess.run(["/usr/lib/jvm/java-25-openjdk-amd64/bin/javac", "--release", "25", "-Xlint:deprecation", "-cp", str(Path(os.environ.get("SRV", Path.home() / "srv")) / "Server-0.8.3.jar"),
                "-d", str(ZIEL), *map(str, sorted((HIER / "java").rglob("*.java")))], check=True)
print("Spieldateien fertig:", ZIEL)
