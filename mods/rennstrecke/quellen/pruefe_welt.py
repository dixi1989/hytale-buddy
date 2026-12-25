"""Prueft die Weltdaten: Kommt man zu Fuss vom Startpunkt ueberall hin, und ist die Strecke frei?"""
import sys
from collections import deque
from pathlib import Path

import numpy as np

D = Path(sys.argv[1]); N, H, O, G = 512, 224, 256, 80
B = np.fromfile(D / "blocks.bin", np.uint16).reshape(H, N, N); W = np.fromfile(D / "fluid.bin", np.uint8).reshape(H, N, N)
namen = (D / "namen.txt").read_text().split()
weich = np.array([n == "Empty" or n.startswith(("Plant_Flower", "Plant_Grass")) for n in namen]); stufe = np.array(["Stairs" in n or n.endswith("_Half") for n in namen])
fest = ~weich[B]
frei = ~fest
start = (-30, G + 1, -13)
gesehen = {start}; q = deque([start])
def ok(x, y, z):
    return frei[y, z + O, x + O] and frei[y + 1, z + O, x + O]
while q:
    x, y, z = q.popleft()
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, c = x + dx, z + dz
        if abs(a) > 250 or abs(c) > 250:
            continue
        for b in (y, y + 1, y - 1, y - 2, y - 3):
            if ok(a, b, c) and (fest[b - 1, c + O, a + O] or W[b, c + O, a + O]) and (b <= y or frei[y + 2, z + O, x + O]) and (b >= y or all(frei[k, c + O, a + O] for k in range(b, y + 2))):
                if (a, b, c) not in gesehen:
                    gesehen.add((a, b, c)); q.append((a, b, c))
                break
ziele = {"Strecke gegenueber": (-140, 81, 172), "Boxengarage": (-66, 81, -4), "Tribuene oben": (-60, 88, -56), "Schatzhoehle": (10, 80, -133), "Villa Wohnzimmer": (165, 81, 12),
         "Garage": (175, 81, 28), "Obergeschoss Flur": (178, 87, 9), "Kinderzimmer 1": (169, 87, 18), "Kinderzimmer 2": (182, 87, 18), "Zimmer 3": (170, 87, 25), "Bad": (179, 87, 25), "Balkon": (160, 87, 12),
         "Penthouse": (175, 93, 10), "Dachterrasse": (172, 93, 29), "Dach": (178, 99, 14), "Scheune": (211, 81, 74), "Feld": (140, 81, 120), "Wiese": (210, 81, 120), "Poolrand": (150, 81, 22), "Sprungbrett": (142, 83, 1)}
fehler = 0
for n, p in ziele.items():
    da = p in gesehen; fehler += not da; print("ok  " if da else "FEHLT", n)
hoehe = fest[G + 1:G + 6].any(0)
strecke = np.fromfile(D / "strecke.bin", np.uint8).reshape(N, N) > 0
print("Hindernisse auf der Strecke:", int((hoehe & strecke).sum()), " Loecher:", int((~fest[G] & strecke).sum()))
sys.exit(bool(fehler or (hoehe & strecke).any() or (~fest[G] & strecke).any()))
