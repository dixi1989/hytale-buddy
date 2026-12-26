"""Baut die Welt der Motorradgang als Blockdaten und prüft, ob Spieler und Motorräder überall durchkommen.

Aufruf: python3 welt.py AUSGABEORDNER
Ergebnis: blocks.bin (y,z,x), fluid.bin und rot.bin (leer, nur für bild.c), tint.bin (z,x) und namen.txt für Weltbau.java,
dazu java/hytalebuddy/bikergang/lager.txt mit allem, was das Programm über die Welt wissen muss:
  W x z            freier Punkt, zu dem ein Motorrad fahren kann
  T x y z          Block des Tors
  F x y z A B      Block der großen Fahne: A = Gang, B = nach dem Sieg
x zeigt nach Osten, z nach Süden, Norden ist -z. Die Maße in Spiel.java passen zu dieser Datei.
"""
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

ZIEL = Path(sys.argv[1]); ZIEL.mkdir(parents=True, exist_ok=True)
N, H, O, G = 256, 160, 128, 80       # Breite, Höhe, Verschiebung, Höhe des Bodenblocks
MITTE = -10; RADIUS = 41             # Lager
B = np.zeros((H, N, N), np.uint16); NAMEN = ["Empty"]
Z, X = np.mgrid[-O:O, -O:O].astype(np.float32); D = np.hypot(X, Z - MITTE); W = np.arctan2(Z - MITTE, X)
A = "HB_Biker_"; zufall = np.random.default_rng(12)


def nr(name):
    if name not in NAMEN:
        NAMEN.append(name)
    return NAMEN.index(name)


