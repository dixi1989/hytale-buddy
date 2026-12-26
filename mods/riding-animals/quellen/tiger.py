"""Der Säbelzahntiger mit Sattel: Modell, Fell, Bewegungen und Schnurren. Aufgerufen von gen.py.
Er ist ein eigenes Modell, weil dem Tiger des Spiels der Knoten "Mount-Attachment" fehlt. Ohne ihn säße der Reiter im Boden.
Modellraum wie in baukasten.py: Y oben, vorne = +Z, 64 Einheiten = 1 Block."""
import math
import numpy as np
import baukasten as b
from baukasten import node, box, both, rotx, spur, V

ORANGE = (232, 134, 44); WEISS = (246, 238, 222); SCHWARZ = (44, 32, 30); NASE = (196, 104, 104); ROSA = (222, 150, 140); ZAHN = (255, 250, 232)
AUGE = (190, 226, 70); ROT = (186, 40, 48); GOLD = (236, 184, 62); LEDER = (122, 74, 42); LEDER2 = (88, 52, 32); STAHL = (178, 186, 198)

# ---------------------------------------------------------------- Fell
_paint = b.paint
def paint(w, h, col, face, style):
    """Zusätzliche Muster: "fell" ist Orange mit Streifen, "rumpf" dazu mit hellem Bauch, "bein" und "schweif" haben Ringe, "stirn" die Zeichnung auf dem Kopf."""
    if style not in ('fell', 'rumpf', 'bein', 'schweif', 'stirn'): return _paint(w, h, col, face, style)
    a = _paint(w, h, col, face, ''); yy, xx = np.mgrid[0:h, 0:w].astype(float)
    schatten = a[..., :3].mean(-1, keepdims=True) / (sum(col) / 3); seite = face in ('left', 'right')
    if style == 'rumpf' and (seite and h > 12 or face == 'bottom'):
        hell = np.ones((h, w), bool) if face == 'bottom' else yy > h * .8 + 1.5 * np.sin(xx * .7)
        a[hell, :3] = (np.array(WEISS) * schatten)[hell]
    if style in ('bein', 'schweif'): dunkel = (yy + 1.2 * np.sin(xx * .8)) % (11 if style == 'bein' else 9) < (3 if style == 'bein' else 4)
    elif style == 'stirn' and face == 'top': dunkel = (yy % 7 < 2.6) & (abs(xx - w / 2) > 3 + (yy // 7) * 1.5) | (abs(xx - w / 2) < 1.5)
    elif style == 'stirn' and face == 'front': dunkel = (yy < h * .3) & ((abs(xx - w / 2) < 1.5) | (abs(abs(xx - w / 2) - 5 + yy * .25) < 1.3))
    elif style == 'stirn': dunkel = seite & (abs(abs(xx - (w - 1) / 2) - 5) < 1.6 - yy * .08) | (face == 'back') & (yy % 8 < 3) & (abs(xx - (w - 1) / 2) > 4)
    elif face in ('bottom', 'front', 'back'): dunkel = np.zeros((h, w), bool)
    else:
        # Streifen quer über den Rücken, spiegelgleich zur Mitte, damit sie an den Kanten zusammenpassen
        lang, tief = (yy, abs(xx - (w - 1) / 2) / (w / 2)) if face == 'top' else (xx, yy / h)
        m = abs(lang - ((h if face == 'top' else w) - 1) / 2); nr = m // 13; rest = m % 13
        breite = 2.6 if face == 'top' else 2.8 * (1 - tief / (.55 + .18 * (nr % 2)))
        dunkel = (abs(rest - 6 - (0 if face == 'top' else 1.3 * np.sin(yy * .35 + nr))) < breite) & ((tief > .16) if face == 'top' else True)
    a[dunkel, :3] = (np.array(SCHWARZ) * schatten)[dunkel]; return a
b.paint = paint

# ---------------------------------------------------------------- Modell
b.neu('HB_Tiger')
SITZ, SITZ_Z = 72, -4; RUMPF_Y = 48
def bein(name, x, z, vorne):
    """Drei Gelenke: Schulter oder Hüfte, Knie, Pfote. Die Ruhestellung ist leicht geknickt."""
    d = 0 if vorne else 1; o, u = (22, 20) if vorne else (21, 21)
    pfote = node(name + '-Pfote', (0, -u + 5, 0), kids=[node(name + '-PfoteK', (0, -2, 4), (14, 7, 18), WEISS), *[node(f'{name}-Kralle{i}', (i * 4, -4, 13), (2, 3, 2), SCHWARZ) for i in (-1, 0, 1)]])
    unten = node(name + '-Unten', (0, -o + 2, 0), kids=[node(name + '-UntenK', (0, -8, 0), (10, 18, 11), ORANGE, 'bein'), pfote])
    return node(name, (x, 44 - RUMPF_Y, z), kids=[node(name + '-ObenK', (0, -7, 0), (13 + d, 30, 18 + 4 * d), ORANGE, 'bein'), unten])
def schweif(i):
    laenge, dicke = 17, (9, 8, 7, 8)[i]; farbe = SCHWARZ if i == 3 else ORANGE
    return node(f'Schweif{i}', (0, 6, -48) if i == 0 else (0, -laenge + 1, 0), rot=rotx((58, -6, -14, -26)[i]),
        kids=[node(f'Schweif{i}K', (0, -laenge / 2, 0), (dicke, laenge + 1, dicke), farbe, '' if i == 3 else 'schweif'), *([schweif(i + 1)] if i < 3 else [])])
def ohr(s): return node('Ohr' + 'RL'[s > 0], (s * 12, 24, -2), kids=[node(f'OhrK{s}', (0, 5, 0), (11, 11, 5), ORANGE), node(f'OhrI{s}', (0, 4, 3), (7, 7, 1), ROSA), node(f'OhrS{s}', (0, 11, 0), (7, 3, 4), SCHWARZ)])
kiefer = node('Kiefer', (0, 2, 10), kids=[box('KieferK', -8, 8, -5, 0, 0, 14, WEISS), box('Zunge', -4, 4, 0, 1, 1, 12, NASE)])
kopf = node('Head', (0, 14, 14), kids=[
    box('Schaedel', -17, 17, -2, 25, -8, 16, ORANGE, 'stirn'), *both('Backe', 14, 20, -5, 11, -4, 10, WEISS), box('Kinn', -13, 13, -4, 0, -6, 11, WEISS),
    box('Schnauze', -10, 10, 1, 12, 15, 27, WEISS), box('Ruecken', -5, 5, 12, 15, 14, 25, ORANGE), box('Nase', -5, 5, 9, 14, 25, 29, NASE), box('Mund', -1, 1, 1, 9, 27, 28, SCHWARZ),
    *both('Zahn', 5, 9, -11, 2, 21, 25, ZAHN), *both('ZahnSpitze', 6, 8, -15, -11, 22, 24, ZAHN),
    *both('Braue', 5, 13, 20, 22, 15, 17, WEISS), *both('Glanz', 7, 9, 15, 17, 18, 19, (255, 255, 255), 'glow'), *both('Auge', 5, 13, 11, 18, 16, 17, AUGE, 'glow'), *both('Pupille', 7, 10, 11, 18, 17, 18, (16, 14, 18)),
    *both('Schnurrhaar', 10, 19, 5, 6, 20, 21, WEISS), kiefer, ohr(1), ohr(-1)])
hals = node('Hals', (0, 10, 40), kids=[node('HalsK', (0, 4, 4), (28, 28, 24), ORANGE, 'fell', rotx(-24)), kopf])
sattel = [box('Decke', -21, 21, 17, 19, -26, 20, ROT), *both('DeckeSeite', 19, 21, -4, 17, -26, 20, ROT), *both('Borte', 21, 22, -4, -1, -26, 20, GOLD), box('BorteV', -22, 22, 16, 20, 18, 21, GOLD), box('BorteH', -22, 22, 16, 20, -27, -24, GOLD),
    box('Sitz', -11, 11, 18, 23, -18, 12, LEDER), box('Polster', -9, 9, 23, 24, -16, 10, LEDER2, 'seat'), box('Knauf', -7, 7, 23, 31, 9, 13, LEDER), box('KnaufGold', -3, 3, 31, 34, 9, 13, GOLD), box('Lehne', -10, 10, 23, 31, -20, -16, LEDER),
    *both('Gurt', 21, 23, -19, 18, 0, 5, LEDER2), box('GurtUnten', -23, 23, -20, -18, 0, 5, LEDER2), *both('Riemen', 22, 24, -3, 18, 6, 9, LEDER2),
    *both('BuegelOben', 24, 31, -2, 0, 6, 9, STAHL), *both('BuegelUnten', 24, 34, -13, -11, 3, 12, STAHL), *both('BuegelInnen', 24, 26, -11, -2, 6, 9, STAHL), *both('BuegelAussen', 32, 34, -11, 0, 6, 9, STAHL)]
rumpf = node('Koerper', (0, RUMPF_Y, 0), kids=[
    box('Rumpf', -18, 18, -17, 17, -34, 30, ORANGE, 'rumpf'), box('Brust', -20, 20, -15, 16, 20, 44, ORANGE, 'rumpf'), box('Hinterteil', -19, 19, -13, 16, -52, -24, ORANGE, 'rumpf'),
    box('Brustfell', -13, 13, -16, 12, 40, 46, WEISS), hals, schweif(0), *sattel, *[bein(f'Bein-{v}{s}', x * (14 if v == 'V' else 13), z, v == 'V') for v, z in (('V', 32), ('H', -38)) for s, x in (('L', 1), ('R', -1))],
    node('Mount-Attachment', (0, SITZ - RUMPF_Y, SITZ_Z))])
tiger = node('Tiger', (0, 0, 0), kids=[rumpf]); b.modell(tiger, .2)

# ---------------------------------------------------------------- Bewegungen. Drehung um X: beim Bein heißt minus nach vorne, beim Kopf nach oben.
def drehung(x=0, y=0, z=0):
    from fahrer import dreh
    return dict(zip('xyzw', (round(float(k), 5) for k in dreh(x, y, z))))
def schreibe(name, dauer, haltung, schritte=12, schleife=True):
    """haltung(p) liefert für p von 0 bis 1: Knotenname -> (x, y, z) in Grad, und "hoch" -> Verschiebung des Körpers."""
    N = {}
    for i in range(schritte + 1):
        for k, w in haltung(i / schritte).items():
            t = N.setdefault('Koerper' if k == 'hoch' else k, spur()); zeit = round(i * dauer / schritte)
            if k == 'hoch': t['position'].append({'time': zeit, 'delta': V(0, w, 0), 'interpolationType': 'smooth'})
            else: t['orientation'].append({'time': zeit, 'delta': drehung(*w), 'interpolationType': 'smooth'})
    b.out(f'Common/NPC/HytaleBuddy/{b.NAME}/Animations/{name}.blockyanim', {'formatVersion': 1, 'duration': dauer, 'holdLastKeyframe': not schleife, 'nodeAnimations': N}); FILME[name] = haltung
FILME = {}; S = lambda p, v=0: math.sin(2 * math.pi * (p + v)); C = lambda p, v=0: math.cos(2 * math.pi * (p + v))
def beine(p, phasen, weit, knick, mitte=0):
    """Pfoten am Boden schwingen gestreckt nach hinten, in der Luft geknickt nach vorne."""
    H = {}
    for n, ph in phasen.items():
        s, luft = S(p, ph), max(0, -C(p, ph)); beuge = knick * luft; vorne = n[0] == 'V'
        oben = weit * s + mitte - (beuge * .55 if vorne else beuge * .6); unten = beuge * 1.25
        H['Bein-' + n] = (oben, 0, 0); H[f'Bein-{n}-Unten'] = (unten, 0, 0); H[f'Bein-{n}-Pfote'] = (-(oben + unten) * (.9 if luft == 0 else .35), 0, 0)
    return H
def schwanz(p, x, y): return {f'Schweif{i}': (x[i], 0, y * S(p, -.12 * i)) for i in range(4)}
def stand(p): # vier Sekunden: atmen, Schweif schwingen, ein Ohr zuckt, kurzer Blick zur Seite
    blick = 14 * (math.sin(math.pi * min(1, max(0, (p - .45) / .4))) ** 2); zuck = 22 * max(0, S(p * 4)) * (.0 < p < .12)
    atem = S(p * 2); return {'hoch': .35 * atem, 'Hals': (.8 * atem, 0, 0), 'Head': (-.6 * atem, blick, blick * .25), 'OhrL': (0, zuck, 0), 'OhrR': (0, 0, 0), 'Kiefer': (0, 0, 0), **schwanz(p, (0, 0, 0, 0), 13)}
def gehen(p): return {'hoch': .7 * C(p * 2), 'Koerper': (0, 0, 1.2 * S(p)), 'Hals': (1.5 * C(p * 2), 0, 0), 'Head': (-1.5 * C(p * 2), 0, -1.2 * S(p)), **beine(p, {'HL': 0, 'VL': .25, 'HR': .5, 'VR': .75}, 21, 34), **schwanz(p, (4, 0, 0, 0), 9)}
def zurueck(p): return gehen(1 - p)
def lauf(weit, hub, kipp, schweif): # Galopp: die Hinterbeine drücken ab, die Vorderbeine greifen weit nach vorne
    def f(p):
        k = kipp * S(p, .12)
        return {'hoch': hub * C(p, .12), 'Koerper': (k, 0, 0), 'Hals': (12 - k * .7, 0, 0), 'Head': (-12 - k * .3, 0, 0), 'OhrL': (-24, 0, 0), 'OhrR': (-24, 0, 0),
            **beine(p, {'VL': .5, 'VR': .6, 'HL': .02, 'HR': .1}, weit, 62), **schwanz(p, (schweif, 8, 10, 8), 7)}
    return f
def bein_fest(v, h, q=1): # v und h: Winkel oben, unten für vorne und hinten; q: Anteil der Pfoten
    return {k: w for n in ('VL', 'VR', 'HL', 'HR') for (o, u) in [(v if n[0] == 'V' else h)] for k, w in ((f'Bein-{n}', (o, 0, 0)), (f'Bein-{n}-Unten', (u, 0, 0)), (f'Bein-{n}-Pfote', ((18 if n[0] == 'H' else -10) * q, 0, 0)))}
def sprung(p): # abstoßen und lang strecken
    q = 1 - (1 - p) ** 2; return {'hoch': 0, 'Koerper': (-13 * q, 0, 0), 'Hals': (6 * q, 0, 0), 'Head': (4 * q, 0, 0), 'Kiefer': (16 * q, 0, 0), 'OhrL': (-20 * q, 0, 0), 'OhrR': (-20 * q, 0, 0), **bein_fest((-62 * q, 34 * q), (52 * q, 8 * q), q), **schwanz(0, [k * q for k in (28, 6, 6, 4)], 0)}
def fallen(p): # Vorderpfoten nach unten zur Landung
    w = 2 * S(p); return {'Koerper': (9, 0, 0), 'Hals': (-6, 0, 0), 'Head': (-4, 0, 0), 'OhrL': (-12, 0, 0), 'OhrR': (-12, 0, 0), **bein_fest((-34 + w, 14), (-16 - w, 34)), **schwanz(p, (46, 6, 0, 0), 5)}
def treffer(p): q = math.sin(math.pi * p); return {'Hals': (-10 * q, 0, 0), 'Head': (-8 * q, 10 * q, 0), 'Kiefer': (30 * q, 0, 0), 'OhrL': (-30 * q, 0, 0), 'OhrR': (-30 * q, 0, 0)}
def hinlegen(p):
    q = p * p * (3 - 2 * p); return {'hoch': -29 * q, 'Hals': (14 * q, 0, 0), 'Head': (4 * q, 0, 0), **bein_fest((-72 * q, 66 * q), (-62 * q, 128 * q)), **{f'Bein-{n}-Pfote': ((6 if n[0] == 'V' else -66) * q, 0, 0) for n in ('VL', 'VR', 'HL', 'HR')}, **schwanz(0, (24 * q, 8 * q, 6 * q, 6 * q), 0)}
schreibe('Stand', 240, stand, 48); schreibe('Gehen', 48, gehen); schreibe('Zurueck', 52, zurueck); schreibe('Laufen', 30, lauf(34, 2.2, 3.5, 22)); schreibe('Rennen', 22, lauf(44, 3, 5, 30))
schreibe('Sprung', 14, sprung, 6, False); schreibe('Fallen', 40, fallen, 8); schreibe('Treffer', 18, treffer, 6, False); schreibe('Hinlegen', 40, hinlegen, 8, False)
def pose(p, haltung): # das Modell in einer Bewegung, für Bilder
    import copy; from fahrer import mal
    H = haltung(p); m = copy.deepcopy(tiger)
    def w(n):
        if n['name'] in H: n['orientation'] = dict(zip('xyzw', mal([n['orientation'][a] for a in 'xyzw'], [drehung(*H[n['name']])[a] for a in 'xyzw'])))
        if n['name'] == 'Koerper': n['position']['y'] += H.get('hoch', 0)
        for k in n['children']: w(k)
    w(m); return m

# ---------------------------------------------------------------- Schnurren
rng = np.random.default_rng(3); T = 2.4; t = np.arange(int(T * 44100)) / 44100
takt = np.clip(np.sin(2 * np.pi * 24 * t), 0, 1) ** 1.5; ton = np.convolve(rng.normal(size=t.size), np.ones(60) / 60, 'same') * 4 + .6 * np.sin(2 * np.pi * 72 * t) + .3 * np.sin(2 * np.pi * 145 * t)
b.snd('Schnurren', ton * takt * (.55 + .45 * np.cos(2 * np.pi * t / 1.2 + np.pi)) * np.minimum(1, t / .1) * np.minimum(1, (T - t) / .3))
