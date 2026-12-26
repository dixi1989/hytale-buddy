"""Der Feuerdrache mit Reiter: Modell, Schuppen, Bewegungen und Geräusche. Aufgerufen von gen.py, die Spieldaten stehen in drachendaten.py.
Beim Fliegen verwandelt sich der Spieler in den Drachen (wie beim Flug-Mech). Der Reiter auf dem Rücken gehört dann zum Modell.
Ohne Spieler steht der Drache mit leerem Sattel da, das ist dasselbe Modell ohne die Figur.
Modellraum wie in baukasten.py: Y oben, vorne = +Z, links = +X, 64 Einheiten = 1 Block."""
import copy, math
import numpy as np
import baukasten as b
from baukasten import node, box, both, rotx, spur, V
from fahrer import puppe, haltung as sitzhaltung, spiegel, dreh, mal, inv

ROT = (190, 40, 36); DUNKEL = (122, 24, 30); BAUCH = (246, 184, 92); HAUT = (238, 122, 44); HORN = (246, 232, 200); STACHEL = (252, 196, 70)
KRALLE = (48, 38, 42); AUGE = (190, 255, 90); SCHWARZ = (20, 16, 20); RACHEN = (120, 26, 34); GLUT = (255, 176, 60); LEDER = (112, 68, 40); LEDER2 = (80, 48, 32); GOLD = (236, 184, 62)
HELM = (86, 104, 134); HELM2 = (60, 74, 100); SCHAL = (60, 170, 190)

# ---------------------------------------------------------------- Schuppen
_paint = b.paint
def paint(w, h, col, face, style):
    """Zusätzliche Muster: "schuppen" für den Körper, "platten" für den Bauch, "flughaut" für die Flügel."""
    if style not in ('schuppen', 'platten', 'flughaut'): return _paint(w, h, col, face, style)
    a = _paint(w, h, col, face, ''); yy, xx = np.mgrid[0:h, 0:w].astype(float)
    if style == 'schuppen': # versetzte Halbkreise, oben am Rücken dunkler
        zeile = yy // 6; x = (xx + 4 * (zeile % 2)) % 8 - 3.5; rand = np.abs(np.hypot(x, yy % 6) - 4.6) < .75
        a[..., :3] *= np.where(rand, .74, 1)[..., None]
        if face == 'top': a[..., :3] *= .8
        elif face != 'bottom': a[..., :3] *= (.84 + .2 * np.minimum(1, yy / (h * .5)))[..., None]
    if style == 'platten': a[..., :3] *= np.where(yy % 8 < 1.5, .72, 1.02)[..., None]
    if style == 'flughaut' and min(w, h) > 4: # Adern, nach hinten heller; vorne ist unten auf dem Bild
        hell = 1 - yy / h; a[..., :3] = a[..., :3] * (.80 + .26 * hell)[..., None]; a[..., 1] *= .82 + .34 * hell
        a[..., :3] *= np.where(np.abs((xx + yy * .35) % 17 - 8) < .8, .78, 1)[..., None]
    return a
b.paint = paint

# ---------------------------------------------------------------- Modell
b.neu('HB_Dragon'); NAME = b.NAME
HOEHE = 58; SITZ, SITZ_Z = 20, 14; FLUEGEL = (15, 14, -12)
def bein(name, s, z, vorne):
    o, u = (24, 22) if vorne else (26, 22); d = 0 if vorne else 3
    pfote = node(name + '-Pfote', (0, -u + 3, 0), kids=[node(name + '-PfoteK', (0, -3, 5), (18, 8, 20), ROT, 'schuppen'), *[node(f'{name}-Kralle{i}', (i * 6, -5, 18), (4, 4, 8), KRALLE) for i in (-1, 0, 1)]])
    unten = node(name + '-Unten', (0, -o + 4, 0), kids=[node(name + '-UntenK', (0, -8, 0), (12, 22, 13), ROT, 'schuppen'), pfote])
    return node(name, (s * 17, 48 - HOEHE if vorne else 50 - HOEHE, z), kids=[node(name + '-ObenK', (0, -8, 0), (15 + d, 32, 21 + 2 * d), ROT, 'schuppen'), unten])
