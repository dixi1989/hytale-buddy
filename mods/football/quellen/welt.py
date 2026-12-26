"""Baut das Fußballstadion als Blockdaten und prüft Wege, Tore und Banden.

Aufruf: python3 welt.py AUSGABEORDNER
Ergebnis: blocks.bin (y,z,x), fluid.bin und rot.bin (leer, nur für bild.c), tint.bin (z,x) und namen.txt.
Weltbau.java macht daraus die Weltdateien. x zeigt nach Osten, z nach Süden, Norden ist -z.
Die Maße des Spielfelds stehen auch in Platz.java. Das Tor der Gegner ist im Norden, das eigene im Süden.
"""
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

ZIEL = Path(sys.argv[1]); ZIEL.mkdir(parents=True, exist_ok=True)
N, H, O, G = 256, 160, 128, 80       # Breite, Höhe, Verschiebung, Höhe des Bodenblocks
FX, FZ, TOR, TORHOCH = 20, 30, 3, 3      # halbe Breite und Länge des Spielfelds, halbe Breite und Höhe des Tors
B = np.zeros((H, N, N), np.uint16); NAMEN = ["Empty"]
Z, X = np.mgrid[-O:O, -O:O].astype(np.float32)
A = "HB_Football_"


def nr(name):
    if name not in NAMEN:
        NAMEN.append(name)
    return NAMEN.index(name)


