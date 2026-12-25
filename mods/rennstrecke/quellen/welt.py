"""Baut die Rennstrecken-Welt als Blockdaten (Landschaft, Strecke, Villa, Felder).

Aufruf: python3 welt.py AUSGABEORDNER
Ergebnis: blocks.bin, rot.bin, fill.bin, fluid.bin (je y,z,x), tint.bin (z,x) und namen.txt.
Weltbau.java macht daraus die Weltdateien, bild.c zeichnet sie. x zeigt nach Osten, z nach Sueden.
"""
import math
import sys
from pathlib import Path

import numpy as np

ZIEL = Path(sys.argv[1]); ZIEL.mkdir(parents=True, exist_ok=True)
N, H, O = 512, 224, 256          # Breite, Hoehe, Verschiebung (Welt von -256 bis 255)
G = 80                           # Hoehe des Bodenblocks
rng = np.random.default_rng(7)

B = np.zeros((H, N, N), np.uint16); R = np.zeros((H, N, N), np.uint8)
F = np.zeros((H, N, N), np.uint16); W = np.zeros((H, N, N), np.uint8)   # W: 1 = stehendes, 2 = fallendes Wasser
NAMEN = ["Empty"]


def nr(name):
    if name not in NAMEN:
        NAMEN.append(name)
    return NAMEN.index(name)


def box(x1, x2, y1, y2, z1, z2, name, rot=0):
    x1, x2 = sorted((x1, x2)); y1, y2 = sorted((y1, y2)); z1, z2 = sorted((z1, z2))
    s = np.s_[y1:y2 + 1, z1 + O:z2 + O + 1, x1 + O:x2 + O + 1]
    B[s] = nr(name) if name else 0; R[s] = rot; F[s] = 0; W[s] = 0


def setz(x, y, z, name, rot=0):
    box(x, x, y, y, z, z, name, rot)


def luft(x1, x2, y1, y2, z1, z2):
    box(x1, x2, y1, y2, z1, z2, None)


def wasser(x1, x2, y1, y2, z1, z2, art=1):
    luft(x1, x2, y1, y2, z1, z2)
    W[y1:y2 + 1, z1 + O:z2 + O + 1, x1 + O:x2 + O + 1] = art


# Moebel des Spiels, die mehrere Bloecke belegen: belegte Zellen (dx, dy, dz) bei Drehung 0
MOEBEL = {
    "Furniture_Tavern_Table": [(x, 0, z) for x in (0, 1) for z in (0, 1)],
    "Furniture_Village_Bed": [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1, 2)],
    "Furniture_Tavern_Wardrobe": [(x, y, 0) for x in (-1, 0) for y in (0, 1)],
    "Furniture_Village_Counter": [(-1, 0, 0), (0, 0, 0)],
    "Furniture_Tavern_Bench": [(-1, 0, 0), (0, 0, 0)],
}


def moebel(x, y, z, name, rot=0):
    for dx, dy, dz in MOEBEL.get(name, [(0, 0, 0)]):
        for _ in range(rot):
            dx, dz = dz, -dx
        assert B[y + dy, z + dz + O, x + dx + O] == 0, (name, x, y, z, "Platz belegt")
        setz(x + dx, y + dy, z + dz, name, rot)
        F[y + dy, z + dz + O, x + dx + O] = (dx & 31) | (dz & 31) << 5 | (dy & 31) << 10


# ---------------------------------------------------------------- Rechenhilfen
Z, X = np.mgrid[-O:O, -O:O].astype(np.float32)


def glatt(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def rauschen(groesse, saat):
    r = np.random.default_rng(saat); n = int(N / groesse) + 3
    w = r.uniform(0, 2 * np.pi, (n, n)); gx, gz = np.cos(w), np.sin(w)
    u, v = (X + O) / groesse, (Z + O) / groesse; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    s, t = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10)
    e = lambda di, dj: gx[j + dj, i + di] * (a - di) + gz[j + dj, i + di] * (b - dj)
    return (e(0, 0) * (1 - s) + e(1, 0) * s) * (1 - t) + (e(0, 1) * (1 - s) + e(1, 1) * s) * t


def kurve(punkte, zu, schritt=0.6):
    """Glatte Linie durch die Punkte (Catmull-Rom), gleichmaessig abgetastet."""
    p = np.array(punkte, float); n = len(p); aus = []
    for i in range(n if zu else n - 1):
        g = (lambda k: p[k % n]) if zu else (lambda k: p[min(max(k, 0), n - 1)])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        ta, tb, tc, td = np.cumsum([0] + [max(np.linalg.norm(q - r) ** .5, 1e-3) for q, r in ((b, a), (c, b), (d, c))])
        t = np.linspace(tb, tc, 60, endpoint=False)[:, None]
        a1 = (tb - t) / (tb - ta) * a + (t - ta) / (tb - ta) * b; a2 = (tc - t) / (tc - tb) * b + (t - tb) / (tc - tb) * c
        a3 = (td - t) / (td - tc) * c + (t - tc) / (td - tc) * d
        b1 = (tc - t) / (tc - ta) * a1 + (t - ta) / (tc - ta) * a2; b2 = (td - t) / (td - tb) * a2 + (t - tb) / (td - tb) * a3
        aus.append((tc - t) / (tc - tb) * b1 + (t - tb) / (tc - tb) * b2)
    q = np.concatenate(aus + ([aus[0][:1]] if zu else [p[-1:]]))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    m = np.arange(0, s[-1], schritt); return np.stack([np.interp(m, s, q[:, k]) for k in (0, 1)], 1)


