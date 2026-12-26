"""Baut die Welt mit Burg, Spielfeld und Höhle als Blockdaten und prüft, ob Gegner und Spieler überall durchkommen.

Aufruf: python3 welt.py AUSGABEORDNER
Ergebnis: blocks.bin (y,z,x), fluid.bin und rot.bin (leer, nur für bild.c), tint.bin (z,x) und namen.txt.
Weltbau.java macht daraus die Weltdateien. x zeigt nach Osten, z nach Süden, Norden ist -z.
Die Maße in Feld.java und Spiel.java (EINGANG, BURGTOR, ZIEL) passen zu dieser Datei, die Hecken stehen in feld.txt.
"""
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

ZIEL = Path(sys.argv[1]); ZIEL.mkdir(parents=True, exist_ok=True)
FELD = (Path(__file__).resolve().parent / "java/hytalebuddy/towerdefense/feld.txt").read_text().split()
N, H, O, G = 256, 160, 128, 80       # Breite, Höhe, Verschiebung, Höhe des Bodenblocks
B = np.zeros((H, N, N), np.uint16); NAMEN = ["Empty"]
Z, X = np.mgrid[-O:O, -O:O].astype(np.float32); A = "HB_TD_"; rng = np.random.default_rng(11)


def nr(name):
    if name not in NAMEN:
        NAMEN.append(name)
    return NAMEN.index(name)


def box(x1, x2, y1, y2, z1, z2, name):
    B[y1:y2 + 1, z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = nr(name) if name else 0


def rauschen(groesse, saat):
    r = np.random.default_rng(saat); n = int(N / groesse) + 3; w = r.uniform(0, 2 * np.pi, (n, n)); gx, gz = np.cos(w), np.sin(w)
    u, v = (X + O) / groesse, (Z + O) / groesse; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    s, t = a * a * (3 - 2 * a), b * b * (3 - 2 * b); e = lambda p, q: gx[j + q, i + p] * (a - p) + gz[j + q, i + p] * (b - q)
    return (e(0, 0) * (1 - s) + e(1, 0) * s) * (1 - t) + (e(0, 1) * (1 - s) + e(1, 1) * s) * t


# ---------------------------------------------------------------- Hügel, im Norden ein Berg
glatt = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
rand = np.minimum(glatt(127, 108, np.abs(X)), glatt(127, 108, np.abs(Z)))                 # am Rand der Welt wieder flach
weg = np.maximum(np.maximum(np.abs(X) - 24, 0), np.maximum(np.abs(Z - 10) - 36, 0))       # Abstand zur Burg und zum Feld
huegel = np.maximum(0, rauschen(34, 3) * 16 + rauschen(13, 4) * 3 + 3) * glatt(4, 34, weg) * rand
berg = 34 * np.exp(-((X / 34) ** 2 + ((Z + 50) / 19) ** 2)) * (1 + .25 * rauschen(9, 8)) * glatt(-19, -27, Z)
h = np.round(G + np.maximum(huegel, berg)).astype(int); fels = (berg > 3) & (berg > huegel)
Y = np.arange(H)[:, None, None]
B[:] = np.where(Y == 0, nr("Rock_Bedrock"), np.where(Y <= G - 4, nr("Rock_Stone"), np.where(Y > h, 0, np.where(fels & (Y > G), np.where((Y + np.round(3 * rauschen(20, 9)).astype(int)) % 7 < 2, nr(A + "Fels_Dunkel"), nr(A + "Fels")), np.where(Y == h, nr("Soil_Grass"), nr("Soil_Dirt"))))))

# ---------------------------------------------------------------- Spielfeld: 13 mal 17 Felder aus 2 mal 2 Blöcken
box(-16, 15, G + 1, H - 1, -17, 16, None)
for z, zeile in enumerate(FELD):
    for x, c in enumerate(zeile):
        bx, bz = -13 + 2 * x, -17 + 2 * z; box(bx, bx + 1, G, G, bz, bz + 1, A + ("Feld_Hell" if (x + z) % 2 == 0 else "Feld_Dunkel"))
        if c == "#": box(bx, bx + 1, G, G, bz, bz + 1, "Soil_Dirt"); box(bx, bx + 1, G + 1, G + 2, bz, bz + 1, A + "Hecke")
for x1, x2 in ((-15, -14), (13, 14)):
    box(x1, x2, G, G, -19, 16, A + "Pflaster"); box(x1, x2, G + 1, G + 2, -19, 16, A + "Mauer")
    for z in range(-16, 17, 8): box(x1, x2, G + 3, G + 3, z, z + 1, A + "Mauer"); box(x1 if x1 > 0 else x2, x1 if x1 > 0 else x2, G + 4, G + 4, z, z, A + "Laterne")

# ---------------------------------------------------------------- Höhle der Gegner im Norden
box(-15, 14, G, G + 6, -21, -18, A + "Fels"); box(-9, 8, G + 7, G + 9, -22, -18, A + "Fels"); box(-6, 5, G + 10, G + 11, -22, -19, A + "Fels_Dunkel")
box(-6, 5, G + 1, G + 8, -29, -18, A + "Fels_Dunkel"); box(-3, 2, G + 1, G + 6, -27, -18, None); box(-3, 2, G, G, -28, -18, A + "Fels_Dunkel")
box(-3, 2, G + 1, G + 6, -28, -28, A + "Portal")
for x in (-5, 4): box(x, x, G + 5, G + 5, -18, -18, A + "Laterne")
for x in (-4, 3): box(x, x, G + 3, G + 3, -23, -23, A + "Portal")

# ---------------------------------------------------------------- Burg im Süden
box(-24, 23, G + 1, G + 30, 17, 46, None); box(-24, 23, G, G, 17, 46, A + "Pflaster")
def mauer(x1, x2, z1, z2, hoch):
    box(x1, x2, G + 1, G + hoch, z1, z2, A + "Mauer"); box(x1, x2, G + 1, G + 1, z1, z2, A + "Mauer_Dunkel")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x in (x1, x2) or z in (z1, z2)) and (x + z) % 3 < 2: box(x, x, G + hoch + 1, G + hoch + 1, z, z, A + "Mauer")
