"""Die Motorräder besiegter Biker: dieselben Maschinen wie in figuren.py, aber ohne Fahrer und mit einem Sitz für Spieler.
Aufgerufen von gen.py. Technik und Spieldaten wie bei den Fahrzeugen (kids-vehicles/quellen), das Programm dazu ist Rad.java."""
import os

import numpy as np
from PIL import Image

import baukasten as b
import fahrer
from baukasten import node, rotx, rotz, spur, V
from figuren import BIKER, CHROM, maschine

NAME = "HB_GangBike_"
RUSTY = "HB_RustyChopper"        # Rustys Maschine gibt es auch als Gegenstand, sie liegt in der Schatztruhe
# Titel, Größe, Tempo, Vollgas, Sitz nach vorn, Drehzahl des Motors. Kleiner als beim Biker, damit Spieler an den Lenker kommen.
RAEDER = {
    "Scout": ("Scout Dirt Bike", .9, 13, 1.6, 0, 1.25),
    "Rider": ("Gang Chopper", 1.0, 13.5, 1.6, 0, 1.0),
    "Bruiser": ("Bruiser Chopper", 1.1, 12.5, 1.6, 5, .85),
    "Boss": ("Big Rusty's Chopper", 1.22, 14.5, 1.7, 12, .7),
}
PROBEN = []


def motor(sekunden, punkte, ein=.03, aus=.12):       # ungleiche Zündungen, wie im Klang der Gang
    t = np.arange(int(sekunden * 44100)) / 44100; ph = np.cumsum(np.interp(t, *zip(*punkte))) / 44100; x = 0 * t
    for versatz, kraft in ((0, 1), (.39, .85)): p = (ph + versatz) % 1; x += kraft * np.exp(-p * 6) * np.sin(2 * np.pi * p * 3.6)
    x += .25 * np.sin(2 * np.pi * ph * 2) + .1 * np.convolve(np.random.default_rng(3).normal(size=t.size), np.ones(24) / 5, "same")
    return np.tanh(2 * x) * np.minimum(1, t / ein) * np.minimum(1, (sekunden - t) / aus)


