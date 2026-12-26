"""Spieldaten des Feuerdrachen: Aussehen, Effekte, Feuer, Rufen, Auf- und Absteigen. Aufgerufen von gen.py nach drache.py.
Der Effekt HB_Dragon_Drin gibt dem Spieler das Aussehen des Drachen. Solange er wirkt, lässt das Programm in java/ ihn fliegen.
Effekte, die auf "_Drin" enden, bringen auch das Jetpack zum Ruhen."""
import math
import baukasten as b
from baukasten import out, P
N = 'HB_Dragon'; D = f'NPC/HytaleBuddy/{N}'; KLANG = f'SFX_{N}_'; E = 'Server/Entity/Effects/HytaleBuddy/'; I = f'Server/Item/Interactions/HytaleBuddy/{N}/'; G = f'Items/Projectiles/HytaleBuddy_{N}'
AUGEN = 2.1; MAUL = (0, -.5, -2.15) # Augenhöhe und Maul von den Augen aus: x rechts, y oben, z nach hinten (vorne ist minus)
HALTEN = .6 # so lange rechts drücken zum Absteigen

for n, laut in (('Fluegel', -12), ('Feuer', -9), ('Feuerball', -4), ('Explosion', -2), ('Bruellen', -3), ('Schnauben', -6)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/{KLANG}{n}.json', {'Parent': f"SFX_Attn_{'Loud' if n in ('Explosion', 'Bruellen') else 'Moderate'}", 'Layers': [{'Files': [f'Sounds/HytaleBuddy/{N}/{n}.ogg'], 'RandomSettings': {'MinPitch': -1, 'MaxPitch': 1}}], 'Volume': laut})
# ---------------------------------------------------------------- Aussehen
def A(n, klang=None, **k): return {'Animations': [{'Animation': f'{D}/Animations/{n}.blockyanim', 'BlendingDuration': .25, **({'SoundEventId': KLANG + klang} if klang else {}), **k}]}
SETS = {'Schweben': 'Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Jump JumpWalk JumpRun JumpFar SwimJump', 'Fliegen': 'Walk Swim FluidWalk Run FluidRun Fly', 'Schnellflug': 'Sprint SwimFast FlyFast',
    'Rueckwaerts': 'WalkBackward RunBackward SwimBackward FluidWalkBackward FlyBackward', 'Segeln': 'Fall FallFar Crouch CrouchSlide CrouchWalk CrouchWalkBackward'}
S = {z: A(n, None if n == 'Segeln' else 'Fluegel') for n, zs in SETS.items() for z in zs.split()} | {'Death': A('Hinlegen', Looping=False)}
w = {'AngleRange': {'Max': 35, 'Min': -35}, 'TargetNodes': ['Head']}
modell = lambda datei, sets, breit, hoch, **k: {'Model': f'{D}/{datei}.blockymodel', 'Texture': f'{D}/Texture.png', 'EyeHeight': AUGEN, 'CrouchOffset': 0, 'MinScale': 1, 'MaxScale': 1, 'HitBox': {'Min': P(-breit, 0, -breit), 'Max': P(breit, hoch, breit)}, 'Camera': {'Pitch': w, 'Yaw': w}, 'AnimationSets': sets, **k}
out(f'Server/Models/HytaleBuddy/{N}.json', modell('Mit_Reiter', S, .75, 2.2, Light={'Radius': 5, 'Color': '#ff9a40'}))
out(f'Server/Models/HytaleBuddy/{N}_Wild.json', modell('Model', {z: A('Stand') for z in S} | {'Hurt': A('Treffer', 'Schnauben', Looping=False), 'Death': A('Hinlegen', Looping=False)}, .75, 1.6))
def gmodell(n, datei, h, **k): out(f'Server/Models/Projectiles/HytaleBuddy/{N}_{n}.json', {'Model': f'{G}/{datei}.blockymodel', 'Texture': f'{G}/Textur.png', 'HitBox': {'Min': P(-h, -h, -h), 'Max': P(h, h, h)}, 'MinScale': 1, 'MaxScale': 1, **k})
gmodell('Funke', 'Funke', .15); gmodell('Feuerball', 'Feuerball', .2, Light={'Radius': 7, 'Color': '#ff9628'})
# Feuerstrahl des offiziellen Flammenwerfers. Er zeigt von sich aus nach hinten, deshalb die halbe Drehung.
gmodell('Strahl', 'Funke', .05, Light={'Radius': 7, 'Color': '#ff9628'}, Particles=[{'SystemId': 'Flamethrower', 'TargetEntityPart': 'Entity', 'TargetNodeName': 'Handle', 'RotationOffset': {'Yaw': 180, 'Pitch': 0, 'Roll': 0}, 'Scale': 1.7}])
out(f'Server/Item/Animations/HytaleBuddy_{N}.json', {'Parent': 'Item', 'Animations': {n: {**dict.fromkeys(('ThirdPerson', 'ThirdPersonMoving'), f'Characters/Animations/HytaleBuddy/{N}/{n}.blockyanim'), 'Speed': 1, 'BlendingDuration': .08, 'Looping': False, 'KeepPreviousFirstPersonAnimation': True} for n in ('Feuer', 'Feuerball')}})
# ---------------------------------------------------------------- Effekte
schutz = lambda a: [{'CalculationType': 'Percent', 'Amount': a}]
toene = lambda n: {'LocalSoundEventId': KLANG + n, 'WorldSoundEventId': KLANG + n}
symbol = {'StatusEffectIcon': f'Icons/ItemsGenerated/{N}.png'}
out(f'{E}{N}_Drin.json', {'Name': f'server.items.{N}.name', 'Infinite': True, 'ModelChange': N, **symbol, 'DamageResistance': {'Physical': schutz(.5), 'Projectile': schutz(.5), 'Fire': schutz(1.0), 'Environment': schutz(.75), 'Fall': schutz(1.0)}, 'ApplicationEffects': {'KnockbackMultiplier': .3, **toene('Bruellen')}})
out(f'{E}{N}_Turbo.json', {'Name': f'server.{N}.turbo', 'Duration': 2.5, 'OverlapBehavior': 'Overwrite', 'ApplicationEffects': toene('Bruellen')})
out(f'{E}{N}_Fallschutz.json', {'Name': f'server.{N}.fallschutz', 'Duration': 15, 'OverlapBehavior': 'Overwrite', 'DamageResistance': {'Fall': schutz(1.0)}})
out(f'{E}{N}_Brand.json', {'Name': f'server.{N}.brand', 'Duration': 3, 'OverlapBehavior': 'Overwrite', 'Debuff': True, 'DamageCalculatorCooldown': 1, 'DamageCalculator': {'BaseDamage': {'Fire': 6}}, 'ApplicationEffects': {'EntityBottomTint': '#8a1800', 'EntityTopTint': '#ff8a20'}})
# ---------------------------------------------------------------- Feuer
out(f'{I}{N}_Weg.json', {'Type': 'RemoveEntity', 'Entity': 'User'})
ZIEL = 24 # so viele Blöcke vor dem Drachen trifft das Feuer genau die Blicklinie
hoch = round(-math.degrees(math.atan(MAUL[1] / ZIEL)), 2)
def geschoss(n, art, tempo, treffer, daneben, kugel, yaw=0, pitch=0, klang=''):
    out(f'Server/ProjectileConfigs/HytaleBuddy/{N}_{n}.json', {'Model': f'{N}_{art}', 'Physics': {'Type': 'Standard', 'Gravity': 0, 'TerminalVelocityAir': 150, 'TerminalVelocityWater': 150, 'RotationMode': 'Velocity', 'Bounciness': 0.0, 'SticksVertically': False, 'ComputeYaw': True, 'ComputePitch': True},
        'LaunchForce': tempo, 'HitSphere': {'Radius': kugel}, 'SpawnOffset': P(*MAUL), 'SpawnRotationOffset': {'Yaw': yaw, 'Pitch': round(hoch + pitch, 2), 'Roll': 0}, **({'LaunchLocalSoundEventId': klang, 'LaunchWorldSoundEventId': klang} if klang else {}),
        'Interactions': {'ProjectileHit': {'Interactions': [*treffer, f'{N}_Weg']}, 'ProjectileMiss': {'Interactions': [*daneben, f'{N}_Weg']}}})
# Die unsichtbaren Funken machen den Schaden. Sie sind viel schneller als der Drache, damit das Feuer auch im Flug nach vorne reicht.
for i, (y, p) in enumerate(((0, 0), (4, 2), (-4, 1), (2, -3))): geschoss(f'Funke_{i + 1}', 'Funke', 42, [f'{N}_Schaden', f'{N}_Anzuenden'], [], .8, y, p, KLANG + 'Feuer' if i % 2 == 0 else '')
# Der sichtbare Strahl hängt an einem kurzlebigen Geschoss, das so schnell ist wie der Drache. So bleibt er beim Fliegen am Maul.
STRAHL = {'Strahl': 2, 'Strahl_Flug': 15, 'Strahl_Turbo': 30}
for n, tempo in STRAHL.items(): geschoss(n, 'Strahl', tempo, [], [], .05)
geschoss('Feuerball', 'Feuerball', 60, [f'{N}_Explosion'], [f'{N}_Explosion'], .5, klang=KLANG + 'Feuerball')
out(f'{I}{N}_Schaden.json', {'Type': 'DamageEntity', 'DamageCalculator': {'BaseDamage': {'Fire': 9}}})
out(f'{I}{N}_Anzuenden.json', {'Type': 'ApplyEffect', 'EffectId': f'{N}_Brand', 'Entity': 'Target'})
out(f'{I}{N}_Explosion.json', {'Type': 'Explode', 'Config': {'DamageEntities': True, 'DamageBlocks': False, 'DetonateExplosiveBlocks': False, 'EntityDamageRadius': 4.5, 'EntityDamage': 70, 'EntityDamageFalloff': .5, 'Knockback': {'Type': 'Point', 'Force': 9, 'VelocityY': 5}, 'Particles': [{'SystemId': 'Explosion_Medium', 'Scale': 1}], 'SoundEventId': KLANG + 'Explosion'}})
# ---------------------------------------------------------------- Bedienung
warte = lambda t, a=None: {'Type': 'Simple', 'RunTime': t, **({'Effects': {'ItemAnimationId': a}} if a else {})}
reihe = lambda *x: {'Type': 'Serial', 'Interactions': list(x)}
hat = lambda e, ja, nein=None: {'Type': 'EffectCondition', 'EntityEffectIds': [f'{N}_{e}'], 'Match': 'All', 'Entity': 'User', 'Next': ja, **({'Failed': nein} if nein else {})}
sag = lambda k: {'Type': 'SendMessage', 'Key': f'server.{N}.{k}'}
klang = lambda s, **k: {'Type': 'Simple', 'Effects': toene_welt(s), **k}
toene_welt = lambda s: {'WorldSoundEventId': KLANG + s, 'LocalSoundEventId': KLANG + s}
gib = lambda e: {'Type': 'ApplyEffect', 'EffectId': f'{N}_{e}', 'Entity': 'User'}
nimm = lambda e: {'Type': 'ClearEntityEffect', 'EntityEffectId': f'{N}_{e}', 'Entity': 'User'}
schuss = lambda n, leben, pause, a=None: {'Type': 'Projectile', 'Config': f'{N}_{n}', 'Lifetime': leben, **({'Effects': {'ItemAnimationId': a}} if a else {}), 'Next': warte(pause)}
strahl = lambda n: {'Type': 'Projectile', 'Config': f'{N}_{n}', 'Lifetime': .2}
out(f'{I}{N}_Strahl.json', hat('Turbo', strahl('Strahl_Turbo'), {'Type': 'MovementCondition', **{r: strahl('Strahl_Flug') for r in ('Forward', 'ForwardLeft', 'ForwardRight')}, 'Failed': strahl('Strahl')}))
out(f'{I}{N}_Feuer.json', reihe(f'{N}_Strahl', schuss('Funke_1', .26, .07, 'Feuer'), schuss('Funke_2', .26, .07), f'{N}_Strahl', schuss('Funke_3', .26, .07), schuss('Funke_4', .26, .07)))
out(f'{I}{N}_Primaer.json', hat('Drin', f'{N}_Feuer', sag('hinweis')))
stell = lambda **k: {'Type': 'SpawnNPC', 'EntityId': N, 'SpawnOffset': P(0, .5, 0), 'AlternateSpawnMaxSearchDistance': 4, 'RequireFullCubeClearance': False, **k}
# Absteigen klappt immer: zuerst zurückverwandeln, danach den Drachen auf den angeschauten Block stellen. Geht das nicht, bleibt er als Gegenstand in der Hand.
out(f'{I}{N}_Absteigen.json', reihe(klang('Schnauben'), gib('Fallschutz'), nimm('Turbo'), nimm('Drin'), stell(Failed=sag('eingepackt'))))
out(f'{I}{N}_Rufen.json', stell(RunTime=.3, Effects=toene_welt('Schnauben')))
out(f'{I}{N}_Feuerball.json', schuss('Feuerball', 4, .5, 'Feuerball'))
out(f'{I}{N}_Sekundaer.json', hat('Drin', {'Type': 'Charging', 'AllowIndefiniteHold': False, 'DisplayProgress': True, 'FailOnDamage': False, 'Next': {'0': f'{N}_Feuerball', str(HALTEN): f'{N}_Absteigen'}}, f'{N}_Rufen'))
out(f'{I}{N}_Schub.json', hat('Drin', reihe(gib('Turbo'), warte(.2))))
R = f'Server/Item/RootInteractions/HytaleBuddy/{N}/Root_{N}_'
out(R + 'Primaer.json', {'RequireNewClick': False, 'Cooldown': {'Id': f'{N}_Primaer', 'Cooldown': .05}, 'Interactions': [f'{N}_Primaer']})
out(R + 'Sekundaer.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'{N}_Sekundaer', 'Cooldown': .8}, 'Interactions': [f'{N}_Sekundaer']})
out(R + 'Schub.json', {'RequireNewClick': True, 'Cooldown': {'Id': f'{N}_Schub', 'Cooldown': 6}, 'Interactions': [f'{N}_Schub']})
# Taste zum Sinken: B am Controller, denn dort lässt sich das Ducken im Flug nicht benutzen. An der Tastatur sinkt man mit Ducken.
out('Server/InputActions/HytaleBuddy_Dragon_Down.json', {'Name': f'server.{N}.taste.name', 'Description': f'server.{N}.taste.text', 'GamepadButton': 'East'})
# ---------------------------------------------------------------- wartender Drache und Gegenstand
person = lambda *f: {'Type': 'Target', 'TargetSlot': 'Reiter', 'Range': 12, 'Filters': list(f)}
FREI = {'Type': 'Not', 'Filter': {'Type': 'EntityEffect', 'EffectId': f'{N}_Drin'}}
out(f'Server/NPC/Roles/HytaleBuddy/{N}.json', {'Type': 'Generic', 'Appearance': f'{N}_Wild', 'MaxHealth': 100, 'KnockbackScale': 0, 'BreathesInWater': True,
    'DefaultPlayerAttitude': 'Neutral', 'DefaultNPCAttitude': 'Ignore', 'StartState': 'Idle', 'MotionControllerList': [{'Type': 'Walk'}],
    'Instructions': [{'Sensor': {'Type': 'State', 'State': 'Idle'}, 'Instructions': [
        {'Sensor': {'Type': 'Player', 'Range': 8}, 'HeadMotion': {'Type': 'Watch'}, 'BodyMotion': {'Type': 'Nothing'}}, {'Sensor': {'Type': 'Any'}, 'BodyMotion': {'Type': 'Nothing'}}]}],
    'InteractionInstruction': {'Instructions': [
        {'Continue': True, 'Sensor': {'Type': 'Any'}, 'Actions': [{'Type': 'SetInteractable', 'Interactable': True, 'Hint': f'server.interactionHints.{N}'}]},
        {'Sensor': {'Type': 'HasInteracted'}, 'Instructions': [
            {'Continue': True, 'Actions': [{'Type': 'LockOnInteractionTarget', 'TargetSlot': 'Reiter'}]},
            # Despawn statt Remove: sofortiges Entfernen mitten in der Aktion bringt die Welt zum Absturz.
            {'Continue': True, 'Sensor': person(FREI, {'Type': 'Inventory', 'Items': [N], 'CountRange': [0, 0]}), 'Actions': [{'Type': 'Inventory', 'Operation': 'Add', 'Item': N, 'Count': 1, 'UseTarget': True}]},
            {'Sensor': person(FREI), 'Actions': [{'Type': 'ApplyEntityEffect', 'EntityEffect': f'{N}_Drin', 'UseTarget': True}, {'Type': 'Despawn'}]}]}]},
    'NameTranslationKey': f'server.npcRoles.{N}.name'})
out(f'Server/Item/Items/HytaleBuddy/{N}.json', {'TranslationProperties': {'Name': f'server.items.{N}.name', 'Description': f'server.items.{N}.description'},
    'Categories': ['Items.Tools'], 'Quality': 'Epic', 'ItemLevel': 60, 'MaxStack': 1, 'PlayerAnimationsId': f'HytaleBuddy_{N}', 'Model': f'{b.I_}/{N}_Item.blockymodel', 'Texture': f'{b.I_}/{N}_Item_Texture.png',
    'Icon': f'Icons/ItemsGenerated/{N}.png', 'Tags': {'Type': ['Weapon']}, 'Weapon': {}, 'Interactions': {'Primary': f'Root_{N}_Primaer', 'Secondary': f'Root_{N}_Sekundaer', 'Ability1': f'Root_{N}_Schub'},
    'Recipe': {'TimeSeconds': 8, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 30}], 'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Workbench', 'Categories': ['Workbench_Survival']}]}})
b.TEXTE.update({f'items.{N}.name': 'Fire Dragon', f'items.{N}.description': 'Right click the ground to call the dragon, then get on. While you fly: jump to go up, crouch (controller: B) to go down, left click breathes fire, right click shoots a fireball, Q makes it faster. To get off, land and keep holding down, or hold right click.',
    f'npcRoles.{N}.name': 'Fire Dragon', f'interactionHints.{N}': 'Press [{key}] to get on', f'{N}.start': 'Go up: jump. Go down: hold crouch, or B on a controller. Left click: fire. To get off: land and keep holding down.',
    f'{N}.hinweis': 'Right click the ground to call the dragon, then get on.', f'{N}.eingepackt': 'The dragon is back in your hand. Right click the ground to call it again.',
    f'{N}.turbo': 'Fast Flight', f'{N}.fallschutz': 'Safe Landing', f'{N}.brand': 'Burning', f'{N}.taste.name': 'Fire Dragon: go down', f'{N}.taste.text': 'Hold to go down. Keep holding on the ground to get off.'})
