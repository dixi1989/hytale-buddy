"""Ergänzt die Platzhalter um das, was die Motorradgang vom Spiel braucht (nur zur Prüfung ohne Spieldaten). Aufruf: python3 stub_zusatz.py PLATZHALTERORDNER"""
import json, shutil, sys
from pathlib import Path
S = Path(sys.argv[1])
def o(p, d): p = S / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))
o("Server/Item/Animations/Sword.json", {"WiggleWeights": {}})
for n in ("Stone", "Metal", "Glass", "Wood"): o(f"Server/Item/Block/Sounds/{n}.json", {}); o(f"Server/Item/Block/Particles/{n}.json", {"Particles": {}})
g = S / "Common/Particles/Textures/Basic/Glow.png"; g.parent.mkdir(parents=True, exist_ok=True); shutil.copy(S / "Common/Particles/t.png", g)
