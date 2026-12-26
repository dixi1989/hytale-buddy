"""Eine fremde Mod für die Prüfung: eine Welt mit festem Schlüssel und ohne Texte und Gegenstände, ein Verlies ohne Schlüssel und eine kaputte Welt.
Nur die erste darf im Portal stehen. Aufruf: python3 stub_zusatz.py ZIELORDNER"""
import json, sys
from pathlib import Path
F = Path(sys.argv[1])
def f(p, d): p = F / p; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(d if isinstance(d, str) else json.dumps(d))
f('manifest.json', {'Group': 'Fremd', 'Name': 'Fremde Welten', 'Version': '1.0.0', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})
welt = {'Version': 5, 'WorldGen': {'Type': 'Void'}, 'SpawnProvider': {'Id': 'Global', 'SpawnPoint': {'X': 0, 'Y': 80, 'Z': 0}}}
f('Server/Instances/Fremd/Sky_Island/instance.bson', {**welt, 'Plugin': {'Instance': {'InstanceKey': 'Sky_Island'}}})
f('Server/Instances/Fremd/Verlies/instance.bson', {**welt, 'Plugin': {'Instance': {}}})
if len(sys.argv) > 2: f('Server/Instances/Kaputt/instance.bson', '{ kaputt')
