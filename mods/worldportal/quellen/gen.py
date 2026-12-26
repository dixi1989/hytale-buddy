"""Erzeugt die Mod "World-Portal" (Modell, Textur, Klang, Menü, Programm) in mods/worldportal/inhalt und das Vorschaubild.
Aufruf: python3 mods/worldportal/quellen/gen.py, danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Modellraum bei Blöcken: 32 Einheiten = 1 Block, Ursprung unten in der Mitte. Das Portal ist 1 Block breit und 2 hoch.

Eine neue Welt braucht hier nichts, sie steht von selbst im Menü. Einen eigenen Satz dazu kann man unten in WELTEN ergänzen."""
import json, math, os, shutil, subprocess, sys, tempfile, wave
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

# Ein Satz je Welt für das Menü (Ordnername unter Server/Instances). Ohne Eintrag steht dort der Untertitel der Welt.
WELTEN = {'HytaleBuddy_Rennstrecke': 'Race through the mountains, past waterfalls, fields and your own villa.',
    'HytaleBuddy_Mecharena': 'Climb into the Mech and fight ten waves of robots.',
    'HytaleBuddy_TowerDefense': 'Place your units and defend the castle against ten waves of enemies.'}

# ---------------------------------------------------------------- Textur: jede Fläche bekommt ihren eigenen Platz
WEISS = (226, 233, 238); BLAU = (40, 122, 176); DUNKEL = (38, 46, 56); LICHT = (110, 225, 255); ORANGE = (245, 140, 40); LILA = (150, 96, 240)
atlas = Image.new('RGBA', (256, 256)); platz = [0, 0, 0]
def strudel(w, h, rund):
    """Bild im Portal: dunkles Violett, das zur Mitte hin hell wird. rund=True ist die drehende Spirale mit durchsichtigem Rand."""
    y, x = np.mgrid[0:h, 0:w]; x = x + .5 - w / 2; y = y + .5 - h / 2
    r = np.hypot(x / (w / 2), y / (h / 2)); a = np.arctan2(y, x)
    b = np.zeros((h, w, 4), np.uint8); b[..., 3] = 255
    if rund:
        arm = np.cos(3 * a + 7 * r); hell = np.clip(1 - r, 0, 1)
        farbe = np.array(LICHT) * (1 - hell[..., None]) + 255 * hell[..., None]
        b[..., :3] = farbe; b[..., 3] = np.where((r < .97) & ((arm > .45) | (r < .22)), 255, 0)
    else:
        t = np.clip(r, 0, 1)[..., None]; stufe = np.round(t * 5) / 5
        b[..., :3] = np.array((186, 140, 255)) * (1 - stufe) + np.array((58, 32, 140)) * stufe
        for i, j in ((3, 5), (17, 9), (5, 30), (18, 27), (9, 2), (15, 35)): b[j % h, i % w, :3] = 255  # Sterne
    return Image.fromarray(b)
def flaeche(w, h, farbe, art, seite):
    if platz[0] + w > 256: platz[:] = [0, platz[1] + platz[2], 0]
    x, y = platz[0], platz[1]; platz[0] += w; platz[2] = max(platz[2], h); assert y + h <= 256, 'Atlas voll'
    im = Image.new('RGBA', (w, h), farbe + (255,)); d = ImageDraw.Draw(im)
    if art == '' and min(w, h) > 3:
        d.rectangle((0, 0, w - 1, h - 1), outline=tuple(int(c * .78) for c in farbe) + (255,))
        d.line((1, 1, w - 2, 1), fill=tuple(min(255, int(c * 1.12)) for c in farbe) + (255,))
    if art in ('portal', 'spirale'):
        im = strudel(w, h, art == 'spirale') if seite in ('front', 'back') else Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if art == 'schirm' and seite in ('front', 'back'):  # Bildschirm mit drei kleinen Welten
        im.paste((16, 34, 52, 255), (0, 0, w, h))
        for i, (himmel, boden) in enumerate((((120, 205, 245), (92, 196, 99)), ((250, 190, 110), (200, 120, 60)), ((190, 160, 250), (110, 120, 140)))):
            a = 1 + i * 6; d.rectangle((a, 1, a + 4, h - 2), fill=himmel + (255,)); d.rectangle((a, h - 4, a + 4, h - 2), fill=boden + (255,)); d.point((a + 1 + i, h - 5), fill=boden + (255,))
    atlas.paste(im, (x, y)); return {'offset': {'x': x, 'y': y}, 'mirror': {'x': False, 'y': False}, 'angle': 0}
