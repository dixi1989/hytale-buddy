"""Gemeinsames Werkzeug von welt.py und welt_dunkel.py: der Block-Quader B und Helfer zum Füllen und Speichern.

Die Achsen: B[y, z, x]. x zeigt nach Osten, z nach Süden, Norden ist -z. Die Mitte der Welt liegt bei O.
"""
from collections import deque

import numpy as np

N, H, O, G = 256, 160, 128, 80       # Breite, Höhe, Verschiebung, Höhe des Bodenblocks
B = np.zeros((H, N, N), np.uint16); NAMEN = ["Empty"]
Z, X = np.mgrid[-O:O, -O:O].astype(np.float32); A = "HB_TD_"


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


glatt = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
setz = lambda x, y, z, name: box(x, x, y, y, z, z, A + name)


def erreichbar(frei, x, z):
    """Alle Stellen, zu denen man von hier aus auf ebenem Boden kommt."""
    start = (z + O, x + O); assert frei[start], ("Start ist zugebaut", x, z); da = {start}; q = deque([start])
    while q:
        a, b = q.popleft()
        for p in ((a, b + 1), (a + 1, b), (a, b - 1), (a - 1, b)):
            if p not in da and 0 <= p[0] < N and 0 <= p[1] < N and frei[p]: da.add(p); q.append(p)
    return da


def speichern(ziel, gras):
    B.tofile(ziel / "blocks.bin"); np.zeros(B.shape, np.uint8).tofile(ziel / "fluid.bin"); np.zeros(B.shape, np.uint8).tofile(ziel / "rot.bin")
    np.full((N, N), gras, np.uint32).tofile(ziel / "tint.bin"); (ziel / "namen.txt").write_text("\n".join(NAMEN) + "\n")
