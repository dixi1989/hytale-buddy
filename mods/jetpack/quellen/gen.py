"""Erzeugt die Mod "Jetpack" (Modell, Textur, Klang, Spieldaten, Programm) in mods/jetpack/inhalt und das Vorschaubild.
Aufruf: python3 mods/jetpack/quellen/gen.py [ORDNER für Prüfbilder], danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).

Das Jetpack ist eine Rüstung für den Oberkörper. Der oberste Knoten heißt "Chest" und ist ein "isPiece": Das Spiel hängt seinen
Inhalt an den gleichnamigen Knochen des Spielers. Maße von dort aus: Rücken bei z = -9, Schultern bei y = 17, 64 Einheiten = 1 Block."""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / 'inhalt'; VER = '1.0.0'
sys.path.insert(0, str(MOD.parent / 'kids-vehicles/quellen'))
import baukasten as b
from fahrer import puppe, haltung, spiegel
shutil.rmtree(R, ignore_errors=True); b.R = str(R); out, node, box, both = b.out, b.node, b.box, b.both
b.neu('Jetpack')
ROT = (222, 54, 46); WEISS = (232, 236, 242); GRAU = (120, 130, 146); DUNKEL = (44, 48, 58); GELB = (255, 200, 50); CYAN = (90, 230, 255)

# ---------------------------------------------------------------- Modell: zwei Raketen, Steuerkasten und Gurte
TANK_X, TANK_Z, DUESE_Y = 10, -20, -14
teile = [
    box('Platte', -11, 11, -4, 16, -13, -10, DUNKEL), box('Kasten', -4, 4, -1, 14, -19, -13, GRAU, 'grille'),
    box('Knopf', -2, 2, 8, 12, -20, -19, CYAN, 'glow'), box('Streifen', -3, 3, 1, 4, -20, -19, GELB),
    *both('Tank', TANK_X - 6, TANK_X + 6, -5, 15, TANK_Z - 6, TANK_Z + 6, WEISS), *both('Ring', TANK_X - 7, TANK_X + 7, 2, 6, TANK_Z - 7, TANK_Z + 7, ROT),
    *both('Kappe', TANK_X - 5, TANK_X + 5, 15, 19, TANK_Z - 5, TANK_Z + 5, ROT), *both('Spitze', TANK_X - 3, TANK_X + 3, 19, 22, TANK_Z - 3, TANK_Z + 3, ROT),
    *both('Hals', TANK_X - 4, TANK_X + 4, -8, -5, TANK_Z - 4, TANK_Z + 4, DUNKEL), *both('Duese', TANK_X - 6, TANK_X + 6, DUESE_Y, -8, TANK_Z - 6, TANK_Z + 6, GRAU, 'grille'),
    *both('Glut', TANK_X - 4, TANK_X + 4, DUESE_Y - 1, DUESE_Y, TANK_Z - 4, TANK_Z + 4, GELB, 'glow'),
    *both('Fluegel', TANK_X + 6, TANK_X + 14, -8, 4, TANK_Z - 1, TANK_Z + 1, ROT), *both('FluegelSpitze', TANK_X + 14, TANK_X + 17, -12, -2, TANK_Z - 1, TANK_Z + 1, ROT),
    # Gurte: über die Schultern, vorne hinunter und um den Bauch
    *both('GurtOben', 5, 9, 17, 19, -13, 11, DUNKEL), *both('GurtVorn', 5, 9, -2, 17, 9, 11, DUNKEL), *both('GurtSeite', 14, 16, -2, 2, -13, 11, DUNKEL),
    box('GurtBauch', -14, 14, -2, 2, 9, 11, DUNKEL), box('Schnalle', -3, 3, -3, 3, 11, 12, GELB), *both('GurtHinten', 11, 16, -2, 2, -13, -11, DUNKEL)]
jetpack = node('Chest', (0, 0, 0), kids=teile); jetpack['shape']['settings']['isPiece'] = True
A_ = 'Items/Armors/HytaleBuddy/Jetpack'
textur = Image.fromarray(b.atlas[:next(h for h in (128, 256, 512) if h >= b.shelf[1] + b.shelf[2])])
out(f'Common/{A_}.blockymodel', {'nodes': [jetpack], 'format': 'prop', 'lod': 'auto'}); b.png(f'Common/{A_}.png', textur)

