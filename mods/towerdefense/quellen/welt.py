"""Baut die Welt mit Burg, Spielfeld und Höhle als Blockdaten und prüft, ob Gegner und Spieler überall durchkommen.

Aufruf: python3 welt.py AUSGABEORDNER
Ergebnis: blocks.bin (y,z,x), fluid.bin und rot.bin (leer, nur für bild.c), tint.bin (z,x) und namen.txt.
Weltbau.java macht daraus die Weltdateien. x zeigt nach Osten, z nach Süden, Norden ist -z.
Die Maße in Feld.java und Spiel.java (EINGANG, BURGTOR, ZIEL) passen zu dieser Datei, die Hecken stehen in feld.txt.
"""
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
    if weg[z + O, x + O] < 7 or fels[z + O, x + O] or any((x - a) ** 2 + (z - b) ** 2 < 42 for a, b in baeume): continue
    baeume.append((x, z)); baum(x, z, int(rng.integers(5, 9)))

# ---------------------------------------------------------------- Prüfung
fest = B > 0
frei = ~fest[G + 1:G + 4].any(0) & fest[G]
def erreichbar(x, z, klettern=0):
    start = (z + O, x + O); assert frei[start], ("Start ist zugebaut", x, z); da = {start}; q = deque([start])
    while q:
        a, b = q.popleft()
        for p in ((a, b + 1), (a + 1, b), (a, b - 1), (a - 1, b)):
            if p not in da and 0 <= p[0] < N and 0 <= p[1] < N and frei[p]: da.add(p); q.append(p)
    return da
da = erreichbar(0, 32)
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
print(len(NAMEN), "Blockarten,", len(baeume), "Bäume, Mauergang auf Höhe", stufen[-1], "höchster Block", int(np.nonzero(B.any((1, 2)))[0].max()))
