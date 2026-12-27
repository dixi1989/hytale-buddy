"""Der Bodyguard: Modell, Bewegungen, Funkgerät und Klänge. Aufgerufen von gen.py.
Baut auf den Bausteinen der Fahrzeuge auf (kids-vehicles/quellen: baukasten.py, fahrer.py).
Modellraum: Y oben, vorne = +Z, links = +X, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte."""
import copy, math
import numpy as np
import baukasten as b
from baukasten import node, box, both, rotx, V
from fahrer import dreh, mal

NAME = 'HB_Bodyguard'; b.neu(NAME)
HAUT = (222, 166, 126); HAAR = (74, 48, 34); ANZUG = (38, 42, 54); REVERS = (58, 64, 80); HEMD = (242, 244, 248); ROT = (212, 40, 48); GOLD = (244, 190, 60)
SCHWARZ = (18, 18, 24); SCHUH = (24, 22, 26); GLANZ = (150, 220, 255); LASER = (255, 60, 60); FUNK = (60, 66, 78); GRUEN = (90, 240, 130)

# ---------------------------------------------------------------- Modell: breite Schultern, schwarzer Anzug, Sonnenbrille, Knopf im Ohr
def arm(n, s):
    hand = node(f'Hand-{n}', (0, -21, 0), kids=[box(f'Faust-{n}', -6, 6, -10, 1, -7, 7, HAUT), box(f'Daumen-{n}', -3, 3, -7, 0, 7, 9, HAUT)])
    unter = node(f'Unterarm-{n}', (0, -21, 0), kids=[box(f'UA-{n}', -7, 7, -19, 3, -7, 7, ANZUG), box(f'Manschette-{n}', -6, 6, -22, -19, -6, 6, HEMD), box(f'Knopf-{n}', *((6, 7) if s > 0 else (-7, -6)), -21, -19, -1, 1, GOLD), hand])
    return node(f'Arm-{n}', (s * 27, 32, 0), kids=[box(f'OA-{n}', -8, 8, -21, 6, -8, 8, ANZUG), box(f'Schulter-{n}', -9, 9, 2, 8, -9, 9, REVERS), unter])
def bein(n, s):
    schuh = node(f'Fuss-{n}', (0, -24, 0), kids=[box(f'Schuh-{n}', -8, 8, -5, 1, -8, 14, SCHUH), box(f'Kappe-{n}', -7, 7, 0, 2, 4, 13, REVERS)])
    return node(f'Bein-{n}', (s * 10, 0, 0), kids=[box(f'OS-{n}', -9, 9, -25, 2, -9, 9, ANZUG), node(f'Knie-{n}', (0, -24, 0), kids=[box(f'US-{n}', -8, 8, -23, 2, -8, 8, ANZUG), schuh])])
kopf = node('Kopf', (0, 40, 1), kids=[
    box('Hals', -7, 7, -3, 4, -7, 7, HAUT), box('Schaedel', -15, 15, 3, 31, -14, 14, HAUT), box('Kinn', -11, 11, 1, 6, 6, 16, HAUT), box('Nase', -3, 3, 11, 17, 14, 18, tuple(int(c * .94) for c in HAUT)),
    box('HaarOben', -16, 16, 28, 35, -15, 15, HAAR), box('HaarTolle', -12, 12, 33, 38, 2, 16, HAAR), box('HaarHinten', -16, 16, 12, 28, -16, -9, HAAR), *both('Koteletten', 15, 16, 14, 28, -9, 3, HAAR), *both('Ohr', 15, 18, 11, 18, -4, 3, HAUT),
    box('Laecheln', -5, 6, 6, 7, 16, 17, (150, 74, 66)), box('Mundwinkel', 6, 7, 7, 8, 16, 17, (150, 74, 66)),
    node('Brille', (0, 20, 15), kids=[*both('Glas', 1, 14, -4, 4, 0, 3, SCHWARZ), box('Steg', -14, 14, 3, 5, 0, 3, SCHWARZ), *both('Buegel', 15, 17, 1, 4, -16, 1, SCHWARZ), *both('Glanz', 9, 12, 1, 3, 3, 4, GLANZ, 'glow')]),
    # Knopf im Ohr mit Kabel, das im Kragen verschwindet
    box('Ohrknopf', -20, -17, 12, 16, -2, 2, (236, 238, 244)), node('Kabel1', (-18, 8, -4), (2, 9, 2), (236, 238, 244), '', rotx(20)), node('Kabel2', (-17, 1, -7), (2, 8, 2), (236, 238, 244), '', rotx(20))])