# ---------------------------------------------------------------- Bilder
ic = b.render([(jetpack, b.atlas)], 900, 900, 14, 215, 18, 0, 4); ic = ic.crop(ic.getbbox()); s = max(ic.size)
symbol = Image.new('RGBA', (s, s)); symbol.paste(ic, ((s - ic.width) // 2, (s - ic.height) // 2)); symbol = symbol.resize((60, 60), Image.LANCZOS).crop((-2, -2, 62, 62))
b.png('Common/Icons/ItemsGenerated/HB_Jetpack.png', symbol)
def figur(neigung, fuesse, haende, flammen):
    """Eine Spielerattrappe mit Jetpack, nur für Bilder."""
    p = puppe((0, 0, 0), haltung((0, 51, 0), neigung, spiegel(fuesse), spiegel(haende)))
    brust = next(k for k in next(k for k in p['children'] if k['name'] == 'Bauch')['children'] if k['name'] == 'Brust'); brust['children'].append(jetpack)
    kopf = next(k for k in brust['children'] if k['name'] == 'Kopf'); HAAR = (92, 56, 34)
    kopf['children'] += [box('HaarOben', -16, 16, 24, 31, -15, 16, HAAR), box('HaarHinten', -16, 16, 8, 24, -16, -8, HAAR), *both('HaarSeite', 15, 16, 14, 24, -8, 6, HAAR)]
    if flammen:
        for i, (breit, lang, farbe) in enumerate(((9, 24, (255, 130, 30)), (6, 32, (255, 196, 60)), (3, 38, (255, 246, 190)))):
            brust['children'] += both(f'Flamme{i}', TANK_X - breit // 2, TANK_X - breit // 2 + breit, DUESE_Y - lang, DUESE_Y - 1, TANK_Z - breit // 2, TANK_Z - breit // 2 + breit, farbe, 'glow')
    return p
flug = figur(14, (9, 6, -10, 0, 30), (30, 62, 14), True)
bild = b.render([(flug, b.atlas)], 2400, 2400, 12, 212, 16, 0, 65); bild = bild.crop(bild.getbbox()); bild.thumbnail((1080, 840), Image.LANCZOS)
v = Image.new('RGBA', (1200, 900)); v.paste(bild, ((1200 - bild.width) // 2, (900 - bild.height) // 2)); v.save(MOD / 'vorschau.png')
if len(sys.argv) > 1:
    steht = figur(0, (9, 0, 0, 0, 0), (20, 48, 2), False); t = Image.new('RGB', (1800, 700))
    for i, w in enumerate((180, 90, 0)): t.paste(b.bild([(steht, b.atlas)], 600, 700, 5, w, 8, 0, 60), (i * 600, 0))
    t.save(f'{sys.argv[1]}/pruefbild.png'); symbol.resize((256, 256)).save(f'{sys.argv[1]}/symbol.png')

# ---------------------------------------------------------------- Klang
SR = 44100; rng = np.random.default_rng(7); zeit = lambda T: np.arange(int(T * SR)) / SR
rausch = lambda n, k: np.convolve(rng.normal(size=n), np.ones(k) / k ** .5, 'same')
# Beide Enden des Fluggeräuschs sind weich und überlappen sich beim Wiederholen (1,5 Sekunden im Programm, 1,8 Sekunden Klang).
t = zeit(1.8); b.snd('Flug', (rausch(t.size, 22) + .5 * np.sin(2 * np.pi * 62 * t)) * np.minimum(1, t / .3) * np.clip((1.8 - t) / .3, 0, 1))
t = zeit(.7); b.snd('Start', (rausch(t.size, 12) * (np.exp(-t * 5) + np.exp(-t * 25)) + .5 * np.sin(2 * np.pi * np.cumsum(90 + 260 * t) / SR)) * np.clip((.7 - t) / .3, 0, 1) * np.minimum(1, t / .01))
for n, laut in (('Flug', -14), ('Start', -7)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_HB_Jetpack_{n}.json', {'Parent': 'SFX_Attn_Moderate', 'Layers': [{'Files': [f'Sounds/HytaleBuddy/Jetpack/{n}.ogg']}], 'Volume': laut})

# ---------------------------------------------------------------- Spieldaten
P = lambda x, y, z: {'X': x, 'Y': y, 'Z': z}
prozent = lambda a: [{'CalculationType': 'Percent', 'Amount': a}]
E_ = 'Server/Entity/Effects/HytaleBuddy/'
# Der Feuerstrahl des offiziellen Flammenwerfers. Er zeigt von sich aus nach hinten, darum kippt ihn die Drehung nach unten.
flammen = [{'SystemId': 'Flamethrower', 'TargetEntityPart': 'Entity', 'TargetNodeName': 'Chest', 'Scale': .35, 'ClearParticlesOnRemove': True,
    'PositionOffset': P(round(s * TANK_X / 64, 3), round(DUESE_Y / 64, 3), round(TANK_Z / 64, 3)), 'RotationOffset': {'Yaw': 0, 'Pitch': -90, 'Roll': 0}} for s in (1, -1)]
out(E_ + 'HB_Jetpack_Flammen.json', {'Name': 'server.items.HB_Jetpack.name', 'Infinite': True,
    'ApplicationEffects': {'Particles': flammen, 'LocalSoundEventId': 'SFX_HB_Jetpack_Start', 'WorldSoundEventId': 'SFX_HB_Jetpack_Start'}})
# Wer das Jetpack hoch oben ablegt, fällt unverletzt.
out(E_ + 'HB_Jetpack_Fallschutz.json', {'Name': 'server.items.HB_Jetpack.name', 'Duration': 15, 'OverlapBehavior': 'Overwrite', 'DamageResistance': {'Fall': prozent(1.0)}})
out('Server/Item/Items/HytaleBuddy/HB_Jetpack.json', {
    'TranslationProperties': {'Name': 'server.items.HB_Jetpack.name', 'Description': 'server.items.HB_Jetpack.description'},
    'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 40, 'MaxStack': 1, 'PlayerAnimationsId': 'Item', 'Model': f'{A_}.blockymodel', 'Texture': f'{A_}.png',
    'Icon': 'Icons/ItemsGenerated/HB_Jetpack.png', 'Interactions': {'Secondary': {'Interactions': [{'Type': 'EquipItem'}]}},
    # Der zusätzliche Sprung ist das Zeichen zum Abheben, siehe JetpackSystem.java.
    'Armor': {'ArmorSlot': 'Chest', 'BaseDamageResistance': 0, 'CosmeticsToHide': ['Cape'], 'MovementSettings': {'ExtraJumpCount': 1},
        'DamageResistance': {'Physical': prozent(.15), 'Projectile': prozent(.15), 'Fall': prozent(1.0)}},
    'Recipe': {'TimeSeconds': 5, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 20}],
        'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
# Runter: B am Controller. An der Tastatur sinkt man mit Ducken, darum ist dort keine Taste belegt.
out('Server/InputActions/HytaleBuddy_Jetpack_Down.json', {'Name': 'server.jetpack.taste.name', 'Description': 'server.jetpack.taste.text', 'GamepadButton': 'East'})
TEXTE = {'items.HB_Jetpack.name': 'Jetpack', 'items.HB_Jetpack.description': 'Wear it on your back. Jump, then jump again in the air to take off.',
    'jetpack.start': 'Jetpack ready! Jump, then jump again in the air to take off. Hold jump to go up. Hold crouch, or B on a controller, to go down and land.',
    'jetpack.taste.name': 'Jetpack: go down', 'jetpack.taste.text': 'Hold to go down with the jetpack and land'}
for sprache in ('en-US', 'de-DE'): out(f'Server/Languages/{sprache}/server.lang', ''.join(f'{k} = {v}\n' for k, v in TEXTE.items())) # überall Englisch, damit die Kinder es lernen
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'Jetpack', 'Version': VER, 'Description': 'A jetpack for your back. Take off, hover and fly wherever you like.',
    'Authors': [{'Name': 'Hytale-Buddy'}], 'Main': 'hytalebuddy.jetpack.Jetpack', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})

# ---------------------------------------------------------------- Programm
umgebung = {k: w for k, w in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}
subprocess.run(['/usr/lib/jvm/java-25-openjdk-amd64/bin/javac', '--release', '25', '-Xlint:deprecation', '-cp', os.path.expanduser('~/srv/Server-0.8.3.jar'), '-d', str(R),
    *map(str, sorted((HIER / 'java').rglob('*.java')))], check=True, env=umgebung)
