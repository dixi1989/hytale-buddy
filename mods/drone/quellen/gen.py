"""Erzeugt die Mod "Drone" (Modelle, Texturen, Klang, Spieldaten, Programm) in mods/drone/inhalt und das Vorschaubild.
Aufruf: python3 mods/drone/quellen/gen.py [ORDNER für Prüfbilder], danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).

Der Gegenstand HB_Drone ist die Fernbedienung. Im Flug sieht der Spieler aus wie das Modell HB_Drone, alles Weitere macht DrohnenSystem.java.
Modellraum: Y oben, vorne = +Z, links = +X, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte."""
import json, math, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; R = MOD / 'inhalt'; VER = '1.1.0'
sys.path.insert(0, str(MOD.parent / 'kids-vehicles/quellen'))
import baukasten as b
from fahrer import puppe, haltung, spiegel
shutil.rmtree(R, ignore_errors=True); b.R = str(R); out, node, box, both, V = b.out, b.node, b.box, b.both, b.V
b.neu('Drone')
WEISS = (234, 238, 244); BLAU = (38, 120, 214); DUNKEL = (44, 48, 58); GRAU = (120, 130, 146); ORANGE = (255, 140, 40); CYAN = (90, 230, 255); ROT = (255, 70, 60); GRUEN = (90, 240, 120)
def roty(grad): q = b.rotx(grad); return {**q, 'x': 0, 'y': q['x']}

# ---------------------------------------------------------------- Modell: Drohne
MITTE = 13 # Höhe der Rumpfmitte. Um diesen Punkt neigt sich die Drohne.
def ausleger(name, winkel, licht): # Arm mit Motor, Rotor und Schutzring; winkel um die Hochachse, 0 = vorne
    ring = []
    for i in range(8): # acht gerade Stücke ergeben den Ring
        a = math.radians(i * 45); ring.append(node(f'Ring{i}-{name}', (14 * math.sin(a), 0, 14 * math.cos(a)), (12, 3, 2), BLAU, rot=roty(i * 45)))
    rotor = node(f'Rotor-{name}', (0, 6, 0), kids=[box(f'BlattA-{name}', -12, 12, 0, 1, -2, 2, DUNKEL), box(f'BlattB-{name}', -2, 2, 0, 1, -12, 12, DUNKEL), box(f'Nabe-{name}', -2, 2, -1, 3, -2, 2, ORANGE)])
    kopf = node(f'Kopf-{name}', (0, 1, 27), rot=roty(-winkel), kids=[box(f'Motor-{name}', -4, 4, -4, 5, -4, 4, GRAU, 'grille'), box(f'Licht-{name}', -2, 2, -6, -4, -2, 2, licht, 'glow'), rotor, node(f'Ring-{name}', (0, 4, 0), kids=ring)])
    return node(f'Arm-{name}', (0, 0, 0), rot=roty(winkel), kids=[box(f'Holm-{name}', -3, 3, -1, 3, 8, 25, DUNKEL), kopf])
kamera = node('Kamera', (0, -6, 11), kids=[box('KameraHalter', -2, 2, 1, 4, -2, 2, DUNKEL), box('KameraKopf', -5, 5, -4, 3, -4, 5, GRAU), box('KameraRing', -4, 4, -4, 3, 5, 6, DUNKEL), box('Linse', -2, 2, -2, 1, 6, 7, CYAN, 'glow')])
lage = node('Lage', (0, MITTE, 0), kids=[
    box('Rumpf', -9, 9, -4, 5, -14, 14, WEISS), box('Haube', -7, 7, 5, 8, -11, 8, WEISS), box('Streifen', -3, 3, 8, 9, -9, 6, ORANGE), box('Bauch', -7, 7, -6, -4, -11, 9, DUNKEL),
    box('Nase', -7, 7, -2, 4, 14, 17, BLAU), *both('Auge', 2, 6, 0, 3, 17, 18, CYAN, 'glow'), box('Heck', -6, 6, -2, 4, -17, -14, DUNKEL, 'grille'), box('Ruecklicht', -4, 4, 0, 2, -18, -17, ROT, 'glow'),
    box('Antenne', -1, 1, 8, 17, -9, -7, DUNKEL), box('AntenneSpitze', -1, 1, 17, 19, -9, -7, ROT, 'glow'),
    *both('Kufe', 9, 12, -13, -11, -12, 12, DUNKEL), *both('KufeV', 8, 10, -11, -4, 6, 8, DUNKEL), *both('KufeH', 8, 10, -11, -4, -8, -6, DUNKEL), kamera,
    *[ausleger(n, w, l) for n, w, l in (('VL', 48, GRUEN), ('HL', 132, ROT), ('HR', 228, ROT), ('VR', 312, GRUEN))]])