def box(x1, x2, y1, y2, z1, z2, name):       # y zählt ab dem Boden: 1 = der erste Block darüber
    x1, x2 = sorted((x1, x2)); z1, z2 = sorted((z1, z2))
    B[G + y1:G + y2 + 1, z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = nr(A + name) if name else 0


def fuelle(maske, y1, y2, name):
    B[G + y1:G + y2 + 1][:, maske] = nr(A + name) if name else 0


def setze(x, y, z, name): box(x, x, y, y, z, z, name)


def rauschen(groesse, saat):
    r = np.random.default_rng(saat); n = int(N / groesse) + 3; w = r.uniform(0, 2 * np.pi, (n, n)); gx, gz = np.cos(w), np.sin(w)
    u, v = (X + O) / groesse, (Z + O) / groesse; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    s, t = a * a * (3 - 2 * a), b * b * (3 - 2 * b); e = lambda p, q: gx[j + q, i + p] * (a - p) + gz[j + q, i + p] * (b - q)
    return (e(0, 0) * (1 - s) + e(1, 0) * s) * (1 - t) + (e(0, 1) * (1 - s) + e(1, 1) * s) * t


# ---------------------------------------------------------------- Schlucht: rund um Lager, Straße und Außenposten ragen Felsen auf
glatt = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
kurve = lambda z: 7 * np.sin(np.clip((z - 34) / 40, 0, 1) * 2 * np.pi)       # Mitte der Straße
STR = X - kurve(Z); LANG = (Z > 26) & (Z < 80)
frei = np.minimum(np.minimum(D - RADIUS - 3, np.where(LANG, np.abs(STR) - 9, 99)), np.maximum(np.abs(X) - 16, np.abs(Z - 90) - 15))       # Abstand zur Schluchtwand
rand = np.minimum(glatt(127, 114, np.abs(X)), glatt(127, 114, np.abs(Z)))
zack = 5 * rauschen(11, 2) + 7 * rauschen(27, 3)
stufe = glatt(1, 4, frei + zack * .6) * 9 + glatt(8, 11, frei + zack) * 9 + glatt(17, 21, frei + zack * 1.4) * 10
h = np.round(G + np.where(frei > 0, stufe + (stufe > 4) * 3 * rauschen(9, 8), 0) * rand).astype(int); fels = h > G + 1
Y = np.arange(H)[:, None, None]
schicht = np.array([nr(A + n) for n in ("Fels", "Fels", "Fels_Hell", "Fels", "Fels_Dunkel", "Fels", "Fels", "Fels_Hell", "Fels_Hell")])[(Y + np.round(2.5 * rauschen(45, 9)).astype(int)) % 9]
B[:] = np.where(Y == 0, 0, np.where(Y <= h, np.where(fels & (Y > G - 3), schicht, 0), 0)); NAMEN += ["Rock_Bedrock", "Rock_Stone", "Soil_Sand"]
B[0] = nr("Rock_Bedrock"); B[1:G - 3] = nr("Rock_Stone"); B[G - 3:G + 1] = np.where(fels, B[G - 3:G + 1], nr("Soil_Sand"))
boden = ~fels

# ---------------------------------------------------------------- Straße und Boden des Lagers
fuelle(LANG & (np.abs(STR) < 5) & boden, 0, 0, "Weg"); fuelle(LANG & (np.abs(STR) < 3.6) & boden, 0, 0, "Asphalt")
fuelle(LANG & (np.abs(STR) < .6) & (Z % 6 < 3), 0, 0, "Asphalt_Gelb")
fleck = rauschen(9, 21) + .5 * rauschen(4, 22)
fuelle(D < RADIUS, 0, 0, "Weg"); fuelle((D < RADIUS) & (fleck > .22), 0, 0, "Kies")
fuelle(np.abs(D - 22) < 3.2, 0, 0, "Asphalt"); fuelle((np.abs(D - 22) < .55) & (np.floor(W * 22) % 3 < 2), 0, 0, "Asphalt_Gelb")       # Rundkurs um das Feuer
fuelle((np.abs(X) < 3.6) & (Z > MITTE + 24) & (Z < 34), 0, 0, "Asphalt")

# ---------------------------------------------------------------- Palisade mit Spitzen, Wachtürmen und Tor
winkel = np.floor((W + np.pi) * 24).astype(int)
wand = (D >= RADIUS) & (D < RADIUS + 2.2)
fuelle(wand, 0, 6, "Stamm"); fuelle(wand & (winkel % 2 == 0), 7, 7, "Stamm"); fuelle(wand & (winkel % 6 == 0), 8, 8, "Knochen")
fuelle((D >= RADIUS - 1) & (D < RADIUS), 4, 4, "Brett")       # Laufbalken innen
def turm(x, z, hoch=11):
    for a in (-2, 2):
        for c in (-2, 2): box(x + a, x + a, 1, hoch, z + c, z + c, "Stamm")
    box(x - 3, x + 3, hoch, hoch, z - 3, z + 3, "Brett")
    for a in range(-3, 4):
        for c in (-3, 3): setze(x + a, hoch + 1, z + c, "Brett"); setze(x + c, hoch + 1, z + a, "Brett")
    for a in (-3, 3):
        for c in (-3, 3): box(x + a, x + a, hoch + 2, hoch + 4, z + c, z + c, "Stamm")
    for i in range(4): box(x - 4 + i, x + 4 - i, hoch + 5 + i, hoch + 5 + i, z - 4 + i, z + 4 - i, "Stoff_Rot" if i % 2 == 0 else "Stoff_Schwarz")
    setze(x, hoch + 1, z, "Lampe")
for w in (-150, -30, 150, 30): turm(round((RADIUS - 5) * math.cos(math.radians(w))), round(MITTE + (RADIUS - 5) * math.sin(math.radians(w))))
TZ = MITTE + RADIUS       # hier steht das Tor
box(-10, 10, 1, 9, TZ - 1, TZ + 3, None)
for s in (-1, 1):
    box(s * 6, s * 10, 1, 13, TZ - 1, TZ + 3, "Stamm"); box(s * 5, s * 11, 14, 14, TZ - 2, TZ + 4, "Brett")
    for a in (5, 7, 9, 11):
        for c in (TZ - 2, TZ + 4): setze(s * a, 15, c, "Knochen")
    box(s * 7, s * 9, 4, 5, TZ + 4, TZ + 4, "Lampe"); setze(s * 8, 15, TZ + 1, "Flammen")
box(-5, 5, 0, 0, TZ - 1, TZ + 3, "Asphalt"); box(-5, 5, 8, 9, TZ - 1, TZ + 3, "Stamm"); box(-5, 5, 10, 18, TZ + 1, TZ + 1, "Rost")
SCHAEDEL = [".XXXXXXX.", "XXXXXXXXX", "X..XXX..X", "X..XXX..X", "XXXX.XXXX", ".XXXXXXX.", "..X.X.X..", "..X.X.X.."]
for r, zeile in enumerate(SCHAEDEL):
    for c, w in enumerate(zeile):
        if w == "X": setze(c - 4, 18 - r, TZ + 2, "Knochen")
        elif 2 <= r <= 3: setze(c - 4, 18 - r, TZ + 2, "Glut")
TOR = [(x, y, TZ + 1) for x in range(-5, 6) for y in range(1, 8)]
for x, y, z in TOR: setze(x, y, z, "Tor")

# ---------------------------------------------------------------- Lagerfeuer in der Mitte
fuelle(D < 5, 0, 0, "Kies"); fuelle((D >= 2) & (D < 3.2), 1, 1, "Fels_Dunkel"); fuelle(D < 2, 0, 0, "Glut")
for x, z in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)): setze(x, 1, z + MITTE, "Flammen")
for w in range(30, 360, 60):
    x, z = 8 * math.cos(math.radians(w)), 8 * math.sin(math.radians(w)); q = (-math.sin(math.radians(w)), math.cos(math.radians(w)))
    for t in (-1, 0, 1): setze(round(x + q[0] * t), 1, round(z + q[1] * t) + MITTE, "Stamm")