mauer(-24, 23, 17, 20, 9); mauer(-24, -21, 21, 46, 8); mauer(20, 23, 21, 46, 8); mauer(-20, 19, 43, 46, 8)
for x, z in ((-26, 15), (19, 15), (-26, 41), (19, 41)):                                    # vier Ecktürme mit spitzem Dach
    mauer(x, x + 6, z, z + 6, 15)
    for i in range(4): box(x + i, x + 6 - i, G + 17 + 2 * i, G + 18 + 2 * i, z + i, z + 6 - i, A + "Fahne_Blau" if i == 3 else A + "Mauer_Dunkel")
for x1, x2 in ((-9, -5), (4, 8)):                                                          # Torhaus
    mauer(x1, x2, 17, 22, 13); box(x1 + 1, x2 - 1, G + 6, G + 10, 16, 16, A + "Fahne_Blau"); box((x1 + x2) // 2, (x1 + x2) // 2, G + 11, G + 11, 16, 16, A + "Laterne")
box(-4, 3, G + 1, G + 11, 17, 20, A + "Mauer")
box(-3, 2, G + 1, G + 6, 17, 20, None); box(-3, 2, G, G, 17, 20, A + "Mauer_Dunkel"); box(-4, 3, G + 12, G + 12, 17, 17, A + "Mauer_Dunkel")
# Treppe auf die Mauer, von dort sieht man das ganze Feld
for i in range(9): box(9 + i, 9 + i, G + 1, G + 1 + i, 21, 23, A + "Pflaster")
box(18, 19, G + 1, G + 9, 21, 23, A + "Pflaster")
box(17, 19, G + 10, G + 11, 18, 21, None); box(-20, 19, G + 10, G + 14, 18, 19, None); box(-9, 8, G + 9, G + 9, 18, 19, A + "Pflaster")
# Startknopf und Heimweg im Burghof
box(4, 6, G + 1, G + 1, 25, 27, A + "Mauer_Dunkel"); box(5, 5, G + 2, G + 2, 26, 26, A + "Start")
box(-3, 3, G + 1, G + 6, 42, 42, A + "Mauer_Dunkel"); box(-1, 1, G + 1, G + 4, 42, 42, A + "Laterne"); box(0, 0, G + 2, G + 2, 42, 42, A + "Heimreise")
for x in (-14, 13):
    for z in (27, 37): box(x, x, G + 1, G + 3, z, z, A + "Stamm"); box(x, x, G + 4, G + 4, z, z, A + "Laterne")

# Mehr Startknöpfe: an beiden Seiten des Feldes und oben auf der Mauer, damit immer einer in der Nähe ist
for z in (-13, -1, 11): box(-14, -14, G + 2, G + 2, z, z, A + "Start"); box(13, 13, G + 2, G + 2, z, z, A + "Start")
for x in (-13, 13): box(x, x, G + 10, G + 10, 17, 17, A + "Mauer_Dunkel"); box(x, x, G + 11, G + 11, 17, 17, A + "Start")

# ---------------------------------------------------------------- Vor der Höhle: finster
def statue(x, z):
    """Steinerner Wächter mit glühenden Augen, schaut nach Süden."""
    box(x - 2, x + 2, G + 1, G + 2, z - 2, z + 2, A + "Mauer_Dunkel"); box(x - 1, x - 1, G + 3, G + 5, z, z, A + "Statue"); box(x + 1, x + 1, G + 3, G + 5, z, z, A + "Statue")
    box(x - 2, x + 2, G + 6, G + 9, z - 1, z + 1, A + "Statue"); box(x - 3, x - 3, G + 5, G + 9, z, z, A + "Statue"); box(x + 3, x + 3, G + 5, G + 9, z, z, A + "Statue")
    box(x - 1, x + 1, G + 10, G + 12, z - 1, z + 1, A + "Statue"); box(x - 1, x - 1, G + 11, G + 11, z + 1, z + 1, A + "Glut"); box(x + 1, x + 1, G + 11, G + 11, z + 1, z + 1, A + "Glut")
    box(x - 2, x - 2, G + 12, G + 14, z, z, A + "Statue"); box(x + 2, x + 2, G + 12, G + 14, z, z, A + "Statue")
    for b in range(-2, 3): box(x + b, x + b, G + 3, G + 7, z + 2, z + 2, A + "Fahne_Rot") if b in (0,) else None
for x in (-19, 18): box(x - 3, x + 3, G, G, -17, -11, A + "Fels_Dunkel"); box(x - 3, x + 3, G + 1, G + 16, -17, -11, None); statue(x, -14)
for x, z, hoch in ((-12, -19, 4), (11, -19, 5), (-9, -20, 3), (8, -20, 3), (-14, -20, 6), (13, -21, 6)): box(x, x, G + 7, G + 6 + hoch, z, z, A + "Kristall")
for x, z, hoch in ((-28, -14, 7), (-30, -12, 4), (-26, -9, 3), (27, -14, 6), (29, -11, 8), (26, -8, 3)): u = int(h[z + O, x + O]); box(x, x + 1, u + 1, u + hoch, z, z + 1, A + "Kristall")
for i in range(5): x = -26 + i * 3; box(-29, -29, G + 1 + int(h[-1 + 3 * i + O, -29 + O]) - G, G + 6 + int(h[-1 + 3 * i + O, -29 + O]) - G, -1 + 3 * i, -1 + 3 * i, A + "Gerippe"); box(-28, -27, G + 6 + int(h[-1 + 3 * i + O, -29 + O]) - G, G + 6 + int(h[-1 + 3 * i + O, -29 + O]) - G, -1 + 3 * i, -1 + 3 * i, A + "Gerippe")

# ---------------------------------------------------------------- Burghof: Markt, Brunnen, Beete, Fahnen
def stand(x, z, stoff):
    box(x, x + 4, G + 1, G + 1, z + 1, z + 1, A + "Holz"); [box(a, a, G + 1, G + 3, b, b, A + "Stamm") for a in (x, x + 4) for b in (z, z + 2)]
    for a in range(5): box(x + a, x + a, G + 4, G + 4, z - 1, z + 3, A + (stoff if a % 2 == 0 else "Putz"))
    setz(x + 1, G + 2, z + 1, "Kiste"); setz(x + 3, G + 2, z + 1, "Fass")
setz = lambda x, y, z, name: box(x, x, y, y, z, z, A + name)
stand(-20, 28, "Stoff_Rot"); stand(-20, 35, "Stoff_Gelb")
box(-10, -4, G + 1, G + 1, 32, 38, A + "Mauer"); box(-9, -5, G + 1, G + 1, 33, 37, A + "Wasser"); box(-7, -7, G + 1, G + 4, 35, 35, A + "Mauer_Dunkel"); box(-7, -7, G + 5, G + 5, 35, 35, A + "Kristall")
box(-8, -6, G + 3, G + 3, 34, 36, A + "Wasser"); box(-7, -7, G + 3, G + 3, 35, 35, A + "Mauer_Dunkel")
for x1, x2, z1, z2 in ((9, 18, 40, 41), (-19, -12, 41, 41), (17, 18, 25, 27)):
    box(x1, x2, G + 1, G + 1, z1, z2, "Soil_Dirt")
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1): setz(x, G + 2, z, ("Blumen_Rot", "Blumen_Weiss", "Blumen_Blau")[(x + z) % 3])
for x, z in ((17, 33), (18, 33), (17, 34)): box(x, x, G + 1, G + 1, z, z, A + "Heu")
box(17, 17, G + 2, G + 2, 33, 33, A + "Heu")
for x in (-20, 19):
    for z in (24, 32, 40): box(x, x, G + 4, G + 7, z, z, A + ("Fahne_Blau" if z != 32 else "Stoff_Gelb"))