brust = node('Brust', (0, 12, 0), kids=[
    box('Rumpf', -23, 23, 0, 38, -12, 12, ANZUG), box('Bauchteil', -19, 19, -12, 2, -11, 11, ANZUG), box('Hemd', -7, 7, 14, 37, 12, 13, HEMD), box('Kragen', -9, 9, 36, 41, -9, 13, HEMD),
    *[node(f'Revers-{n}', (s * 9, 25, 13), (5, 25, 2), REVERS, '', b.rotz(s * -12)) for n, s in (('L', 1), ('R', -1))], box('Knoten', -4, 4, 32, 37, 13, 15, ROT), box('Krawatte', -3, 3, 15, 32, 13, 14, ROT), box('KrawattenSpitze', -4, 4, 11, 20, 13, 14, ROT),
    *[box(f'Knopf{i}', -2, 2, y, y + 3, 12, 13, GOLD) for i, y in enumerate((3, -5))], box('Tuch', 13, 19, 27, 31, 12, 13, ROT), box('Stern', -18, -13, 26, 31, 12, 13, GOLD, 'glow'), kopf, arm('L', 1), arm('R', -1)])
rumpf = node('Rumpf', (0, 52, 0), kids=[box('Huefte', -18, 18, -5, 5, -10, 10, ANZUG), box('Guertel', -19, 19, 1, 5, -12, 12, SCHWARZ), box('Schnalle', -4, 4, 0, 6, 12, 13, GOLD), brust, bein('L', 1), bein('R', -1)])
GANZ = node('Bodyguard', (0, 0, 0), kids=[rumpf])

# Das Funkgerät, mit dem man ihn ruft
funk = node('Funkgeraet', (0, 4, 0), kids=[box('Gehaeuse', -6, 6, -10, 10, -4, 4, FUNK), box('Schirm', -4, 4, 3, 8, 4, 5, GRUEN, 'glow'), *[box(f'Lautsprecher{i}', -4, 4, -8 + 3 * i, -6 + 3 * i, 4, 5, SCHWARZ) for i in range(3)],
    box('Antenne', 2, 5, 10, 24, -2, 1, SCHWARZ), box('AntennenKnopf', 1, 6, 24, 27, -3, 2, ROT), box('Rad', -5, -1, 10, 13, -2, 2, GOLD), box('Sprechtaste', 6, 7, -2, 5, -2, 2, ROT)])

# ---------------------------------------------------------------- Bewegungen: p läuft von 0 bis 1. Winkel in Grad, negatives x hebt Arm oder Bein nach vorne
FILME = {}; S = lambda p, v=0: math.sin(2 * math.pi * (p + v))
def verlauf(p, *punkte):       # weich zwischen (Zeitpunkt, Wert)
    for (a, x), (e, y) in zip(punkte, punkte[1:]):
        if p <= e: t = min(1, max(0, (p - a) / (e - a))); t = t * t * (3 - 2 * t); return x + (y - x) * t
    return punkte[-1][1]
def q(x, y=0, z=0): return dict(zip('xyzw', (round(float(w), 5) for w in dreh(x, y, z))))
def schreibe(name, dauer, haltung, schritte, schleife=True, halten=False):
    """haltung(p) liefert Knotenname -> (x, y, z) in Grad und "@Knotenname" -> Verschiebung."""
    N = {}
    for i in range(schritte + 1):
        for k, w in haltung(i / schritte).items():
            t = N.setdefault(k.lstrip('@'), b.spur()); zeit = round(i * dauer / schritte)
            if k[0] == '@': t['position'].append({'time': zeit, 'delta': V(*w), 'interpolationType': 'smooth'})
            else: t['orientation'].append({'time': zeit, 'delta': q(*w), 'interpolationType': 'smooth'})
    b.out(f'Common/NPC/HytaleBuddy/{NAME}/Animations/{name}.blockyanim', {'formatVersion': 1, 'duration': dauer, 'holdLastKeyframe': halten, 'nodeAnimations': N}); FILME[name] = haltung