def abstand(linie):
    """Abstand jedes Feldes zur Linie und Nummer des naechsten Linienpunkts."""
    d = np.full((N, N), 1e9, np.float32); k = np.zeros((N, N), np.int32)
    for i in range(0, len(linie), 1):
        x, z = linie[i]; a, b = max(int(x) + O - 45, 0), max(int(z) + O - 45, 0); s = np.s_[b:b + 90, a:a + 90]
        e = (X[s] - x) ** 2 + (Z[s] - z) ** 2; m = e < d[s]; d[s][m] = e[m]; k[s][m] = i
    return np.sqrt(d), k


# ---------------------------------------------------------------- Rennstrecke
START = -20
STRECKE = kurve([(-150, -30), (-60, -30), (30, -30), (78, -20), (99, 16), (84, 50), (48, 57), (16, 78), (22, 108), (56, 122),
                 (94, 140), (92, 184), (45, 203), (-15, 190), (-42, 150), (-34, 100), (-62, 66), (-103, 84), (-112, 130),
                 (-140, 172), (-188, 178), (-218, 140), (-198, 100), (-184, 62), (-204, 22), (-194, -17)], True)
SD, SK = abstand(STRECKE)
v1 = np.roll(STRECKE, -8, 0) - STRECKE; v2 = STRECKE - np.roll(STRECKE, 8, 0)
wink = np.arctan2(v2[:, 0] * v1[:, 1] - v2[:, 1] * v1[:, 0], (v1 * v2).sum(1)); KRUEMM = np.convolve(np.r_[wink, wink, wink], np.ones(17) / 17, "same")[len(wink):2 * len(wink)] / (8 * .6)
if __name__ == "__main__":
    print("Runde", round(len(STRECKE) * .6), "Bloecke, engster Radius", round(1 / np.abs(KRUEMM).max(), 1))
BREIT = 7.0

# ---------------------------------------------------------------- Gelaende
hoch = np.full((N, N), float(G), np.float32)
ez = glatt(-100, -150, Z) * glatt(-250, -205, Z); ex = glatt(-250, -190, X) * glatt(250, 195, X)
grat = 1 - np.abs(rauschen(74, 1)) * 2.1; fein = rauschen(26, 2) + .5 * rauschen(12, 3)
berg = ez * ex * (30 + 62 * np.clip(grat, 0, 1) ** 1.5 + 18 * rauschen(46, 4) + 13 * fein)
hoch += np.maximum(berg, 0)
FLUSS = kurve([(-222, -78), (-170, -90), (-120, -93), (-60, -76), (10, -93), (70, -76), (120, -93), (160, -82), (190, -74)], False)
FD, _ = abstand(FLUSS)
SEEN = [(-222, -76, 20, 15), (188, -74, 34, 19)]
FAELLE = [(-120, -119, G + 52, 3), (10, -123, G + 74, 4), (120, -119, G + 44, 3)]
for x0, zc, oben, halb in FAELLE:
    r = np.hypot(X - x0, (Z - zc) * 1.0)
    sued = Z > zc
    hoch = np.where(sued & (r < 40), np.minimum(hoch, G + np.maximum(0, r - 15) * 2.4), hoch)
    dx = np.abs(X - x0)
    felsen = oben + 5 + 5 * rauschen(9, x0 + 500) - np.maximum(0, dx - 11) * 2.2 - np.maximum(0, zc - 24 - Z) * 1.6
    hoch = np.where(~sued, np.maximum(hoch, np.maximum(felsen, G)), hoch)
    rinne = ~sued & (dx <= halb) & (Z > zc - 20)
    hoch = np.where(rinne, oben - 1, hoch)
    hoch = np.where(~sued & (np.hypot(dx, Z - (zc - 20)) < halb + 3.5), oben - 1 - (np.hypot(dx, Z - (zc - 20)) < halb + 1.5), hoch)
    rand = ~sued & ~rinne & (hoch < oben + 1) & (dx <= halb + 6) & (Z > zc - 28) & (np.hypot(dx, Z - (zc - 20)) >= halb + 3.5)
    hoch = np.where(rand, oben + 1 + (rauschen(5, 77) > 0), hoch)
huegel = np.maximum(rauschen(60, 5) * 13 + 2 * rauschen(20, 6), 0) * glatt(24, 60, SD) * glatt(-62, -40, Z) * glatt(250, 215, np.abs(X)) * glatt(250, 215, np.abs(Z))
OSTEN = glatt(108, 122, X)       # hier bleiben Villa und Felder eben
hoch += np.where(Z > -62, huegel * (1 - OSTEN), 0)
SOHLE = np.full((N, N), 99.0, np.float32)
SOHLE = np.minimum(SOHLE, (FD - 4.5 - 1.2 * rauschen(14, 8)) * .8)
for x0, z0, a, b in SEEN:
    SOHLE = np.minimum(SOHLE, (np.hypot((X - x0) / a, (Z - z0) / b) - 1) * 9 + 2 * rauschen(16, 9))
for x0, zc, _, halb in FAELLE:
    SOHLE = np.minimum(SOHLE, np.where(Z <= zc, 99, (np.hypot((X - x0) / 12, (Z - zc - 8) / 9) - 1) * 7))
nass = SOHLE < 0
hoch = np.where(nass, G - 1 - np.clip(-SOHLE, 1, 5), hoch)
ufer = (SOHLE >= 0) & (SOHLE < 2.2) & (Z > -118)
hoch = np.where(ufer, G, hoch)
hoch = np.where((SOHLE >= 0) & (SOHLE < 5) & (Z > -110), np.minimum(hoch, G + (SOHLE - 2)), hoch)
hoch[:, :4] = hoch[:, -4:] = G; hoch[:4] = hoch[-4:] = G
h = np.clip(np.round(hoch), 60, H - 25).astype(int)