def fluegel(s):
    n = 'L' if s > 0 else 'R'; K = lambda name, x0, x1, y0, y1, z0, z1, *a: box(f'{name}-{n}', min(s * x0, s * x1), max(s * x0, s * x1), y0, y1, z0, z1, *a)
    aussen = node(f'Hand-{n}', (s * 54, 0, 0), kids=[K('Finger1', -3, 74, -3, 2, -4, 2, DUNKEL), K('Gelenk', -4, 5, -4, 4, -5, 4, ROT), K('Dorn', -1, 3, -1, 3, 4, 14, HORN),
        K('Haut1', 0, 24, -1, 1, -60, -4, HAUT, 'flughaut'), K('Haut2', 24, 46, -1, 1, -50, -4, HAUT, 'flughaut'), K('Haut3', 46, 64, -1, 1, -34, -4, HAUT, 'flughaut'), K('Haut4', 64, 74, -1, 1, -18, -4, HAUT, 'flughaut'),
        K('Finger2', 22, 25, -2, 2, -56, -4, DUNKEL), K('Finger3', 44, 47, -2, 2, -42, -4, DUNKEL), K('Spitze', 74, 81, -2, 1, -4, 0, HORN)])
    return node(f'Fluegel-{n}', (s * FLUEGEL[0], FLUEGEL[1], FLUEGEL[2]), kids=[K('Arm', 0, 54, -4, 4, -5, 4, ROT, 'schuppen'), K('Haut0', 2, 29, -1, 1, -44, -5, HAUT, 'flughaut'), K('Haut5', 29, 54, -1, 1, -56, -5, HAUT, 'flughaut'), K('Finger0', 28, 31, -2, 2, -50, -5, DUNKEL), aussen])