V = lambda x, y, z: {'x': x, 'y': y, 'z': z}
nodes = []
def kasten(name, x0, x1, y0, y1, z0, z1, farbe, art=''):
    w, h, t = x1 - x0, y1 - y0, z1 - z0
    lay = {s: flaeche(*g, farbe, art, s) for s, g in {'top': (w, t), 'bottom': (w, t), 'front': (w, h), 'back': (w, h), 'left': (t, h), 'right': (t, h)}.items()}
    nodes.append({'id': str(len(nodes) + 1), 'name': name, 'position': V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), 'orientation': {'x': 0, 'y': 0, 'z': 0, 'w': 1},
        'shape': {'type': 'box', 'offset': V(0, 0, 0), 'stretch': V(1, 1, 1), 'settings': {'isPiece': False, 'size': V(w, h, t)}, 'textureLayout': lay, 'unwrapMode': 'custom',
                  'visible': True, 'doubleSided': False, 'shadingMode': 'fullbright' if art else 'flat'}, 'children': []})
# Vorn und hinten sind gleich, darum kann man von beiden Seiten hineinschauen.
kasten('Sockel', -16, 16, 0, 4, -14, 14, DUNKEL); kasten('Koerper', -14, 14, 4, 16, -10, 10, WEISS); kasten('Deckel', -15, 15, 16, 19, -11, 11, BLAU)
for n, s in (('Vorn', 1), ('Hinten', -1)):
    kasten(f'Schirm{n}', -9, 9, 6, 14, *sorted((s * 9, s * 11)), DUNKEL, 'schirm')
    for m, x in (('L', -12), ('R', 10)): kasten(f'Knopf{n}{m}', x, x + 2, 9, 11, *sorted((s * 9, s * 11)), ORANGE, 'licht')
for n, s in (('L', -1), ('R', 1)):
    kasten(f'Pfosten{n}', *sorted((s * 11, s * 15)), 19, 53, -5, 5, BLAU); kasten(f'Ecke{n}', *sorted((s * 9, s * 13)), 53, 57, -5, 5, BLAU)
    for i, y in enumerate((24, 34, 44)): kasten(f'Streifen{n}{i}', *sorted((s * 14, s * 16)), y, y + 5, -3, 3, LICHT, 'licht')
kasten('Bogen', -10, 10, 56, 60, -5, 5, BLAU); kasten('Kristall', -3, 3, 59, 64, -3, 3, LILA, 'licht')
kasten('Portal', -11, 11, 19, 56, -1, 1, LILA, 'portal')
kasten('SpiraleVorn', -11, 11, 26, 48, 1, 2, LICHT, 'spirale'); kasten('SpiraleHinten', -11, 11, 26, 48, -2, -1, LICHT, 'spirale')
B = 'Blocks/HytaleBuddy'
out(f'Common/{B}/WorldPortal.blockymodel', {'nodes': nodes, 'format': 'prop', 'lod': 'auto'})
atlas.save(R / f'Common/{B}/WorldPortal.png')
# Die Spiralen drehen sich in 6 Sekunden einmal herum (60 Bilder je Sekunde), in Schritten von 90 Grad.
def drehung(richtung): return [{'time': i * 90, 'delta': {'x': 0, 'y': 0, 'z': round(math.sin(richtung * i * math.pi / 4), 5), 'w': round(math.cos(i * math.pi / 4), 5)}, 'interpolationType': 'linear'} for i in range(5)]
out(f'Common/{B}/WorldPortal.blockyanim', {'formatVersion': 1, 'duration': 360, 'holdLastKeyframe': False, 'nodeAnimations': {
    n: {'position': [], 'orientation': drehung(1), 'shapeStretch': [], 'shapeVisible': [], 'shapeUvOffset': []} for n in ('SpiraleVorn', 'SpiraleHinten')}})
