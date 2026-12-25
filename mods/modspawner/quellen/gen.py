"""Erzeugt die Mod "ModSpawner" (Modell, Textur, Klang, Menü, Programm) in mods/modspawner/inhalt und das Vorschaubild.
Aufruf: python3 mods/modspawner/quellen/gen.py, danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Modellraum bei Blöcken: 32 Einheiten = 1 Block, Ursprung unten in der Mitte."""
import json, os, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / 'inhalt'; VER = '1.0.0'
sys.path.insert(0, str(MOD.parent.parent / 'werkzeuge'))
from vorschau import zeichne
shutil.rmtree(R, ignore_errors=True)
def out(p, o):
    p = R / p; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(o if isinstance(o, str) else json.dumps(o, indent=2, ensure_ascii=False), encoding='utf-8')

# ---------------------------------------------------------------- Textur: jede Fläche bekommt ihren eigenen Platz
WEISS = (226, 233, 238); BLAU = (40, 122, 176); DUNKEL = (38, 46, 56); LICHT = (110, 225, 255); ORANGE = (245, 140, 40)
atlas = Image.new('RGBA', (256, 256)); platz = [0, 0, 0]
def flaeche(w, h, farbe, seite, art):
    if platz[0] + w > 256: platz[:] = [0, platz[1] + platz[2], 0]
    x, y = platz[0], platz[1]; platz[0] += w; platz[2] = max(platz[2], h); assert y + h <= 256, 'Atlas voll'
    im = Image.new('RGBA', (w, h), farbe + (255,)); d = ImageDraw.Draw(im)
    if art != 'licht' and min(w, h) > 5:
        d.rectangle((0, 0, w - 1, h - 1), outline=tuple(int(c * .78) for c in farbe) + (255,))
        d.line((1, 1, w - 2, 1), fill=tuple(min(255, int(c * 1.12)) for c in farbe) + (255,))
    if art == 'schirm':  # Bildschirm mit vier bunten Gegenständen
        im.paste((16, 34, 52, 255), (0, 0, w, h))
        for i, c in enumerate(((255, 198, 41), (92, 196, 99), (239, 80, 70), LICHT)):
            a, b = 2 + (i % 2) * 9, 1 + (i // 2) * 6
            d.rectangle((a, b, a + 6, b + 4), fill=(36, 72, 100, 255)); d.rectangle((a + 2, b + 1, a + 4, b + 3), fill=c + (255,))
    atlas.paste(im, (x, y)); return {'offset': {'x': x, 'y': y}, 'mirror': {'x': False, 'y': False}, 'angle': 0}
V = lambda x, y, z: {'x': x, 'y': y, 'z': z}
nodes = []
def kasten(name, x0, x1, y0, y1, z0, z1, farbe, art=''):
    w, h, t = x1 - x0, y1 - y0, z1 - z0
    lay = {s: flaeche(*g, farbe, s, art) for s, g in {'top': (w, t), 'bottom': (w, t), 'front': (w, h), 'back': (w, h), 'left': (t, h), 'right': (t, h)}.items()}
    nodes.append({'id': str(len(nodes) + 1), 'name': name, 'position': V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), 'orientation': {'x': 0, 'y': 0, 'z': 0, 'w': 1},
        'shape': {'type': 'box', 'offset': V(0, 0, 0), 'stretch': V(1, 1, 1), 'settings': {'isPiece': False, 'size': V(w, h, t)}, 'textureLayout': lay, 'unwrapMode': 'custom',
                  'visible': True, 'doubleSided': False, 'shadingMode': 'fullbright' if art in ('licht', 'schirm') else 'flat'}, 'children': []})
# Alle vier Seiten sind gleich, darum ist egal, wie herum das Gerät steht.
kasten('Sockel', -16, 16, 0, 4, -16, 16, DUNKEL)
kasten('Koerper', -13, 13, 4, 23, -13, 13, WEISS)
for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    kasten(f'Ecke{i}', *sorted((x * 11, x * 15)), 4, 25, *sorted((z * 11, z * 15)), BLAU)
for n, s in (('Vorn', 1), ('Hinten', -1)):
    kasten(f'Schirm{n}', -9, 9, 10, 22, *sorted((s * 12, s * 14)), DUNKEL, 'schirm')
    kasten(f'Klappe{n}', -6, 6, 5, 8, *sorted((s * 12, s * 14)), ORANGE)
for n, s in (('Rechts', 1), ('Links', -1)):
    kasten(f'Schirm{n}', *sorted((s * 12, s * 14)), 10, 22, -9, 9, DUNKEL, 'schirm')
    kasten(f'Klappe{n}', *sorted((s * 12, s * 14)), 5, 8, -6, 6, ORANGE)