# ---------------------------------------------------------------- Zelte im Westen und Osten, gestreift
def zelt(x, z, lang=7):       # Firstrichtung zeigt zum Feuer (Ost-West), der Eingang auch
    r = 1 if x < 0 else -1; a = x; e = x + r * lang
    for i in range(5):
        for t in range(lang + 1):
            f = "Stoff_Rot" if t // 2 % 2 == 0 else "Stoff_Schwarz"
            setze(a + r * t, 1 + i, z - 4 + i, f); setze(a + r * t, 1 + i, z + 4 - i, f)
        box(a, a, 1 + i, 1 + i, z - 4 + i, z + 4 - i, "Stoff_Schwarz")
    setze(e, 6, z, "Knochen"); setze(a + r * 2, 1, z, "Laterne"); setze(a + r * 2, 1, z + 2, "Kiste")
for x, z in ((-35, -4), (-35, -16), (35, -4), (35, -16)): zelt(x, z)
# Tankstelle im Südwesten, Reifen im Südosten
box(-24, -18, 0, 0, 12, 18, "Asphalt"); box(-23, -21, 1, 5, 17, 19, "Rost"); box(-23, -21, 6, 6, 17, 19, "Warnung")
for x, z in ((-19, 18), (-18, 18), (-19, 19)): setze(x, 1, z, "Fass")
setze(-19, 2, 18, "Fass")
for i, (x, z) in enumerate(((19, 15), (20, 15), (19, 16), (21, 14), (20, 16), (22, 14))):
    for y in range(1, 2 + (i < 3)): setze(x, y, z, "Reifen")

# ---------------------------------------------------------------- Garage im Nordosten, nach Süden offen
box(15, 29, 0, 0, -44, -33, "Asphalt"); box(15, 29, 1, 6, -44, -44, "Rost"); box(15, 15, 1, 6, -44, -34, "Rost"); box(29, 29, 1, 6, -44, -34, "Rost"); box(14, 30, 7, 7, -45, -33, "Rost"); box(14, 30, 7, 7, -33, -33, "Warnung")
box(22, 22, 1, 6, -34, -34, "Stamm")
for x in (18, 22, 26): setze(x, 6, -39, "Lampe"); setze(x, 1, -39, "Motorrad")
setze(16, 1, -43, "Reifen"); setze(16, 2, -43, "Reifen"); setze(17, 1, -43, "Fass"); setze(28, 1, -43, "Kiste"); setze(28, 1, -42, "Reifen"); setze(27, 1, -43, "Kiste"); setze(28, 2, -43, "Kiste")
# Küche im Nordwesten
box(-28, -18, 1, 1, -40, -40, "Brett"); box(-28, -18, 5, 5, -43, -38, "Stoff_Rot")
for x in (-28, -18):
    for z in (-43, -38): box(x, x, 1, 4, z, z, "Stamm")
box(-24, -22, 1, 1, -43, -42, "Fels_Dunkel"); setze(-23, 2, -42, "Flammen"); setze(-20, 1, -42, "Kiste"); setze(-27, 1, -42, "Fass"); setze(-26, 1, -42, "Fass"); setze(-20, 2, -40, "Laterne")