p = np.pad(h, 1, mode="edge")
steil = np.max([np.abs(p[1:-1, 1:-1] - q) for q in (p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:])], 0)
Y = np.arange(H)[:, None, None]
B[:] = np.where(Y == 0, nr("Rock_Bedrock"), np.where(Y <= h - 4, nr("Rock_Stone"), np.where(Y < h, nr("Soil_Dirt"), 0)))
schnee = G + 78 + 9 * rauschen(20, 10)
fels = (steil >= 3) | ((h > G + 48 + 10 * rauschen(18, 11)))
oberste = np.where(fels, nr("Rock_Stone"), nr("Soil_Grass"))
oberste = np.where(fels & (rauschen(7, 12) > .28), nr("Rock_Stone_Mossy"), oberste)
oberste = np.where((h > schnee) & (steil < 5), nr("Soil_Snow"), oberste)
oberste = np.where(nass, np.where(rauschen(9, 13) > .1, nr("Soil_Gravel"), nr("Soil_Sand")), oberste)
oberste = np.where(ufer & (rauschen(16, 14) > -.12), nr("Soil_Sand"), oberste)
zi, xi = np.mgrid[0:N, 0:N]
B[h, zi, xi] = oberste
band = nr("Rock_Slate")
for t in range(1, 5):            # Felswaende statt Erde an steilen Stellen
    B[h - t, zi, xi] = np.where(fels, nr("Rock_Stone"), B[h - t, zi, xi])
lage = ((Y + np.round(4 * rauschen(40, 15))) % 17 < 2) & (B == nr("Rock_Stone")) & (Y > G)
B[lage] = band
W[:] = np.where(nass & (Y > h) & (Y <= G - 1), 1, 0)
for x0, zc, oben, halb in FAELLE:  # Bach oben, fallendes Wasser vorn
    m = (Z <= zc) & (Z > zc - 28) & (h < oben) & (np.abs(X - x0) <= halb + 4)
    W[:] = np.where(m & (Y > h) & (Y <= oben), 1, W)
    box(x0 - halb, x0 + halb, G - 5, oben - 1, zc - 1, zc, "Rock_Stone")
    wasser(x0 - halb, x0 + halb, G, oben, zc + 1, zc + 1, 2)
    wasser(x0 - halb, x0 + halb, G - 4, G - 1, zc + 1, zc + 1, 1)
# Schatzhoehle hinter dem mittleren Wasserfall
x0, zc, oben, halb = FAELLE[1]
luft(x0 - 2, x0 + 2, G, G + 3, zc - 4, zc)
luft(x0 - 5, x0 + 5, G, G + 4, zc - 13, zc - 5)
box(x0 - 5, x0 + 5, G - 1, G - 1, zc - 13, zc, "Rock_Marble_Brick")
for x, z in ((-4, -12), (-3, -12), (-4, -11), (4, -12), (3, -12), (4, -10)):
    setz(x0 + x, G, zc + z, "Rock_Gold_Brick")
setz(x0 - 4, G + 1, zc - 12, "Rock_Gold_Brick")
for x, z in ((-5, -8), (5, -8), (0, -13)):
    setz(x0 + x, G, zc + z, "HB_Leuchte")

# ---------------------------------------------------------------- Strecke auf den Boden legen
FREI = np.zeros((N, N), bool)    # hier wachsen keine Baeume und Blumen


def boden(maske, name, tief=1):
    for t in range(tief):
        B[G - t][maske] = nr(name)
    B[G + 1:][:, maske] = 0; W[G - tief + 1:][:, maske] = 0; FREI[maske] = True


