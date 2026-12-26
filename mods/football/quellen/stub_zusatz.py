"""Ergänzt die Platzhalter aus ../../mech/quellen/stub.py um das, was das Stadion vom Spiel braucht (nur zur Prüfung ohne Spieldaten).
Aufruf: python3 stub_zusatz.py PLATZHALTERORDNER"""
import json, sys
from pathlib import Path
S = Path(sys.argv[1])
def o(p, d): p = S / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))
for n in ("Stone", "Metal", "Glass"):
    o(f"Server/Item/Block/Sounds/{n}.json", {}); o(f"Server/Item/Block/Particles/{n}.json", {"Particles": {}})
for n in ("Block", "Rifle"):
    o(f"Server/Item/Animations/{n}.json", {"WiggleWeights": {}})
o("Server/Audio/ItemSounds/ISS_Weapons_Wood.json", {}); o("Server/Weathers/Zone1_Sunny.json", {}); o("Server/GameplayConfigs/Default.json", {})
for n in ("Rock_Bedrock", "Rock_Stone", "Soil_Sand", "Soil_Dirt", "Soil_Grass"):
    o(f"Server/Item/Items/{n}.json", {"MaxStack": 100, "BlockType": {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{"All": "BlockTextures/Unknown.png"}]}})
o("Server/BlockTypeList/Opaque.json", {"Blocks": ["Rock_Stone"]})
# Ein Bild des Spiels, das unsere Teilchen benutzen
import shutil
g = S / "Common/Particles/Textures/Basic/Glow.png"; g.parent.mkdir(parents=True, exist_ok=True); shutil.copy(S / "Common/Particles/t.png", g)
# Was der Tiger aus der Mod "Riding Animals" braucht
for n in ("Alerted", "Hurt", "Run"):
    o(f"Server/Audio/SoundEvents/SFX_Tiger_Sabertooth_{n}.json", {"Layers": [{"Files": ["Sounds/HytaleBuddy/Mech/Laser.ogg"]}]})