# ---------------------------------------------------------------- Bühne des Bosses im Norden mit Thron, Schatztruhe und großer Fahne
box(-8, 8, 1, 2, -48, -40, "Brett"); box(-8, 8, 2, 2, -40, -40, "Warnung"); box(-3, 3, 1, 1, -39, -39, "Brett"); box(-3, 3, 2, 2, -40, -40, "Brett")
box(-2, 2, 3, 5, -47, -46, "Rost"); box(-1, 1, 3, 3, -45, -45, "Stoff_Rot"); box(-1, 1, 4, 8, -46, -46, "Stoff_Rot"); box(-2, -2, 6, 9, -46, -46, "Knochen"); box(2, 2, 6, 9, -46, -46, "Knochen"); box(-1, 1, 9, 9, -46, -46, "Knochen")
for x in (-7, 7): box(x, x, 3, 4, -41, -41, "Stamm"); setze(x, 5, -41, "Flammen"); setze(x, 3, -44, "Reifen"); setze(x, 4, -44, "Reifen")
setze(0, 3, -42, "Truhe")
box(0, 0, 1, 27, -49, -49, "Stamm")
fahne = []
HERZ = [".XX...XX.", "XXXX.XXXX", "XXXXXXXXX", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X...."]
for r in range(10):
    for c in range(13):
        i, j = r - 1, c - 2; drin = 0 <= i < 8 and 0 <= j < 9
        gang = "Knochen" if drin and SCHAEDEL[i][j] == "X" else "Stoff_Schwarz"; held = "Stoff_Rot" if drin and HERZ[i][j] == "X" else "Stoff_Gelb"
        setze(1 + c, 26 - r, -49, gang); fahne.append((1 + c, G + 26 - r, -49, A + gang, A + held))

# ---------------------------------------------------------------- Außenposten im Süden: Hier kommt man an, die Gang bleibt draußen
box(-14, 14, 0, 0, 77, 104, "Weg"); box(-3, 3, 0, 0, 74, 100, "Kies")
for x in range(-14, 15):
    for z in range(76, 105):
        if (abs(x) == 14 or z in (76, 104)) and not (z == 76 and abs(x) <= 3): box(x, x, 1, 3 if (x + z) % 4 == 0 else 2, z, z, "Stamm" if (x + z) % 4 == 0 else "Brett")
for s in (-1, 1): box(s * 4, s * 4, 1, 6, 76, 76, "Stamm"); setze(s * 4, 7, 76, "Lampe")
box(-4, 4, 7, 7, 76, 76, "Stamm"); setze(4, 8, 76, "Lampe"); setze(-4, 8, 76, "Lampe")
box(-8, 8, 0, 0, 96, 103, "Brett"); box(-8, 8, 1, 6, 103, 103, "Brett"); box(-8, -8, 1, 6, 96, 103, "Brett"); box(8, 8, 1, 6, 96, 103, "Brett")
for x in (-8, 8): box(x, x, 1, 6, 95, 95, "Stamm")
for i in range(5): box(-9 + i * 2, 9 - i * 2, 7 + i, 7 + i, 94, 104, "Stoff_Blau" if i % 2 == 0 else "Stoff_Gelb")       # das Dach des guten Lagers ist blau und gelb
box(-2, 2, 1, 5, 102, 102, "Fels_Hell"); box(-1, 1, 1, 4, 102, 102, "Himmelblau"); setze(0, 2, 102, "Heimreise")
for x in (-6, 6): setze(x, 6, 99, "Lampe"); setze(x, 1, 101, "Kiste")
box(-6, -6, 1, 1, 80, 80, "Brett"); setze(-6, 2, 80, "Waffen"); box(6, 6, 1, 1, 80, 80, "Brett"); setze(6, 2, 80, "Hupe")
for x, z in ((-11, 80), (11, 80), (-11, 94), (11, 94)): box(x, x, 1, 2, z, z, "Stamm"); setze(x, 3, z, "Laterne")
setze(-10, 1, 88, "Flammen"); setze(10, 1, 100, "Fass"); setze(11, 1, 100, "Fass")

# ---------------------------------------------------------------- Am Straßenrand: Laternen, Schilder, Kakteen, Schädel
for z in range(40, 74, 8):
    s = 1 if z // 8 % 2 else -1; x = round(float(kurve(z))) + s * 6; box(x, x, 1, 2, z, z, "Stamm"); setze(x, 3, z, "Laterne")
for z, s in ((44, -1), (62, 1)):       # Warnschilder
    x = round(float(kurve(z))) + s * 8
    if boden[z + O, x - 1 + O:x + 2 + O].all(): box(x, x, 1, 2, z, z, "Stamm"); box(x - 1, x + 1, 3, 5, z, z, "Warnung"); setze(x, 4, z + 1, "Schaedel_Deko")
belegt = B[G + 1] > 0; oben = np.argmax(np.cumsum(B > 0, 0), 0)
for _ in range(260):
    x, z = zufall.integers(-112, 113, 2); y = int(oben[z + O, x + O]) - G
    if LANG[z + O, x + O] and abs(STR[z + O, x + O]) < 6.5 or D[z + O, x + O] < RADIUS + 5 or abs(x) < 16 and z > 74: continue
    if np.ptp(oben[z + O - 1:z + O + 2, x + O - 1:x + O + 2]) > 1 or B[G + y, z + O, x + O] >= nr(A + "Stamm") and B[G + y, z + O, x + O] == nr(A + "Laterne"): continue
    a = zufall.random()
    if a < .45:
        k = int(zufall.integers(2, 5)); box(x, x, y + 1, y + k, z, z, "Kaktus")
        if k > 2: setze(x + 1, y + 2, z, "Kaktus"); setze(x + 1, y + 3, z, "Kaktus")
    else: setze(x, y + 1, z, "Schaedel_Deko" if a < .55 else "Grasbueschel")

# ---------------------------------------------------------------- Prüfung: Wo kommt ein Motorrad (3 breit, 3 hoch) vom Rundkurs aus hin?
WEICH = [NAMEN.index(A + n) for n in ("Grasbueschel", "Schaedel_Deko") if A + n in NAMEN]
fest = (B > 0) & ~np.isin(B, WEICH); offen = fest.copy()
for x, y, z in TOR: offen[G + y, z + O, x + O] = False
def erreichbar(f, start, breit):
    zu = f[G + 1:G + 4].any(0) | ~f[G]; dick = np.zeros_like(zu)
    for a in range(-breit, breit + 1):
        for c in range(-breit, breit + 1): dick |= np.roll(zu, (a, c), (0, 1))
    da = np.zeros_like(zu); s = (start[1] + O, start[0] + O); assert not dick[s]; da[s] = True; q = deque([s])
    while q:
        z, x = q.popleft()
        for a, c in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            p = (z + a, x + c)
            if not dick[p] and not da[p]: da[p] = True; q.append(p)
    return da
mot = erreichbar(offen, (22, MITTE), 1); zu_ = erreichbar(fest, (22, MITTE), 1); fuss = erreichbar(offen, (0, 94), 0)
for name, ok in {"Straße": mot[60 + O, round(float(kurve(60))) + O], "Außenposten zu Fuß bis ins Lager": fuss[MITTE + 22 + O, O], "Garage": mot[-31 + O, 20 + O], "vor der Bühne": mot[-34 + O, O],
                 "Tor hält dicht": not zu_[60 + O, round(float(kurve(60))) + O], "Schlucht hält dicht": not mot[:, :O - 70].any() and not mot[:, O + 70:].any()}.items():
    print("ok  " if ok else "FEHLT", name); assert ok, name
sicher = erreichbar(offen, (22, MITTE), 2)       # etwas mehr Abstand für die Zielpunkte
punkte = [(x, z) for z in range(-56, 73, 3) for x in range(-45, 46, 3) if sicher[z + O, x + O] and (z < 28 or z > 36) and (D[z + O, x + O] < RADIUS or abs(STR[z + O, x + O]) < 6) and D[z + O, x + O] > 5]
assert fest[G, 94 + O, O] and not fest[G + 1:G + 4, 94 + O, O].any()
lager = Path(__file__).resolve().parent / "java/hytalebuddy/bikergang/lager.txt"
lager.write_text("".join([f"W {x} {z}\n" for x, z in punkte] + [f"T {x} {G + y} {z}\n" for x, y, z in TOR] + [f"F {x} {y} {z} {a} {c}\n" for x, y, z, a, c in fahne]))
print(len(punkte), "Zielpunkte, davon Straße:", sum(z > 36 for _, z in punkte))

B.tofile(ZIEL / "blocks.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "fluid.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "rot.bin")
np.full((N, N), 0xFFC8A05A, np.uint32).tofile(ZIEL / "tint.bin"); (ZIEL / "namen.txt").write_text("\n".join(NAMEN) + "\n")
print(len(NAMEN), "Blockarten, höchster Block", int(np.nonzero(B.any((1, 2)))[0].max()))
