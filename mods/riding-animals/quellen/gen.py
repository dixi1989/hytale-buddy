"""Erzeugt die Mod "Riding Animals" mit Säbelzahntiger und Feuerdrache in mods/riding-animals/inhalt und das Vorschaubild.
Aufruf: python3 mods/riding-animals/quellen/gen.py [ORDNER für Prüfbilder], danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar.
Ein weiteres Reittier am Boden ist eine eigene Datei wie tiger.py und ein weiterer Aufruf von spieldaten(). Der Drache ist anders gebaut, siehe drachendaten.py."""
import os, shutil, subprocess, sys
from pathlib import Path
from PIL import Image

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; VER = '1.2.0'
sys.path.insert(0, str(MOD.parent / 'kids-vehicles/quellen'))
import baukasten as b
b.R = str(MOD / 'inhalt'); b.I_ = 'Items/Animals/HytaleBuddy'; shutil.rmtree(b.R, ignore_errors=True)
import tiger as t
from fahrer import puppe, haltung, spiegel
out, P = b.out, b.P

def attrappe(sitz, h): # ein Kind als Reiter, nur für die Bilder. Im Spiel sitzt dort der Spieler.
    p = puppe(sitz, h); finde = lambda n, name: next(x for x in n['children'] if x['name'] == name); HAAR = (92, 56, 34)
    finde(finde(finde(p, 'Bauch'), 'Brust'), 'Kopf')['children'] += [b.box('HaarOben', -16, 16, 24, 31, -15, 16, HAAR), b.box('HaarHinten', -16, 16, 8, 24, -16, -8, HAAR), *b.both('HaarSeite', 15, 16, 14, 24, -8, 6, HAAR)]
    return p
def reiter(m, figur): m['children'][0]['children'].append(figur); return m # bewegt sich mit dem Körper des Tieres

