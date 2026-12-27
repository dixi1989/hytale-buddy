"""Zusätze zu mech/quellen/stub.py: Knöpfe ohne Haltezeit und zwei Test-Lebewesen (nur zur Prüfung)."""
import json, os
S = os.path.expanduser('~/srv/stub')
def o(p, d): os.makedirs(os.path.dirname(f'{S}/{p}'), exist_ok=True); json.dump(d, open(f'{S}/{p}', 'w'))
for k in ('Rufen', 'Heim'): o(f'Server/Item/RootInteractions/Test_{k}.json', {'Interactions': [{'Type': 'HB_BodyguardKnopf', 'Action': k}]})
o('Server/NPC/Attitude/Roles/Prey.json', {'Groups': {'Ignore': []}})
rolle = lambda **k: {'Type': 'Generic', 'Appearance': 'HB_PoopMonster', 'MaxHealth': 500, 'DefaultPlayerAttitude': 'Hostile', 'DefaultNPCAttitude': 'Ignore', 'MotionControllerList': [{'Type': 'Walk'}], 'NameTranslationKey': 'x', **k}
o('Server/NPC/Roles/Test_Beute.json', rolle(AttitudeGroup='Prey', Instructions=[{'BodyMotion': {'Type': 'Nothing'}}]))
o('Server/NPC/Roles/Test_Schlaefer.json', rolle(Instructions=[{'Sensor': {'Type': 'Target', 'TargetSlot': 'LockedTarget', 'Range': 24}, 'BodyMotion': {'Type': 'Nothing'}}, {'BodyMotion': {'Type': 'Nothing'}}]))
