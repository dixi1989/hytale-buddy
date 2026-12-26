"""Erzeugt die Mod "Silly Monsters" mit dem Poop Monster in mods/silly-monsters/inhalt und das Vorschaubild.
Aufruf: python3 mods/silly-monsters/quellen/gen.py [ORDNER für Prüfbilder], danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow und ffmpeg. Die Mod hat kein eigenes Programm.

Ein weiteres Monster: eine eigene Datei wie haufen.py (Modell, Bewegungen, Klänge) und hier ein Abschnitt mit seinen Angriffen und ein Aufruf von monster()."""
import shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image

HIER = Path(__file__).resolve().parent; MOD = HIER.parent; VER = '1.0.0'
sys.path.insert(0, str(MOD.parent / 'kids-vehicles/quellen'))
import baukasten as b
b.R = str(MOD / 'inhalt'); b.I_ = 'Items/Monsters/HytaleBuddy'; shutil.rmtree(b.R, ignore_errors=True)
import haufen as h
out, P = b.out, b.P; N = h.NAME; D = f'NPC/HytaleBuddy/{N}'; SFX = f'SFX_{N}_'
I, RI = f'Server/Item/Interactions/HytaleBuddy/{N}/', f'Server/Item/RootInteractions/HytaleBuddy/{N}/'

