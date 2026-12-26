"""Baut die zweite Karte, die Schattenburg: ein großer Irrgarten aus Ruinen in der Dämmerung, mit Friedhof, Spukhaus und Moor.

Aufruf: python3 welt_dunkel.py AUSGABEORDNER
Ergebnis wie bei welt.py. Die Maße in Karte.java (SCHATTEN) passen zu dieser Datei, die Ruinen stehen in feld_dunkel.txt.
Der Burghof liegt genau so wie auf der ersten Karte, damit man sich gleich zurechtfindet.
"""
import math
import sys
from pathlib import Path

import numpy as np

from weltbasis import A, B, G, H, N, NAMEN, O, X, Z, box, erreichbar, glatt, nr, rauschen, setz, speichern

ZIEL = Path(sys.argv[1]); ZIEL.mkdir(parents=True, exist_ok=True)
FELD = (Path(__file__).resolve().parent / "java/hytalebuddy/towerdefense/feld_dunkel.txt").read_text().split(); rng = np.random.default_rng(31)
BREIT, TIEF, WEST, NORD, HOEHLE = 19, 27, -19, -37, -14       # wie Karte.SCHATTEN, HOEHLE ist die Mitte des Eingangs
assert len(FELD) == TIEF and all(len(z) == BREIT for z in FELD)

# ---------------------------------------------------------------- Karge Hügel, im Nordwesten der Berg mit der Höhle
rand = np.minimum(glatt(127, 108, np.abs(X)), glatt(127, 108, np.abs(Z)))
weg = np.maximum(np.maximum(np.abs(X) - 26, 0), np.maximum(np.abs(Z - 2) - 45, 0))        # Abstand zu Feld und Burg
huegel = np.maximum(0, rauschen(30, 13) * 18 + rauschen(11, 14) * 4 + 2) * glatt(4, 30, weg) * rand
berg = 36 * np.exp(-(((X - HOEHLE) / 36) ** 2 + ((Z + 70) / 19) ** 2)) * (1 + .3 * rauschen(9, 18)) * glatt(-39, -47, Z)
zacken = 26 * np.exp(-(((X - 34) / 13) ** 2 + ((Z + 62) / 12) ** 2)) * (1 + .4 * rauschen(7, 19)) * glatt(-41, -49, Z)
hoch = np.maximum(berg, zacken); h = np.round(G + np.maximum(huegel, hoch)).astype(int); fels = (hoch > 3) & (hoch > huegel)
Y = np.arange(H)[:, None, None]
B[:] = np.where(Y == 0, nr("Rock_Bedrock"), np.where(Y <= G - 4, nr("Rock_Stone"), np.where(Y > h, 0, np.where(fels & (Y > G), np.where((Y + np.round(3 * rauschen(20, 9)).astype(int)) % 6 < 3, nr(A + "Fels_Dunkel"), nr(A + "Fels")), np.where(Y == h, nr("Soil_Grass"), nr("Soil_Dirt"))))))

# ---------------------------------------------------------------- Irrgarten: 19 mal 27 Felder aus 2 mal 2 Blöcken
box(-22, 21, G + 1, H - 1, NORD, 16, None)
# An diesen Stellen ist die Mauer eingestürzt: Spieler hüpfen darüber und sparen sich den langen Weg. Gegner schaffen die Stufe nicht.
LUECKEN = {(2, 8), (9, 8), (12, 8), (6, 15), (11, 15), (16, 15), (3, 21), (9, 21), (13, 21), (1, 7), (7, 1), (13, 4), (9, 12), (15, 13), (13, 18), (7, 25)}
assert all(FELD[z][x] == "#" for x, z in LUECKEN), [p for p in LUECKEN if FELD[p[1]][p[0]] != "#"]
lichter = []
for z, zeile in enumerate(FELD):
    for x, c in enumerate(zeile):
        bx, bz = WEST + 2 * x, NORD + 2 * z; box(bx, bx + 1, G, G, bz, bz + 1, A + ("Moor_Hell" if (x + z) % 2 == 0 else "Moor_Dunkel"))
        if c != "#": continue
        box(bx, bx + 1, G + 1, G + 1, bz, bz + 1, A + ("Pfad" if (x, z) in LUECKEN else "Ruine"))
        if (x, z) in LUECKEN: continue
        box(bx, bx + 1, G + 2, G + 2, bz, bz + 1, A + "Ruine")
        if rng.random() < .22: box(bx + int(rng.integers(0, 2)), bx + 1, G + 3, G + 3, bz, bz + int(rng.integers(0, 2)), A + "Ruine")