for x in (-12, 11): box(x, x, G + 5, G + 8, 16, 16, A + "Fahne_Blau")
for x, z in ((-16, 21), (-15, 21), (-13, 21)): setz(x, G + 1, z, "Fass" if x % 2 else "Kiste")
for x in (-22, -17, -12, 10, 15, 21): setz(x, G + 11, 20, "Fackel") if B[G + 10, 20 + O, x + O] else setz(x, G + 10, 20, "Fackel")

# ---------------------------------------------------------------- Dorf, Windmühle und Riesenpilze auf den Hügeln
belegt = []
def eben(x1, x2, z1, z2):
    """Ein Bauplatz auf mittlerer Höhe, gibt die Höhe des Bodens zurück."""
    y = int(np.median(h[z1 + O:z2 + O + 1, x1 + O:x2 + O + 1])); box(x1, x2, y + 1, y + 30, z1, z2, None); box(x1, x2, G - 3, y - 1, z1, z2, "Soil_Dirt"); box(x1, x2, y, y, z1, z2, "Soil_Grass")
    h[z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = y; belegt.append((x1 - 4, x2 + 4, z1 - 4, z2 + 4)); return y
def haus(x, z, dach, breit=8, tief=7):
    y = eben(x - 2, x + breit + 1, z - 2, z + tief + 1); X2, Z2 = x + breit - 1, z + tief - 1
    box(x, X2, y, y, z, Z2, A + "Mauer"); box(x, X2, y + 1, y + 5, z, Z2, A + "Putz"); box(x + 1, X2 - 1, y + 1, y + 5, z + 1, Z2 - 1, None)
    for a in (x, X2):
        for b in (z, Z2): box(a, a, y + 1, y + 5, b, b, A + "Holz_Dunkel")
        box(a, a, y + 3, y + 3, z + 3, z + 3, A + "Fenster")
    for b in (z, Z2): box(x + 1, X2 - 1, y + 5, y + 5, b, b, A + "Holz_Dunkel"); box(x + 2, x + 2, y + 3, y + 3, b, b, A + "Fenster"); box(X2 - 2, X2 - 2, y + 1, y + 2, b, b, None)
    for i in range((breit + 3) // 2): box(x - 1 + i, X2 + 1 - i, y + 6 + i, y + 6 + i, z - 1, Z2 + 1, A + dach)
    box(X2 - 1, X2 - 1, y + 7, y + 12, z + 1, z + 1, A + "Mauer_Dunkel"); setz(x - 1, y + 1, z - 1, "Fass"); setz(X2 + 1, y + 1, Z2 + 1, "Blumen_Rot"); setz(x, y + 1, Z2 + 1, "Blumen_Blau"); setz(x + 3, y + 1, Z2 + 1, "Blumen_Weiss")
for x, z, dach in ((33, 2, "Dach_Rot"), (44, 16, "Dach_Lila"), (34, 27, "Dach_Blau"), (-43, 20, "Dach_Rot"), (-42, 34, "Dach_Lila"), (30, -18, "Dach_Blau"), (-52, 6, "Dach_Blau")): haus(x, z, dach)
def muehle(x, z):
    y = eben(x - 5, x + 5, z - 5, z + 5)
    for i, r in enumerate((3.6, 3.6, 3.6, 3.2, 3.2, 3.2, 2.8, 2.8, 2.8, 2.8, 2.8, 2.8)):
        for a in range(-4, 5):
            for b in range(-4, 5):
                if a * a + b * b <= r * r: setz(x + a, y + 1 + i, z + b, "Putz" if i > 1 else "Mauer")
    for i in range(4): box(x - 3 + i, x + 3 - i, y + 13 + i, y + 13 + i, z - 3 + i, z + 3 - i, A + "Dach_Rot")
    setz(x, y + 5, z + 3, "Fenster"); n = y + 11; box(x, x, n, n, z + 3, z + 5, A + "Holz_Dunkel")
    for i in range(1, 8):          # Flügel als schräges Kreuz
        for a, b in ((1, 1), (-1, 1), (1, -1), (-1, -1)): setz(x + a * i, n + b * i, z + 5, "Holz_Dunkel"); setz(x + a * i, n + b * (i - 1), z + 5, "Stoff_Gelb" if i > 1 else "Holz_Dunkel")
muehle(-36, 4)
def riesenpilz(x, z, hoch, r):
    y = int(h[z + O, x + O]); box(x, x + 1, y + 1, y + hoch, z, z + 1, A + "Pilzstiel"); belegt.append((x - r - 2, x + r + 2, z - r - 2, z + r + 2))
    for i, q in enumerate((r, r, r - 1, r - 2.2)):
        for a in range(-r, r + 2):
            for b in range(-r, r + 2):
                e = math.hypot(a - .5, b - .5)
                if e <= q + .2 and (i > 0 or e > q - 1.2): setz(x + a, y + hoch + i, z + b, "Pilzhut")
    for a, b in ((-2, 1), (3, 0), (1, 3)): setz(x + a, int(h[z + b + O, x + a + O]) + 1, z + b, "Leuchtpilze")
for x, z, hoch, r in ((-34, -8, 9, 4), (-40, -13, 6, 3), (41, -6, 8, 4), (48, 4, 6, 3), (-60, 30, 10, 5), (58, 34, 9, 4)): riesenpilz(x, z, hoch, r)

# ---------------------------------------------------------------- Bäume
def baum(x, z, hoch):
    y = int(h[z + O, x + O]); laub = A + ("Laub_Hell" if rng.random() < .35 else "Laub")
    for dy in range(hoch - 2, hoch + 4):
        r = (1.6, 2.6, 3.0, 2.6, 2.0, 1.1)[dy - hoch + 2]
        for a in range(-3, 4):
            for b in range(-3, 4):
                if a * a + b * b <= r * r + rng.random() and B[y + dy, z + b + O, x + a + O] == 0: box(x + a, x + a, y + dy, y + dy, z + b, z + b, laub)
    box(x, x, y + 1, y + hoch, z, z, A + "Stamm")
baeume = []
for _ in range(2600):
    x, z = (int(v) for v in rng.integers(-108, 108, 2))
    if weg[z + O, x + O] < 7 or fels[z + O, x + O] or any((x - a) ** 2 + (z - b) ** 2 < 42 for a, b in baeume) or any(x1 <= x <= x2 and z1 <= z <= z2 for x1, x2, z1, z2 in belegt): continue
    baeume.append((x, z)); baum(x, z, int(rng.integers(5, 9)))

# Blumen, Gras, Leuchtpilze und kleine Kristalle auf der Wiese rund um das Feld
wiese = np.nonzero((weg > 0) & (weg < 60)); r3 = np.random.default_rng(21); zahl = 0
for i in r3.permutation(len(wiese[0]))[:3400]:
    z, x = int(wiese[0][i]), int(wiese[1][i]); y = int(h[z, x])
    if B[y, z, x] != nr("Soil_Grass") or B[y + 1:y + 3, z, x].any(): continue
    finster = z - O < -4; t = r3.random(); name = ("Kristalle" if t < .06 else "Schaedel" if t < .1 else "Leuchtpilze" if t < .2 else "Gras") if finster else ("Blumen_Rot" if t < .14 else "Blumen_Blau" if t < .27 else "Blumen_Weiss" if t < .42 else "Gras")
    B[y + 1, z, x] = nr(A + name); zahl += 1

# ---------------------------------------------------------------- Prüfung
PFLANZEN = [nr(A + n) for n in ("Blumen_Rot", "Blumen_Blau", "Blumen_Weiss", "Gras", "Leuchtpilze", "Fackel", "Kristalle", "Schaedel")]
fest = (B > 0) & ~np.isin(B, PFLANZEN)
frei = ~fest[G + 1:G + 4].any(0) & fest[G]
def erreichbar(x, z, klettern=0):
    start = (z + O, x + O); assert frei[start], ("Start ist zugebaut", x, z); da = {start}; q = deque([start])
    while q:
        a, b = q.popleft()
        for p in ((a, b + 1), (a + 1, b), (a, b - 1), (a - 1, b)):
            if p not in da and 0 <= p[0] < N and 0 <= p[1] < N and frei[p]: da.add(p); q.append(p)
    return da
da = erreichbar(0, 32)
for z, x in np.argwhere((B[G + 1:G + 4] > 0).any(0) & np.isin(B[G + 1:G + 4], PFLANZEN).any(0)): assert not (-13 <= x - O <= 12 and -22 <= z - O <= 20), ("Pflanze auf dem Weg der Gegner", x - O, z - O)
for name, (x, z) in {"Höhle": (0, -23), "Feld": (0, -6), "Burgtor": (0, 19), "Startknopf": (3, 26), "Heimtor": (0, 41)}.items():
    print("ok   " if (z + O, x + O) in da else "FEHLT", name); assert (z + O, x + O) in da
assert all(abs(b - O) < 30 and -30 < a - O < 47 for a, b in da), "Spielfeld oder Burg hat ein Loch"
for z, zeile in enumerate(FELD):
    for x, c in enumerate(zeile):
        teil = fest[G + 1:G + 3, -17 + 2 * z + O:-15 + 2 * z + O, -13 + 2 * x + O:-11 + 2 * x + O]
        assert teil.all() if c == "#" else not teil.any(), ("Feld passt nicht zu feld.txt", x, z)
hoehe = lambda x, z: int(np.nonzero(fest[:G + 16, z + O, x + O])[0].max()); stufen = [hoehe(x, 22) for x in range(9, 20)] + [hoehe(18, z) for z in (21, 20, 19)] + [hoehe(x, 19) for x in range(17, -20, -1)]
assert all(b - a <= 1 for a, b in zip(stufen, stufen[1:])), ("Treppe auf die Mauer", stufen)
B.tofile(ZIEL / "blocks.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "fluid.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "rot.bin")
np.full((N, N), 0xFF5B9E28, np.uint32).tofile(ZIEL / "tint.bin"); (ZIEL / "namen.txt").write_text("\n".join(NAMEN) + "\n")
print(len(NAMEN), "Blockarten,", len(baeume), "Bäume,", zahl, "Pflanzen, Mauergang auf Höhe", stufen[-1], "höchster Block", int(np.nonzero(B.any((1, 2)))[0].max()))
