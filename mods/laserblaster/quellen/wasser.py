"""Water Cannon: Modell, Textur, Symbol, Klänge, Wasserspritzer und Spieldaten. Wird von gen.py aufgerufen.
Linksklick: Eine Welle fliegt dorthin, wohin man zielt, und spült alles auf ihrem Weg zurück.
Rechtsklick: Eine Riesenwelle rollt über den Boden, Stufen hinauf und Hänge hinunter. Beide Wellen bestehen aus schmalen Streifen
nebeneinander: Jeder folgt dem Boden unter sich, ein Baum hält nur einen davon auf, und in einer Gruppe wird jeder Gegner getroffen
(das Spiel prüft für jedes Geschoss in jedem Moment nur den nächsten Gegner).
Es ist nie echtes Wasser im Spiel, deshalb wird keine Welt überflutet. Die Wellen benutzen LaunchAbilityProjectile des Spiels:
Pierce = fliegt durch Gegner hindurch und trifft jeden einmal, Physics GroundFollow = folgt dem Boden."""
import json, math, tempfile
import numpy as np
from PIL import Image
from regenbogen import V, P, modell as _modell, zeichne

FELDER = {'tief': (18, 92, 200), 'mitte': (32, 142, 232), 'hell': (92, 200, 255), 'schaum': (240, 252, 255),
          'weiss': (238, 242, 250), 'dunkel': (30, 52, 96), 'gelb': (255, 205, 50), 'griff': (24, 34, 60)}
