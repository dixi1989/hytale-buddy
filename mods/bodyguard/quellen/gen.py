"""Erzeugt die Mod "Bodyguard" (Figur, Funkgerät, Klang, Spieldaten, Programm) in mods/bodyguard/inhalt und das Vorschaubild.
Aufruf: python3 mods/bodyguard/quellen/gen.py [ORDNER für Prüfbilder], danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).

Der Gegenstand HB_Bodyguard ist das Funkgerät. Die Rolle HB_Bodyguard läuft nur zu einem Punkt, alles Weitere macht Wache.java."""
import os, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; VER = '1.0.0'
sys.path.insert(0, str(MOD.parent / 'kids-vehicles/quellen'))
import baukasten as b
b.R = str(MOD / 'inhalt'); shutil.rmtree(b.R, ignore_errors=True)
import figur as f
out, P, node = b.out, b.P, b.node; N = f.NAME; D = f'NPC/HytaleBuddy/{N}'; SFX = f'SFX_{N}_'; I_ = 'Items/Tools/HytaleBuddy'
LEBEN, TEMPO = 400, 10

# ---------------------------------------------------------------- Modell und Verhalten
textur = Image.fromarray(b.atlas[:next(h for h in (128, 256, 512, 1024) if h >= b.shelf[1] + b.shelf[2])])
out(f'Common/{D}/Model.blockymodel', {'nodes': [f.GANZ], 'format': 'character', 'lod': 'auto'}); b.png(f'Common/{D}/Texture.png', textur)
out(f'Common/{I_}/{N}.blockymodel', {'nodes': [node('R-Attachment', (0, 0, 0), kids=[node('Handle', (0, 0, 0), kids=[f.funk])])], 'format': 'prop', 'lod': 'auto'}); b.png(f'Common/{I_}/{N}.png', textur)
A = lambda n, **k: {'Animations': [{'Animation': f'{D}/Animations/{n}.blockyanim', 'BlendingDuration': .15, **k}]}
SETS = {'Stand': 'Idle Alerted Spawn Crouch CrouchSlide SwimIdle SwimFloat SwimSink FluidIdle FlyIdle', 'Gehen': 'Walk CrouchWalk Swim FluidWalk Fly', 'Rennen': 'Run Sprint SwimFast FluidRun FlyFast',
    'Zurueck': 'WalkBackward RunBackward CrouchWalkBackward SwimBackward FluidWalkBackward FlyBackward', 'Fallen': 'Fall FallFar Jump JumpWalk JumpRun JumpFar SwimJump'}
saetze = {z: A(n) for n, zs in SETS.items() for z in zs.split()} | {'Hurt': A('Treffer', Looping=False), 'Death': A('Pause', Looping=False)}
out(f'Server/Models/HytaleBuddy/{N}.json', {'Model': f'{D}/Model.blockymodel', 'Texture': f'{D}/Texture.png', 'EyeHeight': 1.75, 'MinScale': 1, 'MaxScale': 1, 'HitBox': {'Min': P(-.4, 0, -.4), 'Max': P(.4, 1.9, .4)}, 'AnimationSets': saetze})
out(f'Server/NPC/Roles/HytaleBuddy/{N}.json', {'Type': 'Generic', 'Appearance': N, 'MaxHealth': LEBEN, 'KnockbackScale': .15, 'BreathesInWater': True, 'DefaultPlayerAttitude': 'Ignore', 'DefaultNPCAttitude': 'Ignore',
    'ApplySeparation': True, 'SeparationDistance': 1.2, 'SpawnLockTime': .1, 'DeathAnimationTime': 1,
    'MotionControllerList': [{'Type': 'Walk', 'MaxWalkSpeed': TEMPO, 'Acceleration': 26, 'Gravity': 24, 'MaxFallSpeed': 30, 'MaxRotationSpeed': 420, 'MaxClimbHeight': 1.3}],
    # Wohin er läuft und wen er angreift, bestimmt das Programm. Die Rolle läuft nur zum Punkt "Ziel".
    'Instructions': [{'Sensor': {'Type': 'ReadPosition', 'Slot': 'Ziel', 'Range': 100, 'MinRange': .7}, 'BodyMotion': {'Type': 'Seek', 'StopDistance': .6, 'SlowDownDistance': 3, 'UsePathfinder': True, 'RecomputeDistance': 1.2, 'MaxPathLength': 120, 'MaxOpenNodes': 600, 'MaxTotalNodes': 3000}},
        {'BodyMotion': {'Type': 'Nothing'}}], 'NameTranslationKey': f'server.npcRoles.{N}.name'})
