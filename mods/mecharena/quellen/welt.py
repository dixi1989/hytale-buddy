"""Baut die Arena-Welt als Blockdaten und prüft, ob Roboter und Spieler überall durchkommen.

Aufruf: python3 welt.py AUSGABEORDNER
Ergebnis: blocks.bin (y,z,x), fluid.bin und rot.bin (leer, nur für bild.c), tint.bin (z,x) und namen.txt.
Weltbau.java macht daraus die Weltdateien. x zeigt nach Osten, z nach Süden, Norden ist -z.
Die Maße BODEN, TOR, RAND und HALLE in Runde.java passen zu dieser Datei.
"""
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

ZIEL = Path(sys.argv[1]); ZIEL.mkdir(parents=True, exist_ok=True)
N, H, O, G = 256, 160, 128, 80       # Breite, Höhe, Verschiebung, Höhe des Bodenblocks
B = np.zeros((H, N, N), np.uint16); NAMEN = ["Empty"]
Z, X = np.mgrid[-O:O, -O:O].astype(np.float32); D = np.hypot(X, Z); W = np.arctan2(Z, X)
A = "HB_Arena_"


def nr(name):
    if name not in NAMEN:
        NAMEN.append(name)
    return NAMEN.index(name)


def box(x1, x2, y1, y2, z1, z2, name):
    x1, x2 = sorted((x1, x2)); z1, z2 = sorted((z1, z2))
    B[y1:y2 + 1, z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = nr(name) if name else 0


def fuelle(maske, y1, y2, name):
    B[y1:y2 + 1][:, maske] = nr(name) if name else 0


def rauschen(groesse, saat):
    r = np.random.default_rng(saat); n = int(N / groesse) + 3; w = r.uniform(0, 2 * np.pi, (n, n)); gx, gz = np.cos(w), np.sin(w)
    u, v = (X + O) / groesse, (Z + O) / groesse; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    s, t = a * a * (3 - 2 * a), b * b * (3 - 2 * b); e = lambda p, q: gx[j + q, i + p] * (a - p) + gz[j + q, i + p] * (b - q)
    return (e(0, 0) * (1 - s) + e(1, 0) * s) * (1 - t) + (e(0, 1) * (1 - s) + e(1, 1) * s) * t


# ---------------------------------------------------------------- Wüste mit roten Tafelbergen
glatt = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
rand = np.minimum(glatt(127, 112, np.abs(X)), glatt(127, 112, np.abs(Z)))      # am Rand der Welt wieder flach
berg = glatt(.02, .16, rauschen(38, 3) + .25 * rauschen(13, 4)) * (20 + 22 * glatt(-.2, .3, rauschen(60, 5))) * glatt(74, 92, D) * rand
duenen = np.maximum(0, rauschen(24, 6) * 6) * glatt(68, 84, D) * rand
h = np.round(G + np.maximum(berg + 2 * rauschen(7, 8) * (berg > 3), duenen)).astype(int); h = np.where(D < 68, G, h)
Y = np.arange(H)[:, None, None]
schicht = np.array([nr(A + n) for n in ("Fels", "Fels", "Fels_Hell", "Fels", "Fels", "Fels_Dunkel", "Fels", "Fels_Hell", "Fels_Hell")])[(Y + np.round(3 * rauschen(45, 9)).astype(int)) % 9]
B[:] = np.where(Y == 0, nr("Rock_Bedrock"), np.where(Y <= G - 4, nr("Rock_Stone"), np.where(Y <= h, np.where((berg > 3) & (Y > G), schicht, nr("Soil_Sand")), 0)))

# ---------------------------------------------------------------- Kampffläche
fuelle(D < 60, G - 3, G - 1, A + "Wand"); fuelle(D < 60, G, G, A + "Metall"); fuelle(D < 60, G + 1, H - 1, None)
fuelle(D < 34, G, G, A + "Boden"); fuelle((D < 34) & (np.floor(D / 4) % 2 == 0), G, G, A + "Boden_Dunkel")
fuelle(np.abs(D - 32.3) < .8, G, G, A + "Warnung"); fuelle(np.abs(D - 12) < .5, G, G, A + "Neon"); fuelle(D < 2.4, G, G, A + "Neon")
for m in ((np.abs(X) < .5) | (np.abs(Z) < .5),):
    fuelle(m & (D > 14) & (D < 30) & (np.floor(D) % 4 < 2), G, G, A + "Neon")

# ---------------------------------------------------------------- Wand, Tribüne, Außenmauer
fuelle((D >= 34) & (D < 36), G + 1, G + 5, A + "Wand"); fuelle((D >= 34) & (D < 36), G + 5, G + 5, A + "Warnung"); fuelle((D >= 34) & (D < 35) & (np.floor(W * 12) % 4 == 0), G + 3, G + 3, A + "Neon")
fuelle((D >= 34) & (D < 35), G + 6, G + 16, A + "Schutzfeld")
sektor = np.floor((W + np.pi) / (2 * np.pi) * 16).astype(int); gang = np.abs(((W + np.pi) / (2 * np.pi) * 16) % 1 - .5) > .46
for i in range(10):
    ring = (D >= 36 + 2 * i) & (D < 38 + 2 * i); y = G + 5 + i
    fuelle(ring, G + 1, y, A + "Sitz"); hinten = ring & (D >= 37 + 2 * i) & ~gang
    fuelle(hinten & (sektor % 2 == 0), y + 1, y + 1, A + "Sitz_Blau"); fuelle(hinten & (sektor % 2 == 1), y + 1, y + 1, A + "Sitz_Orange")
fuelle((D >= 56) & (D < 59), G + 1, G + 20, A + "Wand"); fuelle((D >= 56) & (D < 59), G + 20, G + 20, A + "Metall"); fuelle((D >= 58) & (D < 59), G + 18, G + 18, A + "Neon")
fuelle((D >= 58) & (D < 60) & (np.abs(((W + np.pi) / (2 * np.pi) * 24) % 1 - .5) < .12), G + 1, G + 21, A + "Metall"); fuelle((D >= 58) & (D < 59.5), G + 1, G + 2, A + "Warnung")
for i in range(8):               # Flutlichtmasten
    w = math.pi / 8 + i * math.pi / 4; x, z = round(57.5 * math.cos(w)), round(57.5 * math.sin(w))
    box(x - 1, x + 1, G + 1, G + 32, z - 1, z + 1, A + "Metall"); box(x - 2, x + 2, G + 32, G + 35, z - 2, z + 2, A + "Metall")
    box(x - 2, x + 2, G + 33, G + 34, z - 2, z + 2, A + "Strahler")

# ---------------------------------------------------------------- Tore der Roboter im Norden, Osten und Westen
def dreh(seite, quer, weit):     # quer zur Torachse, weit vom Mittelpunkt
    return {"N": (quer, -weit), "O": (weit, quer), "W": (-weit, quer), "S": (quer, weit)}[seite]


def torbox(seite, q1, q2, y1, y2, t1, t2, name):
    (xa, za), (xb, zb) = dreh(seite, q1, t1), dreh(seite, q2, t2); box(xa, xb, y1, y2, za, zb, name)


for s in "NOW":
    torbox(s, -7, 7, G + 1, G + 11, 33, 51, A + "Wand"); torbox(s, -5, 5, G + 1, G + 9, 32, 48, None); torbox(s, -5, 5, G, G, 34, 48, A + "Boden_Dunkel")
    torbox(s, -5, 5, G + 1, G + 9, 49, 49, A + "Tor"); torbox(s, -7, 7, G + 10, G + 11, 33, 33, A + "Warnung")
    for q in (-6, 6):
        torbox(s, q, q, G + 1, G + 9, 33, 33, A + "Neon_Rot")
        for t in range(37, 48, 4):
            torbox(s, q, q, G + 5, G + 5, t, t, A + "Neon_Rot")
    for t in (36, 41, 46):
        torbox(s, -2, 2, G + 10, G + 10, t, t, A + "Neon_Rot")
torbox("N", -9, 9, G + 13, G + 19, 33, 33, A + "Metall"); torbox("N", -8, 8, G + 14, G + 18, 33, 33, A + "Tor")      # Anzeigetafel mit einem Mechgesicht
for x, y in [(-5, 17), (-4, 17), (-5, 16), (-4, 16), (5, 17), (4, 17), (5, 16), (4, 16)] + [(x, 14) for x in range(-3, 4)]:
    torbox("N", x, x, G + y, G + y, 32, 32, A + "Neon")

# ---------------------------------------------------------------- Halle der Spieler im Süden
box(-9, 9, G + 1, G + 11, 33, 56, A + "Wand"); box(-7, 7, G + 1, G + 9, 32, 54, None); box(-7, 7, G, G, 34, 54, A + "Metall"); box(-7, 7, G + 1, G + 9, 55, 55, A + "Wand")
box(-9, 9, G + 10, G + 11, 33, 33, A + "Neon")
for x in (-8, 8):
    box(x, x, G + 1, G + 9, 33, 33, A + "Neon")
    for z in range(37, 54, 4):
        box(x, x, G + 5, G + 5, z, z, A + "Neon")
for z in (38, 44, 50):
    box(-3, 3, G + 10, G + 10, z, z, A + "Strahler")
box(-2, 2, G, G, 36, 54, A + "Boden_Dunkel")
box(-1, 1, G + 1, G + 1, 36, 37, A + "Warnung"); box(0, 0, G + 2, G + 2, 36, 36, A + "Start")       # Startknopf zwischen Halle und Kampffläche
box(-2, 2, G + 1, G + 5, 54, 54, A + "Metall"); box(-1, 1, G + 1, G + 4, 54, 54, A + "Neon"); box(0, 0, G + 2, G + 2, 54, 54, A + "Heimreise")

# ---------------------------------------------------------------- Deckung auf der Kampffläche
for i in range(4):
    w = math.pi / 4 + i * math.pi / 2; x, z = round(21 * math.cos(w)), round(21 * math.sin(w))
    box(x - 1, x + 1, G + 1, G + 6, z - 1, z + 1, A + "Wand"); box(x - 1, x + 1, G + 7, G + 7, z - 1, z + 1, A + "Warnung"); box(x - 1, x + 1, G + 4, G + 4, z - 1, z + 1, A + "Neon")
    w = math.pi / 8 + i * math.pi / 2; x, z = round(27 * math.cos(w)), round(27 * math.sin(w)); box(x, x + 1, G + 1, G + 2, z, z + 1, A + "Metall")

# ---------------------------------------------------------------- Prüfung: Kommt auch der Titan (4 breit, 6 hoch) von jedem Tor überall hin?
fest = B > 0; breit = 2
belegt = fest[G + 1:G + 7].any(0) | ~fest[G]; dick = np.zeros_like(belegt)
for a in range(-breit, breit + 1):
    for b in range(-breit, breit + 1):
        dick |= np.roll(belegt, (a, b), (0, 1))
start = (0 + O, 0 + O); gesehen = {start}; q = deque([start])
while q:
    z, x = q.popleft()
    for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        p = (z + a, x + b)
        if p not in gesehen and 0 <= p[0] < N and 0 <= p[1] < N and not dick[p]:
            gesehen.add(p); q.append(p)
for name, (x, z) in {"Tor Norden": (0, -43), "Tor Osten": (43, 0), "Tor Westen": (-43, 0), "Halle": (0, 48)}.items():
    da = (z + O, x + O) in gesehen; print("ok  " if da else "FEHLT", name); assert da
assert max(math.hypot(x - O, z - O) for z, x in gesehen) < 56, "Die Arena hat ein Loch"
assert not fest[G + 1:G + 4, 48 + O, O].any() and fest[G, 48 + O, O]
B.tofile(ZIEL / "blocks.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "fluid.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "rot.bin")
np.full((N, N), 0xFFC8A05A, np.uint32).tofile(ZIEL / "tint.bin"); (ZIEL / "namen.txt").write_text("\n".join(NAMEN) + "\n")
print(len(NAMEN), "Blockarten, höchster Block", int(np.nonzero(B.any((1, 2)))[0].max()))
