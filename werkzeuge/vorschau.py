"""Zeichnet ein Hytale-Modell (.blockymodel + Textur) als PNG mit durchsichtigem Hintergrund.

Aufruf: python3 werkzeuge/vorschau.py MODELL TEXTUR ZIEL.png [Drehung] [Neigung] [Breite]
Braucht: numpy, Pillow
"""
import json
import math
import sys

import numpy as np
from PIL import Image

FLAECHEN = {
    "top": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "bottom": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "front": ((1, 0, 0), (0, -1, 0), (0, 0, 1)), "back": ((-1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "left": ((0, 0, -1), (0, -1, 0), (1, 0, 0)), "right": ((0, 0, 1), (0, -1, 0), (-1, 0, 0)),
}
LICHT = np.array([-0.35, 0.8, 0.5]) / np.linalg.norm([-0.35, 0.8, 0.5])


def matrix(q):
    x, y, z, w = q["x"], q["y"], q["z"], q["w"]
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def flaechen(knoten, m, t, liste):
    p = knoten["position"]
    t = t + m @ np.array([p["x"], p["y"], p["z"]])
    m = m @ matrix(knoten["orientation"])
    form = knoten["shape"]
    if form["type"] == "box":
        g = form["settings"]["size"]
        g = np.array([g["x"], g["y"], g["z"]], float)
        for name, achsen in FLAECHEN.items():
            if name in form["textureLayout"]:
                u, v, n = (np.array(a, float) for a in achsen)
                liste.append((m, t, g, u, v, n, form["textureLayout"][name]["offset"], form.get("shadingMode")))
    for kind in knoten.get("children", []):
        flaechen(kind, m, t, liste)


def zeichne(modell, textur, drehung=35, neigung=22, breite=1200):
    tex = np.asarray(Image.open(textur).convert("RGBA"))
    y, p = math.radians(drehung), math.radians(neigung)
    kamera = (np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
              @ np.array([[math.cos(y), 0, -math.sin(y)], [0, 1, 0], [math.sin(y), 0, math.cos(y)]]))
    liste = []
    for wurzel in json.load(open(modell, encoding="utf-8"))["nodes"]:
        flaechen(wurzel, np.eye(3), np.zeros(3), liste)
    ecken = np.array([kamera @ (m @ ((n * g + a * u * g + b * v * g) / 2) + t)
                      for m, t, g, u, v, n, _, _ in liste for a in (-1, 1) for b in (-1, 1)])
    lo, hi = ecken.min(0), ecken.max(0)
    gross = breite * 2  # doppelt so gross zeichnen, dann verkleinern: glatte Kanten
    s = (gross - 8) / (hi[0] - lo[0])
    hoehe = int((hi[1] - lo[1]) * s) + 8
    bild = np.zeros((hoehe, gross, 4), np.uint8)
    tiefe = np.full((hoehe, gross), -1e9)
    for m, t, g, u, v, n, versatz, modus in liste:
        if (kamera @ m @ n)[2] <= 1e-6:
            continue
        w, h = abs(u) @ g, abs(v) @ g
        k = max(1, math.ceil(s * 1.5))
        a, b = np.meshgrid((np.arange(int(w * k)) + .5) / k, (np.arange(int(h * k)) + .5) / k)
        a, b = a.ravel(), b.ravel()
        c = tex[versatz["y"] + b.astype(int), versatz["x"] + a.astype(int)]
        if modus != "fullbright":
            hell = 0.72 + 0.36 * max(0.0, float(m @ n @ LICHT))
            c = c.astype(float)
            c[:, :3] = np.clip(c[:, :3] * hell, 0, 255)
            c = c.astype(np.uint8)
        pt = kamera @ (m @ ((n * g / 2)[:, None] + u[:, None] * (a - w / 2) + v[:, None] * (b - h / 2)) + t[:, None])
        px = ((pt[0] - lo[0]) * s + 4).astype(int)
        py = ((hi[1] - pt[1]) * s + 4).astype(int)
        ok = (px >= 0) & (px < gross) & (py >= 0) & (py < hoehe) & (c[:, 3] > 0)
        px, py, pz, c = px[ok], py[ok], pt[2][ok], c[ok]
        o = np.argsort(pz)
        px, py, pz, c = px[o], py[o], pz[o], c[o]
        vorn = pz >= tiefe[py, px]
        tiefe[py[vorn], px[vorn]] = pz[vorn]
        bild[py[vorn], px[vorn]] = c[vorn]
    return Image.fromarray(bild).resize((breite, hoehe // 2), Image.LANCZOS)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    zeichne(sys.argv[1], sys.argv[2], *map(int, sys.argv[4:7])).save(sys.argv[3])