ks = KRUEMM[SK]; seite = np.sign((X - STRECKE[SK][..., 0]) * -(np.roll(STRECKE, -1, 0) - STRECKE)[SK][..., 1] + (Z - STRECKE[SK][..., 1]) * (np.roll(STRECKE, -1, 0) - STRECKE)[SK][..., 0])
aussen = seite * ks < 0
boden(SD < BREIT + 12, "Soil_Grass")
kies = (SD >= BREIT + 1.2) & (SD < BREIT + 7.5) & aussen & (np.abs(ks) > .022)
boden(kies, "Soil_Gravel")
boden(SD < BREIT, "HB_Asphalt")
rand = (SD >= BREIT) & (SD < BREIT + 1.3)
rot = (SK // 7) % 2 == 0
boden(rand & rot, "HB_Randstein_Rot"); boden(rand & ~rot, "HB_Randstein_Weiss")
boden((SD < .55) & ((SK // 8) % 3 == 0), "HB_Asphalt_Weiss")
reifen = (SD >= BREIT + 8) & (SD < BREIT + 9.1) & aussen & (np.abs(ks) > .03)
B[G + 1][reifen] = np.where((SK[reifen] // 9) % 3 == 0, nr("HB_Reifen_Rot"), nr("HB_Reifen"))
FREI |= SD < BREIT + 12


def weg(punkte, breit, name):
    d, _ = abstand(kurve(punkte, False)); m = (d < breit) & (SD > BREIT + 1.3 if name != "HB_Asphalt" else SD > BREIT - .5)
    boden(m & ~nass, name); return d


# Start und Ziel, Boxen, Tribuene, Startbogen
for x in range(START - 1, START + 2):
    for z in range(-36, -23):
        setz(x, G, z, "HB_Ziel")
for i in range(6):               # Startplaetze
    x = START - 6 - i * 7; z = -34 if i % 2 else -28
    box(x, x, G, G, z, z + 3, "HB_Asphalt_Weiss")
for z in (-39, -21):
    box(START, START + 1, G + 1, G + 8, z, z, "HB_Metall")
box(START, START + 1, G + 8, G + 10, -39, -21, "HB_Ziel")
box(START, START + 1, G + 11, G + 11, -39, -21, "HB_Randstein_Rot")
for z in range(-37, -22, 3):
    box(START - 1, START - 1, G + 7, G + 7, z, z, "HB_Leuchte")
PLATZ = (X >= -92) & (X <= 34) & (Z >= -21.7) & (Z <= 2)
boden(PLATZ, "HB_Asphalt")
box(-84, 26, G + 1, G + 1, -21, -21, "HB_Randstein_Weiss")   # Boxenmauer mit Ein- und Ausfahrt
for x in range(-84, 27, 4):
    box(x, x + 1, G + 1, G + 1, -21, -21, "HB_Randstein_Rot")
for i in range(5):               # fuenf Boxengaragen
    a = -72 + i * 13; farbe = ["Red", "Blue", "Yellow", "Green", "Orange"][i]
    box(a, a + 12, G + 1, G + 6, -9, 2, "HB_Putz"); luft(a + 1, a + 11, G + 1, G + 5, -9, 1)
    box(a, a + 12, G + 6, G + 6, -10, -10, f"Cloth_Block_Wool_{farbe}"); box(a, a + 12, G + 5, G + 5, -9, -9, f"Cloth_Block_Wool_{farbe}")
    box(a + 1, a + 11, G, G, -8, 1, "Rock_Stone_Brick_Smooth"); box(a + 3, a + 9, G + 6, G + 6, -4, -4, "HB_Leuchte")
    box(a + 1, a + 1, G + 1, G + 2, 0, 1, "HB_Reifen"); box(a + 11, a + 11, G + 1, G + 1, -1, 1, "HB_Reifen_Rot")
    box(a + 4, a + 8, G + 3, G + 4, 2, 2, "HB_Glas")
box(-72, -7, G + 7, G + 7, -9, 2, "HB_Putz")
# Tribuene gegenueber
for i in range(7):
    box(-62, 22, G + 1, G + 1 + i, -44 - 2 * i, -45 - 2 * i, "HB_Putz")
    for x in range(-61, 22):
        if (x + 61) % 14 not in (0, 13):
            setz(x, G + 2 + i, -45 - 2 * i, "Wood_Redwood_Stairs" if i % 2 else "Wood_Lightwood_Stairs", 0)
    for x in range(-62, 23):
        if (x + 61) % 14 in (0, 13) and i < 6:
            setz(x, G + 2 + i, -45 - 2 * i, "Rock_Stone_Brick_Stairs", 0)
FREI |= (X >= -66) & (X <= 26) & (Z >= -62) & (Z <= -38)
for x in range(-62, 23, 14):
    box(x, x, G + 1, G + 13, -59, -59, "HB_Metall")
box(-63, 23, G + 14, G + 14, -60, -46, "HB_Putz"); box(-63, 23, G + 14, G + 14, -46, -46, "HB_Randstein_Rot")
# Tor nach Hause
box(-37, -33, G, G, -17, -13, "Rock_Marble_Brick")
box(-37, -37, G + 1, G + 4, -15, -15, "Rock_Marble_Brick"); box(-33, -33, G + 1, G + 4, -15, -15, "Rock_Marble_Brick")
box(-37, -33, G + 5, G + 5, -15, -15, "Rock_Marble_Brick"); setz(-35, G + 1, -15, "HB_Heimreise"); setz(-35, G + 5, -15, "HB_Leuchte")

# ---------------------------------------------------------------- Wege
weg([(92, 33), (112, 32), (135, 29), (160, 29)], 3.6, "HB_Asphalt")
weg([(131, 29), (127, 45), (128, 70), (134, 92)], 3.2, "Soil_Pathway")
weg([(38, -46), (40, -62), (34, -80), (26, -97), (18, -107)], 2.4, "Soil_Pathway")
for k, (x, z) in enumerate(kurve([(40, -62), (34, -80), (26, -97), (18, -107)], False, .4)):   # Holzbruecke
    for a in range(-2, 3):
        px, pz = int(round(x + a)), int(round(z)); q = (pz + O, px + O)
        if nass[q]:
            setz(px, G, pz, "Wood_Hardwood_Planks"); luft(px, px, G + 1, G + 3, pz, pz)
            if abs(a) == 2 and B[G + 1][q] == 0:
                setz(px, G + 1, pz, "Wood_Hardwood_Fence")

# ---------------------------------------------------------------- Villa
P, L, D, GL = "HB_Putz", "Wood_Lightwood_Planks", "Wood_Hardwood_Planks", "HB_Glas"
boden((X >= 128) & (X <= 226) & (Z >= -40) & (Z <= 62) & (SOHLE > 3), "Soil_Grass"); FREI |= (X >= 131) & (X <= 196) & (Z >= -8) & (Z <= 40)
boden((X >= 130) & (X <= 162) & (Z >= 26) & (Z <= 32), "HB_Asphalt")
box(130, 159, G, G, -4, 25, L); box(130, 159, G, G, 25, 25, "Rock_Marble_Brick_Smooth"); box(130, 130, G, G, -4, 25, "Rock_Marble_Brick_Smooth"); box(130, 159, G, G, -4, -4, "Rock_Marble_Brick_Smooth")
# Pool: tiefe Seite im Norden, flache Seite mit Stufen im Sueden
box(135, 150, G - 5, G, -1, 21, "HB_Pool"); wasser(136, 149, G - 4, G, 0, 12); wasser(136, 149, G - 2, G, 13, 20)
box(136, 149, G - 5, G - 3, 13, 20, "HB_Pool"); W[G - 5:G - 2, 13 + O:21 + O, 136 + O:150 + O] = 0
for i in range(3):
    box(140, 145, G - 2, G - 1 - i, 20 - i, 20 - i, "HB_Pool"); W[G - 2:G - i, 20 - i + O, 140 + O:146 + O] = 0
for x, z in ((136, 4), (149, 4), (136, 12), (149, 12)):
    setz(x, G - 3, z, "HB_Leuchte")
box(142, 143, G + 1, G + 1, -3, -2, P); box(142, 143, G + 2, G + 2, -2, 2, L)     # Sprungbrett
for z in (1, 6, 11, 16):          # Liegen mit Sonnenschirmen
    box(131, 131, G + 1, G + 1, z, z + 1, "Cloth_Block_Wool_White"); box(132, 133, G + 1, G + 1, z, z + 1, "Wood_Lightwood_Planks_Half")
    farbe = "Cloth_Block_Wool_Red" if z % 2 else "Cloth_Block_Wool_Blue"
    box(131, 131, G + 1, G + 3, z + 2, z + 2, "Wood_Hardwood_Fence"); box(130, 132, G + 4, G + 4, z + 1, z + 3, farbe); setz(131, G + 5, z + 2, "Cloth_Block_Wool_White")

VX1, VX2, VZ1, VZ2 = 160, 187, 0, 33


def geschoss(y, x1, x2, z1, z2, west_glas=True):
    """Aussenwaende eines Stockwerks: Boden y, Raum y+1 bis y+5."""
    box(x1, x2, y + 1, y + 5, z1, z2, P); luft(x1 + 1, x2 - 1, y + 1, y + 5, z1 + 1, z2 - 1)
    for z in range(z1 + 1, z2):
        if (z - z1) % 6:
            box(x1, x1, y + 1, y + 5, z, z, GL)
            box(x2, x2, y + 2, y + 4, z, z, GL)
    for x in range(x1 + 1, x2):
        if (x - x1) % 7 > 1:
            box(x, x, y + 2, y + 4, z1, z1, GL); box(x, x, y + 2, y + 4, z2, z2, GL)


def decke(y, x1, x2, z1, z2, innen=L):
    box(x1, x2, y, y, z1, z2, P)
    if innen:
        box(x1 + 1, x2 - 1, y, y, z1 + 1, z2 - 1, innen)


def lampen(y, x1, x2, z1, z2, abstand=6):
    for x in range(x1, x2 + 1, abstand):
        for z in range(z1, z2 + 1, abstand):
            if B[y, z + O, x + O]:
                setz(x, y, z, "HB_Leuchte")


def treppe(x, y, z1, z2, richtung):
    """Sechs Stufen hoch: richtung +1 nach Osten, -1 nach Westen."""
    for i in range(6):
        box(x + i * richtung, x + i * richtung, y + 1, y + 1 + i, z1, z2, P)
        box(x + i * richtung, x + i * richtung, y + 1 + i, y + 1 + i, z1, z2, "Rock_Marble_Brick_Stairs", 3 if richtung > 0 else 1)
        luft(x + i * richtung, x + i * richtung, y + 2 + i, y + 5 + i, z1, z2)


F0, F1, F2, F3 = G, G + 6, G + 12, G + 18
box(VX1, VX2, G - 1, G, VZ1, VZ2, "Rock_Marble_Brick_Smooth")
geschoss(F0, VX1, VX2, VZ1, VZ2)
decke(F1, VX1 - 3, VX2, VZ1 - 1, VZ2 + 1); geschoss(F1, VX1 + 5, VX2, VZ1, VZ2)
decke(F2, VX1 + 3, VX2, VZ1 - 1, VZ2 + 1); geschoss(F2, VX1 + 10, VX2, VZ1, VZ1 + 21)
decke(F3, VX1 + 8, VX2 + 1, VZ1 - 1, VZ1 + 22, None)
# Innenwaende Erdgeschoss: Garage im Sueden
box(161, 186, F0 + 1, F0 + 5, 23, 23, P); luft(178, 180, F0 + 1, F0 + 3, 23, 23)
luft(160, 160, F0 + 1, F0 + 4, 26, 32); box(161, 186, F0, F0, 24, 32, "HB_Asphalt"); box(160, 160, F0, F0, 26, 32, "HB_Asphalt")
box(184, 186, F0 + 1, F0 + 2, 31, 32, "HB_Reifen"); setz(183, F0 + 1, 32, "HB_Reifen_Rot")
luft(160, 160, F0 + 1, F0 + 3, 9, 10); luft(160, 160, F0 + 1, F0 + 3, 14, 15)   # Terrassentueren
luft(187, 187, F0 + 1, F0 + 3, 15, 16); setz(188, F0, 15, "Rock_Marble_Brick_Smooth"); setz(188, F0, 16, "Rock_Marble_Brick_Smooth")
# Treppen und Oeffnungen
treppe(174, F0, 2, 4, 1); treppe(185, F1, 6, 8, -1); treppe(181, F2, 2, 4, 1)
box(174, 179, F1 + 1, F1 + 1, 5, 5, GL); box(173, 173, F1 + 1, F1 + 1, 1, 5, GL)
box(180, 186, F2 + 1, F2 + 1, 9, 9, GL); box(180, 186, F2 + 1, F2 + 1, 5, 5, GL)
box(181, 187, F3 + 1, F3 + 1, 1, 1, GL); box(180, 180, F3 + 1, F3 + 1, 1, 5, GL); box(181, 186, F3 + 1, F3 + 1, 5, 5, GL); box(188, 188, F3 + 1, F3 + 1, 0, 6, GL)
# Gelaender: Balkon, Dachterrasse, Dach
box(157, 157, F1 + 1, F1 + 1, -1, 34, GL); box(157, 164, F1 + 1, F1 + 1, -1, -1, GL); box(157, 164, F1 + 1, F1 + 1, 34, 34, GL)
box(163, 163, F2 + 1, F2 + 1, -1, 34, GL); box(163, 187, F2 + 1, F2 + 1, 34, 34, GL); box(187, 187, F2 + 1, F2 + 1, 22, 34, GL); box(163, 169, F2 + 1, F2 + 1, -1, -1, GL)
box(168, 168, F3 + 1, F3 + 1, -1, 22, GL); box(168, 188, F3 + 1, F3 + 1, 22, 22, GL); box(168, 188, F3 + 1, F3 + 1, -1, -1, GL); box(188, 188, F3 + 1, F3 + 1, 7, 22, GL)
luft(165, 165, F1 + 1, F1 + 3, 9, 10); luft(165, 165, F1 + 1, F1 + 3, 26, 27); luft(170, 170, F2 + 1, F2 + 3, 9, 10); luft(178, 179, F2 + 1, F2 + 3, 21, 21)
for z in (-1, 11, 22, 34):        # Saeulen unter dem Balkon
    box(157, 157, F0 + 1, F0 + 5, z, z, P)
for x in range(170, 187):         # Landeplatz auf dem Dach
    for z in range(8, 21):
        d = math.hypot(x - 178, z - 14)
        if 4.6 <= d < 5.7:
            setz(x, F3, z, "HB_Randstein_Rot")
for x, z in [(176, z) for z in range(12, 17)] + [(180, z) for z in range(12, 17)] + [(177, 14), (178, 14), (179, 14)]:
    setz(x, F3, z, "HB_Randstein_Rot")
# Obergeschoss: drei Zimmer und Bad
box(166, 186, F1 + 1, F1 + 5, 11, 11, P); luft(169, 170, F1 + 1, F1 + 3, 11, 11); luft(182, 183, F1 + 1, F1 + 3, 11, 11)
box(176, 176, F1 + 1, F1 + 5, 12, 32, P); luft(176, 176, F1 + 1, F1 + 3, 17, 18)
box(166, 175, F1 + 1, F1 + 5, 22, 22, P); luft(173, 174, F1 + 1, F1 + 3, 22, 22); box(177, 186, F1 + 1, F1 + 5, 22, 22, P); luft(178, 179, F1 + 1, F1 + 3, 22, 22)
box(177, 186, F1, F1, 23, 32, "Rock_Marble_Brick_Smooth"); box(182, 185, F1 + 1, F1 + 1, 28, 31, "HB_Pool"); wasser(183, 184, F1 + 1, F1 + 1, 29, 30)
lampen(F1, 163, 185, 3, 21); lampen(F1, 163, 185, 28, 28, 4); lampen(F2, 168, 185, 3, 9); lampen(F2, 169, 185, 15, 31, 7); lampen(F3, 173, 185, 9, 19, 5)
for x in (161, 167, 173):
    setz(x - 2, F1, 30, "HB_Leuchte")
# Moebel Erdgeschoss: Sofaecke, Esstisch, Kueche
box(163, 169, F0, F0, 3, 8, "Cloth_Block_Wool_White"); box(163, 169, F0 + 1, F0 + 1, 2, 2, "Cloth_Block_Wool_Red"); box(163, 169, F0 + 1, F0 + 1, 3, 3, "Wood_Redwood_Stairs", 0)
moebel(165, F0 + 1, 6, "Furniture_Tavern_Table")
box(171, 171, F0 + 1, F0 + 4, 1, 8, D); box(170, 170, F0 + 2, F0 + 3, 4, 7, "HB_Bildschirm"); setz(170, F0 + 1, 5, D); setz(170, F0 + 1, 6, D)
for x in (166, 168, 170):
    moebel(x, F0 + 1, 16, "Furniture_Tavern_Table"); moebel(x, F0 + 1, 15, "Furniture_Tavern_Chair", 0); moebel(x + 1, F0 + 1, 15, "Furniture_Tavern_Chair", 0)
    moebel(x, F0 + 1, 18, "Furniture_Tavern_Chair", 2); moebel(x + 1, F0 + 1, 18, "Furniture_Tavern_Chair", 2)
box(186, 186, F0 + 1, F0 + 1, 17, 22, D); box(182, 185, F0 + 1, F0 + 1, 22, 22, D); box(181, 181, F0 + 1, F0 + 1, 17, 19, P)
for z in (18, 20):
    setz(186, F0 + 2, z, "Furniture_Tavern_Planter")
for x, z in ((162, 21), (162, 12), (172, 21)):
    setz(x, F0 + 1, z, "Furniture_Tavern_Planter")
# Zimmer
moebel(167, F1 + 1, 14, "Furniture_Village_Bed", 0); moebel(171, F1 + 1, 14, "Furniture_Village_Bed", 0); moebel(175, F1 + 1, 20, "Furniture_Village_Bookcase", 3); moebel(175, F1 + 1, 21, "Furniture_Village_Bookcase", 3)
box(167, 172, F1, F1, 17, 20, "Cloth_Block_Wool_Blue")
moebel(180, F1 + 1, 14, "Furniture_Village_Bed", 0); moebel(184, F1 + 1, 14, "Furniture_Village_Bed", 0); box(180, 185, F1, F1, 17, 20, "Cloth_Block_Wool_Red"); moebel(186, F1 + 1, 21, "Furniture_Village_Bookcase", 3)
moebel(168, F1 + 1, 29, "Furniture_Village_Bed", 0); box(167, 172, F1, F1, 25, 28, "Cloth_Block_Wool_White"); moebel(175, F1 + 1, 29, "Furniture_Village_Bookcase", 3)
# Penthouse
moebel(172, F2 + 1, 14, "Furniture_Village_Bed", 1); box(172, 178, F2, F2, 12, 17, "Cloth_Block_Wool_White")
moebel(183, F2 + 1, 15, "Furniture_Tavern_Table"); moebel(182, F2 + 1, 15, "Furniture_Tavern_Chair", 1); moebel(182, F2 + 1, 16, "Furniture_Tavern_Chair", 1)
box(166, 166, F2 + 1, F2 + 1, 25, 31, "Cloth_Block_Wool_Blue"); box(167, 168, F2 + 1, F2 + 1, 25, 31, "Wood_Lightwood_Planks_Half")
moebel(174, F2 + 1, 27, "Furniture_Tavern_Table"); moebel(173, F2 + 1, 27, "Furniture_Tavern_Chair", 1); moebel(176, F2 + 1, 28, "Furniture_Tavern_Chair", 3)
for x, z in ((186, 24), (186, 33), (164, 33), (164, 0)):
    setz(x, F2 + 1, z, "Furniture_Tavern_Planter")
for z in (3, 18, 31):
    setz(159, F1 + 1, z, "Furniture_Tavern_Planter")


# ---------------------------------------------------------------- Pflanzen
def oben(x, z):
    s = B[:, z + O, x + O]; return int(np.nonzero(s)[0].max())


def blatt(x, y, z, name):
    if 0 < y < H and abs(x) < O - 2 and abs(z) < O - 2 and B[y, z + O, x + O] == 0:
        setz(x, y, z, name)


def palme(x, z, hoehe, saat):
    r = np.random.default_rng(saat); y = oben(x, z); neig = r.uniform(-.28, .28, 2); px, pz = float(x), float(z)
    FREI[z + O - 1:z + O + 2, x + O - 1:x + O + 2] = True
    for i in range(1, hoehe + 1):
        nx, nz = px + neig[0] * i / hoehe, pz + neig[1] * i / hoehe
        if round(nx) != round(px) or round(nz) != round(pz):
            setz(round(nx), y + i - 1, round(nz), "Wood_Palm_Trunk")
        px, pz = nx, nz; setz(round(px), y + i, round(pz), "Wood_Palm_Trunk")
    cx, cz, t = round(px), round(pz), y + hoehe
    blatt(cx, t + 1, cz, "Plant_Leaves_Palm")
    for a in range(8):
        w = a * math.pi / 4 + saat
        for s, dy in ((1, 1), (2, 1), (3, 0), (4, -1), (5, -2)):
            if s < 5 or a % 2:
                blatt(round(cx + math.cos(w) * s), t + dy, round(cz + math.sin(w) * s), "Plant_Leaves_Palm")


def baum(x, z, hoehe, saat):
    r = np.random.default_rng(saat); y = oben(x, z); box(x, x, y + 1, y + hoehe, z, z, "Wood_Oak_Trunk"); k = r.uniform(2.6, 3.6)
    for dx in range(-4, 5):
        for dy in range(-3, 4):
            for dz in range(-4, 5):
                if (dx * dx + dz * dz) / k ** 2 + dy * dy / (k * .8) ** 2 + r.uniform(-.15, .2) < 1:
                    blatt(x + dx, y + hoehe + dy, z + dz, "Plant_Leaves_Oak")


def tanne(x, z, hoehe, saat):
    y = oben(x, z); box(x, x, y + 1, y + hoehe - 1, z, z, "Wood_Fir_Trunk")
    for i in range(2, hoehe + 2):
        rad = min((hoehe + 1 - i) * .36, 3.4) * (1 if i % 2 else .62) + .25
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if math.hypot(dx, dz) <= rad:
                    blatt(x + dx, y + i, z + dz, "Plant_Leaves_Fir")


for i, (x, z, a) in enumerate([(132, -7, 9), (140, -8, 11), (149, -7, 9), (156, -8, 10), (127, 2, 10), (126, 11, 9), (127, 20, 11), (156, 22, 8), (155, 0, 8), (130, 37, 10), (140, 36, 9), (150, 37, 11),
                               (160, 38, 9), (193, 2, 10), (195, 14, 9), (193, 26, 11), (170, -9, 9), (182, -10, 11), (172, 39, 10), (184, 38, 9),
                               (158, -52, 9), (170, -48, 11), (184, -47, 9), (198, -49, 10), (212, -52, 11), (-205, -56, 9), (-226, -55, 10), (-216, -58, 11)]):
    palme(x, z, a, 100 + i)
# Hecke um den Garten
for x in range(131, 200):
    for z in (-14, 43):
        if x % 23 not in (0, 1, 2):
            box(x, x, G + 1, G + 2, z, z, "Plant_Leaves_Oak")
for z in range(-14, 44):
    if abs(z - 15) > 2:
        box(200, 200, G + 1, G + 2, z, z, "Plant_Leaves_Oak")
FREI |= (X >= 122) & (X <= 202) & (Z >= -16) & (Z <= 45)

# ---------------------------------------------------------------- Felder
FX1, FX2, FZ1, FZ2 = 124, 236, 92, 232
boden((X >= FX1 - 3) & (X <= FX2 + 3) & (Z >= FZ1 - 3) & (Z <= FZ2 + 3), "Soil_Grass")
boden((X >= FX1) & (X <= FX2) & (Z >= FZ1) & (Z <= FZ2) & ((np.abs(X - 180) < 4) | (np.abs(Z - 162) < 4)), "Soil_Pathway")
for x1, x2 in ((128, 173), (187, 232)):
    for z1, z2 in ((96, 155), (169, 228)):
        if (x1, z1) != (187, 96):         # ein Viertel bleibt Wiese fuer Tiere oder eigene Ideen
            box(x1, x2, G, G, z1, z2, "Soil_Dirt")
            wasser((x1 + x2) // 2, (x1 + x2) // 2 + 1, G, G, z1 + 1, z2 - 1)
for x in range(FX1, FX2 + 1):
    for z in (FZ1, FZ2):
        if not (abs(x - 180) < 4 or (z == FZ1 and 130 <= x <= 138)):
            setz(x, G + 1, z, "Wood_Hardwood_Fence")
for z in range(FZ1, FZ2 + 1):
    for x in (FX1, FX2):
        if abs(z - 162) >= 4:
            setz(x, G + 1, z, "Wood_Hardwood_Fence")
weg([(128, 70), (134, 82), (134, 98)], 3.2, "Soil_Pathway"); weg([(134, 86), (160, 88), (180, 88), (180, 96)], 3.2, "Soil_Pathway")
# Scheune fuer den Traktor
sx1, sx2, sz1, sz2 = 200, 222, 64, 82
boden((X >= sx1 - 2) & (X <= sx2 + 2) & (Z >= sz1 - 2) & (Z <= sz2 + 2), "Soil_Pathway"); weg([(180, 88), (196, 87), (211, 84)], 3.2, "Soil_Pathway")
box(sx1, sx2, G + 1, G + 6, sz1, sz2, "Wood_Redwood_Planks"); luft(sx1 + 1, sx2 - 1, G + 1, G + 6, sz1 + 1, sz2 - 1); luft(206, 216, G + 1, G + 5, sz2, sz2)
box(205, 205, G + 1, G + 6, sz2, sz2, P); box(217, 217, G + 1, G + 6, sz2, sz2, P); box(205, 217, G + 6, G + 6, sz2, sz2, P)
for i in range(12):
    a, b = sx1 - 1 + i, sx2 + 1 - i
    if i:
        for z in (sz1, sz2):
            box(max(a, sx1), min(b, sx2), G + 6 + i, G + 6 + i, z, z, "Wood_Redwood_Planks")
    box(a, a, G + 6 + i, G + 6 + i, sz1 - 1, sz2 + 1, "Wood_Hardwood_Stairs" if a != b else D, 3); box(b, b, G + 6 + i, G + 6 + i, sz1 - 1, sz2 + 1, "Wood_Hardwood_Stairs", 1)
    if a + 1 >= b:
        break
box(201, 203, G + 1, G + 2, 65, 72, "Plant_Hay_Bundle"); box(201, 202, G + 3, G + 3, 65, 69, "Plant_Hay_Bundle")
box(sx1 + 1, sx2 - 1, G + 7, G + 7, 73, 73, D)     # Balken mit Lampen
for x in (204, 211, 218):
    setz(x, G + 7, 73, "HB_Leuchte")
FREI |= (X >= FX1 - 4) & (Z >= 58)

# Laternen an Strecke und Wegen
for i in range(0, len(STRECKE), 60):
    t = STRECKE[(i + 1) % len(STRECKE)] - STRECKE[i]; n = np.array([-t[1], t[0]]) / np.linalg.norm(t)
    x, z = np.round(STRECKE[i] + n * (BREIT + 10.5)).astype(int)
    if SD[z + O, x + O] > BREIT + 8 and B[G + 1:G + 7, z + O, x + O].max() == 0 and B[G, z + O, x + O] == nr("Soil_Grass"):
        box(x, x, G + 1, G + 5, z, z, "HB_Metall"); setz(x, G + 6, z, "HB_Leuchte")

# Baeume und Blumen
wald = rauschen(48, 20); belegt = []
for i in range(5200):
    x, z = (int(v) for v in rng.integers(-240, 240, 2)); q = (z + O, x + O)
    if FREI[q] or SOHLE[q] < 3 or FREI[q[0] - 3:q[0] + 4, q[1] - 3:q[1] + 4].any() or steil[q] > 2:
        continue
    y = int(h[q]); o = B[y][q]
    if o != nr("Soil_Grass") or B[y + 1][q] or any((x - a) ** 2 + (z - b) ** 2 < 22 for a, b in belegt):
        continue
    berg_ = Z[q] < -96
    if not berg_ and (wald[q] < .12 or rng.random() < .45):
        continue
    belegt.append((x, z)); (tanne(x, z, int(rng.integers(8, 15)), i) if berg_ and y > G + 4 or rng.random() < .15 else baum(x, z, int(rng.integers(5, 8)), i))
blumen = ["Plant_Flower_Common_Red", "Plant_Flower_Common_Yellow", "Plant_Flower_Common_White", "Plant_Flower_Common_Blue"]
fleck = [rauschen(22, 30 + i) for i in range(4)]
for zz in range(6, N - 6):
    for xx in range(6, N - 6):
        y = int(h[zz, xx]) if not FREI[zz, xx] else G
        if (FREI[zz, xx] and SD[zz, xx] < BREIT + 9) or B[y, zz, xx] != 0 and NAMEN[B[y, zz, xx]] != "Soil_Grass" or B[y, zz, xx] == 0 or B[y + 1, zz, xx] or W[y + 1, zz, xx]:
            continue
        r = rng.random(); f = [i for i in range(4) if fleck[i][zz, xx] > .42]
        if f and r < .22:
            B[y + 1, zz, xx] = nr(blumen[f[0]])
        elif r < .05:
            B[y + 1, zz, xx] = nr("Plant_Grass_Lush_Short")

ROT_NATUR = np.isin(B, [nr(n) for n in ("Soil_Grass", "Rock_Stone", "Soil_Dirt", "Soil_Sand")])
R[ROT_NATUR] = 0
farbe = np.stack([91 + 16 * rauschen(50, 40), 158 + 14 * rauschen(35, 41), 40 + 10 * rauschen(50, 42)], -1)
rand_ = np.minimum(glatt(256, 225, np.abs(X)), glatt(256, 225, np.abs(Z)))[..., None]
farbe = (np.array([91, 158, 40]) * (1 - rand_) + farbe * rand_).astype(np.int64)
tint = (0xFF000000 | farbe[..., 0] << 16 | farbe[..., 1] << 8 | farbe[..., 2]).astype(np.uint32)
B[W > 0] = 0
if __name__ == "__main__":
    for n, a in (("blocks", B), ("rot", R), ("fill", F), ("fluid", W), ("tint", tint)):
        a.tofile(ZIEL / f"{n}.bin")
    (SD < BREIT).astype(np.uint8).tofile(ZIEL / "strecke.bin")
    (ZIEL / "namen.txt").write_text("\n".join(NAMEN) + "\n")
    print(len(NAMEN), "Blockarten, hoechster Block", int(np.nonzero(B.any((1, 2)))[0].max()), "Baeume", len(belegt))
