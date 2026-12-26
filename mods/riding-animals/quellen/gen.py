"""Erzeugt die Mod "Riding Animals" mit dem Säbelzahntiger in mods/riding-animals/inhalt und das Vorschaubild.
Aufruf: python3 mods/riding-animals/quellen/gen.py [ORDNER für Prüfbilder], danach pruefen.sh und werkzeuge/bauen.py. Braucht numpy, Pillow und ffmpeg.
Ein weiteres Tier ist eine eigene Datei wie tiger.py und ein weiterer Aufruf von spieldaten()."""
import shutil, sys
from pathlib import Path
from PIL import Image

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; VER = '1.0.0'
sys.path.insert(0, str(MOD.parent / 'kids-vehicles/quellen'))
import baukasten as b
b.R = str(MOD / 'inhalt'); b.I_ = 'Items/Animals/HytaleBuddy'; shutil.rmtree(b.R, ignore_errors=True)
import tiger as t
from fahrer import puppe, haltung, spiegel
out, P = b.out, b.P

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
        'InteractionInstruction': {'Instructions': [
            {'Continue': True, 'Sensor': {'Type': 'Any'}, 'Actions': [{'Type': 'SetInteractable', 'Interactable': True, 'Hint': f'server.interactionHints.{N}'}]},
            {'Sensor': {'Type': 'HasInteracted'}, 'Actions': [{'Type': 'PlaySound', 'SoundEventId': SPIEL + 'Alerted'}, {'Type': 'Mount', 'AnchorNodeName': 'Mount-Attachment', 'MovementConfig': f'{N}_Reiten'}]}]},
        'NameTranslationKey': f'server.npcRoles.{N}.name'})
    out(f'Server/Item/Interactions/HytaleBuddy/{N}_Rufen.json', {'Type': 'SpawnNPC', 'EntityId': N, 'SpawnOffset': P(0, .5, 0), 'AlternateSpawnMaxSearchDistance': 4, 'RequireFullCubeClearance': False, 'RunTime': .3, 'Effects': {'WorldSoundEventId': f'SFX_{N}_Schnurren'}})
    out(f'Server/Item/RootInteractions/HytaleBuddy/Root_{N}_Rufen.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'{N}_Rufen', 'Cooldown': 2}, 'Interactions': [f'{N}_Rufen']})
    out(f'Server/Item/Items/HytaleBuddy/{N}.json', {'TranslationProperties': {'Name': f'server.items.{N}.name', 'Description': f'server.items.{N}.description'},
        'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 50, 'MaxStack': 1, 'PlayerAnimationsId': 'Item', 'Model': f'{b.I_}/{N}_Item.blockymodel', 'Texture': f'{b.I_}/{N}_Item_Texture.png',
        'Icon': f'Icons/ItemsGenerated/{N}.png', 'Interactions': {'Secondary': f'Root_{N}_Rufen'},
        'Recipe': {'TimeSeconds': 5, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': eisen}], 'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
    b.TEXTE.update({f'items.{N}.name': titel, f'items.{N}.description': f'Right click the ground to call a {titel.lower()} you can ride. You can use this again and again.', f'npcRoles.{N}.name': titel, f'interactionHints.{N}': 'Press [{key}] to ride'})
spieldaten('Sabertooth Tiger', 10, 1.75, 18, 60, 1.35, .55, 1.4, 15)
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
for l in ('en-US', 'de-DE'): out(f'Server/Languages/{l}/server.lang', ''.join(f'{k} = {v}\n' for k, v in b.TEXTE.items()))
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'Riding-Animals', 'Version': VER, 'Description': 'Animals you can ride: a sabertooth tiger with a saddle.', 'Authors': [{'Name': 'Hytale-Buddy'}], 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})

# ---------------------------------------------------------------- Bilder
ic = b.render([(t.tiger, b.atlas)], 900, 900, 4, 35, 14, 0, 50); ic = ic.crop(ic.getbbox()); s = max(ic.size)
symbol = Image.new('RGBA', (s, s)); symbol.paste(ic, ((s - ic.width) // 2, (s - ic.height) // 2)); symbol = symbol.resize((60, 60), Image.LANCZOS).crop((-2, -2, 62, 62)); b.png(f'Common/Icons/ItemsGenerated/{b.NAME}.png', symbol)
def reiter(m): # Attrappe in der Reithaltung des Spiels, sitzt am Knoten im Körper und bewegt sich mit
    k = m['children'][0]; h = haltung((0, 6, 0), 6, spiegel((27, -34, 8, 12, 0)), spiegel((9, 14, 26)), knie=(1, .4, .8))
    p = puppe((0, t.SITZ - t.RUMPF_Y, t.SITZ_Z), h); finde = lambda n, name: next(x for x in n['children'] if x['name'] == name); HAAR = (92, 56, 34)
    finde(finde(finde(p, 'Bauch'), 'Brust'), 'Kopf')['children'] += [b.box('HaarOben', -16, 16, 24, 31, -15, 16, HAAR), b.box('HaarHinten', -16, 16, 8, 24, -16, -8, HAAR), *b.both('HaarSeite', 15, 16, 14, 24, -8, 6, HAAR)]
    k['children'].append(p); return m
bild = b.render([(reiter(t.pose(.62, t.FILME['Laufen'])), b.atlas)], 2400, 2400, 9, 42, 12, 0, 75); bild = bild.crop(bild.getbbox()); bild.thumbnail((1080, 840), Image.LANCZOS)
v = Image.new('RGBA', (1200, 900)); v.paste(bild, ((1200 - bild.width) // 2, (900 - bild.height) // 2)); v.save(MOD / 'vorschau.png')
if len(sys.argv) > 1:
    z = Path(sys.argv[1]); tafel = Image.new('RGB', (2000, 1000))
    for i, (yaw, pit) in enumerate(((35, 14), (90, 4), (0, 6), (180, 12), (215, 30), (0, 80))): tafel.paste(b.bild([(t.tiger, b.atlas)], 660, 500, 3.6, yaw, pit, 0, 55 if pit < 50 else 0), (i % 3 * 667, i // 3 * 500))
    tafel.save(z / 'modell.png'); film = Image.new('RGB', (6 * 330, 8 * 250))
    for y, n in enumerate(('Gehen', 'Laufen', 'Rennen', 'Sprung', 'Fallen', 'Treffer', 'Hinlegen', 'Stand')):
        for x in range(6): film.paste(b.bild([(reiter(t.pose(x / (6 if n in ('Gehen', 'Laufen', 'Rennen') else 5), t.FILME[n])), b.atlas)], 328, 248, 1.35, 90, 3, 0, 72), (x * 330, y * 250))
    film.save(z / 'film.png'); symbol.resize((256, 256)).save(z / 'symbol.png')