kasten('Deckel', -14, 14, 25, 27, -14, 14, BLAU); kasten('Hals', -12, 12, 23, 25, -12, 12, DUNKEL)
kasten('Ring', -9, 9, 27, 29, -9, 9, DUNKEL); kasten('Leuchte', -7, 7, 29, 31, -7, 7, LICHT, 'licht')
B = 'Blocks/HytaleBuddy'
out(f'Common/{B}/ModSpawner.blockymodel', {'nodes': nodes, 'format': 'prop', 'lod': 'auto'})
atlas.save(R / f'Common/{B}/ModSpawner.png')
def bild(breite): return zeichne(str(R / f'Common/{B}/ModSpawner.blockymodel'), str(R / f'Common/{B}/ModSpawner.png'), 35, 24, breite)
sym = bild(240); sym.thumbnail((60, 60), Image.LANCZOS); icon = Image.new('RGBA', (64, 64)); icon.paste(sym, ((64 - sym.width) // 2, (64 - sym.height) // 2))
(R / 'Common/Icons/ItemsGenerated').mkdir(parents=True); icon.save(R / 'Common/Icons/ItemsGenerated/HB_ModSpawner.png')
g = bild(820); v = Image.new('RGBA', (1200, 900)); v.paste(g, ((1200 - g.width) // 2, (900 - g.height) // 2)); v.save(MOD / 'vorschau.png')

# ---------------------------------------------------------------- Klang: kurzes, helles Plopp
t = np.arange(int(.32 * 44100)) / 44100
x = np.sin(2 * np.pi * np.cumsum(240 + 620 * np.minimum(1, t / .09)) / 44100) * np.exp(-t * 16) + .3 * np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 22)
x *= np.minimum(1, t / .004); x = x / np.abs(x).max() * .8
with tempfile.TemporaryDirectory() as tmp:
    with wave.open(f'{tmp}/t.wav', 'wb') as w: w.setparams((1, 2, 44100, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes())
    ziel = R / 'Common/Sounds/HytaleBuddy/ModSpawner/Plopp.ogg'; ziel.parent.mkdir(parents=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{tmp}/t.wav', '-ac', '1', '-c:a', 'libvorbis', '-q:a', '5', '-map_metadata', '-1', str(ziel)], check=True)
out('Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_HB_ModSpawner.json', {'Parent': 'SFX_Attn_Moderate', 'Layers': [{'Files': ['Sounds/HytaleBuddy/ModSpawner/Plopp.ogg']}], 'Volume': -4})

# ---------------------------------------------------------------- Spieldaten
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'ModSpawner', 'Version': VER, 'Description': 'Ein Gerät für die Basis, das Gegenstände aus allen installierten Mods ausgibt.',
    'Authors': [{'Name': 'Hytale-Buddy'}], 'Main': 'hytalebuddy.modspawner.ModSpawner', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})
out('Server/Item/Items/HytaleBuddy/HB_ModSpawner.json', {
    'TranslationProperties': {'Name': 'server.items.HB_ModSpawner.name', 'Description': 'server.items.HB_ModSpawner.description'},
    'Categories': ['Items.Tools'], 'Quality': 'Epic', 'MaxStack': 10, 'Icon': 'Icons/ItemsGenerated/HB_ModSpawner.png', 'PlayerAnimationsId': 'Block',
    'BlockType': {'Material': 'Solid', 'DrawType': 'Model', 'Opacity': 'Transparent', 'CustomModel': f'{B}/ModSpawner.blockymodel',
        'CustomModelTexture': [{'Texture': f'{B}/ModSpawner.png', 'Weight': 1}], 'ParticleColor': '#287ab0', 'BlockSoundSetId': 'Stone', 'BlockParticleSetId': 'Stone',
        'Light': {'Color': '#8cf', 'Radius': 6}, 'Gathering': {'Breaking': {'GatherType': 'Rocks'}},
        'InteractionHint': 'server.interactionHints.hb_modspawner', 'Interactions': {'Use': {'Interactions': [{'Type': 'OpenCustomUI', 'Page': {'Id': 'HB_ModSpawner'}}]}}},
    'Recipe': {'TimeSeconds': 3, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 5}],
        'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
TEXTE = {
    'de-DE': {'items.HB_ModSpawner.name': 'Mod-Spawner', 'items.HB_ModSpawner.description': 'Stell das Gerät in deine Basis. Es gibt dir Gegenstände aus allen Mods, die in dieser Welt an sind.',
        'interactionHints.hb_modspawner': '[{key}] drücken, um einen Gegenstand auszuwählen', 'hb.modspawner.titel': 'Mod-Spawner', 'hb.modspawner.menge': 'Menge:', 'hb.modspawner.stapel': 'Ganzer Stapel',
        'hb.modspawner.hinweis': 'Links eine Mod auswählen, dann rechts auf einen Gegenstand klicken.', 'hb.modspawner.ausgegeben': 'Ausgegeben: {anzahl} x {name}'},
    'en-US': {'items.HB_ModSpawner.name': 'Mod Spawner', 'items.HB_ModSpawner.description': 'Put it in your base. It gives you items from every mod that is enabled in this world.',
        'interactionHints.hb_modspawner': 'Press [{key}] to choose an item', 'hb.modspawner.titel': 'Mod Spawner', 'hb.modspawner.menge': 'Amount:', 'hb.modspawner.stapel': 'Full stack',
        'hb.modspawner.hinweis': 'Choose a mod on the left, then click an item on the right.', 'hb.modspawner.ausgegeben': 'Here you go: {anzahl} x {name}'}}
for sprache, texte in TEXTE.items(): out(f'Server/Languages/{sprache}/server.lang', ''.join(f'{k} = {v}\n' for k, v in texte.items()))
shutil.copytree(HIER / 'ui', R / 'Common/UI/Custom/HytaleBuddy')

# ---------------------------------------------------------------- Programm
java = '/usr/lib/jvm/java-25-openjdk-amd64'
subprocess.run([f'{java}/bin/javac', '--release', '25', '-Xlint:deprecation', '-cp', os.path.expanduser('~/srv/Server-0.8.3.jar'), '-d', str(R),
    *map(str, sorted((HIER / 'java').rglob('*.java')))], check=True)