def bauen():
    """Schreibt alle Dateien und gibt die Texte zurück."""
    fahrer.LISTE.clear(); b.TEXTE.clear()
    for typ, (titel, k, tempo, sprint, vor, dreh) in RAEDER.items():
        b.neu(NAME + typ); N = b.NAME
        teile, vorne, hinten = maschine(typ, BIKER[typ])
        teile = [n for n in teile if n["name"] != "WeisseFahne"]
        teile.append(node("Staender", (14, 17, -4), rot=rotx(0), kids=[node("Staender-Bein", (3, -8, 0), (3, 19, 4), CHROM, "", rotz(10))]))
        roh = node("Gangrad", (0, 0, 0), kids=[node("Rumpf", (0, 0, 0), kids=teile), vorne, hinten])
        figur = b.shrink(roh, k); sitz = (0, 41 * k, -20 * k + vor); figur["children"][0]["children"].append(node("Mount-Attachment", sitz))
        textur = Image.fromarray(b.atlas[:next(h for h in (256, 512, 1024) if h >= b.shelf[1] + b.shelf[2])])
        b.out(f"Common/NPC/HytaleBuddy/{N}/Model.blockymodel", {"nodes": [figur], "format": "character", "lod": "auto"}); b.png(f"Common/NPC/HytaleBuddy/{N}/Texture.png", textur)

        def takt(name, dauer, umdrehung=0, hub=0, zurueck=False):
            spuren = {}
            if umdrehung:
                spuren = {r: spur(orientation=b.dreh(dauer, umdrehung, zurueck)) for r in ("Rad-V", "Rad-H")}
                spuren["Rumpf"] = spur(position=[{"time": dauer * i // 12, "delta": V(0, hub * k * (0, 1, 0, -1)[i % 4], 0), "interpolationType": "smooth"} for i in range(13)])
                spuren["Staender"] = spur(orientation=[{"time": z, "delta": rotx(80), "interpolationType": "linear"} for z in (0, dauer)])       # eingeklappt
            b.anim(name, dauer, spuren)
        takt("Stand", 60); takt("Langsam", 60, 60, .3); takt("Rueckwaerts", 60, 60, .3, True); takt("Fahren", 60, 20, .5); takt("Vollgas", 60, 12, .8)
        b.snd("Motor_Start", motor(1.8, [(0, 12 * dreh), (.3, 24 * dreh), (.5, 88 * dreh), (.85, 36 * dreh), (1.1, 100 * dreh), (1.8, 34 * dreh)], aus=.5))
        b.snd("Motor_Fahren", motor(1.12, [(0, 62 * dreh), (.56, 67 * dreh), (1.12, 62 * dreh)])); b.snd("Motor_Vollgas", motor(1.12, [(0, 112 * dreh), (.56, 120 * dreh), (1.12, 112 * dreh)]))
        b.spieldaten(titel, "a", 0, 100, tempo, sprint, 1.2, (.5, 1.4), (-6, -12, -9))

        # Haltung: zurückgelehnt, Füße vorn auf den Rasten, Hände am hohen Lenker. Alle Orte vom Sitz aus.
        fuss = fahrer.spiegel((18 * k, 20 * k - 41 * k, 17 * k + 20 * k - vor, 8, -14)); hand = fahrer.spiegel((26 * k, 46 * k, 33 * k - vor))
        def lage(neigung, hub): return fahrer.haltung((0, 7 + hub, 0), neigung, fuss, hand, knie=(.5, .7, .4), kopf=4)
        haltungen = {"Stand": (120, [lage(4, h) for h in (0, .6)]), "Fahren": (60, [lage(6, h) for h in (0, .4, 0, -.4)]), "Vollgas": (40, [lage(12, h) for h in (0, .5, 0, -.5)])}
        for name, (dauer, bilder) in haltungen.items(): fahrer.schreibe(f"{N}_{name}", dauer, bilder)
        atlas = b.atlas.copy(); PROBEN.append((figur, atlas, sitz, haltungen["Fahren"][1][0]))

        # spieldaten() legt zu jedem Fahrzeug einen Gegenstand an. Hier gibt es nur den für Rustys Maschine, ohne Rezept und Kategorie, denn man soll ihn gewinnen.
        ding = f"{b.R}/Server/Item/Items/HytaleBuddy/Vehicle_{N}.json"
        os.remove(ding)
        for x in (f"items.Vehicle_{N}.name", f"items.Vehicle_{N}.description"): del b.TEXTE[x]
        b.TEXTE[f"interactionHints.{N.lower()}"] = "Press [{key}] to ride"
        if typ != "Boss":
            os.remove(f"{b.R}/Server/Item/Interactions/HytaleBuddy/{N}_Hinstellen.json"); os.remove(f"{b.R}/Server/Item/RootInteractions/HytaleBuddy/Root_{N}_Hinstellen.json")
            continue
        spielzeug = b.shrink(roh, .15); spielzeug["position"]["y"] = -2; B = f"Items/HytaleBuddy/{RUSTY}"
        b.out(f"Common/{B}.blockymodel", {"nodes": [node("R-Attachment", (0, 0, 0), kids=[node("Handle", (0, 0, 0), kids=[spielzeug])])], "format": "prop", "lod": "auto"}); b.png(f"Common/{B}.png", textur)
        bild = b.render([(roh, atlas)], 900, 900, 2.8, 35, 18, 0, 80); bild = bild.crop(bild.getbbox()); bild.thumbnail((62, 62), Image.LANCZOS)
        symbol = Image.new("RGBA", (64, 64)); symbol.paste(bild, ((64 - bild.width) // 2, (64 - bild.height) // 2)); b.png(f"Common/Icons/ItemsGenerated/{RUSTY}.png", symbol)
        b.TEXTE |= {f"items.{RUSTY}.name": titel, f"items.{RUSTY}.description": "You won it from the biker boss. Right click the ground to park it there, in any world. You can use this again and again."}
        b.out(f"Server/Item/Items/HytaleBuddy/{RUSTY}.json", {"TranslationProperties": {"Name": f"server.items.{RUSTY}.name", "Description": f"server.items.{RUSTY}.description"}, "Quality": "Epic", "ItemLevel": 60, "MaxStack": 1, "PlayerAnimationsId": "Item",
            "Model": f"{B}.blockymodel", "Texture": f"{B}.png", "Icon": f"Icons/ItemsGenerated/{RUSTY}.png", "Interactions": {"Secondary": f"Root_{N}_Hinstellen"}})
    b.out("Server/Item/Interactions/HytaleBuddy/Biker/HB_GangBike_Einsteigen.json", {"Type": "HB_GangBikeMount"})
    b.out("Server/Item/RootInteractions/HytaleBuddy/Biker/Root_HB_GangBike_Einsteigen.json", {"RequireNewClick": True, "Cooldown": {"Id": "HB_GangBike_Einsteigen", "Cooldown": .3}, "Interactions": ["HB_GangBike_Einsteigen"]})
    fahrer.fertig("HB_GangBike_Fahrer")
    return dict(b.TEXTE)