def box(x1, x2, y1, y2, z1, z2, name):
    x1, x2 = sorted((x1, x2)); z1, z2 = sorted((z1, z2))
    B[y1:y2 + 1, z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = nr(A + name) if name else 0


def fuelle(maske, y1, y2, name):
    B[y1:y2 + 1][:, maske] = nr(A + name) if name else 0


def rauschen(groesse, saat):
    r = np.random.default_rng(saat); n = int(N / groesse) + 3; w = r.uniform(0, 2 * np.pi, (n, n)); gx, gz = np.cos(w), np.sin(w)
    u, v = (X + O) / groesse, (Z + O) / groesse; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    s, t = a * a * (3 - 2 * a), b * b * (3 - 2 * b); e = lambda p, q: gx[j + q, i + p] * (a - p) + gz[j + q, i + p] * (b - q)
    return (e(0, 0) * (1 - s) + e(1, 0) * s) * (1 - t) + (e(0, 1) * (1 - s) + e(1, 1) * s) * t


# ---------------------------------------------------------------- Hügelige Wiese mit Bäumen rund um das Stadion
glatt = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
D = np.maximum(np.abs(X) - FX - 1, np.abs(Z) - FZ - 1)       # Abstand zur Bande: 0 = Bande, 1 bis 3 = Laufbahn, danach Tribüne
rand = np.minimum(glatt(127, 108, np.abs(X)), glatt(127, 108, np.abs(Z)))
h = np.round(G + np.maximum(0, rauschen(40, 3) * 26 + rauschen(14, 4) * 4) * glatt(30, 52, D) * rand).astype(int)
Y = np.arange(H)[:, None, None]
B[:] = np.where(Y == 0, nr("Rock_Bedrock"), np.where(Y < h, nr("Rock_Stone"), np.where(Y == h, nr(A + "Wiese"), 0)))
zufall = np.random.default_rng(11); baeume = []
while len(baeume) < 90:
    x, z = zufall.integers(-116, 117, 2); d = D[z + O, x + O]
    if d < 32 or any(math.hypot(x - a, z - b) < 7 for a, b in baeume): continue
    baeume.append((x, z)); u = int(h[z + O, x + O]); hoch = int(zufall.integers(4, 7)); r = zufall.uniform(2.4, 3.4); laub = "Laub" if zufall.random() < .6 else "Laub_Hell"
    for a in range(-4, 5):
        for b in range(-4, 5):
            for c in range(-3, 5):
                if a * a + b * b + (c * 1.15) ** 2 < r * r + zufall.uniform(-1, 1): B[u + hoch + 1 + c, z + b + O, x + a + O] = nr(A + laub)
    box(x, x, u + 1, u + hoch, z, z, "Stamm")

# ---------------------------------------------------------------- Spielfeld: breite Streifen, Linien einen Block breit
innen = D < 23.5
fuelle(innen, G - 2, G, "Beton"); fuelle(innen, G + 1, H - 1, None)
feld = D < 0; fuelle(feld & (np.floor((Z + 33) / 6) % 2 == 0), G, G, "Rasen_Hell"); fuelle(feld & (np.floor((Z + 33) / 6) % 2 == 1), G, G, "Rasen_Dunkel")
fuelle((D >= 0) & (D < 4), G, G, "Laufbahn")
r = np.hypot(X, Z); linie = (np.abs(Z) < .5) | (np.abs(r - 6) < .5) | (r < .9) | ((np.abs(Z) > 29.5) & (np.abs(X) <= TOR))
for s in (-1, 1):
    zz = Z * s; linie |= (zz == 20) & (np.abs(X) <= 10) | (np.abs(X) == 10) & (zz >= 20) | (zz == 23) & (X == 0)
fuelle(feld & linie, G, G, "Linie")

# ---------------------------------------------------------------- Bande und Zaun, mit zwei Toren und einem Eingang im Süden
bande = (D >= 0) & (D < 1); muster = np.floor((X + Z + 300) / 4) % 2 == 0
fuelle(bande & muster, G + 1, G + 1, "Bande_Blau"); fuelle(bande & ~muster, G + 1, G + 1, "Bande_Rot"); fuelle(bande, G + 2, G + 3, "Zaun")
fuelle(bande & (np.abs(Z) > FZ), G + 4, G + 7, "Zaun")
for s in (-1, 1):
    t = s * (FZ + 1)
    box(-TOR, TOR, G, G, t, s * (FZ + 3), "Linie"); box(-TOR - 1, TOR + 1, G + 1, G + TORHOCH + 1, t, s * (FZ + 4), "Netz"); box(-TOR, TOR, G + 1, G + TORHOCH, t, s * (FZ + 3), None)
    for x in (-TOR - 1, TOR + 1): box(x, x, G + 1, G + TORHOCH + 1, t, t, "Pfosten")
    box(-TOR - 1, TOR + 1, G + TORHOCH + 1, G + TORHOCH + 1, t, t, "Pfosten")
EIN = (10, 12)
box(*EIN, G + 1, G + 3, FZ + 1, FZ + 1, None); box(*EIN, G, G, FZ + 1, FZ + 1, "Laufbahn")
for x in (EIN[0] - 1, EIN[1] + 1): box(x, x, G + 1, G + 4, FZ + 1, FZ + 1, "Metall")
box(EIN[0], EIN[1], G + 4, G + 4, FZ + 1, FZ + 1, "Metall")

# ---------------------------------------------------------------- Tribünen mit Sitzen und Zuschauern
STUFEN = 9; plaetze = []
fuelle((D >= 4) & (D < 5), G + 1, G + 2, "Wand")
gang = ((np.abs(X) <= FX) & (np.abs(np.abs(X) - 10) < 1) & (np.abs(Z) > FZ)) | ((np.abs(Z) <= FZ) & (np.abs(np.abs(Z) - 15) < 1) & (np.abs(X) > FX))
for i in range(STUFEN):
    ring = (D >= 5 + 2 * i) & (D < 7 + 2 * i); y = G + 2 + i
    fuelle(ring, G + 1, y, "Beton"); sitz = (D >= 6 + 2 * i) & (D < 7 + 2 * i) & ~gang
    blau = Z > 0; fuelle(sitz & blau, y, y, "Sitz_Blau"); fuelle(sitz & ~blau, y, y, "Sitz_Rot")
    for z, x in np.argwhere(sitz): plaetze.append((int(x) - O, y + 1, int(z) - O))
fuelle((D >= 22) & (D < 23), G + 1, G + 15, "Wand"); fuelle((D >= 22) & (D < 23), G + 13, G + 13, "Sitz_Blau"); fuelle((D >= 22) & (D < 23), G + 15, G + 15, "Metall")
fuelle((D >= 23) & (D < 23.5), G + 1, G + 15, "Metall")

# ---------------------------------------------------------------- Flutlicht in den Ecken
for sx in (-1, 1):
    for sz in (-1, 1):
        x, z = sx * (FX + 20), sz * (FZ + 20); box(x - 1, x + 1, G + 1, G + 30, z - 1, z + 1, "Metall"); box(x - 4, x + 4, G + 30, G + 36, z, z, "Metall"); box(x - 3, x + 3, G + 31, G + 35, z - sz, z - sz, "Flutlicht")

# ---------------------------------------------------------------- Anzeigetafel über der Nordtribüne. Die Ziffern setzt Tafel.java.
box(-13, 13, G + 14, G + 23, -FZ - 21, -FZ - 21, "Metall"); box(-12, 12, G + 15, G + 22, -FZ - 20, -FZ - 20, "Tafel")
for x in (-11, 11): box(x - 1, x + 1, G + 1, G + 14, -FZ - 21, -FZ - 21, "Metall")

for links, farbe in ((-7, "Ziffer_Blau"), (5, "Ziffer_Rot")): box(links, links + 2, G + 17, G + 21, -FZ - 20, -FZ - 20, farbe); box(links + 1, links + 1, G + 18, G + 20, -FZ - 20, -FZ - 20, "Tafel")
for y in (18, 20): box(0, 0, G + y, G + y, -FZ - 20, -FZ - 20, "Ziffer_Weiss")

# ---------------------------------------------------------------- Kabine im Süden, von dort geht es geradeaus aufs Spielfeld
box(8, 20, G + 1, G + 7, FZ + 4, FZ + 23, "Wand"); box(9, 19, G + 1, G + 5, FZ + 4, FZ + 22, None); box(9, 19, G, G, FZ + 4, FZ + 22, "Beton"); box(10, 12, G, G, FZ + 1, FZ + 22, "Laufbahn")
box(8, 20, G + 6, G + 7, FZ + 4, FZ + 4, "Sitz_Blau"); box(9, 19, G + 6, G + 6, FZ + 5, FZ + 22, "Wand")
for z in (FZ + 8, FZ + 14, FZ + 20): box(12, 16, G + 6, G + 6, z, z, "Flutlicht")
for z in range(FZ + 13, FZ + 21): box(19, 19, G + 1, G + 1, z, z, "Sitz_Blau"); box(9, 9, G + 1, G + 1, z, z, "Sitz_Blau")
for st, x in ((1, 14), (2, 16), (3, 18)): box(x, x, G + 1, G + 1, FZ + 7, FZ + 7, "Metall"); box(x, x, G + 2, G + 2, FZ + 7, FZ + 7, f"Start_{st}")
box(12, 16, G + 1, G + 4, FZ + 22, FZ + 22, "Metall"); box(13, 15, G + 1, G + 3, FZ + 22, FZ + 22, "Sitz_Blau"); box(14, 14, G + 2, G + 2, FZ + 22, FZ + 22, "Heimreise")

# ---------------------------------------------------------------- Zuschauer: nicht zu viele, damit es auch auf dem Steam Deck flüssig läuft
fans = 0
for x, y, z in plaetze:
    if 7 <= x <= 21 and z > FZ or abs(x) <= 13 and z < -FZ - 18: continue
    if zufall.random() > .24 or B[y, z + O, x + O] or B[y + 1, z + O, x + O] or not B[y - 1, z + O, x + O]: continue
    blick = ("W" if x > 0 else "O") if abs(x) - FX > abs(z) - FZ else ("N" if z > 0 else "S")
    B[y, z + O, x + O] = nr(f"{A}Fan_{blick}{zufall.integers(1, 4)}"); fans += 1

# ---------------------------------------------------------------- Prüfung: Wege für einen Spieler (2 hoch), Tore offen, Bande sonst dicht
fest = (B > 0) & ~np.isin(B, [i for i, n in enumerate(NAMEN) if "Fan_" in n])
frei = ~fest[G + 1:G + 3].any(0) & fest[G]; start = (49 + O, 14 + O); assert frei[start]
gesehen = {start}; q = deque([start])
while q:
    z, x = q.popleft()
    for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        p = (z + a, x + b)
        if p not in gesehen and 0 <= p[0] < N and 0 <= p[1] < N and frei[p]: gesehen.add(p); q.append(p)
for name, (x, z) in {"Anstoß": (0, 8), "Tor im Norden": (0, -33), "Tor im Süden": (0, 33), "Eingang": (11, 31), "Kabine": (11, 45)}.items():
    da = (z + O, x + O) in gesehen; print("ok  " if da else "FEHLT", name); assert da
assert max(max(abs(x - O) - FX, abs(z - O) - FZ) for z, x in gesehen) < 24, "Das Stadion hat ein Loch"
for z in range(-FZ, FZ + 1): assert fest[G + 1, z + O, FX + 1 + O] and fest[G + 1, z + O, -FX - 1 + O]
for s in (-1, 1): assert [x for x in range(-FX, FX + 1) if not fest[G + 1, s * (FZ + 1) + O, x + O]] == [*range(-TOR, TOR + 1), *(range(EIN[0], EIN[1] + 1) if s > 0 else ())]
assert not fest[G + 1:G + 9, O - FZ:O + FZ + 1, O - FX:O + FX + 1].any(), "Etwas steht auf dem Spielfeld"
for x, y, z in ((14, G + 2, FZ + 7), (14, G + 2, FZ + 22)): assert NAMEN[B[y, z + O, x + O]].endswith(("Start_1", "Heimreise"))
B.tofile(ZIEL / "blocks.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "fluid.bin"); np.zeros(B.shape, np.uint8).tofile(ZIEL / "rot.bin")
np.full((N, N), 0xFF70A44A, np.uint32).tofile(ZIEL / "tint.bin"); (ZIEL / "namen.txt").write_text("\n".join(NAMEN) + "\n")
print(len(NAMEN), "Blockarten,", fans, "Zuschauer, höchster Block", int(np.nonzero(B.any((1, 2)))[0].max()))