ORT = {k: (i % 2 * 256, i // 2 * 128) for i, k in enumerate(FELDER)}      # jedes Farbfeld 256 x 128
WASSER = ('tief', 'mitte', 'hell', 'schaum')
W, G = 'Items/Weapons/WaterCannon', 'Items/Projectiles/WaterCannon'
S = 'SFX_WaterCannon_'
modell = lambda teile, *huellen: _modell(teile, *huellen, ort=ORT, leuchtet={'schaum', 'hell'})


def textur():
    y, x = np.mgrid[0:128, 0:256]
    im = Image.new('RGBA', (512, 512))
    for k, ort in ORT.items():
        if k in WASSER:      # sanfte Wellenlinien
            f = 1 + (.03 if k == 'schaum' else .09) * np.sign(np.sin(y / 5 + 1.6 * np.sin(x / 11))) * (np.sin(y / 5 + 1.6 * np.sin(x / 11)) ** 2 > .8)
        else:                # Metall mit Fugen
            f = np.where((y % 16 == 0) | (x % 21 == 20), .84, 1.06 - .012 * (y % 8))
        bild = np.clip(np.array(FELDER[k])[None, None] * f[..., None], 0, 255).astype(np.uint8)
        im.paste(Image.fromarray(bild).convert('RGBA'), ort)
    return im


def waffe():
    a = math.radians(9)
    schraeg = (round(math.sin(a), 4), 0, 0, round(math.cos(a), 4))
    t = [('Grip', (0, -3, 0), (5, 14, 6), 'griff', schraeg), ('Body', (0, 7, 6), (11, 11, 28), 'weiss'), ('Under', (0, .5, 10), (8, 3, 20), 'dunkel'),
         ('Stock', (0, 6, -12), (6, 8, 12), 'dunkel'), ('StockPad', (0, 5, -19), (8, 12, 3), 'gelb'),
         ('TankFoot', (0, 13, 4), (6, 2, 18), 'dunkel'), ('Tank', (0, 19.5, 4), (12, 11, 20), 'hell'), ('TankWater', (0, 17, 4), (12.6, 6, 20.6), 'mitte'),
         ('TankBack', (0, 19.5, -7), (13.5, 12.5, 3), 'gelb'), ('TankFront', (0, 19.5, 15), (13.5, 12.5, 3), 'gelb'), ('TankCap', (0, 26, 4), (5, 3, 5), 'dunkel'),
         ('Pipe', (0, 16, 21), (4, 4, 12), 'dunkel'),
         ('Barrel', (0, 8, 31), (10, 10, 24), 'dunkel'), ('Horn', (0, 8, 45), (15, 12, 6), 'gelb'), ('Mouth', (0, 8, 50), (19, 14, 5), 'gelb'), ('Water', (0, 8, 52.6), (15, 10, 1), 'hell')]
    for i, z in enumerate((24, 31, 38)):
        t.append((f'Ring{i}', (0, 8, z), (12, 12, 3), 'mitte'))
    for s in (1, -1):
        t.append((f'Stripe{s}', (5.6 * s, 7, 6), (1, 5, 22), 'mitte'))
    return t


def welle(breit, hoch, tief=1.0, name=''):
    """Eine sich überschlagende Welle, vorne = +Z, Ursprung unten in der Mitte. 64 Einheiten = 1 Block."""
    h, t = hoch / 100, tief
    # Name, unten, oben (Prozent der Höhe), hinten, vorne, Farbe
    schichten = [('Base', 0, 24, -40, 34, 'tief'), ('Low', 24, 46, -38, 14, 'tief'), ('Middle', 46, 68, -34, 6, 'mitte'), ('High', 68, 86, -28, 14, 'mitte'),
                 ('Crest', 86, 100, -18, 34, 'hell'), ('Lip', 80, 95, 30, 48, 'schaum'), ('Drip', 71, 82, 42, 54, 'schaum'), ('Cap', 98, 106, -10, 40, 'schaum'), ('Foot', 0, 10, 32, 52, 'schaum'), ('Shine', 30, 62, 5, 17, 'hell')]
    return [(name + n, (0, round((u + o) / 2 * h, 2), round((a + b) / 2 * t, 2)), (breit - (6 if n in ('Drip', 'Shine') else 0), round((o - u) * h, 2), round((b - a) * t, 2)), f)
            for n, u, o, a, b, f in schichten]


# Die Streifen der beiden Wellen: seitlicher Abstand in Blöcken, Höhe in Einheiten, Abstand hinter der Mitte
KLEIN = [(0, 88, 0), (-.8, 72, .12), (.8, 72, .12)]
BAHNEN = [(0, 200, 0), (-1.5, 180, .15), (1.5, 180, .15), (-3, 145, .45), (3, 145, .45)]


def bauen(out, png, snd, R):
    out(f'Common/{W}/WaterCannon.blockymodel', modell(waffe(), 'Handle', 'R-Attachment'))
    png(f'Common/{W}/WaterCannon_Texture.png', textur())
    png(f'Common/{G}/Texture.png', textur())
    sym = zeichne(f'{R}/Common/{W}/WaterCannon.blockymodel', f'{R}/Common/{W}/WaterCannon_Texture.png', -68, 14, 400)
    sym = sym.rotate(33, expand=True, resample=Image.BICUBIC)
    sym = sym.crop(sym.getbbox())
    sym.thumbnail((62, 62), Image.LANCZOS)
    icon = Image.new('RGBA', (64, 64))
    icon.paste(sym, ((64 - sym.width) // 2, (64 - sym.height) // 2))
    png('Common/Icons/ItemsGenerated/Weapon_Water_Cannon.png', icon)

    # ---- Klänge: gefiltertes Rauschen, dazu blubbernde Tropfen
    rng = np.random.default_rng(7)

    def rauschen(T, f0, f1):
        """Rauschen, dessen Klang von f0 nach f1 (Hertz) wandert"""
        x, y, a = rng.normal(size=int(T * 44100)), [], 0.0
        b = 0.0
        k = 1 - np.exp(-2 * np.pi * np.geomspace(f0, f1, x.size) / 44100)
        for v, q in zip(x, k):
            a += q * (v - a)
            b += q * (a - b)
            y.append(b)
        y = np.array(y)
        return y / np.abs(y).max()

    def tropfen(x, zahl, laut):
        for _ in range(zahl):
            t = np.arange(int(.06 * 44100)) / 44100
            a = int(rng.uniform(.05, .75) * (x.size - t.size))
            x[a:a + t.size] += laut * np.sin(2 * np.pi * rng.uniform(350, 900) * t * (1 + 9 * t)) * np.exp(-t * 60) * np.minimum(1, t * 900)
        return x
    t = np.arange(int(.55 * 44100)) / 44100
    snd('Water_Shot', tropfen(rauschen(.55, 5000, 500) * np.minimum(1, t * 60) * np.exp(-t * 6), 7, .35) * np.minimum(1, (.55 - t) * 40))
    t = np.arange(int(2.2 * 44100)) / 44100
    x = rauschen(2.2, 350, 2600) * np.minimum(1, t * 3) * np.exp(-np.maximum(0, t - .7) * 1.8) + .5 * rauschen(2.2, 120, 90) * np.exp(-t * 1.2) * np.minimum(1, t * 8)
    snd('Water_Wave', tropfen(x, 26, .2) * np.minimum(1, (2.2 - t) * 8))
    for n, laut in (('Shot', 'Moderate'), ('Wave', 'Loud')):
        out(f'Server/Audio/SoundEvents/SFX/Weapons/WaterCannon/{S}{n}.json', {'Parent': f'SFX_Attn_{laut}', 'Layers': [{'Files': [f'Sounds/Weapons/Laserblaster/Water_{n}.ogg'], 'RandomSettings': {'MinPitch': -1, 'MaxPitch': 1}}], 'Volume': -4})

    # ---- Wasserspritzer mit eigenem Tropfenbild
    y, x = np.mgrid[0:32, 0:32] - 15.5
    r = np.hypot(x, y)
    tropf = np.zeros((32, 32, 4), np.uint8)
    tropf[..., :3] = 255
    tropf[..., 3] = np.clip((14 - r) / 3, 0, 1) * np.clip(.65 + .35 * r / 14, 0, 1) * 255
    png('Common/Particles/HytaleBuddy/Water_Drop.png', Image.fromarray(tropf))
    spanne = lambda a, b: {'Min': a, 'Max': b}

    def teilchen(name, zahl, gross, tempo, weit, dauer):
        def bild(deckt, farbe, a, b):
            return {'FrameIndex': spanne(0, 0), 'Opacity': deckt, 'Color': farbe, 'Scale': {'X': spanne(a, b)}}
        anfang = bild(1, '#ffffff', gross * .6, gross)
        out(f'Server/Particles/WaterCannon/{name}.particlespawner', {'RenderMode': 'BlendLinear', 'ParticleRotationInfluence': 'Billboard', 'LinearFiltering': True, 'LightInfluence': .5,
            'MaxConcurrentParticles': zahl, 'ParticleLifeSpan': spanne(dauer * .5, dauer), 'SpawnRate': spanne(1, 1), 'EmitOffset': {'X': spanne(-weit, weit), 'Y': spanne(0, weit), 'Z': spanne(-weit, weit)},
            'Particle': {'Texture': 'Particles/HytaleBuddy/Water_Drop.png', 'FrameSize': {'Width': 32, 'Height': 32}, 'ScaleRatioConstraint': 'OneToOne',
                'Animation': {'0': anfang, '40': bild(.9, '#8fdcff', gross * .5, gross * .8), '100': bild(0, '#2a8cf0', gross * .15, gross * .3)}, 'InitialAnimationFrame': anfang},
            'InitialVelocity': {'Speed': spanne(tempo * .4, tempo), 'Yaw': spanne(-180, 180), 'Pitch': spanne(10, 90)}, 'SpawnBurst': True, 'TotalParticles': spanne(zahl * 2 // 3, zahl)})
        out(f'Server/Particles/WaterCannon/{name}.particlesystem', {'Spawners': [{'SpawnerId': name, 'PositionOffset': P(0, 0, 0)}], 'LifeSpan': 1.5, 'CullDistance': 64, 'BoundingRadius': 6, 'IsImportant': True})
    teilchen('WaterCannon_Splash', 28, .32, 5, .5, .8)
    teilchen('WaterCannon_Trail', 7, .22, 2.2, .6, .6)

    # ---- Wellen
    I, RI = 'Server/Item/Interactions/WaterCannon/', 'Server/Item/RootInteractions/WaterCannon/'
    out('Server/Entity/Effects/WaterCannon/WaterCannon_Wet.json', {'Duration': 2.5, 'OverlapBehavior': 'Overwrite', 'ApplicationEffects': {'EntityBottomTint': '#1e6fe0', 'EntityTopTint': '#7fd0ff'}})
    out(I + 'WaterCannon_Wet.json', {'Type': 'ApplyEffect', 'EffectId': 'WaterCannon_Wet', 'Entity': 'Target'})
    out(I + 'WaterCannon_Gone.json', {'Type': 'RemoveEntity', 'Entity': 'User'})
    out(I + 'WaterCannon_Splash.json', {'Type': 'Explode', 'Config': {'DamageEntities': False, 'DamageBlocks': False, 'DetonateExplosiveBlocks': False, 'Particles': [{'SystemId': 'WaterCannon_Splash', 'Scale': 1}]}})

    def treffer(name, schaden, schub, hoch, dauer):
        # "Set" statt "Add": Wer von zwei Streifen getroffen wird, fliegt trotzdem nicht doppelt so weit.
        # VelocityConfig muss dabei sein: Ohne sie nimmt der Server den Stoß in jedem Moment von "Duration" mal 25, und der Gegner fliegt aus der Welt.
        out(I + name + '.json', {'Type': 'DamageEntity', 'DamageCalculator': {'BaseDamage': {'Projectile': schaden}}, 'DamageEffects': {
            'Knockback': {'Type': 'Angled', 'Angle': 0, 'AngleReference': 'Rotation', 'Force': schub, 'VelocityY': hoch, 'VelocityType': 'Set', 'Duration': dauer,
                'VelocityConfig': {'GroundResistance': .92, 'GroundResistanceMax': .82, 'AirResistance': .98, 'AirResistanceMax': .96, 'Threshold': 3, 'Style': 'Linear'}},
            'WorldParticles': [{'SystemId': 'WaterCannon_Splash', 'Scale': 1}]}})
    # Der Schub ist schneller als die Welle (18 und 15): So geben die Getroffenen den Weg zu den Gegnern hinter ihnen frei.
    treffer('WaterCannon_Push', 12, 20, 3, .2)
    treffer('WaterCannon_Sweep', 20, 17, 4, .6)

    def geschoss(name, physik, tempo, versatz, treffer, **mehr):
        out(f'Server/ProjectileConfigs/WaterCannon/{name}.json', {'Model': mehr.pop('modell', name), 'Physics': {**physik, 'Gravity': 0, 'TerminalVelocityAir': 60, 'TerminalVelocityWater': 60,
            'RotationMode': 'Velocity', 'Bounciness': 0.0, 'SticksVertically': False, 'ComputeYaw': True, 'ComputePitch': True}, 'LaunchForce': tempo, 'SpawnOffset': P(*versatz), **mehr,
            'Interactions': {'ProjectileHit': {'Interactions': [treffer, 'WaterCannon_Wet']}, 'ProjectileMiss': {'Interactions': ['WaterCannon_Splash', 'WaterCannon_Gone']}}})

    def aussehen(name, teile, box):
        out(f'Common/{G}/{name}.blockymodel', {**modell(teile, 'Handle'), 'lod': 'off'})
        out(f'Server/Models/Projectiles/WaterCannon/{name}.json', {'Model': f'{G}/{name}.blockymodel', 'Texture': f'{G}/Texture.png', 'HitBox': box, 'MinScale': 1, 'MaxScale': 1, 'Light': {'Radius': 3, 'Color': '#50b4ff'}})

    # Kleine Welle: drei Streifen. Blöcke stoppen einen Streifen nur in der Mitte, Gegner trifft er mit seiner ganzen Breite (HitSphere).
    klein = []
    for i, (seite, hoch, zurueck) in enumerate(KLEIN, 1):
        n = f'WaterCannon_Wave_{i}'
        aussehen(n, [(t, (x, y - 40, z), *rest) for t, (x, y, z), *rest in welle(51, hoch, .8)], {'Min': P(-.15, -.15, -.15), 'Max': P(.15, .15, .15)})
        geschoss(n, {'Type': 'Standard'}, 18, (seite, -.3, zurueck - 1.2), 'WaterCannon_Push', HitSphere={'Radius': .45})
        klein.append({'Type': 'LaunchAbilityProjectile', 'Projectile': n, 'Pierce': True, 'Distance': 24, 'Lifetime': 2, 'TrailParticles': 'WaterCannon_Trail', 'TrailInterval': .1,
            **({'Effects': {'ItemAnimationId': 'Shoot', 'WorldSoundEventId': S + 'Shot', 'LocalSoundEventId': S + 'Shot'}} if i == 1 else {})})
    out(I + 'WaterCannon_Shoot.json', {'Type': 'Serial', 'Interactions': [*klein, {'Type': 'Simple', 'RunTime': .2}]})

    # Riesenwelle: startet an den Füßen des Spielers (1,5 unter den Augen) und rollt immer waagerecht los
    start = []
    for i, (seite, hoch, zurueck) in enumerate(BAHNEN, 1):
        n = f'WaterCannon_Giant_{i}'
        b, h = .8, round(hoch / 64, 2)
        aussehen(n, welle(96, hoch, 1.25), {'Min': P(-b, 0, -b), 'Max': P(b, h, b)})
        geschoss(n, {'Type': 'GroundFollow', 'MaxClimb': 2, 'MaxDrop': 5}, 15, (seite, -1.5, zurueck - 1.6), 'WaterCannon_Sweep')
        start.append({'Type': 'LaunchAbilityProjectile', 'Projectile': n, 'IgnorePitch': True, 'Pierce': True, 'Distance': 32, 'Lifetime': 4, 'TrailParticles': 'WaterCannon_Trail', 'TrailInterval': .1, 'TrailScale': 1.6,
            **({'Effects': {'ItemAnimationId': 'Shoot', 'WorldSoundEventId': S + 'Wave', 'LocalSoundEventId': S + 'Wave'}} if i == 1 else {})})
    out(I + 'WaterCannon_Giant.json', {'Type': 'Serial', 'Interactions': [*start, {'Type': 'Simple', 'RunTime': .4}]})

    # ---- Waffe
    out(RI + 'Root_WaterCannon_Shoot.json', {'RequireNewClick': False, 'Cooldown': {'Id': 'WaterCannon_Shoot', 'Cooldown': .45}, 'Interactions': ['WaterCannon_Shoot']})
    out(RI + 'Root_WaterCannon_Giant.json', {'RequireNewClick': True, 'Cooldown': {'Id': 'WaterCannon_Giant', 'Cooldown': 4}, 'Interactions': ['WaterCannon_Giant']})
    out('Server/Item/Items/Weapon/WaterCannon/Weapon_Water_Cannon.json', {
        'TranslationProperties': {'Name': 'server.items.Weapon_Water_Cannon.name', 'Description': 'server.items.Weapon_Water_Cannon.description'},
        'Categories': ['Items.Weapons'], 'Quality': 'Epic', 'ItemLevel': 50, 'MaxStack': 1, 'PlayerAnimationsId': 'Rifle',
        'Model': f'{W}/WaterCannon.blockymodel', 'Texture': f'{W}/WaterCannon_Texture.png', 'Icon': 'Icons/ItemsGenerated/Weapon_Water_Cannon.png',
        'Light': {'Radius': 2, 'Color': '#50b4ff'}, 'Tags': {'Type': ['Weapon']}, 'Weapon': {}, 'ItemSoundSetId': 'ISS_Weapons_Wood',
        'Interactions': {'Primary': 'Root_WaterCannon_Shoot', 'Secondary': 'Root_WaterCannon_Giant'},
        'Recipe': {'TimeSeconds': 3, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 12}],
            'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Weapon_Bench', 'Categories': ['Weapon_Sword']}]}})
    return {'Weapon_Water_Cannon': ('Water Cannon', 'Left click: a wave that pushes enemies back. Right click: a giant wave that sweeps everything away.')}


def vorschaubild(R, laser, ziel):
    """Links die beiden Laserwaffen, rechts die Water Cannon mit ihrer Riesenwelle."""
    with tempfile.TemporaryDirectory() as tmp:
        def male(teile, dreh, neig, breite):
            json.dump(modell(teile, 'Handle'), open(tmp + '/m.blockymodel', 'w'))
            return zeichne(tmp + '/m.blockymodel', f'{R}/Common/{W}/WaterCannon_Texture.png', dreh, neig, breite)
        kanone = male(waffe(), -52, 24, 620)
        gross = [(n, (x + s * 64, y, z - r * 64), *rest) for i, (s, h, r) in enumerate(BAHNEN) for n, (x, y, z), *rest in welle(96, h, 1.25, str(i))]
        flut = male(gross, -40, 18, 860)
    laser.thumbnail((760, 760), Image.LANCZOS)
    b = Image.new('RGBA', (1500, 960))
    b.alpha_composite(laser, (0, 0))
    b.alpha_composite(kanone, (40, 960 - kanone.height))
    b.alpha_composite(flut, (1500 - flut.width, 960 - flut.height))
    b = b.crop(b.getbbox())
    b.save(ziel)