drohne = node('Drohne', (0, 0, 0), kids=[lage])

# ---------------------------------------------------------------- Modell: Fernbedienung
fern = node('Fernbedienung', (0, 0, 0), kids=[box('Gehaeuse', -10, 10, -2, 3, -6, 6, DUNKEL), *both('Griff', 7, 11, -4, 2, -9, -1, BLAU), box('Schirm', -5, 5, 3, 4, -1, 5, CYAN, 'glow'), box('Rahmen', -6, 6, 3, 4, 5, 6, GRAU),
    *both('Sockel', 5, 9, 3, 4, -5, -1, GRAU), *both('Hebel', 6, 8, 4, 8, -4, -2, WEISS), *both('Kappe', 5, 9, 8, 9, -5, -1, ORANGE), box('Taste', -2, 2, 3, 4, -5, -3, ROT, 'glow'),
    *both('Antenne', 7, 8, 2, 14, 4, 5, GRAU), *both('AntennenKopf', 6, 9, 14, 16, 3, 6, ORANGE)])
D = 'NPC/HytaleBuddy/Drone'; I_ = 'Items/Tools/HytaleBuddy'
textur = Image.fromarray(b.atlas[:next(h for h in (128, 256, 512) if h >= b.shelf[1] + b.shelf[2])])
out(f'Common/{D}/Model.blockymodel', {'nodes': [drohne], 'format': 'character', 'lod': 'auto'}); b.png(f'Common/{D}/Texture.png', textur)
out(f'Common/{I_}/HB_Drone.blockymodel', {'nodes': [node('R-Attachment', (0, 0, 0), kids=[node('Handle', (0, 0, 0), kids=[fern])])], 'format': 'prop', 'lod': 'auto'}); b.png(f'Common/{I_}/HB_Drone.png', textur)