def bild(breite): return zeichne(str(R / f'Common/{B}/WorldPortal.blockymodel'), str(R / f'Common/{B}/WorldPortal.png'), 28, 14, breite)
sym = bild(240); sym.thumbnail((62, 62), Image.LANCZOS); icon = Image.new('RGBA', (64, 64)); icon.paste(sym, ((64 - sym.width) // 2, (64 - sym.height) // 2))
(R / 'Common/Icons/ItemsGenerated').mkdir(parents=True); icon.save(R / 'Common/Icons/ItemsGenerated/HB_WorldPortal.png')
g = bild(480); v = Image.new('RGBA', (1200, 900)); v.paste(g, ((1200 - g.width) // 2, (900 - g.height) // 2)); v.save(MOD / 'vorschau.png'); assert g.height <= 880

# ---------------------------------------------------------------- Klang: aufsteigendes Rauschen mit hellem Klingen
t = np.arange(int(1.4 * 44100)) / 44100; rng = np.random.default_rng(1)
x = .7 * np.sin(2 * np.pi * np.cumsum(140 + 520 * (t / 1.4) ** 2) / 44100) * np.sin(np.pi * t / 1.4)
x += .25 * np.convolve(rng.normal(size=t.size), np.ones(24) / 24, 'same') * 3 * np.sin(np.pi * t / 1.4) ** 2
for i, f in enumerate((880, 1109, 1319, 1760)): s = np.maximum(0, t - .25 - i * .13); x += .22 * np.sin(2 * np.pi * f * s) * np.exp(-s * 6) * np.minimum(1, s / .005)
x *= np.minimum(1, (1.4 - t) / .1); x = x / np.abs(x).max() * .8
with tempfile.TemporaryDirectory() as tmp:
    with wave.open(f'{tmp}/t.wav', 'wb') as w: w.setparams((1, 2, 44100, 0, 'NONE', '')); w.writeframes((x * 32767).astype('<i2').tobytes())
    ziel = R / 'Common/Sounds/HytaleBuddy/WorldPortal/Reise.ogg'; ziel.parent.mkdir(parents=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{tmp}/t.wav', '-ac', '1', '-c:a', 'libvorbis', '-q:a', '5', '-map_metadata', '-1', str(ziel)], check=True)
out('Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_HB_WorldPortal.json', {'Parent': 'SFX_Attn_Moderate', 'Layers': [{'Files': ['Sounds/HytaleBuddy/WorldPortal/Reise.ogg']}], 'Volume': -4})

# ---------------------------------------------------------------- Spieldaten
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'World-Portal', 'Version': VER, 'Description': 'A portal for your base that takes you to the worlds of all installed mods.',
    'Authors': [{'Name': 'Hytale-Buddy'}], 'Main': 'hytalebuddy.worldportal.WorldPortal', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})
out('Server/Item/Block/Hitboxes/HytaleBuddy/HB_WorldPortal.json', {'Boxes': [{'Min': {'X': 0, 'Y': 0, 'Z': .0625}, 'Max': {'X': 1, 'Y': 2, 'Z': .9375}}]})
out('Server/Item/Items/HytaleBuddy/HB_WorldPortal.json', {
    'TranslationProperties': {'Name': 'server.items.HB_WorldPortal.name', 'Description': 'server.items.HB_WorldPortal.description'},
    'Categories': ['Items.Tools'], 'Quality': 'Epic', 'MaxStack': 10, 'Icon': 'Icons/ItemsGenerated/HB_WorldPortal.png', 'PlayerAnimationsId': 'Block',
    'BlockType': {'Material': 'Solid', 'DrawType': 'Model', 'Opacity': 'Transparent', 'CustomModel': f'{B}/WorldPortal.blockymodel',
        'CustomModelTexture': [{'Texture': f'{B}/WorldPortal.png', 'Weight': 1}], 'CustomModelAnimation': f'{B}/WorldPortal.blockyanim', 'Looping': True,
        'HitboxType': 'HB_WorldPortal', 'VariantRotation': 'NESW', 'ParticleColor': '#9660f0', 'BlockSoundSetId': 'Stone', 'BlockParticleSetId': 'Stone',
        'Light': {'Color': '#a7f', 'Radius': 8}, 'Gathering': {'Breaking': {'GatherType': 'Rocks'}},
        'InteractionHint': 'server.interactionHints.hb_worldportal', 'Interactions': {'Use': {'Interactions': [{'Type': 'OpenCustomUI', 'Page': {'Id': 'HB_WorldPortal'}}]}}},
    'Recipe': {'TimeSeconds': 3, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 5}],
        'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
TEXTE = {'items.HB_WorldPortal.name': 'World Portal', 'items.HB_WorldPortal.description': 'Put it in your base. It takes you to the worlds of all your mods, no ticket needed.',
    'interactionHints.hb_worldportal': 'Press [{key}] to choose a world', 'hb.worldportal.title': 'World Portal', 'hb.worldportal.here': 'You are here',
    'hb.worldportal.hint': 'Click a world to travel there. The blue gate in that world takes you back home.',
    'hb.worldportal.already': 'You are already in this world.',
    'hb.worldportal.empty': 'No worlds found. Install a mod with a world, such as Race Track, and tick it in the settings of this world.'}
TEXTE |= {f'hb.worldportal.world.{w}': text for w, text in WELTEN.items()}
for sprache in ('en-US', 'de-DE'): out(f'Server/Languages/{sprache}/server.lang', ''.join(f'{k} = {v}\n' for k, v in TEXTE.items()))
shutil.copytree(HIER / 'ui', R / 'Common/UI/Custom/HytaleBuddy')

# ---------------------------------------------------------------- Programm
java = '/usr/lib/jvm/java-25-openjdk-amd64'
subprocess.run([f'{java}/bin/javac', '--release', '25', '-Xlint:deprecation', '-cp', os.path.expanduser('~/srv/Server-0.8.3.jar'), '-d', str(R),
    *map(str, sorted((HIER / 'java').rglob('*.java')))], check=True)
