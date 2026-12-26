"""Rainbow Laser: Modell, Textur, Symbol, Klänge und Spieldaten. Wird von gen.py aufgerufen.
Linksklick: Jeder Schuss hat die nächste Regenbogenfarbe und den nächsten Ton der Tonleiter, Getroffene leuchten kurz in dieser Farbe.
Rechtsklick: Alle sieben Farben fliegen gleichzeitig als Regenbogen los."""
import json, math, os, sys, tempfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../werkzeuge'))
from vorschau import zeichne

FARBEN = [('Red', (255, 45, 55)), ('Orange', (255, 135, 25)), ('Yellow', (255, 225, 40)), ('Green', (60, 220, 80)),
          ('Cyan', (50, 220, 255)), ('Blue', (60, 100, 255)), ('Violet', (190, 70, 255))]
HEX = ['#%02x%02x%02x' % f for _, f in FARBEN]
FELDER = {**dict(FARBEN), 'weiss': (238, 240, 250), 'dunkel': (52, 44, 78), 'griff': (34, 28, 50), 'gold': (255, 200, 70), 'licht': (255, 255, 255), 'kristall': (255, 170, 240)}
ORT = {k: (i % 4 * 64, i // 4 * 64) for i, k in enumerate(FELDER)}
LEUCHTET = {n for n, _ in FARBEN} | {'licht', 'kristall'}
W, G = 'Items/Weapons/RainbowLaser', 'Items/Projectiles/RainbowLaser'
S = 'SFX_RainbowLaser_'
V = lambda x, y, z: {'x': x, 'y': y, 'z': z}
P = lambda x, y, z: {'X': x, 'Y': y, 'Z': z}


def textur():
    im = Image.new('RGBA', (256, 256))
    for k, (ox, oy) in ORT.items():
        for y in range(64):
            for x in range(64):
                f = 1.0 if k in LEUCHTET else .84 if y % 16 == 0 or x % 21 == 20 else 1.06 - .012 * (y % 8)
                im.putpixel((ox + x, oy + y), tuple(min(255, int(v * f)) for v in FELDER[k]) + (255,))
    return im


def knoten(name, pos, groesse=None, feld='', dreh=(0, 0, 0, 1), kinder=(), ort=ORT, leuchtet=LEUCHTET):
    knoten.nr += 1
    form = {'type': 'box' if groesse else 'none', 'offset': V(0, 0, 0), 'stretch': V(1, 1, 1), 'settings': {'isPiece': False}, 'visible': True, 'doubleSided': False,
            'shadingMode': 'fullbright' if feld in leuchtet else 'flat', 'unwrapMode': 'custom', 'textureLayout': {}}
    if groesse:
        form['settings']['size'] = V(*groesse)
        x, y = ort[feld]
        form['textureLayout'] = {f: {'offset': {'x': x, 'y': y}, 'mirror': {'x': False, 'y': False}, 'angle': 0} for f in ('top', 'bottom', 'front', 'back', 'left', 'right')}
    r = {'id': str(knoten.nr), 'name': name, 'position': V(*pos), 'orientation': dict(zip('xyzw', dreh)), 'shape': form}
    return {**r, 'children': list(kinder)} if kinder else r


def modell(teile, *huellen, **farben):
    """farben: eigene Farbfelder (ort, leuchtet), sonst die des Rainbow Lasers"""
    knoten.nr = 0
    k = [knoten(*t, **farben) for t in teile]
    for h in huellen:
        k = [knoten(h, (0, 0, 0), kinder=k)]
    return {'nodes': k, 'format': 'prop', 'lod': 'auto'}


def waffe():
    a = math.radians(9)
    schraeg = (round(math.sin(a), 4), 0, 0, round(math.cos(a), 4))
    raute = (0, 0, round(math.sin(math.pi / 8), 4), round(math.cos(math.pi / 8), 4))
    t = [('Grip', (0, -3, 0), (5, 14, 6), 'griff', schraeg), ('Body', (0, 7, 7), (9, 10, 28), 'weiss'), ('Under', (0, 1.5, 12), (7, 3, 18), 'gold'),
         ('Stock', (0, 6, -12), (6, 8, 12), 'dunkel'), ('StockPad', (0, 5, -19), (7, 11, 3), 'gold'),
         ('Barrel', (0, 8, 35), (5, 5, 30), 'dunkel'), ('Muzzle', (0, 8, 51), (8, 8, 3), 'gold'), ('Lens', (0, 8, 53), (5, 5, 2), 'kristall'),
         ('Holder', (0, 13, 6), (5, 2, 16), 'gold'), ('Crystal', (0, 17, 6), (6, 6, 12), 'kristall', raute)]
    for i, (f, _) in enumerate(FARBEN):
        t += [(f'Ring{f}', (0, 8, 23 + i * 4), (9, 9, 2), f), (f'Stripe{f}', (0, 7, -2 + i * 3), (11, 6, 3), f)]
    return t


def strahl(farbe, dick, lang):
    return [('Strahl', (0, 0, 0), (dick, dick, lang), farbe), ('Kern', (0, 0, 0), (dick - 2, dick - 2, lang + 4), 'licht')]


def bauen(out, png, snd, R):
    out(f'Common/{W}/RainbowLaser.blockymodel', modell(waffe(), 'Handle', 'R-Attachment'))
    png(f'Common/{W}/RainbowLaser_Texture.png', textur())
    png(f'Common/{G}/Texture.png', textur())
    sym = zeichne(f'{R}/Common/{W}/RainbowLaser.blockymodel', f'{R}/Common/{W}/RainbowLaser_Texture.png', -68, 14, 400)
    sym = sym.rotate(33, expand=True, resample=Image.BICUBIC)
    sym = sym.crop(sym.getbbox())
    sym.thumbnail((62, 62), Image.LANCZOS)
    icon = Image.new('RGBA', (64, 64))
    icon.paste(sym, ((64 - sym.width) // 2, (64 - sym.height) // 2))
    png('Common/Icons/ItemsGenerated/Weapon_Rainbow_Laser.png', icon)

    # ---- Klänge: sieben Töne der Tonleiter, beim Regenbogen alle schnell nacheinander
    def ton(f, T, abfall):
        t = np.arange(int(T * 44100)) / 44100
        phase = 2 * np.pi * np.cumsum(f * (1 + 1.2 * np.exp(-t * 55))) / 44100
        return (np.sin(phase) + .3 * np.sin(2 * phase) + .15 * np.sign(np.sin(phase))) * np.exp(-t * abfall) * np.minimum(1, t * 500) * np.minimum(1, (T - t) * 100)
    noten = [523.25 * 2 ** (h / 12) for h in (0, 2, 4, 5, 7, 9, 11)]
    for i, f in enumerate(noten):
        snd(f'Shot_{i + 1}', ton(f, .3, 13))
    x = np.zeros(int(1.2 * 44100))
    for i, f in enumerate(noten + [1046.5]):
        a, y = int(i * .055 * 44100), ton(f, .75, 5)
        x[a:a + y.size] += y
    snd('Rainbow', x)
    for n, laut in [(f'Shot_{i + 1}', 'Moderate') for i in range(7)] + [('Rainbow', 'Loud')]:
        out(f'Server/Audio/SoundEvents/SFX/Weapons/RainbowLaser/{S}{n}.json', {'Parent': f'SFX_Attn_{laut}', 'Layers': [{'Files': [f'Sounds/Weapons/Laserblaster/{n}.ogg']}], 'Volume': -5})

    # ---- Geschosse
    I, RI = 'Server/Item/Interactions/RainbowLaser/', 'Server/Item/RootInteractions/RainbowLaser/'
    out(I + 'RainbowLaser_Beam_Gone.json', {'Type': 'RemoveEntity', 'Entity': 'User'})

    def geschoss(name, modell_id, tempo, versatz, dreh, klang, schaden, i):
        weg = 'RainbowLaser_Beam_Gone'
        out(f'Server/ProjectileConfigs/RainbowLaser/{name}.json', {'Model': modell_id, 'Physics': {'Type': 'Standard', 'Gravity': 0, 'TerminalVelocityAir': 150, 'TerminalVelocityWater': 150,
            'RotationMode': 'Velocity', 'Bounciness': 0.0, 'SticksVertically': False, 'ComputeYaw': True, 'ComputePitch': True},
            'LaunchForce': tempo, 'HitSphere': {'Radius': .25}, 'SpawnOffset': P(*versatz), 'SpawnRotationOffset': {'Yaw': dreh[0], 'Pitch': dreh[1], 'Roll': 0},
            **({'LaunchLocalSoundEventId': S + klang, 'LaunchWorldSoundEventId': S + klang} if klang else {}),
            'Interactions': {'ProjectileHit': {'Interactions': [schaden, f'RainbowLaser_Paint_{i + 1}', weg]}, 'ProjectileMiss': {'Interactions': [weg]}}})

    def treffer(name, schaden, stoss, i):
        out(I + name + '.json', {'Type': 'DamageEntity', 'DamageCalculator': {'BaseDamage': {'Projectile': schaden}}, 'DamageEffects': {
            'Knockback': {'Type': 'Directional', 'Force': stoss, 'RelativeZ': -stoss, 'VelocityY': stoss / 2},
            'WorldParticles': [{'SystemId': 'Impact_Critical', 'Scale': 1, 'Color': HEX[i]}]}})

    for i, (f, _) in enumerate(FARBEN):
        nr = i + 1
        for art, dick, lang in (('Beam', 4, 44), ('Rainbow', 8, 60)):
            out(f'Common/{G}/{art}_{f}.blockymodel', {**modell(strahl(f, dick, lang), 'Handle'), 'lod': 'off'})
            h = dick / 40
            out(f'Server/Models/Projectiles/RainbowLaser/RainbowLaser_{art}_{nr}.json', {'Model': f'{G}/{art}_{f}.blockymodel', 'Texture': f'{G}/Texture.png',
                'HitBox': {'Min': P(-h, -h, -h), 'Max': P(h, h, h)}, 'MinScale': 1, 'MaxScale': 1, 'Light': {'Radius': 3, 'Color': HEX[i]}})
        # Getroffene leuchten kurz in der Farbe des Strahls
        out(f'Server/Entity/Effects/RainbowLaser/RainbowLaser_Glow_{nr}.json', {'Duration': .8, 'OverlapBehavior': 'Overwrite', 'ApplicationEffects': {'EntityBottomTint': HEX[i], 'EntityTopTint': HEX[i]}})
        out(I + f'RainbowLaser_Paint_{nr}.json', {'Type': 'ApplyEffect', 'EffectId': f'RainbowLaser_Glow_{nr}', 'Entity': 'Target'})
        treffer(f'RainbowLaser_Damage_{nr}', 25, 2, i)
        treffer(f'RainbowLaser_Rainbow_Damage_{nr}', 60, 8, i)
        geschoss(f'Projectile_Config_RainbowLaser_{nr}', f'RainbowLaser_Beam_{nr}', 120, (.2, -.2, -.8), (0, 0), f'Shot_{nr}', f'RainbowLaser_Damage_{nr}', i)
        # Der mittlere Strahl trifft genau das Fadenkreuz, die äußeren fliegen zur Seite und etwas tiefer: ein Bogen
        s = i - 3
        geschoss(f'Projectile_Config_RainbowLaser_Rainbow_{nr}', f'RainbowLaser_Rainbow_{nr}', 90, (round(s * .22, 2), round(-.05 * s * s, 2), -.9), (round(-s * 2.5, 2), round(-.3 * s * s, 2)),
                 'Rainbow' if s == 0 else '', f'RainbowLaser_Rainbow_Damage_{nr}', i)
        out(I + f'RainbowLaser_Shoot_{nr}.json', {'Type': 'Projectile', 'Config': f'Projectile_Config_RainbowLaser_{nr}', 'Lifetime': 3, 'Effects': {'ItemAnimationId': 'Shoot'}, 'Next': {'Type': 'Simple', 'RunTime': .1}})
    # ---- Waffe
    out(I + 'RainbowLaser_Shoot.json', {'Type': 'Chaining', 'ChainId': 'RainbowLaser', 'ChainingAllowance': 4, 'Next': [f'RainbowLaser_Shoot_{i}' for i in range(1, 8)]})
    out(I + 'RainbowLaser_Rainbow.json', {'Type': 'Serial', 'Interactions': [
        *({'Type': 'Projectile', 'Config': f'Projectile_Config_RainbowLaser_Rainbow_{i}', 'Lifetime': 3, **({'Effects': {'ItemAnimationId': 'Shoot'}} if i == 1 else {})} for i in range(1, 8)), {'Type': 'Simple', 'RunTime': .4}]})
    out(RI + 'Root_RainbowLaser_Shoot.json', {'RequireNewClick': False, 'Cooldown': {'Id': 'RainbowLaser_Shoot', 'Cooldown': .13}, 'Interactions': ['RainbowLaser_Shoot']})
    out(RI + 'Root_RainbowLaser_Rainbow.json', {'RequireNewClick': True, 'Cooldown': {'Id': 'RainbowLaser_Rainbow', 'Cooldown': 3}, 'Interactions': ['RainbowLaser_Rainbow']})
    out('Server/Item/Items/Weapon/RainbowLaser/Weapon_Rainbow_Laser.json', {
        'TranslationProperties': {'Name': 'server.items.Weapon_Rainbow_Laser.name', 'Description': 'server.items.Weapon_Rainbow_Laser.description'},
        'Categories': ['Items.Weapons'], 'Quality': 'Epic', 'ItemLevel': 50, 'MaxStack': 1, 'PlayerAnimationsId': 'Rifle',
        'Model': f'{W}/RainbowLaser.blockymodel', 'Texture': f'{W}/RainbowLaser_Texture.png', 'Icon': 'Icons/ItemsGenerated/Weapon_Rainbow_Laser.png',
        'Light': {'Radius': 3, 'Color': '#ff9cf0'}, 'Tags': {'Type': ['Weapon']}, 'Weapon': {}, 'ItemSoundSetId': 'ISS_Weapons_Wood',
        'Interactions': {'Primary': 'Root_RainbowLaser_Shoot', 'Secondary': 'Root_RainbowLaser_Rainbow'},
        'Recipe': {'TimeSeconds': 3, 'KnowledgeRequired': False, 'Input': [{'ItemId': 'Ingredient_Bar_Iron', 'Quantity': 15}],
            'BenchRequirement': [{'Type': 'Crafting', 'Id': 'Weapon_Bench', 'Categories': ['Weapon_Sword']}]}})
    return {'Weapon_Rainbow_Laser': ('Rainbow Laser', 'Left click: lasers in all colors of the rainbow. Right click: a whole rainbow at once.')}


def vorschaubild(R):
    """Beide Laserwaffen untereinander, der Rainbow Laser schießt gerade seinen Regenbogen."""
    with tempfile.TemporaryDirectory() as tmp:
        m = modell(waffe() + [(f'S{f}', ((i - 3) * 5, 10 - (i - 3) ** 2 * .9, 84), (5, 5, 44), f) for i, (f, _) in enumerate(FARBEN)], 'Handle')
        json.dump(m, open(tmp + '/m.blockymodel', 'w'))
        oben = zeichne(tmp + '/m.blockymodel', f'{R}/Common/{W}/RainbowLaser_Texture.png', -52, 24, 1000)
    L = f'{R}/Common/Items/Weapons/Laserblaster/Laserblaster'
    unten = zeichne(L + '.blockymodel', L + '_Texture.png', -52, 24, 640)
    b = Image.new('RGBA', (1000, oben.height + unten.height - 40))
    b.alpha_composite(oben, (0, 0))
    b.alpha_composite(unten, (0, b.height - unten.height))
    return b
