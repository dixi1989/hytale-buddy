"""Die vier Biker: Motorrad und Fahrer sind zusammen eine Figur. Aufgerufen von gen.py.
Baut auf den Bausteinen der Fahrzeuge auf (kids-vehicles/quellen: baukasten.py, fahrer.py).
Modellraum: Y oben, vorne = +Z, links = +X, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte."""
import json, math
import numpy as np
import baukasten as b
from baukasten import node, box, both, rotx, rotz, spur, V
from fahrer import puppe, haltung, glieder, von_nach

CHROM = (190, 198, 210); SCHWARZ = (24, 24, 28); REIFEN = (30, 30, 34); LEDER = (58, 50, 52); BRAUN = (104, 66, 40); KNOCHEN = (238, 232, 214)
GELB = (255, 200, 60); LICHT = (255, 246, 210); ROTLICHT = (255, 50, 40); GOLD = (240, 186, 56); HAUT = (226, 170, 128); GLUT = (255, 140, 40); BLAUGLUT = (120, 230, 255)

# Name: Lack, Flammen, Bandana oder Helm, Hemd, Bartfarbe, Klinge, Größe, Leben, Tempo, Trefferkasten (halbe Breite, Höhe)
BIKER = {
    "Scout": dict(lack=(64, 158, 74), flamme=(200, 236, 90), stoff=(64, 158, 74), hemd=(96, 86, 72), bart=None, klinge="holz", k=.9, leben=60, tempo=8.0, kasten=(.6, 1.9)),
    "Rider": dict(lack=(40, 40, 48), flamme=(236, 72, 40), stoff=(214, 48, 40), hemd=(44, 44, 52), bart=(70, 44, 30), klinge="stahl", k=1.0, leben=110, tempo=8.5, kasten=(.65, 2.1)),
    "Bruiser": dict(lack=(112, 62, 156), flamme=(250, 170, 50), stoff=(112, 62, 156), hemd=(70, 52, 92), bart=(200, 104, 40), klinge="breit", k=1.22, leben=260, tempo=6.5, kasten=(.8, 2.6)),
    "Boss": dict(lack=(168, 26, 30), flamme=(255, 206, 64), stoff=(168, 26, 30), hemd=(36, 34, 40), bart=(236, 120, 36), klinge="feuer", k=1.75, leben=1300, tempo=7.0, kasten=(1.15, 3.7)),
}


