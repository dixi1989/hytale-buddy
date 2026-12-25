"""Ergänzt die Platzhalter aus ../../mech/quellen/stub.py, damit alle Mods zusammen laden (nur zur Prüfung ohne Spieldaten).
Aufruf: python3 stub_zusatz.py PLATZHALTERORDNER"""
import json, sys
from pathlib import Path
S = Path(sys.argv[1])
def o(p, d): p = S / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))
for n in ('Stone', 'Metal', 'Glass', 'Water', 'Wood'):
    o(f'Server/Item/Block/Sounds/{n}.json', {}); o(f'Server/Item/Block/Particles/{n}.json', {'Particles': {}})
o('Server/Item/Animations/Block.json', {'WiggleWeights': {}})
o('Server/Item/Block/FluidFX/Water.json', {})
w = {'Opacity': 'Transparent', 'Textures': [{'Weight': 1, 'All': 'BlockTextures/Unknown.png'}], 'FluidFXId': 'Water', 'Tags': {'Fluid': ['Water']}}
o('Server/Item/Block/Fluids/Water_Source.json', {**w, 'MaxFluidLevel': 1, 'Ticker': {'CanDemote': False, 'SpreadFluid': 'Water'}})
o('Server/Item/Block/Fluids/Water.json', {**w, 'MaxFluidLevel': 8, 'Ticker': {'SupportedBy': 'Water_Source'}})
o('Server/Weathers/Zone1_Sunny.json', {}); o('Server/GameplayConfigs/Default.json', {})
# Eine fremde Mod mit 95 Gegenständen, um das Blättern zu prüfen
F = Path(sys.argv[2])
def f(p, d): p = F / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))
f('manifest.json', {'Group': 'Fremd', 'Name': 'Grosse Mod', 'Version': '1.0.0', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})
for i in range(95): f(f'Server/Item/Items/Fremd_{i:02}.json', {'MaxStack': 5, 'Categories': ['Items.Tools']})
o('Server/Item/Animations/Rifle.json', {'WiggleWeights': {}}); o('Server/Audio/ItemSounds/ISS_Weapons_Wood.json', {})