def stand(p):        # Hände vor dem Bauch, schaut nach links und rechts, einmal fasst er sich an den Knopf im Ohr
    blick = 34 * verlauf(p, (0, 0), (.1, 0), (.16, 1), (.3, 1), (.38, -1), (.5, -1), (.56, 0), (1, 0)); ohr = verlauf(p, (0, 0), (.62, 0), (.69, 1), (.86, 1), (.94, 0), (1, 0)); atmen = S(p * 4)
    return {'Kopf': (4 * ohr, blick, -5 * ohr), 'Brust': (1.2 * atmen, 0, 0), 'Arm-L': (-22, 0, -14), 'Unterarm-L': (-52, 0, -34), 'Arm-R': (-22 - 26 * ohr, 0, 14 - 40 * ohr), 'Unterarm-R': (-52 - 82 * ohr, 0, 34 - 14 * ohr),
            'Bein-L': (0, 0, 7), 'Bein-R': (0, 0, -7), 'Fuss-L': (0, 0, -7), 'Fuss-R': (0, 0, 7), '@Brust': (0, .5 * atmen, 0)}
def schritt(weit, knie, armweit, arme, neig, hub):
    def f(p):
        s = S(p); return {'Rumpf': (neig, 0, 0), '@Rumpf': (0, hub * abs(s) - hub, 0), 'Brust': (0, 7 * s, 0), 'Kopf': (-neig * .7, -7 * s, 0), 'Bein-L': (-weit * s, 0, 0), 'Bein-R': (weit * s, 0, 0),
            'Knie-L': (knie * max(0, S(p, .25)), 0, 0), 'Knie-R': (knie * max(0, -S(p, .25)), 0, 0), 'Fuss-L': (0, 0, 0), 'Fuss-R': (0, 0, 0), 'Arm-L': (armweit * s, 0, 6), 'Arm-R': (-armweit * s, 0, -6), 'Unterarm-L': (-arme, 0, 0), 'Unterarm-R': (-arme, 0, 0)}
    return f
gehen, rennen = schritt(32, 40, 24, 16, 2, 2), schritt(54, 82, 52, 88, 13, 4)
def fallen(p): return {'Arm-L': (-20, 0, 100 + 12 * S(p)), 'Arm-R': (-20, 0, -100 + 12 * S(p)), 'Bein-L': (-24, 0, 6), 'Bein-R': (12, 0, -6), 'Knie-L': (40, 0, 0), 'Knie-R': (34, 0, 0), 'Kopf': (10, 0, 0)}
def schlag(p):       # rechter Haken, Treffer bei p = .45
    a = verlauf(p, (0, 0), (.25, 1), (.42, -1), (.58, -1), (1, 0)); holt, haut = max(0, a), max(0, -a)
    return {'Brust': (10 * haut, -34 * holt + 42 * haut, 0), 'Kopf': (0, 28 * holt - 36 * haut, 0), 'Arm-R': (30 * holt - 92 * haut, 0, -20 * holt), 'Unterarm-R': (-110 * holt - 6 * haut, 0, 0), 'Arm-L': (-42 * abs(a), 0, 0), 'Unterarm-L': (-104 * abs(a), 0, 0),
            'Bein-L': (-18 * abs(a), 0, 0), 'Bein-R': (16 * abs(a), 0, 0), '@Rumpf': (0, -2 * abs(a), 9 * haut)}
def laser(p):        # fasst an die Brille, Schuss bei p = .5
    a = verlauf(p, (0, 0), (.34, 1), (.7, 1), (1, 0)); stoss = verlauf(p, (0, 0), (.48, 0), (.54, 1), (.75, 0), (1, 0))
    return {'Arm-R': (-74 * a, 0, -30 * a), 'Unterarm-R': (-106 * a, 0, 30 * a), 'Arm-L': (8 * a, 0, 12 * a), 'Unterarm-L': (-16 * a, 0, 0), 'Kopf': (5 * a - 10 * stoss, 0, 0), 'Brust': (-5 * stoss, -8 * a, 0), 'Bein-L': (-12 * a, 0, 0), 'Bein-R': (10 * a, 0, 0)}
