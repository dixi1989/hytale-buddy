"""Ergaenzt die Platzhalter aus ../../kids-vehicles/quellen/stub.py um die Originalbloecke dieser Welt (nur zur Pruefung ohne Spieldaten).

Aufruf: python3 stub_zusatz.py PLATZHALTERORDNER namen.txt
"""
import json
import sys
from pathlib import Path

S = Path(sys.argv[1])


def o(p, d):
    p = S / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))


for n in Path(sys.argv[2]).read_text().split():
    if n == "Empty" or n.startswith("HB_"):
        continue
    b = {"Material": "Solid", "DrawType": "Cube", "Opacity": "Solid", "Textures": [{"All": "BlockTextures/Unknown.png"}]}
    if "Leaves" in n:
        b["Opacity"] = "Cutout"
    elif n.startswith(("Plant_Flower", "Plant_Grass")):
        b.update(Material="Empty", Opacity="Transparent")
    elif n.startswith("Furniture") or n.endswith(("_Stairs", "_Half", "_Fence")):
        b["Opacity"] = "Transparent"
    o(f"Server/Item/Items/{n}.json", {"MaxStack": 100, "BlockType": b})
o("Server/Item/Block/FluidFX/Water.json", {})
for n in ("Stone", "Metal", "Glass", "Water"):
    o(f"Server/Item/Block/Sounds/{n}.json", {}); o(f"Server/Item/Block/Particles/{n}.json", {"Particles": {}})
w = {"Opacity": "Transparent", "Textures": [{"Weight": 1, "All": "BlockTextures/Unknown.png"}], "FluidFXId": "Water", "Tags": {"Fluid": ["Water"]}}
o("Server/Item/Block/Fluids/Water_Source.json", {**w, "MaxFluidLevel": 1, "Ticker": {"CanDemote": False, "SpreadFluid": "Water"}})
o("Server/Item/Block/Fluids/Water.json", {**w, "MaxFluidLevel": 8, "Ticker": {"SupportedBy": "Water_Source"}})
o("Server/Weathers/Zone1_Sunny.json", {})
o("Server/GameplayConfigs/Default.json", {})
o("Server/Item/Animations/Block.json", {"WiggleWeights": {}})