bew = lambda n, schleife=False: {**dict.fromkeys(('ThirdPerson', 'ThirdPersonMoving'), f'{D}/Animations/{n}.blockyanim'), 'Speed': 1, 'BlendingDuration': .08, 'Looping': schleife, 'KeepPreviousFirstPersonAnimation': True}
out(f'Server/Item/Animations/{N}.json', {'Parent': 'Item', 'Animations': {**{n: bew(n) for n in ('Schlag', 'Laser', 'Salut')}, 'Pause': bew('Pause', True)}})

# ---------------------------------------------------------------- Klang und Teilchen
f.klaenge()
for n, laut, art in (('Rufen', -7, 'Moderate'), ('Bleib', -7, 'Moderate'), ('Heim', -7, 'Moderate'), ('Schlag', -3, 'Moderate'), ('Laser', -8, 'Moderate'), ('Pause', -4, 'Moderate')):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/{SFX}{n}.json', {'Parent': f'SFX_Attn_{art}', 'Layers': [{'Files': [f'Sounds/HytaleBuddy/{N}/{n}.ogg'], 'RandomSettings': {'MinPitch': -1, 'MaxPitch': 1}}], 'Volume': laut})
y, x = np.mgrid[0:32, 0:32] - 15.5; r = np.hypot(x, y); deckt = np.clip(1.25 * (1 - r / 15.5), 0, 1) ** 1.4
b.png(f'Common/Particles/HytaleBuddy/{N}_Licht.png', Image.fromarray(np.dstack([np.full((32, 32, 3), 255, np.uint8), (deckt * 255).astype(np.uint8)]), 'RGBA'))
sp = lambda a, e: {'Min': a, 'Max': e}
def teilchen(name, hell, dunkel, zahl, gross, tempo, weit, hoch, dauer):
    n = f'{N}_{name}'; stufe = lambda deckt, farbe, g: {'FrameIndex': sp(0, 0), 'Opacity': deckt, 'Color': farbe, 'Scale': {'X': sp(g * .8, g)}}
    out(f'Server/Particles/HytaleBuddy/{N}/{n}.particlespawner', {'RenderMode': 'BlendAdd', 'ParticleRotationInfluence': 'Billboard', 'LinearFiltering': True, 'LightInfluence': 0, 'MaxConcurrentParticles': zahl, 'ParticleLifeSpan': sp(dauer * .7, dauer), 'SpawnRate': sp(1, 1),
        'EmitOffset': {'X': sp(-weit, weit), 'Y': sp(0, hoch), 'Z': sp(-weit, weit)}, 'Particle': {'Texture': f'Particles/HytaleBuddy/{N}_Licht.png', 'FrameSize': {'Width': 32, 'Height': 32}, 'ScaleRatioConstraint': 'OneToOne',
            'InitialAnimationFrame': stufe(1, hell, gross), 'Animation': {'0': stufe(1, hell, gross), '100': stufe(0, dunkel, gross * .4)}}, 'InitialVelocity': {'Speed': sp(tempo * .4, tempo), 'Yaw': sp(-180, 180), 'Pitch': sp(-30, 90)}, 'SpawnBurst': True, 'TotalParticles': sp(max(1, zahl * 2 // 3), zahl)})
    out(f'Server/Particles/HytaleBuddy/{N}/{n}.particlesystem', {'Spawners': [{'SpawnerId': n, 'PositionOffset': P(0, 0, 0)}], 'LifeSpan': dauer + .1, 'CullDistance': 64, 'BoundingRadius': 3, 'IsImportant': True})
teilchen('Strahl', '#ff6a5a', '#ff1010', 2, .34, .05, .02, .02, .22); teilchen('Funken', '#ffd0a0', '#ff3020', 10, .24, 3, .1, .1, .4); teilchen('Wumms', '#fff2b0', '#ffa030', 12, .32, 3.4, .15, .15, .35); teilchen('Da', '#bfeaff', '#3a90e0', 22, .4, 1.4, .5, 1.8, .7)

# ---------------------------------------------------------------- Funkgerät
WI, RI = 'Server/Item/Interactions/HytaleBuddy/', 'Server/Item/RootInteractions/HytaleBuddy/'
knopf = lambda a: {'Type': 'HB_BodyguardKnopf', 'Action': a}
out(RI + f'Root_{N}_Funken.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'{N}_Funken', 'Cooldown': .8}, 'Interactions': [{'Type': 'Charging', 'AllowIndefiniteHold': False, 'DisplayProgress': True, 'FailOnDamage': False, 'Next': {'0': knopf('Rufen'), '0.6': knopf('Heim')}}]})
out(f'Server/Item/Items/HytaleBuddy/{N}.json', {'TranslationProperties': {'Name': f'server.items.{N}.name', 'Description': f'server.items.{N}.description'},
    'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 50, 'MaxStack': 1, 'PlayerAnimationsId': 'Item', 'Model': f'{I_}/{N}.blockymodel', 'Texture': f'{I_}/{N}.png', 'Icon': f'Icons/ItemsGenerated/{N}.png',
    'Interactions': {'Secondary': f'Root_{N}_Funken'}, 'Recipe': {'TimeSeconds': 5, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 10}], 'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
TEXTE = {f'items.{N}.name': 'Bodyguard Radio', f'items.{N}.description': 'Right click to call your bodyguard. He follows you and fights the monsters that attack you. Right click again: he guards this place, or follows you again. Hold right click: he goes home.',
    f'npcRoles.{N}.name': 'Bodyguard', 'bodyguard.da': 'Your bodyguard is here! He follows you and protects you.', 'bodyguard.bleib': 'Your bodyguard guards this place now.', 'bodyguard.folge': 'Your bodyguard follows you again.',
    'bodyguard.heim': 'Your bodyguard goes home. Right click to call him again.', 'bodyguard.keiner': 'Your bodyguard is not here. Right click to call him.', 'bodyguard.boden': 'Your bodyguard comes as soon as you stand on the ground.',
    'bodyguard.pause': 'Your bodyguard needs a short rest. Watch out!', 'bodyguard.fit': 'Your bodyguard is fit again.'}
for l in ('en-US', 'de-DE'): out(f'Server/Languages/{l}/server.lang', ''.join(f'{k} = {v}\n' for k, v in TEXTE.items()))      # überall Englisch, damit die Kinder es lernen
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'Bodyguard', 'Version': VER, 'Description': 'Call a bodyguard who follows you and fights the monsters that attack you.', 'Authors': [{'Name': 'Hytale-Buddy'}], 'Main': 'hytalebuddy.bodyguard.Bodyguard', 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})

# ---------------------------------------------------------------- Programm
umgebung = {k: w for k, w in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}
subprocess.run(['/usr/lib/jvm/java-25-openjdk-amd64/bin/javac', '--release', '25', '-Xlint:deprecation', '-cp', os.path.expanduser('~/srv/Server-0.8.3.jar'), '-d', b.R, *map(str, sorted((HIER / 'java').rglob('*.java')))], check=True, env=umgebung)

# ---------------------------------------------------------------- Bilder
def quadrat(bild, g, rand=2):
    bild = bild.crop(bild.getbbox()); s = max(bild.size); z = Image.new('RGBA', (s, s)); z.paste(bild, ((s - bild.width) // 2, (s - bild.height) // 2)); return z.resize((g - 2 * rand,) * 2, Image.LANCZOS).crop((-rand, -rand, g - rand, g - rand))
portraet = b.render([(f.GANZ, b.atlas)], 800, 800, 8, 24, 6, 0, 118).crop((0, 0, 800, 640)); b.png(f'Common/Icons/ItemsGenerated/{N}.png', quadrat(portraet, 64))
def frei(name, p, hoch, yaw, nei=8): v = b.render([(f.pose(p, name), b.atlas)], 2000, 1900, 10, yaw, nei, 0, 74); v = v.crop(v.getbbox()); return v.resize((round(v.width * hoch / v.height), hoch), Image.LANCZOS)
bild = Image.new('RGBA', (1200, 900)); schlag = frei('Schlag', .5, 640, -38); laser = frei('Laser', .5, 640, 40); g0 = frei('Stand', 0, 840, 14)
strahl = Image.new('RGBA', bild.size); stift = ImageDraw.Draw(strahl)       # der Laser aus der Brille
for dick, farbe in ((20, (255, 60, 50, 90)), (11, (255, 70, 60, 255)), (4, (255, 225, 215, 255))):
    for o in ((126, 320), (190, 328)): stift.line([o, (0, o[1] + 40)], farbe, dick)
bild.alpha_composite(laser, (20, 240)); bild.alpha_composite(strahl); bild.alpha_composite(schlag, (1180 - schlag.width, 240)); bild.alpha_composite(g0, ((1200 - g0.width) // 2, 40)); bild.save(MOD / 'vorschau.png')
if len(sys.argv) > 1:       # Prüfbilder: jede Bewegung als Reihe von Bildern
    z = Path(sys.argv[1]); im = Image.new('RGB', (8 * 220, len(f.FILME) * 220))
    for j, n in enumerate(f.FILME):
        for i in range(8): im.paste(b.bild([(f.pose(i / 7, n), b.atlas)], 218, 218, 1.3, 35, 10, 0, 74), (i * 220, j * 220))
    im.save(z / 'filme.png'); Image.open(Path(b.R) / f'Common/Icons/ItemsGenerated/{N}.png').resize((384, 384), Image.NEAREST).save(z / 'symbol.png'); b.bild([(f.funk, b.atlas)], 400, 400, 9, 30, 15, 0, 10).save(z / 'funk.png')