# ---------------------------------------------------------------- Animationen (60 Bilder pro Sekunde)
DAUER = 120
def rotor(umdrehung, dauer, richtung): # Nach zwei Umdrehungen passt das Vorzeichen wieder, so springt nichts zurück.
    schritt = umdrehung // 4; assert umdrehung % 4 == 0 and dauer % (2 * umdrehung) == 0
    q = lambda i: {k: round(math.sin(math.radians(45 * i * richtung)), 5) if k == 'y' else round(math.cos(math.radians(45 * i)), 5) if k == 'w' else 0 for k in 'xyzw'}
    return [{'time': i * schritt, 'delta': q(i % 8), 'interpolationType': 'linear'} for i in range(dauer // schritt + 1)]
def flug(name, neigung, umdrehung, schweben): # neigung nach vorne in Grad, die Kamera gleicht sie aus
    N = {n: b.spur() for n in ('Lage', 'Kamera')}
    for t in range(0, DAUER + 1, 10):
        w = 2 * math.pi * t / DAUER; seite = 2 * schweben * math.sin(w); s = math.sin(math.radians(seite / 2))
        x = b.rotx(neigung + schweben * math.sin(2 * w)); c = math.cos(math.radians(seite / 2))
        N['Lage']['position'].append({'time': t, 'delta': V(0, 3 * schweben * math.sin(w), 0), 'interpolationType': 'smooth'})
        N['Lage']['orientation'].append({'time': t, 'delta': {'x': round(x['x'] * c, 5), 'y': round(-x['x'] * s, 5), 'z': round(x['w'] * s, 5), 'w': round(x['w'] * c, 5)}, 'interpolationType': 'smooth'})
        N['Kamera']['orientation'].append({'time': t, 'delta': b.rotx(-neigung), 'interpolationType': 'smooth'})
    if umdrehung:
        for n, r in (('VL', 1), ('HL', -1), ('HR', 1), ('VR', -1)): N[f'Rotor-{n}'] = b.spur(orientation=rotor(umdrehung, DAUER, r))
    b.anim(name, DAUER, N)
flug('Schweben', 0, 12, 1); flug('Vorwaerts', 16, 12, .6); flug('Schnell', 28, 12, .3); flug('Rueckwaerts', -12, 12, .6); flug('Aus', 0, 0, 0)

# ---------------------------------------------------------------- Bilder
def quadrat(bild, groesse, rand=2):
    bild = bild.crop(bild.getbbox()); s = max(bild.size); q = Image.new('RGBA', (s, s)); q.paste(bild, ((s - bild.width) // 2, (s - bild.height) // 2))
    return q.resize((groesse - 2 * rand,) * 2, Image.LANCZOS).crop((-rand, -rand, groesse - rand, groesse - rand))
symbolbild = b.render([(drohne, b.atlas)], 1000, 1000, 10, 35, 32, 0, 12); b.png('Common/Icons/ItemsGenerated/HB_Drone.png', quadrat(symbolbild, 64))
def ort(teil, x, y, z, dreh=0, neig=0): return node('Ort', (x, y, z), rot=roty(dreh), kids=[node('Neigung', (0, 0, 0), rot=b.rotx(neig), kids=[teil])])
def pilotfigur(): # Spielerattrappe mit Fernbedienung, nur für Bilder
    p = puppe((0, 0, 0), haltung((0, 51, 0), 0, spiegel((9, 0, 0, 0, 0)), spiegel((12, 62, 20)), kopf=-14))
    brust = next(k for k in next(k for k in p['children'] if k['name'] == 'Bauch')['children'] if k['name'] == 'Brust'); kopf = next(k for k in brust['children'] if k['name'] == 'Kopf'); HAAR = (92, 56, 34)
    kopf['children'] += [box('HaarOben', -16, 16, 24, 31, -15, 16, HAAR), box('HaarHinten', -16, 16, 8, 24, -16, -8, HAAR), *both('HaarSeite', 15, 16, 14, 24, -8, 6, HAAR)]
    return node('Pilotfigur', (0, 0, 0), kids=[p, node('Hand', (0, 64, 23), rot=b.rotx(-20), kids=[fern])])
szene = [(ort(pilotfigur(), -62, 0, -30, 25), b.atlas), (ort(drohne, 52, 92, 34, -14, 10), b.atlas)]
bild = b.render(szene, 2600, 2400, 11, 24, 12, 0, 70); bild = bild.crop(bild.getbbox()); bild.thumbnail((1080, 800), Image.LANCZOS)
v = Image.new('RGBA', (1200, 900)); v.paste(bild, ((1200 - bild.width) // 2, (900 - bild.height) // 2)); v.save(MOD / 'vorschau.png')
if len(sys.argv) > 1:
    t = Image.new('RGB', (1800, 1200))
    for i, (w, n) in enumerate(((0, 0), (90, 0), (180, 15), (35, 25), (215, 35), (35, -30))): t.paste(b.bild([(drohne, b.atlas)], 600, 600, 6, w, n, 0, 12), (i % 3 * 600, i // 3 * 600))
    t.save(f'{sys.argv[1]}/pruefbild.png'); b.bild([(fern, b.atlas)], 600, 600, 16, 35, 40, 0, 3).save(f'{sys.argv[1]}/fernbedienung.png'); v.save(f'{sys.argv[1]}/vorschau.png')

# ---------------------------------------------------------------- Klang
SR = 44100; rng = np.random.default_rng(11); zeit = lambda T: np.arange(int(T * SR)) / SR; ton = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR)
def surren(t, f): return sum(a * np.sin(2 * np.pi * np.cumsum(f * k) / SR) for k, a in ((1, .6), (2, .5), (3, .35), (5, .15)))
fest = lambda f: np.full(int(2 * SR), float(f)) # ganze Zahl an Schwingungen in 2 Sekunden, so ist die Schleife nahtlos
t = zeit(2); b.snd('Flug', surren(t, fest(110)) + .8 * surren(t, fest(113)) + .6 * surren(t, fest(167)) * (1 + .2 * np.sin(2 * np.pi * 3 * t)))
hoch = zeit(1.1); b.snd('Start', surren(hoch, 40 + 90 * np.minimum(1, hoch / .8)) * np.minimum(1, hoch / .15) * np.clip((1.1 - hoch) / .35, 0, 1))
b.snd('Zurueck', surren(hoch, 125 - 85 * np.minimum(1, hoch / .9)) * np.minimum(1, hoch / .05) * np.clip((1.1 - hoch) / .5, 0, 1))
t = zeit(.42); b.snd('Hupe', ton(np.where(t < .2, 880., 1175.)) * np.where((t < .15) | (t > .2), 1, 0) * np.minimum(1, t / .005) * np.clip((.42 - t) / .06, 0, 1))
S_ = 'SFX_HB_Drone_'
for n, laut in (('Flug', -17), ('Start', -9), ('Zurueck', -9), ('Hupe', -7)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/{S_}{n}.json', {'Parent': 'SFX_Attn_Moderate', 'Layers': [{'Files': [f'Sounds/HytaleBuddy/Drone/{n}.ogg']}], 'Volume': laut})

# ---------------------------------------------------------------- Spieldaten
P = lambda x, y, z: {'X': x, 'Y': y, 'Z': z}
A = lambda n, **k: {'Animations': [{'Animation': f'{D}/Animations/{n}.blockyanim', 'BlendingDuration': .25, 'SoundEventId': S_ + 'Flug', **k}]}
SETS = {'Schweben': 'Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide CrouchWalk CrouchWalkBackward Jump JumpWalk JumpRun JumpFar SwimJump Fall FallFar',
    'Vorwaerts': 'Walk Swim FluidWalk Run FluidRun Fly', 'Rueckwaerts': 'WalkBackward RunBackward SwimBackward FluidWalkBackward FlyBackward', 'Schnell': 'Sprint SwimFast FlyFast'}
animationen = {k: A(n) for n, ks in SETS.items() for k in ks.split()}
animationen['Death'] = {'Animations': [{'Animation': f'{D}/Animations/Aus.blockyanim', 'Looping': False}]}
out('Server/Models/HytaleBuddy/HB_Drone.json', {'Model': f'{D}/Model.blockymodel', 'Texture': f'{D}/Texture.png', 'EyeHeight': .3, 'CrouchOffset': 0, 'MinScale': 1, 'MaxScale': 1,
    'HitBox': {'Min': P(-.4, 0, -.4), 'Max': P(.4, .5, .4)}, 'AnimationSets': animationen, 'Light': {'Radius': 6, 'Color': '#bfeeff'}})
E_ = 'Server/Entity/Effects/HytaleBuddy/'; NAME = 'server.items.HB_Drone.name'
klang = lambda n: {'LocalSoundEventId': S_ + n, 'WorldSoundEventId': S_ + n}
# Das Programm gibt und nimmt diese Effekte. Namen mit "_Drin" am Ende lassen das Jetpack ruhen.
out(E_ + 'HB_Drone_Drin.json', {'Name': NAME, 'Infinite': True, 'ModelChange': 'HB_Drone', 'Invulnerable': True, 'StatusEffectIcon': 'Icons/ItemsGenerated/HB_Drone.png', 'ApplicationEffects': klang('Start')})
out(E_ + 'HB_Drone_Fallschutz.json', {'Name': NAME, 'Duration': 5, 'OverlapBehavior': 'Overwrite', 'DamageResistance': {'Fall': [{'CalculationType': 'Percent', 'Amount': 1.0}]}, 'ApplicationEffects': klang('Zurueck')})
out(E_ + 'HB_Drone_Turbo.json', {'Name': 'server.drone.turbo', 'Duration': 2.5, 'OverlapBehavior': 'Overwrite', 'ApplicationEffects': klang('Start')})
for n in ('Knopf', 'Heim'): out(E_ + f'HB_Drone_{n}.json', {'Name': NAME, 'Duration': .5, 'OverlapBehavior': 'Overwrite'})
wurzel = lambda n, pause, was: out(f'Server/Item/RootInteractions/HytaleBuddy/Root_HB_Drone_{n}.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'HB_Drone_{n}', 'Cooldown': pause}, 'Interactions': [was]})
gib = lambda e: {'Type': 'ApplyEffect', 'EffectId': f'HB_Drone_{e}', 'Entity': 'User'}
fliegt = lambda ja, nein=None: {'Type': 'EffectCondition', 'EntityEffectIds': ['HB_Drone_Drin'], 'Match': 'All', 'Entity': 'User', 'Next': ja, **({'Failed': nein} if nein else {})}
# Dieselben Knöpfe wie bei Mech und Drache: rechts gedrückt halten und Benutzen-Taste bringen zurück, Q macht schneller. Beim Benutzen kommen wie im Spiel zuerst Block und Lebewesen dran.
wurzel('Knopf', 1, fliegt({'Type': 'Charging', 'AllowIndefiniteHold': False, 'DisplayProgress': True, 'FailOnDamage': False, 'Next': {'0': {'Type': 'SendMessage', 'Key': 'server.drone.hold'}, '0.6': gib('Heim')}}, gib('Knopf')))
wurzel('Turbo', 6, fliegt(gib('Turbo')))
out('Server/Item/RootInteractions/HytaleBuddy/Root_HB_Drone_Benutzen.json', {'RequireNewClick': True, 'Interactions': [{'Type': 'UseBlock', 'Failed': {'Type': 'UseEntity', 'Failed': fliegt(gib('Heim'), {'Type': 'BreakBlock', 'Harvest': True})}}]})
wurzel('Hupe', .5, fliegt({'Type': 'Simple', 'RunTime': .1, 'Effects': klang('Hupe')}))
out('Server/Item/Items/HytaleBuddy/HB_Drone.json', {
    'TranslationProperties': {'Name': NAME, 'Description': 'server.items.HB_Drone.description'},
    'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 40, 'MaxStack': 1, 'PlayerAnimationsId': 'Item', 'Model': f'{I_}/HB_Drone.blockymodel', 'Texture': f'{I_}/HB_Drone.png',
    'Icon': 'Icons/ItemsGenerated/HB_Drone.png', 'Interactions': {'Primary': 'Root_HB_Drone_Hupe', 'Secondary': 'Root_HB_Drone_Knopf', 'Ability1': 'Root_HB_Drone_Turbo', 'Use': 'Root_HB_Drone_Benutzen'},
    'Recipe': {'TimeSeconds': 5, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 15}],
        'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
# Runter: B am Controller. An der Tastatur sinkt man mit Ducken, darum ist dort keine Taste belegt.
out('Server/InputActions/HytaleBuddy_Drone_Down.json', {'Name': 'server.drone.taste.name', 'Description': 'server.drone.taste.text', 'GamepadButton': 'East'})
TEXTE = {'items.HB_Drone.name': 'Drone', 'items.HB_Drone.description': 'Right click to fly the drone. While you fly: jump to go up, crouch (controller: B) to go down, left click beeps, Q makes it faster. To come back: press the use button, hold right click, or take another item in your hand.',
    'drone.start': 'You are flying the drone! Jump: up. Crouch, or B on a controller: down. Left click: beep. To come back: press the use button.', 'drone.hold': 'To come back: hold right click, or press the use button.', 'drone.turbo': 'Turbo',
    'drone.back': 'The drone is back.', 'drone.ground': 'Stand on the ground first. Then you can start the drone.', 'drone.busy': 'Get out or get off first. Then you can start the drone.',
    'drone.taste.name': 'Drone: go down', 'drone.taste.text': 'Hold to go down with the drone. Keep holding on the ground to come back'}
for sprache in ('en-US', 'de-DE'): out(f'Server/Languages/{sprache}/server.lang', ''.join(f'{k} = {v}\n' for k, v in TEXTE.items())) # überall Englisch, damit die Kinder es lernen
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'Drone', 'Version': VER, 'Description': 'Fly a small drone, look around from above and return to where you started.',
    'Authors': [{'Name': 'Hytale-Buddy'}], 'Main': 'hytalebuddy.drone.Drone', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})

# ---------------------------------------------------------------- Programm
umgebung = {k: w for k, w in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}
subprocess.run(['/usr/lib/jvm/java-25-openjdk-amd64/bin/javac', '--release', '25', '-Xlint:deprecation', '-cp', os.path.expanduser('~/srv/Server-0.8.3.jar'), '-d', str(R),
    *map(str, sorted((HIER / 'java').rglob('*.java')))], check=True, env=umgebung)