def rad(name, z, r, breit, felge):
    d = round(r * 2 * .924 / 2) * 2; h = round(r * 2 * .383 / 2) * 2      # Achteck aus vier gedrehten Kästen
    k = [node(f"{name}-Reifen{i}", (.12 * i, 0, 0), (breit, r * 2, h), REIFEN, "tire", rotx(45 * i)) for i in range(4)]
    k += [node(f"{name}-Felge{i}", (.12 * i, 0, 0), (breit + 2, round(r * 1.3), max(3, h // 2)), SCHWARZ, "", rotx(45 * i)) for i in range(4)]
    k += [node(f"{name}-Speiche{i}", (.1 * i, 0, 0), (breit + 4, round(r * 1.3), 3), felge, "", rotx(45 * i)) for i in range(4)]
    k.append(node(f"{name}-Nabe", (0, 0, 0), (breit + 8, 8, 8), CHROM))
    return node(name, (0, r, z), kids=k)


def schaedel(name, pos, g=1.0, dreh=None):
    m = lambda *w: tuple(max(1, round(x * g)) for x in w); o = lambda *w: tuple(x * g for x in w)
    return node(name, pos, rot=dreh, kids=[node(name + "Kopf", o(0, 3, 0), m(14, 11, 10), KNOCHEN), node(name + "Kiefer", o(0, -5, 1), m(9, 6, 8), KNOCHEN), *[node(f"{name}Auge{s}", o(s * 3.4, 2.5, 5), m(4, 4, 1), SCHWARZ) for s in (1, -1)],
                                           *[node(f"{name}Zahn{i}", o(i * 2.6, -5, 5.2), m(1, 4, 1), SCHWARZ) for i in (-1, 0, 1)]])


def flammen(x, y, z, farbe):       # Zacken aus Kästen, die nach hinten auslaufen
    aus = []
    for s in (1, -1):
        for i, (dy, lang) in enumerate(((8, 22), (4, 30), (0, 20), (-4, 13))):
            aus.append(node(f"Flamme{i}-{s}", (s * x, y + dy, z - lang / 2), (1, 4, lang), farbe if i % 2 else tuple(min(255, int(c * 1.12 + 14)) for c in farbe)))
    return aus


def klinge(art):       # die Klinge zeigt nach +Z, der Griff liegt in der Hand
    if art == "holz":
        teile = [box("Klinge", -2, 2, -4, 4, 9, 46, (186, 134, 78)), box("Spitze", -2, 2, -2, 2, 46, 51, (186, 134, 78)), box("Parier", -3, 3, -9, 9, 6, 10, BRAUN)]
    elif art == "stahl":
        teile = [box("Klinge", -1, 1, -5, 5, 9, 56, CHROM), box("Rinne", -2, 2, -1, 1, 11, 50, (142, 150, 164)), box("Spitze", -1, 1, -2, 2, 56, 62, CHROM), box("Parier", -3, 3, -12, 12, 6, 10, (214, 48, 40))]
    elif art == "breit":
        teile = [box("Klinge", -2, 2, -9, 9, 10, 56, CHROM), *[box(f"Zacke{i}", -2, 2, 9, 13, 14 + i * 14, 22 + i * 14, CHROM) for i in range(3)], box("Spitze", -2, 2, -5, 5, 56, 61, CHROM), box("Parier", -4, 4, -13, 13, 6, 11, GOLD)]
    else:
        teile = [box("Klinge", -2, 2, -6, 6, 9, 62, GLUT, "glow"), box("Kern", -3, 3, -2, 2, 10, 58, (255, 232, 140), "glow"), box("Spitze", -2, 2, -3, 3, 62, 69, GLUT, "glow"),
                 *[box(f"Flamme{i}", -1, 1, 6 if i % 2 else -11, 11 if i % 2 else -6, 14 + i * 11, 21 + i * 11, ROTLICHT, "glow") for i in range(5)], box("Parier", -4, 4, -14, 14, 5, 10, GOLD)]
    return [box("Griff", -2, 2, -3, 3, -8, 8, BRAUN), box("Knauf", -3, 3, -4, 4, -12, -8, GOLD if art in ("breit", "feuer") else BRAUN), *teile]


def finde(n, name):
    if n["name"] == name: return n
    return next((t for k in n["children"] if (t := finde(k, name))), None)


def stellung(n, name, m=np.eye(3)):       # Drehung eines Gelenks im Raum der ganzen Figur
    m = m @ b.qm(n["orientation"])
    if n["name"] == name: return m
    return next((t for k in n["children"] if (t := stellung(k, name, m)) is not None), None)


def fahrer(typ, d):
    sitz = (0, 41, -20)
    # links am hohen Lenker, rechts das Schwert zur Seite; die Beine liegen vorn auf den Rasten
    h = haltung((0, 7, 0), -6 if typ != "Scout" else 8, {"L": (18, -19, 38, 8, -14), "R": (-18, -19, 38, -8, -14)}, {"L": (25, 37, 34), "R": (-38, 28, 16)}, knie=(.5, .7, .4), kopf=4)
    p = puppe(sitz, h, (HAUT, d["hemd"], (52, 62, 92) if typ == "Scout" else (40, 42, 54), SCHWARZ)); s = d["stoff"]
    brust, kopf = finde(p, "Brust"), finde(p, "Kopf")
    # Weste mit Schädel auf dem Rücken
    brust["children"] += [box("Weste", -14, 14, -3, 17, -10, -6, SCHWARZ), *both("WesteSeite", 7, 14, -3, 17, 5, 8, SCHWARZ), schaedel("Rueckenbild", (0, 7, -10), .8, {"x": 0, "y": 1, "z": 0, "w": 0}), *both("Schulter", 11, 19, 12, 18, -7, 6, SCHWARZ)]
    k = kopf["children"]
    k += [box("Nase", -3, 3, 7, 12, 15, 19, tuple(int(c * .93) for c in HAUT)), *both("Braue", 3, 11, 18, 20, 15, 17, d["bart"] or BRAUN)]
    if d["bart"]:
        k += [box("Schnauzer", -11, 11, 4, 8, 15, 18, d["bart"]), *both("SchnauzerEnde", 9, 13, 0, 6, 14, 17, d["bart"])]
    if typ in ("Bruiser", "Boss"):
        k += [box("Bart", -13, 13, -8, 5, 8, 17, d["bart"]), box("BartSpitze", -7, 7, -16, -8, 9, 16, d["bart"])]
    if typ == "Scout":           # Bandana und Fliegerbrille
        k += [box("Bandana", -16, 16, 20, 30, -14, 16, s), box("Knoten", -5, 5, 18, 25, -19, -14, s), node("Zipfel", (4, 14, -19), (4, 11, 2), s, "", rotx(18)), box("Brille", -14, 14, 20, 26, 16, 18, BRAUN), *both("Glas", 2, 11, 21, 25, 18, 19, (150, 226, 255), "glow")]
    elif typ == "Rider":         # schwarzer Helm mit Irokese
        k += [box("Helm", -17, 17, 18, 31, -15, 16, SCHWARZ), box("HelmHinten", -17, 17, 4, 18, -15, -7, SCHWARZ), box("HelmRand", -18, 18, 17, 20, 10, 18, s), *[box(f"Iro{i}", -3, 3, 30, 38 + (i % 2) * 4 + 2 * (2 - abs(i - 2)), -14 + i * 6, -8 + i * 6, s) for i in range(5)]]
    elif typ == "Bruiser":       # Helm mit Hörnern
        k += [box("Helm", -17, 17, 18, 32, -15, 16, CHROM), box("HelmBand", -18, 18, 17, 21, -16, 17, GOLD), *[node(f"Horn-{n}", (q * 19, 25, 0), rot=rotz(-q * 62), kids=[node(f"Horn1-{n}", (0, 5, 0), (9, 12, 9), KNOCHEN), node(f"Horn2-{n}", (q * 1.5, 15, 0), (6, 11, 6), KNOCHEN, "", rotz(q * 22)), node(f"Horn3-{n}", (q * 5, 23, 0), (3, 9, 3), KNOCHEN, "", rotz(q * 40))]) for n, q in (("L", 1), ("R", -1))]]
    else:                        # Boss: Krone aus Gold über dem Bandana, Sonnenbrille
        k += [box("Bandana", -16, 16, 20, 29, -14, 16, s), box("Krone", -18, 18, 27, 33, -16, 18, GOLD), *[box(f"Zacke{i}{j}", x - 3, x + 3, 33, 41 if x else 45, z - 2, z + 2, GOLD) for i, x in enumerate((-14, 0, 14)) for j, z in enumerate((-13, 15))],
              box("Rubin", -3, 3, 28, 32, 18, 19, ROTLICHT, "glow"), box("Brille", -15, 15, 15, 17, 16, 18, SCHWARZ), *both("Glas", 2, 13, 9, 17, 16, 18, SCHWARZ), *both("Blitzen", 4, 6, 13, 16, 18, 19, (210, 230, 250), "glow")]
    # Der Schwertarm hängt an einem eigenen Drehpunkt in der Schulter, damit die Bewegungen ihn einfach schwingen können
    i = next(i for i, n in enumerate(brust["children"]) if n["name"] == "ROA"); arm = brust["children"][i]; ort = arm["position"]; arm["position"] = V(0, 0, 0)
    brust["children"][i] = node("Schwertarm", (ort["x"], ort["y"], ort["z"]), kids=[arm])
    ua = finde(arm, "RUA"); hand = glieder(-1)[5]
    richtung = von_nach(np.array([0, 0, 1.]), stellung(p, "RUA").T @ np.array([-.42, .8, .5]))      # die Klinge zeigt schräg nach vorn oben außen
    ua["children"].append(node("Schwert", tuple(hand), rot=dict(zip("xyzw", map(float, richtung))), kids=klinge(d["klinge"])))
    # Der linke Arm winkt beim Aufgeben mit der weißen Fahne. Bis dahin steckt sie im Motor (siehe weisse_fahne).
    i = next(i for i, n in enumerate(brust["children"]) if n["name"] == "LOA"); arm = brust["children"][i]; ort = arm["position"]; arm["position"] = V(0, 0, 0)
    brust["children"][i] = node("Lenkerarm", (ort["x"], ort["y"], ort["z"]), kids=[arm])
    return node("Fahrer", (0, 0, 0), kids=[p])


def maschine(typ, d):
    L, F = d["lack"], d["flamme"]; scout = typ == "Scout"; dick = typ in ("Bruiser", "Boss")
    vz, vr, hz, hr, hb = (62, 22, -46, 22, 14) if scout else (74, 24, -48, 26, 20 if not dick else 28)
    oben, vorn = (80, 22), (vr, vz); lang = math.hypot(oben[0] - vorn[0], vorn[1] - oben[1]); neig = -math.degrees(math.atan2(vorn[1] - oben[1], oben[0] - vorn[0]))
    gabel = [node(f"Gabel-{n}", (s * 9, (oben[0] + vorn[0]) / 2, (oben[1] + vorn[1]) / 2), (4, round(lang) + 4, 5), CHROM, "", rotx(neig)) for n, s in (("L", 1), ("R", -1))]
    t = [*gabel, box("Motor", -14, 14, 14, 34, -14, 18, SCHWARZ, "grille"), node("Zylinder1", (0, 38, 10), (14, 20, 12), CHROM, "grille", rotx(20)), node("Zylinder2", (0, 38, -6), (14, 20, 12), CHROM, "grille", rotx(-20)),
         *both("Deckel", 14, 18, 18, 30, -8, 8, CHROM), box("Rahmen", -5, 5, 34, 40, -46, 26, SCHWARZ), node("Rahmenrohr", (0, 32, 27), (7, 34, 7), L, "", rotx(neig)),
         box("Tank", -11, 11, 46, 62, -4, 28, L), box("TankSeite", -14, 14, 48, 59, -1, 25, L), box("TankDeckel", -3, 3, 62, 64, 12, 18, CHROM), *flammen(14.5, 53, 25, F),
         box("Sitz", -12, 12, 38, 42, -34, -6, LEDER, "seat"), node("SitzLehne", (0, 48, -36), (20, 16, 5), LEDER, "seat", rotx(-14)),
         node("Schutzblech", (0, hr * 2 + 4, hz), (hb + 4, 4, 34), L), node("SchutzblechH", (0, hr * 2 - 5, hz - 25), (hb + 4, 4, 24), L, "", rotx(-48)), box("Ruecklicht", -6, 6, hr + 12, hr + 18, hz - 36, hz - 32, ROTLICHT, "glow"),
         *[node(f"Auspuff{i}-{n}", (s * 18, 16 + 8 * i, -24 - 6 * i), (6, 6, 62), CHROM, "", rotx(5)) for i in (0, 1) for n, s in (("L", 1), ("R", -1))], *[node(f"Endrohr{i}-{n}", (s * 18, 19 + 8 * i, -58 - 6 * i), (8, 8, 7), SCHWARZ, "", rotx(5)) for i in (0, 1) for n, s in (("L", 1), ("R", -1))],
         *both("Raste", 13, 24, 18, 21, 14, 20, SCHWARZ),
         box("Lenkkopf", -8, 8, 72, 80, 18, 26, CHROM), *[node(f"Hochlenker-{n}", (s * 16, 80, 18), (4, 24, 4), CHROM, "", rotz(-s * 34)) for n, s in (("L", 1), ("R", -1))], *both("Griff", 20, 34, 86, 91, 11, 16, SCHWARZ),
         box("Lampe", -8, 8, 58, 72, 36, 46, CHROM), box("LampeLicht", -6, 6, 60, 70, 46, 48, LICHT, "glow"), node("SchutzblechV", (0, vr * 2 + 3, vz), (14, 3, 26), L)]
    if typ != "Scout": t.append(schaedel("Bugschaedel", (0, 80, 30), 1.0))
    if typ == "Scout": t += [node("Antenne", (10, 72, hz - 22), (2, 62, 2), SCHWARZ), node("Wimpel", (10, 96, hz - 34), (1, 12, 22), F)]
    if dick: t += [*both("Tasche", 16, 26, 22, 42, -58, -30, BRAUN), *both("TascheDeckel", 15, 27, 38, 44, -60, -28, GOLD), *[node(f"Stachel{i}", (0, vr * 2 + 8, vz - 8 + 8 * i), (4, 9, 4), CHROM) for i in range(3)]]
    if typ == "Boss":            # große Gangfahne und brennende Auspuffe
        t += [node("Mast", (20, 92, -58), (4, 110, 4), SCHWARZ), node("Fahne", (20, 126, -61), kids=[node("FahneTuch", (0, 0, -27), (2, 38, 54), SCHWARZ), node("FahneRand", (0, 19, -27), (3, 3, 54), GOLD), schaedel("FahneL", (1, 1, -27), 1.7, {"x": 0, "y": .70711, "z": 0, "w": .70711}), schaedel("FahneR", (-1, 1, -27), 1.7, {"x": 0, "y": -.70711, "z": 0, "w": .70711})]),
              *[node(f"Feuer{i}-{n}", (s * 18, 20 + 8 * i, -68 - 6 * i), (5, 5, 14), GLUT if i else GELB, "glow", rotx(5)) for i in (0, 1) for n, s in (("L", 1), ("R", -1))]]
    # Zum Aufgeben: eine weiße Fahne, die bis dahin quer im Motor steckt
    t.append(node("WeisseFahne", (0, 24, 2), kids=[node("WFStab", (0, -7, 0), (2, 2, 30), BRAUN), node("WFTuch", (0, 2, 6), (2, 16, 18), (250, 250, 250), "", None)]))
    return t, rad("Rad-V", vz, vr, 8 if not dick else 12, F), rad("Rad-H", hz, hr, hb, F)


def bauen(typ):
    d = BIKER[typ]; b.neu(f"HB_Biker_{typ}"); teile, vorne, hinten = maschine(typ, d)
    figur = node("Biker", (0, 0, 0), kids=[node("Rumpf", (0, 0, 0), kids=[*teile, fahrer(typ, d)]), vorne, hinten])
    gross = b.shrink(figur, d["k"]) if d["k"] != 1 else figur; ordner = f"Common/NPC/HytaleBuddy/{b.NAME}"
    b.out(f"{ordner}/Model.blockymodel", {"nodes": [gross], "format": "character", "lod": "auto"})
    hoch = next(h for h in (256, 512, 1024) if h >= b.shelf[1] + b.shelf[2]); textur = b.Image.fromarray(b.atlas[:hoch]); b.png(f"{ordner}/Texture.png", textur)
    bewegungen(typ, d["k"]); return figur


def geparkt():       # Motorrad ohne Fahrer als Deko-Block, 32 Einheiten = 1 Block; steht schräg auf dem Ständer
    b.neu("HB_Biker_Geparkt"); teile, vorne, hinten = maschine("Rider", BIKER["Rider"])
    figur = node("Geparkt", (0, 0, 0), rot=rotz(-7), kids=[*teile, vorne, hinten, node("Staender", (14, 9, -4), (3, 20, 4), CHROM, "", rotz(24))])
    return b.shrink(figur, .5), b.Image.fromarray(b.atlas[:next(h for h in (256, 512, 1024) if h >= b.shelf[1] + b.shelf[2])])


def bewegungen(typ, k):
    def kurve(dauer, werte, art="smooth"): return [{"time": round(t * dauer), "delta": w, "interpolationType": art} for t, w in werte]
    ort = lambda dauer, *w: spur(position=kurve(dauer, [(t, V(x * k, y * k, z * k)) for t, x, y, z in w]))
    drehung = lambda dauer, f, *w: spur(orientation=kurve(dauer, [(t, f(g)) for t, g in w]))
    wehen = lambda dauer, weit, mal=2: spur(orientation=kurve(dauer, [(i / (mal * 4), roty(weit * math.sin(i * math.pi / 2))) for i in range(mal * 4 + 1)])) if typ == "Boss" else None
    def schreib(name, dauer, N, halten=False): b.out(f"Common/NPC/HytaleBuddy/{b.NAME}/Animations/{name}.blockyanim", {"formatVersion": 1, "duration": dauer, "holdLastKeyframe": halten, "nodeAnimations": {n: s for n, s in N.items() if s}})
    schreib("Stand", 60, {"Rumpf": ort(60, *[(i / 12, 0, .35 * (i % 2), 0) for i in range(13)]), "Schwertarm": drehung(60, rotx, (0, 0), (.5, -8), (1, 0)), "Kopf": None, "Fahne": wehen(60, 10, 1)})
    for name, umdrehung, hub, neig in (("Fahren", 20, 1.0, 0), ("Vollgas", 12, 1.6, -3)):
        schreib(name, 60, {"Rad-V": spur(orientation=b.dreh(60, umdrehung)), "Rad-H": spur(orientation=b.dreh(60, umdrehung)), "Rumpf": ort(60, *[(i / 12, 0, hub * math.sin(i * math.pi / 2), 0) for i in range(13)]), "Schwertarm": drehung(60, rotx, (0, -4), (.5, -16), (1, -4)), "Fahne": wehen(60, 16)})
    # Ausholen nach oben hinten, dann in weitem Bogen nach vorn unten
    schreib("Schlag", 36, {"Schwertarm": drehung(36, rotx, (0, -4), (.3, -84), (.42, -90), (.6, 42), (.76, 34), (1, -4)), "Fahrer": drehung(36, rotx, (0, 0), (.35, -5), (.6, 7), (1, 0))})
    # Besiegt: Das Motorrad kippt zur Seite, das Schwert sinkt, und die weiße Fahne kommt heraus
    schreib("Aufgeben", 48, {"Rumpf": spur(orientation=kurve(48, [(0, rotz(0)), (.2, rotz(-8)), (.5, rotz(22)), (.6, rotz(18)), (1, rotz(20))]), position=kurve(48, [(0, V(0, 0, 0)), (.5, V(0, -4 * k, 0)), (1, V(0, -4 * k, 0))])),
        "Schwertarm": drehung(48, rotx, (0, -4), (.4, 48), (1, 42)), "Lenkerarm": drehung(48, rotx, (0, 0), (.4, -70), (.6, -84), (.8, -62), (1, -84)),
        "WeisseFahne": spur(position=kurve(48, [(0, V(0, 0, 0)), (.3, V(24 * k, 60 * k, -8 * k)), (.45, V(25 * k, 102 * k, -18 * k)), (.65, V(25 * k, 102 * k, -24 * k)), (.82, V(25 * k, 102 * k, -12 * k)), (1, V(25 * k, 102 * k, -24 * k))]), orientation=kurve(48, [(0, rotx(0)), (.45, rotx(-90)), (1, rotx(-90))]),
                            shapeStretch=[])}, True)


def roty(grad): q = rotx(grad); return {"x": 0, "y": q["x"], "z": 0, "w": q["w"]}