for x1, x2 in ((-21, -20), (19, 20)):
    box(x1, x2, G, G, NORD - 2, 16, A + "Pfad"); box(x1, x2, G + 1, G + 2, NORD - 2, 16, A + "Burgstein_Dunkel")
    for z in range(NORD + 2, 17, 6): box(x1, x2, G + 3, G + 3 + (z // 6) % 2, z, z + 1, A + "Burgstein"); setz(x1 if x1 > 0 else x2, G + 4 + (z // 6) % 2, z, "Seelenlicht"); lichter.append((x1, z))
# Seelenlichter auf den Ruinen, bis jedes Feld nah an einem Licht liegt
orte = [(WEST + 2 * x, NORD + 2 * z) for z, zeile in enumerate(FELD) for x, c in enumerate(zeile) if c == "#" and (x, z) not in LUECKEN]
felder = [(WEST + 2 * x + .5, NORD + 2 * z + .5) for z in range(TIEF) for x in range(BREIT) if FELD[z][x] != "#"]
NAH = 9.5
while dunkel := [f for f in felder if min(math.dist(f, l) for l in lichter) > NAH]:
    neu = max(orte, key=lambda o: sum(math.dist(f, o) <= NAH for f in dunkel)); lichter.append(neu); assert sum(math.dist(f, neu) <= NAH for f in dunkel), dunkel
    x, z = neu; box(x, x, G + 3, G + 3, z, z, A + "Burgstein_Dunkel"); setz(x, G + 4, z, "Seelenlicht")

# ---------------------------------------------------------------- Höhle der Gegner im Nordwesten
C = HOEHLE; q = NORD + 17       # dieselbe Höhle wie auf der ersten Karte, nur verschoben
box(C - 9, C + 8, G, G + 6, q - 21, q - 18, A + "Fels"); box(-22, 21, G, G + 4, q - 21, q - 18, A + "Fels"); box(C - 6, C + 5, G + 7, G + 9, q - 22, q - 18, A + "Fels_Dunkel")
box(C - 6, C + 5, G + 1, G + 8, q - 29, q - 18, A + "Fels_Dunkel"); box(C - 3, C + 2, G + 1, G + 6, q - 27, q - 18, None); box(C - 3, C + 2, G, G, q - 28, q - 18, A + "Fels_Dunkel")
box(C - 3, C + 2, G + 1, G + 6, q - 28, q - 28, A + "Portal")
for x in (C - 5, C + 4): setz(x, G + 5, q - 18, "Glut")
for x in (C - 4, C + 3): setz(x, G + 3, q - 23, "Portal")
for x, d in ((C - 3, 1), (C + 2, -1)):                                                    # Reißzähne im Höhleneingang
    for i, l in enumerate((3, 2, 1)): box(x + d * i, x + d * i, G + 7 - l, G + 6, q - 18, q - 18, A + "Gerippe")
for x, z, l in ((-2, q - 20, 6), (2, q - 19, 4), (9, q - 20, 7), (13, q - 19, 4), (17, q - 20, 5)): box(x, x, G + 5, G + 4 + l, z, z, A + "Kristall")

# ---------------------------------------------------------------- Schattenburg im Süden, Maße wie bei der ersten Burg
S, D = A + "Burgstein", A + "Burgstein_Dunkel"
box(-24, 23, G + 1, G + 34, 17, 46, None); box(-24, 23, G, G, 17, 46, A + "Pfad")
def mauer(x1, x2, z1, z2, hoch):
    box(x1, x2, G + 1, G + hoch, z1, z2, S); box(x1, x2, G + 1, G + 1, z1, z2, D)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x in (x1, x2) or z in (z1, z2)) and (x + z) % 3 < 2: box(x, x, G + hoch + 1, G + hoch + 1, z, z, S)
mauer(-24, 23, 17, 20, 9); mauer(-24, -21, 21, 46, 8); mauer(20, 23, 21, 46, 8); mauer(-20, 19, 43, 46, 8)
for x, z, hoch_ in ((-26, 15, 17), (19, 15, 17), (-26, 41, 21), (19, 41, 21)):             # Türme mit hohen, spitzen Dächern
    mauer(x, x + 6, z, z + 6, hoch_)
    for i in range(4): box(x + i, x + 6 - i, G + hoch_ + 1 + 3 * i, G + hoch_ + 3 + 3 * i, z + i, z + 6 - i, A + "Dach_Lila")
    for b in (0, 6): box(x + 3, x + 3, G + hoch_ - 4, G + hoch_ - 3, z + b, z + b, A + "Fenster")
    for a in (0, 6): box(x + a, x + a, G + hoch_ - 4, G + hoch_ - 3, z + 3, z + 3, A + "Fenster")
for x1, x2 in ((-9, -5), (4, 8)):
    mauer(x1, x2, 17, 22, 13); box(x1 + 1, x2 - 1, G + 6, G + 10, 16, 16, A + "Fahne_Lila"); setz((x1 + x2) // 2, G + 11, 16, "Seelenlicht")
box(-4, 3, G + 1, G + 11, 17, 20, S); box(-3, 2, G + 1, G + 6, 17, 20, None); box(-3, 2, G, G, 17, 20, D); box(-4, 3, G + 12, G + 12, 17, 17, D)
for i in range(9): box(9 + i, 9 + i, G + 1, G + 1 + i, 21, 23, A + "Pfad")                 # Treppe auf die Mauer
box(18, 19, G + 1, G + 9, 21, 23, A + "Pfad")
box(17, 19, G + 10, G + 11, 18, 21, None); box(-20, 19, G + 10, G + 14, 18, 19, None); box(-9, 8, G + 9, G + 9, 18, 19, A + "Pfad")
box(4, 6, G + 1, G + 1, 25, 27, D); setz(5, G + 2, 26, "Start")
box(-3, 3, G + 1, G + 6, 42, 42, D); box(-1, 1, G + 1, G + 4, 42, 42, A + "Laterne"); setz(0, G + 2, 42, "Heimreise")
for x in (-14, 13):
    for z in (27, 37): box(x, x, G + 1, G + 3, z, z, A + "Totholz"); setz(x, G + 4, z, "Seelenlicht")
for x in (-20, 19):
    for z in (24, 32, 40): box(x, x, G + 4, G + 7, z, z, A + "Fahne_Lila")
for x in (-12, 11): box(x, x, G + 5, G + 8, 16, 16, A + "Fahne_Lila")
for x in (-22, -17, -12, 10, 15, 21): setz(x, G + 11, 20, "Fackel") if B[G + 10, 20 + O, x + O] else setz(x, G + 10, 20, "Fackel")
# Hexenkessel im Hof, Vorräte und ein paar Gräber
box(-10, -5, G + 1, G + 1, 33, 38, D); box(-9, -6, G + 1, G + 1, 34, 37, A + "Sumpf")
for x, z in ((-10, 33), (-5, 33), (-10, 38), (-5, 38)): box(x, x, G + 2, G + 3, z, z, D); setz(x, G + 4, z, "Glut")
for x, z in ((16, 28), (17, 28), (17, 29), (-19, 24), (-18, 24)): setz(x, G + 1, z, "Fass" if (x + z) % 2 else "Kiste")
# Startknöpfe: außen am Irrgarten, mitten in den Ruinen und oben auf der Mauer
for z in (-29, -17, -5, 7): setz(-20, G + 2, z, "Start"); setz(19, G + 2, z, "Start")
for x, z in ((5, 8), (10, 15), (6, 21)): assert FELD[z][x] == "#"; setz(WEST + 2 * x, G + 2, NORD + 2 * z + 1, "Start")
for x in (-13, 13): box(x, x, G + 10, G + 10, 17, 17, D); setz(x, G + 11, 17, "Start")

# ---------------------------------------------------------------- Ringsum: Wächter, Friedhof, Spukhaus, Moor, Ruinen
belegt = []
def eben(x1, x2, z1, z2):
    y = int(np.median(h[z1 + O:z2 + O + 1, x1 + O:x2 + O + 1])); box(x1, x2, y + 1, y + 30, z1, z2, None); box(x1, x2, G - 3, y - 1, z1, z2, "Soil_Dirt"); box(x1, x2, y, y, z1, z2, "Soil_Grass")
    h[z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = y; belegt.append((x1 - 4, x2 + 4, z1 - 4, z2 + 4)); return y
def waechter(x, z):
    """Steinerner Riese mit glühenden Augen, schaut nach Süden."""
    y = eben(x - 3, x + 3, z - 3, z + 3); box(x - 2, x + 2, y + 1, y + 2, z - 2, z + 2, D)
    for a in (-1, 1): box(x + a, x + a, y + 3, y + 6, z, z, A + "Statue"); box(x + 3 * a, x + 3 * a, y + 5, y + 11, z, z, A + "Statue"); box(x + 2 * a, x + 2 * a, y + 14, y + 17, z, z, A + "Statue")
    box(x - 2, x + 2, y + 7, y + 11, z - 1, z + 1, A + "Statue"); box(x - 1, x + 1, y + 12, y + 14, z - 1, z + 1, A + "Statue")
    for a in (-1, 1): setz(x + a, y + 13, z + 1, "Glut")
for x, z in ((-29, -33), (28, -33), (-29, -8), (28, -8)): waechter(x, z)
def spukhaus(x, z):
    y = eben(x - 2, x + 11, z - 2, z + 10); box(x, x + 9, y + 1, y + 10, z, z + 8, A + "Holz_Dunkel"); box(x + 1, x + 8, y + 1, y + 9, z + 1, z + 7, None)
    for a in (x, x + 9):
        for b in (z, z + 8): box(a, a, y + 1, y + 10, b, b, D)
    for a in (x + 2, x + 7):
        for b in (z, z + 8): box(a, a, y + 3, y + 4, b, b, A + "Fenster"); box(a, a, y + 7, y + 8, b, b, A + "Fenster")
    for b in (z + 2, z + 6):
        for a in (x, x + 9): box(a, a, y + 7, y + 8, b, b, A + "Fenster")
    for i in range(6): box(x - 1 + i, x + 10 - i, y + 11 + 2 * i, y + 12 + 2 * i, z - 1, z + 9, A + "Dach_Lila")
    box(x + 7, x + 8, y + 1, y + 22, z + 1, z + 2, D); setz(x + 7, y + 23, z + 1, "Glut"); setz(x + 11, y + 1, z + 9, "Kiste")
spukhaus(36, 8); spukhaus(-49, 24)
def friedhof(x1, x2, z1, z2):
    y = eben(x1, x2, z1, z2)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x in (x1, x2) or z in (z1, z2)) and not (x == x2 and abs(z - (z1 + z2) // 2) < 2): box(x, x, y + 1, y + 1 + ((x + z) % 2 == 0), z, z, A + "Ruine")
    for x in range(x1 + 3, x2 - 1, 4):
        for z in range(z1 + 3, z2 - 1, 4):
            box(x, x + 1, y, y, z + 1, z + 2, "Soil_Dirt"); box(x, x + 1, y + 1, y + 1, z, z, A + "Grabstein"); box(x, x + int(rng.integers(0, 2)), y + 2, y + 2, z, z, A + "Grabstein")
            if rng.random() < .35: setz(x, y + 1, z + 1, "Schaedel")
    m = (x1 + x2) // 2; setz(m, y + 1, z2 - 1, "Seelenlicht"); setz(x1 + 1, y + 1, z1 + 1, "Seelenlicht"); setz(x2 - 1, y + 1, z1 + 1, "Seelenlicht")
friedhof(-52, -32, 0, 17); friedhof(33, 50, -24, -7)
def moorloch(x, z, r):
    y = int(h[z + O, x + O]); belegt.append((x - r - 2, x + r + 2, z - r - 2, z + r + 2))
    for a in range(-r - 1, r + 2):
        for b in range(-r - 1, r + 2):
            e = math.hypot(a, b) + .6 * math.sin(3 * math.atan2(a, b))
            if e > r + .8: continue
            box(x + a, x + a, G - 1, y, z + b, z + b, "Soil_Dirt"); box(x + a, x + a, y + 1, y + 9, z + b, z + b, None); setz(x + a, y, z + b, "Sumpf" if e < r - .4 else "Ruine")
for x, z, r in ((-32, 26, 3), (32, 26, 4), (-34, -18, 4), (56, -2, 4), (-58, 8, 4), (30, 40, 3)): moorloch(x, z, r)
def riesenpilz(x, z, hoch, r):
    y = int(h[z + O, x + O]); box(x, x + 1, y + 1, y + hoch, z, z + 1, A + "Pilzstiel"); belegt.append((x - r - 2, x + r + 2, z - r - 2, z + r + 2))
    for i, k in enumerate((r, r, r - 1, r - 2.2)):
        for a in range(-r, r + 2):
            for b in range(-r, r + 2):
                e = math.hypot(a - .5, b - .5)
                if e <= k + .2 and (i > 0 or e > k - 1.2): setz(x + a, y + hoch + i, z + b, "Pilzhut_Blau")
    for a, b in ((-2, 1), (3, 0), (1, 3)): setz(x + a, int(h[z + b + O, x + a + O]) + 1, z + b, "Leuchtpilze")
for x, z, l, r in ((-30, -22, 10, 4), (31, -1, 9, 4), (-31, 38, 8, 3), (44, 30, 11, 5), (-60, -20, 9, 4), (62, 14, 8, 4)): riesenpilz(x, z, l, r)
def turmruine(x, z, r, hoch):
    y = int(h[z + O, x + O]); belegt.append((x - r - 2, x + r + 2, z - r - 2, z + r + 2))
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            e = math.hypot(a, b); l = hoch * (.55 + .45 * math.sin(math.atan2(b, a) + x))
            if r - 1.2 < e <= r + .3: box(x + a, x + a, y - 2, y + int(l), z + b, z + b, A + "Ruine")
    setz(x, y + 1, z, "Glut")
for x, z, r, l in ((-44, -34, 4, 15), (54, -34, 5, 18), (-40, 48, 4, 13), (58, 44, 4, 16)): turmruine(x, z, r, l)
for i in range(6):                                                                        # ein Gerippe so groß wie ein Drache
    z0 = 52 + 3 * i; y = int(h[z0 + O, 8 + O]); [box(8 + s * 5, 8 + s * 5, y + 1, y + 5, z0, z0, A + "Gerippe") for s in (-1, 1)]; box(4, 12, y + 6, y + 6, z0, z0, A + "Gerippe"); box(8, 8, y + 7, y + 7, z0, z0 + 2, A + "Gerippe")
belegt.append((0, 16, 48, 72))

# ---------------------------------------------------------------- Kahle und finstere Bäume
def kahl(x, z, hoch):
    y = int(h[z + O, x + O]); box(x, x, y + 1, y + hoch, z, z, A + "Totholz")
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if rng.random() < .3: continue
        s = y + int(rng.integers(hoch // 2, hoch)); l = int(rng.integers(2, 4))
        for i in range(1, l + 1): setz(x + a * i, s + i // 2, z + b * i, "Totholz")
def finster(x, z, hoch):
    y = int(h[z + O, x + O]); laub = A + ("Laub_Lila" if rng.random() < .45 else "Laub_Finster")
    for dy in range(3, hoch + 4):                                                         # schmale Tannen
        r = max(.4, (hoch + 4 - dy) * .42 - (dy % 2) * .8)
        for a in range(-3, 4):
            for b in range(-3, 4):
                if a * a + b * b <= r * r and B[y + dy, z + b + O, x + a + O] == 0: box(x + a, x + a, y + dy, y + dy, z + b, z + b, laub)
    box(x, x, y + 1, y + hoch, z, z, A + "Totholz")
baeume = []
for _ in range(2600):
    x, z = (int(v) for v in rng.integers(-108, 108, 2))
    if weg[z + O, x + O] < 7 or fels[z + O, x + O] or any((x - a) ** 2 + (z - b) ** 2 < 38 for a, b in baeume) or any(x1 <= x <= x2 and z1 <= z <= z2 for x1, x2, z1, z2 in belegt): continue
    baeume.append((x, z)); (kahl if rng.random() < .4 else finster)(x, z, int(rng.integers(6, 11)))
wiese = np.nonzero((weg > 0) & (weg < 60)); r3 = np.random.default_rng(22); zahl = 0
for i in r3.permutation(len(wiese[0]))[:3000]:
    z, x = int(wiese[0][i]), int(wiese[1][i]); y = int(h[z, x])
    if B[y, z, x] != nr("Soil_Grass") or B[y + 1:y + 3, z, x].any(): continue
    t = r3.random(); setz(x - O, y + 1, z - O, "Leuchtpilze" if t < .13 else "Kristalle" if t < .2 else "Schaedel" if t < .25 else "Blumen_Blau" if t < .3 else "Gras"); zahl += 1

# ---------------------------------------------------------------- Prüfung
PFLANZEN = [nr(A + n) for n in ("Blumen_Rot", "Blumen_Blau", "Blumen_Weiss", "Gras", "Leuchtpilze", "Fackel", "Kristalle", "Schaedel")]
fest = (B > 0) & ~np.isin(B, PFLANZEN); frei = ~fest[G + 1:G + 4].any(0) & fest[G]
da = erreichbar(frei, 0, 32)
for name, (x, z) in {"Höhle": (HOEHLE, -43), "Feld": (0, -19), "Burgtor": (0, 19), "Startknopf": (3, 26), "Heimtor": (0, 41)}.items():
    print("ok   " if (z + O, x + O) in da else "FEHLT", name); assert (z + O, x + O) in da
assert all(abs(b - O) < 30 and -50 < a - O < 47 for a, b in da), "Irrgarten oder Burg hat ein Loch"
for z, zeile in enumerate(FELD):
    for x, c in enumerate(zeile):
        teil = fest[G + 1:G + 3, NORD + 2 * z + O:NORD + 2 * z + 2 + O, WEST + 2 * x + O:WEST + 2 * x + 2 + O]
        assert teil[0].all() if c == "#" else not teil.any(), ("Feld passt nicht zu feld_dunkel.txt", x, z)
hoehe = lambda x, z: int(np.nonzero(fest[:G + 16, z + O, x + O])[0].max()); stufen = [hoehe(x, 22) for x in range(9, 20)] + [hoehe(18, z) for z in (21, 20, 19)] + [hoehe(x, 19) for x in range(17, -20, -1)]
assert all(b - a <= 1 for a, b in zip(stufen, stufen[1:])), ("Treppe auf die Mauer", stufen)
speichern(ZIEL, 0xFF3F5A4C)
print(len(NAMEN), "Blockarten,", len(baeume), "Bäume,", zahl, "Pflanzen,", len(lichter), "Lichter am Irrgarten")