# ---------------------------------------------------------------- für jedes Monster gleich: Modell, Verhalten und der Gegenstand zum Rufen
def monster(titel, artikel, leben, tempo, augen, breite, hoehe, eisen, regeln, sprueche, **modell):
    A = lambda n, klang=None, **k: {'Animations': [{'Animation': f'{D}/Animations/{n}.blockyanim', 'BlendingDuration': .15, **({'SoundEventId': SFX + klang} if klang else {}), **k}]}
    S = {z: A('Stand') for z in 'Idle Alerted Spawn Crouch CrouchSlide SwimIdle SwimFloat SwimSink FluidIdle FlyIdle'.split()}
    S |= {z: A('Gehen', 'Hopser') for z in 'Walk CrouchWalk Swim SwimFast FluidWalk FluidRun Fly FlyFast'.split()} | {z: A('Rennen', 'Hopser') for z in 'Run Sprint'.split()}
    S |= {z: A('Zurueck') for z in 'WalkBackward RunBackward CrouchWalkBackward SwimBackward FluidWalkBackward FlyBackward'.split()} | {z: A('Fallen') for z in 'Fall FallFar Jump JumpWalk JumpRun JumpFar SwimJump'.split()}
    S |= {'Hurt': A('Treffer', 'Aua', Looping=False), 'Death': A('Tod', 'Ende', Looping=False)}
    out(f'Server/Models/HytaleBuddy/{N}.json', {'Model': f'{D}/Model.blockymodel', 'Texture': f'{D}/Texture.png', 'EyeHeight': augen, 'MinScale': 1, 'MaxScale': 1,
        'HitBox': {'Min': P(-breite, 0, -breite), 'Max': P(breite, hoehe, breite)}, 'AnimationSets': S, **modell})
    out(f'Server/NPC/Roles/HytaleBuddy/{N}.json', {'Type': 'Generic', 'Appearance': N, 'MaxHealth': leben, 'KnockbackScale': .1, 'BreathesInWater': True, 'DefaultPlayerAttitude': 'Hostile', 'DefaultNPCAttitude': 'Ignore',
        'ApplySeparation': True, 'SeparationDistance': 2.0, 'SpawnLockTime': 1.0, 'SpawnParticles': f'{N}_Splat', 'DeathAnimationTime': 2.2, 'DeathParticles': f'{N}_Splat',
        'MotionControllerList': [{'Type': 'Walk', 'MaxWalkSpeed': tempo, 'Acceleration': 10, 'Gravity': 20, 'MaxFallSpeed': 20, 'MaxRotationSpeed': 160}],
        # Ohne Spieler in Sicht hüpft es gemütlich herum.
        'Instructions': [*regeln, {'Sensor': {'Type': 'Any'}, 'BodyMotion': {'Type': 'WanderInCircle', 'Radius': 8, 'RelativeSpeed': .4}}], 'NameTranslationKey': f'server.npcRoles.{N}.name'})
    out(I + f'{N}_Rufen.json', {'Type': 'SpawnNPC', 'EntityId': N, 'SpawnOffset': P(0, .5, 0), 'AlternateSpawnMaxSearchDistance': 6, 'RequireFullCubeClearance': False, 'RunTime': .3, 'Effects': {'WorldSoundEventId': SFX + 'Rufen'}})
    out(RI + f'Root_{N}_Rufen.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'{N}_Rufen', 'Cooldown': 3}, 'Interactions': [f'{N}_Rufen']})
    out(f'Server/Item/Items/HytaleBuddy/{N}.json', {'TranslationProperties': {'Name': f'server.items.{N}.name', 'Description': f'server.items.{N}.description'},
        'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 50, 'MaxStack': 1, 'PlayerAnimationsId': 'Item', 'Model': f'{b.I_}/{N}_Item.blockymodel', 'Texture': f'{b.I_}/{N}_Item_Texture.png',
        'Icon': f'Icons/ItemsGenerated/{N}.png', 'Interactions': {'Secondary': f'Root_{N}_Rufen'},
        'Recipe': {'TimeSeconds': 5, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': eisen}], 'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
    b.TEXTE.update({f'items.{N}.name': titel, f'items.{N}.description': f'Right click the ground to call {artikel} {titel.lower()}. {sprueche} You can use this again and again.', f'npcRoles.{N}.name': titel})

def klang(name, laut, art='Moderate'): out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/{SFX}{name}.json', {'Parent': f'SFX_Attn_{art}', 'Layers': [{'Files': [f'Sounds/HytaleBuddy/{N}/{name}.ogg'], 'RandomSettings': {'MinPitch': -2, 'MaxPitch': 2}}], 'Volume': laut})
for n, laut, art in (('Rufen', -2, 'Loud'), ('Wurf', -5, 'Moderate'), ('Salve', -3, 'Loud'), ('Platsch', -4, 'Moderate'), ('Plumps', -2, 'Loud'), ('Hopser', -12, 'Moderate'), ('Aua', -7, 'Moderate'), ('Ende', -1, 'Loud')): klang(n, laut, art)

# ---------------------------------------------------------------- Teilchen: braune Spritzer und grüner Mief
y, x = np.mgrid[0:32, 0:32] - 15.5; r = np.hypot(x, y)
for name, deckt in (('Klecks', np.clip((13 - r - 1.5 * np.sin(np.arctan2(y, x) * 5)) / 2, 0, 1)), ('Mief', np.clip(1 - r / 15, 0, 1) ** 1.3)):
    b.png(f'Common/Particles/HytaleBuddy/{N}_{name}.png', Image.fromarray(np.dstack([np.full((32, 32, 3), 255, np.uint8), (deckt * 255).astype(np.uint8)]), 'RGBA'))
sp = lambda a, e: {'Min': a, 'Max': e}
def teilchen(name, bild, farben, zahl, gross, tempo, weit, hoch, dauer, neigung, rate=None):
    stufe = lambda deckt, farbe, a, e: {'FrameIndex': sp(0, 0), 'Opacity': deckt, 'Color': farbe, 'Scale': {'X': sp(a, e)}}
    anfang = stufe(1 if not rate else 0, farben[0], gross * .6, gross)
    out(f'Server/Particles/HytaleBuddy/{N}/{name}.particlespawner', {'RenderMode': 'BlendLinear', 'ParticleRotationInfluence': 'Billboard', 'LinearFiltering': True, 'LightInfluence': .7, 'MaxConcurrentParticles': zahl, 'ParticleLifeSpan': sp(dauer * .6, dauer),
        'SpawnRate': sp(*(rate or (1, 1))), 'EmitOffset': {'X': sp(-weit, weit), 'Y': sp(0, hoch), 'Z': sp(-weit, weit)},
        'Particle': {'Texture': f'Particles/HytaleBuddy/{N}_{bild}.png', 'FrameSize': {'Width': 32, 'Height': 32}, 'ScaleRatioConstraint': 'OneToOne', 'InitialAnimationFrame': anfang,
            'Animation': {'0': anfang, '40': stufe(.95 if not rate else .5, farben[1], gross * .6, gross * .9), '100': stufe(0, farben[2], gross * (.2 if not rate else 1), gross * (.4 if not rate else 1.5))}},
        'InitialVelocity': {'Speed': sp(tempo * .4, tempo), 'Yaw': sp(-180, 180), 'Pitch': sp(*neigung)}, **({} if rate else {'SpawnBurst': True, 'TotalParticles': sp(zahl * 2 // 3, zahl)})})
    out(f'Server/Particles/HytaleBuddy/{N}/{name}.particlesystem', {'Spawners': [{'SpawnerId': name, 'PositionOffset': P(0, 0, 0)}], **({} if rate else {'LifeSpan': 1.5}), 'CullDistance': 64, 'BoundingRadius': 6, 'IsImportant': not rate})
teilchen(f'{N}_Splat', 'Klecks', ('#8a5630', '#744426', '#4a2a18'), 26, .34, 5, .4, .5, .8, (15, 90))
teilchen(f'{N}_Mief', 'Mief', ('#b8e05a', '#98c840', '#6a9a30'), 14, .8, .7, 1.2, .8, 2.2, (70, 90), (3, 5))

# ---------------------------------------------------------------- Angriffe des Poop Monsters
bew = lambda n: {'ThirdPerson': f'{D}/Animations/{n}.blockyanim', 'ThirdPersonMoving': f'{D}/Animations/{n}.blockyanim', 'Speed': 1, 'BlendingDuration': .06, 'Looping': False, 'KeepPreviousFirstPersonAnimation': True}
out(f'Server/Item/Animations/{N}.json', {'Parent': 'Item', 'Animations': {n: bew(n) for n in ('Werfen', 'Salve', 'Plumps')}})
def warte(t, film=None, ton=None): e = {**({'ItemPlayerAnimationsId': N, 'ItemAnimationId': film} if film else {}), **({'WorldSoundEventId': SFX + ton} if ton else {})}; return {'Type': 'Simple', 'RunTime': t, **({'Effects': e} if e else {})}
def wurzel(name, art, *teile): out(I + f'{N}_{name}.json', {'Type': 'Serial', 'Interactions': list(teile)}); out(RI + f'Root_{N}_{name}.json', {'Tags': {'Attack': [art]}, 'Interactions': [f'{N}_{name}']})
def schaden(name, art, menge, stoss, hoch): out(I + f'{N}_{name}.json', {'Type': 'DamageEntity', 'DamageCalculator': {'BaseDamage': {art: menge}}, 'DamageEffects': {'Knockback': {'Type': 'Point', 'Force': stoss, 'VelocityY': hoch}, 'WorldParticles': [{'SystemId': f'{N}_Splat', 'Scale': 1}], 'WorldSoundEventId': SFX + 'Platsch'}})
schaden('Treffer', 'Projectile', 8, 3, 2); schaden('Plumpser', 'Physical', 12, 9, 6)
# Wer getroffen wird, stinkt drei Sekunden lang: grüner Schimmer, Stinkwolke und etwas langsamer.
out(f'Server/Entity/Effects/HytaleBuddy/{N}_Stinkt.json', {'Name': f'server.{N}.stinkt', 'Duration': 3, 'OverlapBehavior': 'Overwrite', 'Debuff': True, 'StatusEffectIcon': f'Icons/ItemsGenerated/{N}.png',
    'ApplicationEffects': {'EntityBottomTint': '#5a7a18', 'EntityTopTint': '#a8d850', 'HorizontalSpeedMultiplier': .8, 'Particles': [{'SystemId': f'{N}_Mief', 'Scale': .6}]}})
b.TEXTE[f'{N}.stinkt'] = 'Stinky'
out(I + f'{N}_Stinken.json', {'Type': 'ApplyEffect', 'EffectId': f'{N}_Stinkt', 'Entity': 'Target'}); out(I + f'{N}_Weg.json', {'Type': 'RemoveEntity', 'Entity': 'User'})
out(I + f'{N}_Spritzer.json', {'Type': 'Explode', 'Config': {'DamageEntities': False, 'DamageBlocks': False, 'DetonateExplosiveBlocks': False, 'Particles': [{'SystemId': f'{N}_Splat', 'Scale': 1}], 'SoundEventId': SFX + 'Platsch'}})
out(f'Server/Models/Projectiles/HytaleBuddy/{N}_Haeufchen.json', {'Model': f'Items/Projectiles/HytaleBuddy_{N}/Haeufchen.blockymodel', 'Texture': f'Items/Projectiles/HytaleBuddy_{N}/Textur.png', 'HitBox': {'Min': P(-.2, -.2, -.2), 'Max': P(.2, .2, .2)}, 'MinScale': 1, 'MaxScale': 1})
def geschoss(name, seite, dreh=0): # fliegt im Bogen; den Winkel nach oben berechnet das Spiel aus Schwerkraft und Tempo
    out(f'Server/ProjectileConfigs/HytaleBuddy/{N}_{name}.json', {'Model': f'{N}_Haeufchen', 'Physics': {'Type': 'Standard', 'Gravity': 14, 'TerminalVelocityAir': 60, 'TerminalVelocityWater': 20, 'RotationMode': 'Velocity', 'Bounciness': 0.0, 'SticksVertically': False, 'ComputeYaw': True, 'ComputePitch': True},
        'LaunchForce': 20, 'HitSphere': {'Radius': .35}, 'SpawnOffset': P(seite, .5, -1.7), 'SpawnRotationOffset': {'Yaw': dreh, 'Pitch': 0, 'Roll': 0},
        'Interactions': {'ProjectileHit': {'Interactions': [f'{N}_Treffer', f'{N}_Stinken', f'{N}_Weg']}, 'ProjectileMiss': {'Interactions': [f'{N}_Spritzer', f'{N}_Weg']}}})
geschoss('Wurf', .9); [geschoss(f'Salve_{n}', s, d) for n, s, d in (('L', -.9, 11), ('M', 0, 0), ('R', .9, -11))]
def flug(n): # das Merkmal "AimingReference" sagt dem Spiel, für welches Geschoss es beim Zielen den Bogen ausrechnen soll
    out(I + f'{N}_Flug_{n}.json', {'Type': 'Projectile', 'Config': f'{N}_{n}', 'Lifetime': 5, **({} if n in ('Salve_L', 'Salve_R') else {'Tags': {'AimingReference': []}})}); return f'{N}_Flug_{n}'
wurzel('Werfen', 'Ranged', warte(.46, 'Werfen'), warte(.02, None, 'Wurf'), flug('Wurf'), warte(.35))
wurzel('Salve', 'Ranged', warte(.64, 'Salve', 'Salve'), flug('Salve_L'), flug('Salve_M'), flug('Salve_R'), warte(.5))
wurzel('Plumps', 'Melee', warte(.54, 'Plumps'), warte(.02, None, 'Plumps'), {'Type': 'Selector', 'RunTime': .1, 'Selector': {'Id': 'AOECircle', 'Range': 4.4}, 'HitEntity': {'Interactions': [f'{N}_Plumpser', f'{N}_Stinken']}}, warte(.5))
sieht = lambda w: {'Type': 'Player', 'Range': w}
zu = {'Type': 'Seek', 'StopDistance': 2.4, 'SlowDownDistance': 4, 'AbortDistance': 60, 'MaxPathLength': 100, 'MaxTotalNodes': 1500, 'MaxOpenNodes': 400}
def regel(weit, name, pause, kopf, geht=zu, **m): return {'Sensor': sieht(weit), 'HeadMotion': kopf, 'BodyMotion': geht, 'Actions': [{'Type': 'Attack', 'Attack': f'Root_{N}_{name}', 'AttackPauseRange': pause, 'AimingTimeRange': [.3, .7], **m}]}
wirft = {'Type': 'Aim', 'Spread': 1.2, 'HitProbability': .7}
monster('Poop Monster', 'a giant', 350, 3.2, 2.7, 1.2, 3.7, 5, [regel(3.8, 'Plumps', [1.6, 2.6], {'Type': 'Aim'}, {'Type': 'Nothing'}, MeleeConeAngle=120), regel(9, 'Salve', [2.2, 3.4], wirft, LineOfSight=True, MeleeConeAngle=25),
    regel(24, 'Werfen', [1.3, 2.4], wirft, LineOfSight=True, MeleeConeAngle=20), {'Sensor': sieht(40), 'HeadMotion': {'Type': 'Watch'}, 'BodyMotion': zu}], 'Watch out, it throws poop at you!',
    Particles=[{'SystemId': f'{N}_Mief', 'TargetNodeName': 'Ring3', 'Scale': 1.2}])

# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
for l in ('en-US', 'de-DE'): out(f'Server/Languages/{l}/server.lang', ''.join(f'{k} = {v}\n' for k, v in b.TEXTE.items()))
out('manifest.json', {'Group': 'HytaleBuddy', 'Name': 'Silly-Monsters', 'Version': VER, 'Description': 'Funny enemies you can call: a giant poop monster with bicycle glasses.', 'Authors': [{'Name': 'Hytale-Buddy'}], 'ServerVersion': '^0.8.0', 'IncludesAssetPack': True})

# ---------------------------------------------------------------- Bilder
ic = b.render([(h.GANZ, b.atlas)], 1000, 1000, 3, 22, 8, 0, 130); ic = ic.crop(ic.getbbox()); s = max(ic.size); im = Image.new('RGBA', (s, s)); im.paste(ic, ((s - ic.width) // 2, (s - ic.height) // 2))
b.png(f'Common/Icons/ItemsGenerated/{N}.png', im.resize((60, 60), Image.LANCZOS).crop((-2, -2, 62, 62)))
v = b.render([(h.pose(.5, 'Werfen'), b.atlas)], 2400, 2000, 6, 24, 7, 0, 130); v = v.crop(v.getbbox()); v.thumbnail((1000, 860), Image.LANCZOS)
def flieger(k, yaw, nei): f = b.render([(h.wurf, b.atlas)], 900, 900, 14, yaw, nei, 0, 10); f = f.crop(f.getbbox()); f.thumbnail((k, k), Image.LANCZOS); return f
bild = Image.new('RGBA', (1200, 900)); bild.alpha_composite(v, (10, 890 - v.height))
for k, yaw, nei, ort in ((130, 20, 25, (760, 60)), (180, 60, 40, (930, 250)), (250, -30, 55, (920, 560))): bild.alpha_composite(flieger(k, yaw, nei).rotate(-25, expand=True, resample=Image.BICUBIC), ort)
bild.save(MOD / 'vorschau.png')
if len(sys.argv) > 1: # Prüfbilder: jede Bewegung als Reihe von Bildern
    z = Path(sys.argv[1]); im = Image.new('RGB', (8 * 250, len(h.FILME) * 250))
    for j, n in enumerate(h.FILME):
        for i in range(8): im.paste(b.bild([(h.pose(i / 7, n), b.atlas)], 248, 248, .78, 30, 8, 0, 150), (i * 250, j * 250))
    im.save(z / 'poop.png'); Image.open(Path(b.R) / f'Common/Icons/ItemsGenerated/{N}.png').resize((512, 512), Image.NEAREST).save(z / 'symbol.png')