def pause(p):        # sitzt am Boden, schnauft und wischt sich über die Stirn. Beginn und Ende sind gleich, damit es weiterlaufen kann.
    atmen = S(p * 4); wisch = verlauf(p, (0, 0), (.3, 0), (.42, 1), (.62, 1), (.75, 0), (1, 0)); hin = S(p * 6) * wisch
    return {'@Rumpf': (0, -43, 0), 'Rumpf': (-8, 0, 0), 'Brust': (18 + 5 * atmen, 0, 0), 'Kopf': (10 - 16 * wisch, 6 * hin, 0), 'Bein-L': (-78, 0, 12), 'Bein-R': (-78, 0, -12), 'Knie-L': (6, 0, 0), 'Knie-R': (6, 0, 0), 'Fuss-L': (0, 0, 0), 'Fuss-R': (0, 0, 0),
            'Arm-L': (14, 0, 16), 'Unterarm-L': (-20, 0, 0), 'Arm-R': (14 - 104 * wisch, 0, -16 + 6 * wisch), 'Unterarm-R': (-20 - 96 * wisch, 0, (34 + 16 * hin) * wisch)}
def salut(p):        # Begrüßung
    a = verlauf(p, (0, 0), (.2, 1), (.72, 1), (1, 0)); return {'Arm-R': (-62 * a, 0, -52 * a), 'Unterarm-R': (-122 * a, 0, 26 * a), 'Arm-L': (0, 0, 3 * a), 'Kopf': (-3 * a, 0, 0), 'Brust': (-3 * a, 0, 0)}
def treffer(p): k = math.sin(math.pi * p); return {'Brust': (-10 * k, 6 * k, 0), 'Kopf': (-8 * k, 0, 4 * k), 'Arm-L': (-20 * k, 0, 14 * k), 'Arm-R': (-20 * k, 0, -14 * k)}
schreibe('Stand', 420, stand, 84); schreibe('Gehen', 52, gehen, 16); schreibe('Rennen', 34, rennen, 16); schreibe('Zurueck', 56, lambda p: gehen(1 - p), 16); schreibe('Fallen', 60, fallen, 12)
schreibe('Schlag', 30, schlag, 20, False); schreibe('Laser', 42, laser, 21, False); schreibe('Pause', 240, pause, 60); schreibe('Salut', 84, salut, 21, False); schreibe('Treffer', 18, treffer, 6, False)
def pose(p, name):       # das Modell in einer Bewegung, für Bilder
    H = FILME[name](p); m = copy.deepcopy(GANZ)
    def w(n):
        if n['name'] in H: n['orientation'] = dict(zip('xyzw', mal([n['orientation'][a] for a in 'xyzw'], [q(*H[n['name']])[a] for a in 'xyzw'])))
        if '@' + n['name'] in H:
            for a, x in zip('xyz', H['@' + n['name']]): n['position'][a] += x
        for k in n['children']: w(k)
    w(m); return m

# ---------------------------------------------------------------- Klänge, alle künstlich erzeugt
SR = 44100; rng = np.random.default_rng(7); zeit = lambda s: np.arange(int(s * SR)) / SR; ton = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR)
rausch = lambda n, k: np.convolve(rng.normal(size=n), np.ones(k) / math.sqrt(k), 'same')
rand = lambda t, an=.005, aus=.04: np.minimum(1, t / an) * np.clip((t[-1] - t) / aus, 0, 1)
def funkspruch(*toene):      # Rauschen, Piepser, Rauschen wie bei einem Funkgerät
    x = []
    for f, s in toene: t = zeit(s); x.append((.16 * rausch(t.size, 3) if not f else .8 * np.sign(ton(np.full(t.size, float(f)))) * .5 + .05 * rausch(t.size, 3)) * rand(t, .003, .01))
    return np.concatenate(x)
def klaenge():
    b.snd('Rufen', funkspruch((0, .12), (1180, .09), (0, .04), (1570, .14), (0, .16))); b.snd('Bleib', funkspruch((0, .06), (980, .1), (0, .05), (980, .1), (0, .08))); b.snd('Heim', funkspruch((0, .08), (1570, .1), (0, .03), (1180, .1), (0, .03), (880, .16), (0, .1)))
    t = zeit(.32); b.snd('Schlag', 1.3 * ton(55 + 150 * np.exp(-t * 34)) * np.exp(-t * 14) + .9 * rausch(t.size, 10) * np.exp(-t * 34))
    t = zeit(.34); b.snd('Laser', (ton(280 + 1900 * np.exp(-t * 13)) + .45 * ton(560 + 3800 * np.exp(-t * 13))) * np.exp(-t * 7) * rand(t, .003, .05))
    t = zeit(1.5); b.snd('Pause', rausch(t.size, 16) * (np.exp(-((t - .3) / .16) ** 2) + .8 * np.exp(-((t - 1.0) / .22) ** 2)) * (1 + .3 * ton(np.full(t.size, 150.))))