# Geräusche des Tigers aus dem Spiel. Nur das Schnurren ist eigenes.
SPIEL = 'SFX_Tiger_Sabertooth_'
def spieldaten(titel, tempo, sprint, sprung, leben, augen, breite, hoehe, eisen):
    N = b.NAME; D = f'NPC/HytaleBuddy/{N}'
    A = lambda n, klang=None, **k: {'Animations': [{'Animation': f'{D}/Animations/{n}.blockyanim', 'BlendingDuration': .15, **({'SoundEventId': klang} if klang else {}), **k}]}
    S = {z: A('Stand') for z in 'Idle Crouch Alerted Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle'.split()}
    S |= {z: A('Gehen') for z in 'Walk CrouchWalk Swim SwimFast FluidWalk FluidRun Fly'.split()}
    S |= {z: A('Zurueck') for z in 'WalkBackward RunBackward CrouchWalkBackward SwimBackward FluidWalkBackward FlyBackward'.split()}
    S |= {'Run': A('Laufen', SPIEL + 'Run'), 'Sprint': A('Rennen', SPIEL + 'Run'), 'FlyFast': A('Laufen')}
    S |= {z: A('Sprung', Looping=False) for z in 'Jump JumpWalk JumpRun JumpFar SwimJump'.split()} | {z: A('Fallen') for z in 'Fall FallFar'.split()}
    S |= {'Hurt': A('Treffer', SPIEL + 'Hurt', Looping=False), 'Death': A('Hinlegen', Looping=False)}
    w = {'AngleRange': {'Max': 40, 'Min': -40}, 'TargetNodes': ['Head']}
    out(f'Server/Models/HytaleBuddy/{N}.json', {'Model': f'{D}/Model.blockymodel', 'Texture': f'{D}/Texture.png', 'EyeHeight': augen, 'MinScale': 1, 'MaxScale': 1,
        'HitBox': {'Min': P(-breite, 0, -breite), 'Max': P(breite, hoehe, breite)}, 'Camera': {'Pitch': w, 'Yaw': w}, 'AnimationSets': S})
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_{N}_Schnurren.json', {'Parent': 'SFX_Attn_Moderate', 'Layers': [{'Files': [f'Sounds/HytaleBuddy/{N}/Schnurren.ogg']}], 'Volume': -4})
    out(f'Server/Entity/MovementConfig/{N}_Reiten.json', {'Parent': 'Mount', 'BaseSpeed': tempo, 'JumpForce': sprung, 'ForwardRunSpeedMultiplier': 1.0, 'ForwardSprintSpeedMultiplier': sprint, 'Fly': 'Disabled'})
    # Ohne Reiter bleibt das Tier an seinem Platz und schaut Spielern nach, die in die Nähe kommen.
    out(f'Server/NPC/Roles/HytaleBuddy/{N}.json', {'Type': 'Generic', 'Appearance': N, 'MaxHealth': leben, 'KnockbackScale': 0, 'BreathesInWater': True,
        'DefaultPlayerAttitude': 'Neutral', 'DefaultNPCAttitude': 'Ignore', 'StartState': 'Idle', 'MotionControllerList': [{'Type': 'Walk'}],
        'Instructions': [{'Sensor': {'Type': 'State', 'State': 'Idle'}, 'Instructions': [
            {'Sensor': {'Type': 'Player', 'Range': 8}, 'HeadMotion': {'Type': 'Watch'}, 'BodyMotion': {'Type': 'Nothing'}}, {'Sensor': {'Type': 'Any'}, 'BodyMotion': {'Type': 'Nothing'}}]}],
        # Aufsteigen: ParkSystem.java und Aufsteigen.java. Die NPC-Aktion "Mount" bemerkt im Kreativmodus keinen Spieler.
        'NameTranslationKey': f'server.npcRoles.{N}.name'})
    out(f'Server/Item/Interactions/HytaleBuddy/{N}_Rufen.json', {'Type': 'SpawnNPC', 'EntityId': N, 'SpawnOffset': P(0, .5, 0), 'AlternateSpawnMaxSearchDistance': 4, 'RequireFullCubeClearance': False, 'RunTime': .3, 'Effects': {'WorldSoundEventId': f'SFX_{N}_Schnurren'}})
    out(f'Server/Item/RootInteractions/HytaleBuddy/Root_{N}_Rufen.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'{N}_Rufen', 'Cooldown': 2}, 'Interactions': [f'{N}_Rufen']})
    out(f'Server/Item/Items/HytaleBuddy/{N}.json', {'TranslationProperties': {'Name': f'server.items.{N}.name', 'Description': f'server.items.{N}.description'},
        'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 50, 'MaxStack': 1, 'PlayerAnimationsId': 'Item', 'Model': f'{b.I_}/{N}_Item.blockymodel', 'Texture': f'{b.I_}/{N}_Item_Texture.png',
        'Icon': f'Icons/ItemsGenerated/{N}.png', 'Interactions': {'Secondary': f'Root_{N}_Rufen'},
        'Recipe': {'TimeSeconds': 5, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': eisen}], 'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
    b.TEXTE.update({f'items.{N}.name': titel, f'items.{N}.description': f'Right click the ground to call a {titel.lower()} you can ride. You can use this again and again.', f'npcRoles.{N}.name': titel, f'interactionHints.{N}': 'Press [{key}] to ride'})
spieldaten('Sabertooth Tiger', 10, 1.75, 18, 60, 1.35, .55, 1.4, 15); TIGER, TA, REITER = b.NAME, b.atlas, attrappe((0, t.SITZ - t.RUMPF_Y, t.SITZ_Z), haltung((0, 6, 0), 6, spiegel((27, -34, 8, 12, 0)), spiegel((9, 14, 26)), knie=(1, .4, .8)))
import drache as d, drachendaten; DA = b.atlas; KIND = attrappe((0, d.SITZ, d.SITZ_Z), d.HALTUNG) # ab hier gehört das Texturblatt dem Drachen
# Benutzen-Taste an einem Tier (Aufsteigen.java)
out('Server/Item/Interactions/HytaleBuddy/HB_Tier_Aufsteigen.json', {'Type': 'HB_AnimalMount'})
out('Server/Item/RootInteractions/HytaleBuddy/Root_HB_Tier_Aufsteigen.json', {'RequireNewClick': True, 'Cooldown': {'Id': 'HB_Tier_Aufsteigen', 'Cooldown': .3}, 'Interactions': ['HB_Tier_Aufsteigen']})
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
for l in ('en-US', 'de-DE'): out(f'Server/Languages/{l}/server.lang', ''.join(f'{k} = {v}\n' for k, v in b.TEXTE.items()))
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'Riding-Animals', 'Version': VER, 'Description': 'Animals you can ride: a sabertooth tiger and a fire dragon that flies.', 'Authors': [{'Name': 'Hytale-Buddy'}], 'Main': 'hytalebuddy.ridinganimals.RidingAnimals', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})

subprocess.run(['/usr/lib/jvm/java-25-openjdk-amd64/bin/javac', '--release', '25', '-Xlint:deprecation', '-cp', os.path.expanduser('~/srv/Server-0.8.3.jar'), '-d', b.R, *map(str, sorted(HIER.glob('java/**/*.java')))],
    check=True, env={k: v for k, v in os.environ.items() if k != 'JAVA_TOOL_OPTIONS'})

# ---------------------------------------------------------------- Bilder
def symbol(name, szene, mass, mitte):
    ic = b.render(szene, 900, 900, mass, 35, 14, 0, mitte); ic = ic.crop(ic.getbbox()); s = max(ic.size)
    im = Image.new('RGBA', (s, s)); im.paste(ic, ((s - ic.width) // 2, (s - ic.height) // 2)); im = im.resize((60, 60), Image.LANCZOS).crop((-2, -2, 62, 62)); b.png(f'Common/Icons/ItemsGenerated/{name}.png', im); return im
symbole = [symbol(TIGER, [(t.tiger, TA)], 4, 50), symbol(d.NAME, [(d.pose(d.modell, .95, d.FILME['Schweben']), DA)], 3, 70)]
def ausschnitt(szene, mass, yaw, neig, mitte, gross): im = b.render(szene, 2400, 2000, mass, yaw, neig, 0, mitte); im = im.crop(im.getbbox()); im.thumbnail(gross, Image.LANCZOS); return im
v = Image.new('RGBA', (1200, 900)); maul = lambda p: d.FILME['Fliegen'](p) | {'Kiefer': (30, 0, 0), 'Hals0': (14, 0, 0)}; feuer = reiter(d.pose(d.modell, .02, maul), KIND)
def flammen(n): # gemalte Flammen vor dem Maul; im Spiel kommen dort die Flammen des Flammenwerfers
    if n['name'] == 'Head':
        for i in range(70):
            z = i / 70; x, y = ((i * p % 101 / 50 - 1) * (2 + 17 * z) for p in (37, 61)); n['children'].append(b.node(f'Fl{i}', (x, y - 5, 40 + 84 * z), (3 + i % 5 + round(5 * z),) * 3, ((255, 240, 160), (255, 196, 80), (255, 140, 40), (236, 84, 30))[min(3, int(z * 2.6) + i % 2)], 'glow', b.rotz(i * 40)))
    for k in n['children']: flammen(k)
flammen(feuer); gross = ausschnitt([(feuer, DA)], 5, 42, 14, 75, (1180, 780)); klein = ausschnitt([(reiter(t.pose(.62, t.FILME['Laufen']), REITER), TA)], 6, 42, 12, 75, (400, 390))
v.alpha_composite(gross, (10, 10)); v.alpha_composite(klein, (1170 - klein.width, 890 - klein.height)); v.save(MOD / 'vorschau.png')
if len(sys.argv) > 1: # Prüfbilder: Modell von allen Seiten, und jede Bewegung als Reihe von Bildern
    z = Path(sys.argv[1])
    def film(name, szene, filme, mass, mitte, yaw):
        im = Image.new('RGB', (6 * 330, len(filme) * 250))
        for y, n in enumerate(filme):
            for x in range(6): im.paste(b.bild([szene(n, x / 6)], 328, 248, mass, yaw, 8, 0, mitte), (x * 330, y * 250))
        im.save(z / f'{name}.png')
    film('tiger', lambda n, p: (reiter(t.pose(p, t.FILME[n]), REITER), TA), ('Gehen', 'Laufen', 'Rennen', 'Sprung', 'Fallen', 'Treffer', 'Hinlegen', 'Stand'), 1.35, 72, 90)
    film('drache', lambda n, p: (reiter(d.pose(d.modell, p, d.FILME[n]), KIND), DA), ('Schweben', 'Fliegen', 'Schnellflug', 'Rueckwaerts', 'Segeln', 'Stand', 'Hinlegen'), .95, 80, 60)
    tafel = Image.new('RGB', (2000, 1500))
    for i, (n, yaw, pit) in enumerate((('Stand', 35, 14), ('Stand', 90, 4), ('Stand', 0, 6), ('Stand', 215, 25), ('Schweben', 35, 10), ('Fliegen', 90, 4), ('Fliegen', 180, 20), ('Fliegen', 0, 85), ('Schnellflug', 40, 12))):
        m = d.pose(d.modell, .15 if n != 'Stand' else 0, d.FILME[n]); tafel.paste(b.bild([(m if n == 'Stand' else reiter(m, KIND), DA)], 660, 495, 2.1, yaw, pit, 0, 75 if pit < 50 else 0), (i % 3 * 667, i // 3 * 500))
    tafel.save(z / 'modell.png'); tafel = Image.new('RGBA', (512, 256)); [tafel.paste(s.resize((256, 256)), (i * 256, 0)) for i, s in enumerate(symbole)]; tafel.save(z / 'symbol.png')