def schweif(i):
    dick = (24, 20, 16, 12, 9, 7)[i]; lang = 20
    kids = [node(f'Schweif{i}K', (0, 0, -lang / 2), (dick, dick, lang + 3), ROT, 'schuppen'), node(f'SchweifBauch{i}', (0, -dick / 2, -lang / 2), (dick - 6 if dick > 8 else 3, 2, lang), BAUCH, 'platten'), node(f'SchweifStachel{i}', (0, dick / 2 + 3, -lang / 2), (3, 8 - i // 2, 8), STACHEL)]
    if i == 5: kids += [node('Pfeil1', (0, 0, -24), (26, 4, 10), STACHEL), node('Pfeil2', (0, 0, -33), (16, 4, 8), STACHEL), node('Pfeil3', (0, 0, -40), (7, 4, 6), STACHEL)]
    else: kids.append(schweif(i + 1))
    return node(f'Schweif{i}', (0, 2, -48) if i == 0 else (0, 0, -lang), rot=rotx((-22, -8, 4, 10, 10, 6)[i]), kids=kids) # minus: Spitze nach unten
kiefer = node('Kiefer', (0, -4, 4), kids=[box('KieferK', -9, 9, -7, 0, 0, 34, ROT, 'schuppen'), box('Zunge', -5, 5, 0, 1, 3, 30, RACHEN), *both('ZahnUnten', 6, 8, 0, 4, 29, 31, HORN)])
kopf = node('Head', (0, 0, 20), rot=rotx(20), kids=[
    box('Schaedel', -14, 14, -4, 18, -8, 16, ROT, 'schuppen'), box('Schnauze', -11, 11, -4, 9, 16, 40, ROT, 'schuppen'), box('Nase', -9, 9, 9, 12, 30, 39, DUNKEL), *both('Nuester', 3, 6, 4, 7, 40, 41, SCHWARZ),
    box('Gaumen', -9, 9, -5, -4, 6, 38, RACHEN), box('Glut', -5, 5, -4, 2, 13, 16, GLUT, 'glow'), *both('ZahnV', 5, 8, -10, -2, 38, 41, HORN), *both('ZahnS', 9, 11, -8, -4, 26, 28, HORN), *both('ZahnT', 9, 11, -7, -4, 18, 20, HORN),
    *both('Auge', 14, 15, 5, 12, 5, 13, AUGE, 'glow'), *both('AugeV', 7, 13, 9, 14, 16, 17, AUGE, 'glow'), *both('Pupille', 9, 11, 9, 14, 17, 18, SCHWARZ), *both('PupilleS', 15, 16, 5, 12, 8, 10, SCHWARZ), *both('Braue', 6, 16, 14, 18, 4, 19, DUNKEL),
    *[node(f'Horn{s}', (s * 9, 16, -4), rot=rotx(-58), kids=[node(f'HornA{s}', (0, 8, 0), (7, 18, 7), HORN), node(f'HornB{s}', (0, 16, 0), rot=rotx(28), kids=[node(f'HornC{s}', (0, 7, 0), (5, 15, 5), HORN)])]) for s in (1, -1)],
    *[node(f'Ohr{s}', (s * 14, 8, -4), rot=dict(zip('xyzw', (float(round(q, 5)) for q in dreh(y=s * 35)))), kids=[box(f'OhrK{s}', min(0, s * 16), max(0, s * 16), -4, 5, -3, -1, HAUT, 'flughaut')]) for s in (1, -1)],
    box('Kamm', -2, 2, 18, 25, -6, 4, STACHEL), kiefer])
def halsglied(i, kind): # Kette vom Rumpf zum Kopf, jedes Glied entlang +Z
    d = (24, 21, 18)[i]
    return node(f'Hals{i}', (0, 8, 40) if i == 0 else (0, 0, 20), rot=rotx((-52, 10, 22)[i]), kids=[node(f'Hals{i}K', (0, 0, 10), (d, d, 25), ROT, 'schuppen'), node(f'HalsBauch{i}', (0, -d / 2, 10), (d - 8, 2, 22), BAUCH, 'platten'), node(f'HalsStachel{i}', (0, d / 2 + 4, 12), (3, 9, 9), STACHEL), kind])
hals = halsglied(0, halsglied(1, halsglied(2, kopf)))
sattel = [box('Decke', -22, 22, 17, 19, -4, 30, SCHAL), *both('DeckeSeite', 20, 22, 0, 17, -4, 30, SCHAL), *both('Borte', 22, 23, 0, 3, -4, 30, GOLD), box('Sitz', -10, 10, 18, 20, 0, 26, LEDER), box('Lehne', -9, 9, 19, 29, -5, -1, LEDER), box('Knauf', -6, 6, 19, 28, 26, 30, LEDER), box('KnaufGold', -3, 3, 28, 31, 26, 30, GOLD),
    *both('Gurt', 20, 22, -21, 0, 10, 15, LEDER2), box('GurtUnten', -20, 20, -22, -20, 10, 15, LEDER2), *both('Buegel', 22, 34, -17, -15, 18, 27, GOLD), *both('BuegelRiemen', 22, 24, -15, 0, 21, 24, LEDER2)]
def baue(reiter=None):
    kids = [box('Rumpf', -18, 18, -18, 17, -30, 30, ROT, 'schuppen'), box('Brust', -20, 20, -16, 15, 14, 44, ROT, 'schuppen'), box('Hinterteil', -17, 17, -13, 15, -52, -28, ROT, 'schuppen'),
        box('BauchV', -14, 14, -20, -16, -26, 40, BAUCH, 'platten'), box('BauchH', -11, 11, -15, -12, -48, -26, BAUCH, 'platten'), box('Brustplatte', -13, 13, -14, 10, 44, 46, BAUCH, 'platten'),
        *[box(f'Stachel{i}', -2, 2, 15, 25 - i, -20 - i * 13, -11 - i * 13, STACHEL) for i in range(3)], hals, schweif(0), fluegel(1), fluegel(-1), *sattel,
        *[bein(f'Bein-{v}{n}', s, z, v == 'V') for v, z in (('V', 30), ('H', -34)) for n, s in (('L', 1), ('R', -1))], node('R-Attachment', (0, 0, -14)), *([reiter] if reiter else [])]
    return node('Drache', (0, 0, 0), kids=[node('Koerper', (0, HOEHE, 0), kids=kids)])
def baue_reiter(): # Figur mit Helm, damit sie zu jedem Kind passt
    h = sitzhaltung((0, 6, 0), 10, spiegel((27, -33, 8, 12, 0)), spiegel((8, 12, 25)), knie=(1, .4, .8), kopf=4)
    p = puppe((0, SITZ, SITZ_Z), h, ((196, 148, 114), (70, 108, 84), (92, 70, 52), LEDER2)); finde = lambda n, name: next(x for x in n['children'] if x['name'] == name); brust = finde(finde(p, 'Bauch'), 'Brust')
    finde(brust, 'Kopf')['children'] += [box('HelmOben', -17, 17, 22, 32, -15, 17, HELM), *both('HelmSeite', 15, 17, 4, 22, -15, 9, HELM), box('HelmHinten', -17, 17, 4, 22, -16, -13, HELM), box('HelmRand', -18, 18, 20, 23, -16, 18, HELM2), box('HelmKamm', -2, 2, 32, 38, -14, 12, SCHAL), *both('HelmHorn', 17, 23, 24, 29, -2, 3, HORN), *both('HelmHornS', 20, 23, 29, 36, -2, 3, HORN)]
    brust['children'] += [box('Schal', -12, 12, 13, 18, -9, 10, SCHAL), node('Umhang', (0, 15, -9), rot=rotx(24), kids=[box('UmhangK', -11, 11, -30, 0, -2, 0, SCHAL)])]
    return p
wild = baue(); drache = baue(baue_reiter())

# ---------------------------------------------------------------- Bewegungen. Drehung um X: beim Bein heißt minus nach vorne, bei Hals und Kopf nach oben.
def q_aus(u, m): # Drehung, die einen linken Flügelteil entlang u legt; die Flughaut zeigt nach m
    u = np.array(u, float); u /= np.linalg.norm(u); m = np.array(m, float); m -= u * (u @ m); m /= np.linalg.norm(m); z = -m; R = np.column_stack((u, np.cross(z, u), z))
    w = math.sqrt(max(0, 1 + np.trace(R))) / 2; assert w > .05; return np.array([(R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w), w])
ZU1 = q_aus((.42, .62, -.66), (0, -1, -.5)); ZU2 = mal(inv(ZU1), q_aus((-.12, -.42, -.9), (0, -1, .3)))
def misch(a, c, t): c = c if a @ c >= 0 else -c; q = a * (1 - t) + c * t; return q / np.linalg.norm(q)
def fluegelpaar(q1, q2): # linker Flügel, der rechte ist gespiegelt
    sp = lambda q: np.array([q[0], -q[1], -q[2], q[3]]); return {'Fluegel-L': q1, 'Hand-L': q2, 'Fluegel-R': sp(q1), 'Hand-R': sp(q2)}
FILME = {}; S = lambda p, v=0: math.sin(2 * math.pi * (p + v)); C = lambda p, v=0: math.cos(2 * math.pi * (p + v))
def als_q(w): return w if len(w) == 4 else dreh(*w)
def schreibe(pfad, dauer, haltung, schritte=12, schleife=True):
    """haltung(p) liefert für p von 0 bis 1: Knotenname -> (x, y, z) in Grad oder Quaternion, und "ort" -> Verschiebung des Körpers."""
    N = {}
    for i in range(schritte + 1):
        for k, w in haltung(i / schritte).items():
            t = N.setdefault('Koerper' if k == 'ort' else k, spur()); zeit = round(i * dauer / schritte)
            if k == 'ort': t['position'].append({'time': zeit, 'delta': V(*w), 'interpolationType': 'smooth'})
            else:
                q = als_q(w); alt = t['orientation'][-1]['delta'] if t['orientation'] else None
                if alt and sum(alt[a] * x for a, x in zip('xyzw', q)) < 0: q = -q # kürzester Weg
                t['orientation'].append({'time': zeit, 'delta': {a: round(float(x), 5) for a, x in zip('xyzw', q)}, 'interpolationType': 'smooth'})
    b.out(f'Common/{pfad}.blockyanim', {'formatVersion': 1, 'duration': dauer, 'holdLastKeyframe': not schleife, 'nodeAnimations': N}); FILME[pfad.split('/')[-1]] = haltung
D = f'NPC/HytaleBuddy/{NAME}/Animations/'; F = f'Characters/Animations/HytaleBuddy/{NAME}/'
def beine(vorne, hinten, w=0): # je (oben, unten, Pfote)
    return {k: x for n in ('VL', 'VR', 'HL', 'HR') for o, u, f in [vorne if n[0] == 'V' else hinten] for k, x in ((f'Bein-{n}', (o + (w if n[1] == 'L' else -w), 0, 0)), (f'Bein-{n}-Unten', (u, 0, 0)), (f'Bein-{n}-Pfote', (f, 0, 0)))}
def schwanz(p, x, y): return {f'Schweif{i}': (x[i], y * S(p, -.1 * i), 0) for i in range(6)}
def flug(neigung, hoch, schlag, mitte, pfeil, halsx, bv, bh, schweifx, hub):
    """Ein Flügelschlag. Die Hand folgt dem Arm etwas später, dadurch biegt sich der Flügel. Beim Abschlag steigt der Körper."""
    def f(p):
        a = mitte + schlag * C(p); hand = -6 + schlag * .62 * C(p, -.17) - (schlag * .3 * max(0, -S(p)))
        return {'ort': (0, hoch - hub * C(p, -.1), 0), 'Koerper': (neigung + 1.5 * S(p), 0, 0), **fluegelpaar(dreh(0, pfeil, a), dreh(0, pfeil * .5, hand)),
            'Hals0': (halsx[0] - neigung * .5, 0, 0), 'Hals1': (halsx[1] + 2 * S(p, .1), 0, 0), 'Hals2': (halsx[2] - 2 * S(p, .1), 0, 0), 'Head': (halsx[3] - neigung * .5 - 1.5 * S(p), 0, 0),
            **beine(bv, bh, 3 * S(p)), **schwanz(p, schweifx, 5), 'Umhang': (30 + 10 * S(p, .2), 0, 0)}
    return f
TUCK = (62, 40, 40), (74, 34, 60)
def segeln(p): # Sinkflug: Flügel ruhig ausgebreitet, Beine zur Landung nach unten
    w = S(p); return {'ort': (0, 8 + w, 0), 'Koerper': (-8, 0, 2 * w), **fluegelpaar(dreh(0, 4, 20 + 2 * w), dreh(0, 4, -12 + 3 * S(p, .15))), 'Hals0': (12, 0, 0), 'Hals1': (2, 0, 0), 'Hals2': (4, 0, 0), 'Head': (0, 0, 0), **beine((-14, 24, -6), (12, 20, -20), 2 * w), **schwanz(p, (6, 6, 2, 0, 0, 0), 7), 'Umhang': (40 + 6 * w, 0, 0)}
def stand(p): # vier Sekunden: atmen, Schweif schwingen, kurzer Blick zur Seite, Flügel rücken
    atem = S(p * 2); blick = 16 * (math.sin(math.pi * min(1, max(0, (p - .4) / .45))) ** 2); ruck = .06 * max(0, S(p * 2, .1)) * (p < .5)
    return {'ort': (0, .5 * atem, 0), 'Koerper': (0, 0, 0), **fluegelpaar(misch(ZU1, np.array([0, 0, 0, 1.]), ruck), ZU2), 'Hals0': (atem, blick * .4, 0), 'Hals1': (0, blick * .4, 0), 'Hals2': (-atem, blick * .3, 0), 'Head': (0, blick * .3, 0), 'Kiefer': (2 + 2 * atem, 0, 0), **beine((0, 0, 0), (0, 0, 0)), **schwanz(p, (0,) * 6, 11)}
def hinlegen(p):
    t = p * p * (3 - 2 * p); H = stand(0); H |= {'ort': (0, -34 * t, 0), 'Hals0': (44 * t, 0, 0), 'Hals1': (-4 * t, 0, 0), 'Hals2': (-14 * t, 0, 0), 'Head': (-2 * t, 0, 0), **beine((-70 * t, 60 * t, 10 * t), (-62 * t, 118 * t, -56 * t)), **schwanz(0, [x * t for x in (18, 8, -2, -6, -8, -6)], 0)}; return H
def treffer(p): t = math.sin(math.pi * p); return {**stand(0), 'Hals0': (-10 * t, 0, 0), 'Head': (-8 * t, 10 * t, 0), 'Kiefer': (30 * t, 0, 0)}
schreibe(D + 'Stand', 240, stand, 24); schreibe(D + 'Treffer', 18, treffer, 6, False); schreibe(D + 'Hinlegen', 50, hinlegen, 8, False)
schreibe(D + 'Schweben', 54, flug(-16, 16, 44, 8, 4, (10, 0, 0, 2), (-6, 38, 10), (26, 30, 10), (8, 6, 2, 0, 0, 0), 5))
schreibe(D + 'Fliegen', 60, flug(2, 14, 36, 8, 6, (26, 2, -10, -14), *TUCK, (18, 6, -2, -6, -6, -4), 4))
schreibe(D + 'Schnellflug', 40, flug(7, 16, 28, 6, 24, (38, 0, -14, -20), *TUCK, (22, 8, -4, -10, -10, -6), 3))
schreibe(D + 'Rueckwaerts', 48, flug(-26, 18, 46, 4, -4, (14, 0, 0, 0), (-16, 40, 10), (10, 34, 10), (4, 4, 0, 0, 0, 0), 5))
schreibe(D + 'Segeln', 120, segeln)
# Überlagert den Flug, solange Feuer kommt: Maul auf, am Ende wieder zu.
schreibe(F + 'Feuer', 24, lambda p: {'Kiefer': (30 * min(1, (1 - p) * 4), 0, 0)}, 8, False)
schreibe(F + 'Feuerball', 24, lambda p: {'Kiefer': (36 * math.sin(math.pi * min(1, .25 + p * .75)), 0, 0)}, 8, False)

def pose(root, p, haltung): # das Modell in einer Bewegung, für Bilder und das Spielzeug
    H = haltung(p); m = copy.deepcopy(root)
    def w(n):
        if n['name'] in H: n['orientation'] = {a: round(float(x), 5) for a, x in zip('xyzw', mal([n['orientation'][a] for a in 'xyzw'], als_q(H[n['name']])))}
        if n['name'] == 'Koerper' and 'ort' in H:
            for a, x in zip('xyz', H['ort']): n['position'][a] = round(n['position'][a] + x, 4)
        for k in n['children']: w(k)
    w(m); return m

# ---------------------------------------------------------------- Dateien
def ohne(n, *namen): n = copy.deepcopy(n); n['children'] = [ohne(c, *namen) for c in n['children'] if c['name'] not in namen]; return n
ball = node('Handle', (0, 0, 0), kids=[node('Ball', (0, 0, 0), (22, 22, 22), (255, 120, 30), 'glow'), node('BallX', (0, 0, -2), (28, 14, 20), GLUT, 'glow'), node('BallY', (0, 0, -2), (14, 28, 20), GLUT, 'glow'), node('BallKern', (0, 0, 6), (14, 14, 14), (255, 240, 170), 'glow'), node('BallSchweif', (0, 0, -22), (12, 12, 26), (255, 150, 40), 'glow')])
funke = node('Handle', (0, 0, 0), kids=[node('Funke', (0, 0, 0), (2, 2, 2), GLUT, 'glow')])
b.modell(wild, .2) # auch Textur
klein = b.shrink(ohne(pose(wild, 0, stand), 'R-Attachment'), .15); klein['position']['y'] = -4 # das Spielzeug mit angelegten Flügeln, versteckt sich beim Fliegen im Rumpf
b.out(f'Common/{b.I_}/{NAME}_Item.blockymodel', {'nodes': [node('R-Attachment', (0, 0, 0), kids=[node('Handle', (0, 0, 0), kids=[klein])])], 'format': 'prop', 'lod': 'auto'})
b.out(f'Common/NPC/HytaleBuddy/{NAME}/Mit_Reiter.blockymodel', {'nodes': [drache], 'format': 'character', 'lod': 'auto'})
b.geschoss('Feuerball', ball); b.geschoss('Funke', funke)

# ---------------------------------------------------------------- Geräusche
SR = 44100; rng = np.random.default_rng(11); zeit = lambda T: np.arange(int(T * SR)) / SR; ton = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR)
rausch = lambda n, k: np.convolve(rng.normal(size=n), np.ones(k) / math.sqrt(k), 'same')
def huelle(t, an, aus): T = t[-1]; return np.minimum(1, t / an) * np.clip((T - t) / aus, 0, 1)
t = zeit(.6); b.snd('Fluegel', rausch(t.size, 34) * np.sin(np.pi * np.minimum(1, t / .5)) ** 2 * huelle(t, .05, .1))
t = zeit(.4); b.snd('Feuer', rausch(t.size, 18) * (.8 + .2 * np.sin(2 * np.pi * 23 * t)) * huelle(t, .05, .2))
t = zeit(.8); b.snd('Feuerball', (rausch(t.size, 22) * (np.exp(-t * 4) + np.exp(-t * 25)) + .6 * ton(60 + 150 * np.exp(-t * 9)) * np.exp(-t * 5)) * huelle(t, .004, .3))
t = zeit(1.3); b.snd('Explosion', np.tanh(1.6 * (1.4 * ton(36 + 90 * np.exp(-t * 13)) * np.exp(-t * 3.8) + rausch(t.size, 40) * np.exp(-t * 4.5) + .5 * rausch(t.size, 7) * np.exp(-t * 16))) * huelle(t, .004, .4))
def bruellen(T, hoehe): # rauer Ton: tiefe Stimme mit Flattern, dazu Atem
    t = zeit(T); q = t / T; f = hoehe * (1 + .7 * np.sin(np.pi * q) ** .7) * (1 + .03 * np.convolve(rng.normal(size=t.size), np.ones(900) / 30, 'same')); ph = 2 * np.pi * np.cumsum(f) / SR
    stimme = sum(np.sin(k * ph) * g for k, g in ((1, 1), (2, .8), (3, .6), (4, .4), (5, .3), (7, .2))); flattern = .6 + .4 * np.clip(np.sin(2 * np.pi * 31 * t + 2 * np.sin(2 * np.pi * 5 * t)), -.4, 1)
    return np.tanh(1.3 * stimme * flattern + .5 * rausch(t.size, 9)) * huelle(t, .08, T * .45)
b.snd('Bruellen', bruellen(1.7, 82)); b.snd('Schnauben', bruellen(.7, 60) * .5 + rausch(int(.7 * SR), 14) * huelle(zeit(.7), .05, .5) * .6)
