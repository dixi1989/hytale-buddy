"""Prüft die Menüdateien: Klammern, eindeutige Namen, und ob jeder Befehl aus der Testwelt sein Element findet.
Aufruf nach pruefen.sh: python3 pruefe_menue.py ~/srv/tdp/*/befehle.txt"""
import re, sys
from pathlib import Path
UI = Path(__file__).resolve().parent / 'ui'; fehler = []; ids = {}
for f in sorted(UI.glob('*.ui')):
    t = re.sub(r'//.*', '', f.read_text(encoding='utf-8')); ohne = re.sub(r'"[^"]*"', '""', t); stapel = []
    for z in ohne:
        if z in '({': stapel.append(z)
        elif z in ')}' and (not stapel or stapel.pop() + z not in ('()', '{}')): fehler.append(f'{f.name}: Klammern')
    if stapel: fehler.append(f'{f.name}: Klammer offen')
    n = re.findall(r'#([A-Za-z]\w*)\s*\{', ohne); ids[f'HytaleBuddy/{f.name}'] = set(n)
    if len(n) != len(set(n)): fehler.append(f'{f.name}: Name doppelt')
    for zeile in ohne.splitlines():  # jede Eigenschaft endet mit einem Semikolon
        if re.search(r':\s*[^;{}]*\}', re.sub(r'\([^()]*(\([^()]*(\([^()]*\)[^()]*)*\)[^()]*)*\)', '', zeile)): fehler.append(f'{f.name}: Semikolon fehlt: {zeile.strip()}')
inhalt = {}; anzahl = 0
for z in (z for f in sys.argv[1:] for z in open(f, encoding='utf-8').read().splitlines()):
    art, ziel, text, _ = z.split('\t', 3); anzahl += 1
    if art == 'Append':
        if text not in ids: fehler.append(f'Datei fehlt: {text}')
        if ziel not in ('null', ''): inhalt.setdefault(ziel, []).append(text)
        continue
    if art == 'Clear': inhalt[ziel] = []
    m = re.fullmatch(r'(#\w+)(?:\[(\d+)\] (#\w+))?(\.\w+)?', ziel)
    if not m: fehler.append(f'unbekanntes Ziel {ziel}'); continue
    if m[1][1:] not in ids['HytaleBuddy/TdBauen.ui'] | ids['HytaleBuddy/TdAnzeige.ui']: fehler.append(f'Element fehlt: {ziel}')
    if m[2] and (int(m[2]) >= len(inhalt.get(m[1], [])) or m[3][1:] not in ids[inhalt[m[1]][int(m[2])]]): fehler.append(f'Element fehlt: {ziel}')
print('\n'.join(fehler) or f'Menü in Ordnung ({anzahl} Befehle)'); sys.exit(bool(fehler))
