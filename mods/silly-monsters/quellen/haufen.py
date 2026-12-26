"""Das Poop Monster: ein riesiger Kackhaufen mit einer Brille, die ein Fahrrad ist. Modell, Bewegungen und Klänge. Aufgerufen von gen.py.
Modellraum wie in baukasten.py: Y oben, vorne = +Z, 64 Einheiten = 1 Block. Die Zahlen hier werden am Ende mit GROSS malgenommen.
Die Ringe hängen ineinander (Ring0 trägt Ring1 und so weiter), dadurch wackelt der ganze Haufen wie Pudding."""
import copy, math
import numpy as np
import baukasten as b
from baukasten import node, V
from fahrer import dreh, mal

NAME = 'HB_PoopMonster'; GROSS = 1.25
BRAUN = ((104, 62, 34), (116, 70, 38), (128, 78, 43), (141, 88, 49), (154, 98, 56)); DUNKEL = (62, 34, 22); WEISS = (250, 250, 246); SCHWARZ = (22, 20, 24)
REIFEN = (38, 40, 48); FELGE = (206, 214, 224); ROT = (226, 44, 44); GELB = (250, 200, 50); ZUNGE = (232, 104, 120); GRUEN = (142, 200, 64); FLUEGEL = (214, 232, 244)
q = lambda x=0, y=0, z=0: dict(zip('xyzw', (round(float(k), 5) for k in dreh(x, y, z))))

_paint = b.paint
def paint(w, h, col, face, style):
    if style != 'haufen': return _paint(w, h, col, face, style)
    # weiche Wülste: oben Glanz, unten Schatten, dazu ein paar dunkle Krümel
    a = _paint(w, h, col, face, ''); yy, xx = np.mgrid[0:h, 0:w]; r = np.random.default_rng(w * 991 + h)
    if face not in ('top', 'bottom'):
        t = yy / max(1, h - 1); a[..., :3] = np.array(col) * (1.16 - .42 * t ** 1.6)[..., None]
        a[(t > .12) & (t < .24) & (np.sin(xx / 9 + h) > .1), :3] = np.clip(np.array(col) * 1.42, 0, 255)
    else: a[..., :3] = np.array(col) * (1.1 if face == 'top' else .6)
    for _ in range(w * h // 420):
        x, y = r.integers(1, max(2, w - 3)), r.integers(1, max(2, h - 3)); a[y:y + 2, x:x + 3, :3] *= .8
    return a
b.paint = paint; b.neu(NAME)

def scheibe(name, r, h, y, col, neig=(0, 0), style='haufen'):
    """Achteckige Scheibe aus vier gedrehten Kästen. Kleine Höhenunterschiede verhindern Flimmern."""
    k = max(1, round(r * 2 * .4142)); d = round(r * 2)
    return node(name, (0, y, 0), rot=q(neig[0], 0, neig[1]), kids=[node(f'{name}{i}', (0, i * .3, 0), (k, h, d), col, style, q(0, 45 * i)) for i in range(4)])
def wulst(name, r, h, y, col, neig=(0, 0)): # dicker Ring mit runden Kanten
    return node(name, (0, y, 0), rot=q(neig[0], 0, neig[1]), kids=[scheibe(name + 'a', r, round(h * .56), 0, col), scheibe(name + 'b', r - 7, h + 14, -6, col)]) # nach unten verlängert, damit beim Hüpfen keine Lücke entsteht
def haeufchen(name, k=1.0): # der kleine Haufen: Wurfgeschoss und Munition in der Hand
    g = lambda x: max(1, round(x * k))
    return node(name, (0, 0, 0), kids=[scheibe(name + '1', g(12), g(8), 0, BRAUN[1]), scheibe(name + '2', g(9), g(7), 7 * k, BRAUN[2]), scheibe(name + '3', g(5), g(6), 13 * k, BRAUN[3]), node(name + 'S', (1.5 * k, 18 * k, 0), (g(4), g(6), g(4)), BRAUN[4], 'haufen', q(0, 0, -20))])

# ---------------------------------------------------------------- Brille = Fahrrad von der Seite. Die Räder sitzen vor den Augen.
AX, RAD = 38, 29 # Abstand der Augen von der Mitte, Halbmesser der Räder
def rad(n, x):
    teile = []; L = round(2 * RAD * math.tan(math.pi / 12)) + 1
    for i in range(12):
        w = 360 / 12 * i; s, c = math.sin(math.radians(w)), math.cos(math.radians(w))
        teile.append(node(f'Reifen{n}{i}', (-s * RAD, c * RAD, 0), (L, 5, 7), REIFEN, 'tire', q(0, 0, w))); teile.append(node(f'Felge{n}{i}', (-s * (RAD - 4), c * (RAD - 4), 0), (L - 2, 3, 4), FELGE, '', q(0, 0, w)))
    teile += [node(f'Speiche{n}{i}', (0, 0, -.4 * i), (1, 2 * RAD - 8, 1), FELGE, '', q(0, 0, 60 * i)) for i in range(3)]
    return node('Rad' + n, (x, 0, 0), kids=[*teile, node('Nabe' + n, (0, 0, 1), (6, 6, 5), ROT), node('Ventil' + n, (0, RAD - 9, 0), (3, 5, 3), GELB)])
def rohr(name, a, c, dick, col, z=0): # Rohr zwischen zwei Punkten in der Brillenebene
    dx, dy = c[0] - a[0], c[1] - a[1]; return node(name, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, z), (dick, round(math.hypot(dx, dy)) + 1, dick), col, '', q(0, 0, math.degrees(math.atan2(-dx, dy))))
HI, VO, TRET, SATTEL, KOPF = (-AX, 0), (AX, 0), (-5, -6), (-15, 34), (24, 36)
kurbel = node('Kurbel', (*TRET, 7), kids=[scheibe('Blatt', 9, 3, 0, FELGE, (90, 0), ''), node('KurbelA', (0, 7, 3), (3, 15, 2), SCHWARZ), node('KurbelB', (0, -7, 3), (3, 15, 2), SCHWARZ), node('PedalA', (0, 14, 6), (11, 3, 7), GELB), node('PedalB', (0, -14, 6), (11, 3, 7), GELB)])
def brille(y, z):
    buegel = [node(f'Buegel{s}', (s * (AX + RAD), 4, -33), (4, 4, 66), ROT) for s in (1, -1)] + [node(f'Haken{s}', (s * (AX + RAD), -4, -66), (4, 16, 5), ROT) for s in (1, -1)] # die Bügel hinter die nicht vorhandenen Ohren
    return node('Brille', (0, y, z), kids=[rad('H', -AX), rad('V', AX), kurbel, *buegel,
        rohr('Sattelrohr', TRET, SATTEL, 5, ROT, 4), rohr('Oberrohr', SATTEL, KOPF, 5, ROT, 4), rohr('Unterrohr', TRET, KOPF, 5, ROT, 4), rohr('Kettenstrebe', TRET, HI, 4, ROT, 4), rohr('Sitzstrebe', SATTEL, HI, 4, ROT, 4), rohr('Gabel', KOPF, VO, 4, FELGE, 4),
        rohr('Sattelstuetze', SATTEL, (-18, 43), 4, FELGE, 4), node('Sattel', (-18, 46, 4), (24, 5, 11), SCHWARZ), node('SattelNase', (-3, 45, 4), (9, 4, 6), SCHWARZ),
        rohr('Vorbau', KOPF, (21, 47), 4, FELGE, 4), node('Lenker', (24, 48, 4), (13, 4, 4), FELGE), node('Griff', (17, 48, 4), (4, 5, 34), SCHWARZ), node('Klingel', (24, 52, 6), (6, 5, 6), GELB)])
def auge(n, s): # Augapfel mit Pupille und Lid, die Fahrradräder sitzen davor
    return node('Auge' + n, (s * AX, 98 - 78, 44), kids=[node('Apfel' + n, (0, 0, -4), rot=q(90), kids=[node(f'Apfel{n}{i}', (0, i * .3, 0), (20, 40, 48), WEISS, 'haufen', q(0, 45 * i)) for i in range(4)]),
        node('Pupille' + n, (0, 0, 17.5), kids=[node('PupilleK' + n, (-s * 4, -2, 0), (19, 24, 3), SCHWARZ), node('Glanz' + n, (-s * 4 + 4, 5, 1.5), (6, 6, 2), WEISS, 'glow')]),
        node('Lid' + n, (0, 24, 0), kids=[node('LidK' + n, (0, 2, 1), (46, 10, 40), BRAUN[2], 'haufen', q(0, 0, s * 11))])])
def fliege(i, w, r, y):
    return node(f'Fliege{i}', (0, y, 0), rot=q(0, w), kids=[node(f'FliegeK{i}', (0, 0, r), kids=[node(f'FliegeL{i}', (0, 0, 0), (9, 6, 6), SCHWARZ), node(f'FliegeA{i}', (5, 1, 0), (3, 4, 7), (190, 40, 40)), node(f'FluegelL{i}', (-1, 5, 4), (5, 1, 9), FLUEGEL, '', q(-28)), node(f'FluegelR{i}', (-1, 5, -4), (5, 1, 9), FLUEGEL, '', q(28))])])
def arm(n, s):
    hand = [node('Hand' + n, (0, -34, 4), kids=[node('HandK' + n, (0, 0, 0), (28, 22, 28), BRAUN[3], 'haufen'), node('HandB' + n, (0, 0, 0), (22, 28, 22), BRAUN[3], 'haufen'), *([node('Munition', (0, -12, 8), rot=q(60), kids=[haeufchen('MunitionK', 1.2)])] if n == 'R' else [])])]
    return node('Arm-' + n, (s * 66, 74 - 40, 6), rot=q(-24, 0, s * 34), kids=[node('ArmO' + n, (0, -6, 0), (24, 26, 24), BRAUN[2], 'haufen'), node('ArmU' + n, (0, -20, 2), (18, 22, 18), BRAUN[2], 'haufen'), *hand])
mund = node('Mund', (0, 56 - 40, 66), kids=[node('Schlund', (0, 0, 0), (62, 16, 6), DUNKEL), node('SchlundU', (0, -10, 0), (46, 9, 6), DUNKEL), node('Zunge', (5, -9, 2), (26, 8, 5), ZUNGE), node('ZahnL', (9, 4, 2), (13, 10, 5), WEISS), node('ZahnR', (-9, 3, 2), (13, 12, 5), WEISS)])
spitze = node('Ring4', (3, 38, 0), kids=[wulst('W4', 24, 24, 8, BRAUN[4], (0, -7)), node('Zipfel', (3, 24, 0), kids=[scheibe('Z1', 13, 16, 0, BRAUN[4], (0, -14)), node('Z2', (5, 12, 0), (13, 13, 13), BRAUN[4], 'haufen', q(0, 0, -32)), node('Z3', (13, 17, 0), (11, 7, 8), BRAUN[4], 'haufen', q(0, 0, -58))])])
ring3 = node('Ring3', (0, 38, 0), kids=[wulst('W3', 41, 34, 14, BRAUN[3], (0, 6)), spitze])
ring2 = node('Ring2', (0, 38, 0), kids=[wulst('W2', 57, 46, 18, BRAUN[2], (0, -4)), auge('L', 1), auge('R', -1), brille(98 - 78, 66), ring3])
ring1 = node('Ring1', (0, 40, 0), kids=[wulst('W1', 72, 46, 17, BRAUN[1], (0, 4)), mund, arm('L', 1), arm('R', -1), ring2])
fliegen = [fliege(0, 20, 92, 150), fliege(1, 150, 78, 178), fliege(2, 260, 100, 120)]
haufen = node('Haufen', (0, 0, 0), kids=[node('Ring0', (0, 0, 0), kids=[wulst('W0', 88, 44, 35, BRAUN[0]), node('Klecks1', (62, 5, 58), (44, 10, 36), BRAUN[0], 'haufen', q(0, 30)), node('Klecks2', (-70, 4, 50), (38, 8, 32), BRAUN[0], 'haufen', q(0, -24)), ring1]), *fliegen])
GANZ = b.shrink(haufen, GROSS); wurf = node('Handle', (0, 0, 0), kids=[b.shrink(haeufchen('Wurf', 1.0), 1.25)])
knoten = lambda n: 1 + sum(map(knoten, n['children'])); assert knoten(GANZ) <= 250, 'zu viele Teile für ein Modell'
b.modell(GANZ, .13); b.geschoss('Haeufchen', wurf)

# ---------------------------------------------------------------- Bewegungen: p läuft von 0 bis 1
FILME = {}; S = lambda p, v=0: math.sin(2 * math.pi * (p + v)); C = lambda p, v=0: math.cos(2 * math.pi * (p + v))
def verlauf(p, *punkte): # weich zwischen (Zeitpunkt, Wert)
    for (a, x), (e, y) in zip(punkte, punkte[1:]):
        if p <= e: t = min(1, max(0, (p - a) / (e - a))); t = t * t * (3 - 2 * t); return x + (y - x) * t
    return punkte[-1][1]
def schreibe(name, dauer, haltung, schritte, schleife=True):
    """haltung(p) liefert Knotenname -> (x, y, z) in Grad und "@Knotenname" -> Verschiebung."""
    N = {}
    for i in range(schritte + 1):
        for k, w in haltung(i / schritte).items():
            t = N.setdefault(k.lstrip('@'), b.spur()); zeit = round(i * dauer / schritte)
            if k[0] == '@': t['position'].append({'time': zeit, 'delta': V(*(x * GROSS for x in w)), 'interpolationType': 'smooth'})
            else: t['orientation'].append({'time': zeit, 'delta': q(*w), 'interpolationType': 'smooth'})
    b.out(f'Common/NPC/HytaleBuddy/{NAME}/Animations/{name}.blockyanim', {'formatVersion': 1, 'duration': dauer, 'holdLastKeyframe': not schleife, 'nodeAnimations': N}); FILME[name] = haltung
def stauch(d): # d > 0 drückt den Haufen zusammen, d < 0 zieht ihn lang
    return {'@Ring1': (0, -10 * d, 0), '@Ring2': (0, -9 * d, 0), '@Ring3': (0, -8 * d, 0), '@Ring4': (0, -6 * d, 0)}
def pudding(p, x=0, z=0, spaet=.09): # jeder Ring schwingt etwas später als der unter ihm
    return {f'Ring{i}': (x * S(p, -spaet * i), 0, z * S(p, -spaet * i)) for i in range(1, 5)}
def fliegt(p, runden=1): return {f'Fliege{i}': (0, 360 * p * runden * (1 if i != 1 else -1), 0) for i in range(3)} | {f'@Fliege{i}': (0, 7 * S(p * 3, i / 3), 0) for i in range(3)}
def lid(z): return {'@LidL': (0, -z, 0), '@LidR': (0, -z, 0)}
def stand(p): # vier Sekunden: wabbeln, blinzeln, umherschauen
    blick = 6 * verlauf(p, (0, 0), (.3, 0), (.36, 1), (.5, 1), (.58, -1), (.75, -1), (.82, 0), (1, 0)); zu = max(0, 1 - abs(p - .2) / .03) + max(0, 1 - abs(p - .9) / .03)
    return {**stauch(.25 * S(p * 2)), **pudding(p * 2, 0, 1.6), **fliegt(p), **lid(15 * zu), '@PupilleL': (blick, 0, 0), '@PupilleR': (blick, 0, 0), 'Arm-L': (4 * S(p * 2), 0, 0), 'Arm-R': (-4 * S(p * 2), 0, 0), 'RadH': (0, 0, 0), 'RadV': (0, 0, 0)}
def gehen(hoch, kipp, runden): # hüpft wie ein Pudding, Räder und Pedale der Brille drehen sich mit
    def f(p):
        luft = max(0, S(p)); platt = max(0, -S(p))
        return {'@Haufen': (0, hoch * luft, 0), 'Haufen': (0, 0, 0), **stauch(1.0 * platt - .55 * luft), **pudding(p, kipp, 0), **fliegt(p), 'RadH': (0, 0, -360 * p * runden), 'RadV': (0, 0, -360 * p * runden), 'Kurbel': (0, 0, -360 * p),
            'Arm-L': (-30 * luft, 0, 26 * luft), 'Arm-R': (-30 * luft, 0, -26 * luft), '@Mund': (0, -2 * luft, 0)}
    return f
def rueck(p): return gehen(7, 2, 1)(1 - p)
def werfen(p): # ausholen, werfen bei p = .55
    holt = verlauf(p, (0, 0), (.38, 1), (.46, 1), (.56, -1), (.75, -.5), (1, 0))
    return {'Arm-R': (-150 * max(0, holt) - 70 * max(0, -holt), 0, 20 * max(0, holt)), 'Arm-L': (-40 * max(0, holt), 0, 14 * abs(holt)), **{f'Ring{i}': (-5 * holt if holt > 0 else -6 * holt, 0, 0) for i in range(1, 5)}, **stauch(.5 * holt),
        '@Munition': (0, verlauf(p, (0, 0), (.54, 0), (.57, 12), (.9, 12), (1, 0)), verlauf(p, (0, 0), (.54, 0), (.57, -10), (.9, -10), (1, 0))), '@Mund': (0, -4 * max(0, holt), 0), **lid(7 * max(0, holt))}
def salve(p): # drückt mit zusammengekniffenen Augen und wirft bei p = .55 mit beiden Armen
    holt = verlauf(p, (0, 0), (.36, 1), (.47, 1), (.56, -1), (.75, -.6), (1, 0)); z = 2.5 * S(p * 9) * (p < .5)
    a = -150 * max(0, holt) - 75 * max(0, -holt)
    return {'Arm-R': (a, 0, 14 * max(0, holt)), 'Arm-L': (a, 0, -14 * max(0, holt)), **{f'Ring{i}': (-4 * holt, 0, z) for i in range(1, 5)}, **stauch(1.3 * holt), **lid(16 * max(0, holt)), '@Munition': (0, verlauf(p, (0, 0), (.54, 0), (.57, 12), (.9, 12), (1, 0)), 0)}
def plumps(p): # springt hoch und plumpst bei p = .5 auf den Boden
    h = verlauf(p, (0, 0), (.16, 0), (.34, 1), (.5, 0), (1, 0)); d = verlauf(p, (0, 0), (.16, 1.4), (.32, -1), (.46, -.6), (.54, 1.9), (.7, -.5), (.84, .35), (1, 0))
    return {'@Haufen': (0, 52 * h, 0), **stauch(d), 'Arm-L': (-60 * h, 0, 60 * h), 'Arm-R': (-60 * h, 0, -60 * h), **lid(9 * h), 'RadH': (0, 0, -360 * p), 'RadV': (0, 0, -360 * p)}
def treffer(p): k = math.sin(math.pi * p); return {**{f'Ring{i}': (-7 * k, 0, 3 * k) for i in range(1, 5)}, **stauch(.5 * k), **lid(14 * k), '@Brille': (0, 9 * k, 4 * k), 'Brille': (0, 0, 9 * k)}
def tod(p): # zerfließt zu einem flachen Fladen, die Brille fällt nach vorne
    d = verlauf(p, (0, 0), (.15, -.8), (.7, 3.2), (1, 3.2)); k = verlauf(p, (0, 0), (.15, 0), (.7, 1), (1, 1))
    return {**stauch(d), 'Ring2': (6 * k, 0, 0), 'Ring3': (4 * k, 0, 10 * k), 'Ring4': (0, 0, 26 * k), 'Arm-L': (30 * k, 0, 40 * k), 'Arm-R': (30 * k, 0, -40 * k), **lid(18 * k), '@Brille': (0, -20 * k, 22 * k), 'Brille': (34 * k, 0, -12 * k), **{f'@Fliege{i}': (0, 40 * k, 0) for i in range(3)}}
def fallen(p): return {**stauch(-.7), 'Arm-L': (-50 + 14 * S(p), 0, 60), 'Arm-R': (-50 - 14 * S(p), 0, -60), **fliegt(p)}
schreibe('Stand', 240, stand, 48); schreibe('Gehen', 44, gehen(12, 3, 1), 12); schreibe('Rennen', 30, gehen(18, 5, 1), 12); schreibe('Zurueck', 48, rueck, 12); schreibe('Fallen', 60, fallen, 12)
schreibe('Werfen', 52, werfen, 26, False); schreibe('Salve', 72, salve, 36, False); schreibe('Plumps', 66, plumps, 33, False); schreibe('Treffer', 18, treffer, 6, False); schreibe('Tod', 60, tod, 15, False)
def pose(p, name): # das Modell in einer Bewegung, für Bilder
    H = FILME[name](p); m = copy.deepcopy(GANZ)
    def w(n):
        if n['name'] in H: n['orientation'] = dict(zip('xyzw', mal([n['orientation'][a] for a in 'xyzw'], [q(*H[n['name']])[a] for a in 'xyzw'])))
        if '@' + n['name'] in H:
            for a, x in zip('xyz', H['@' + n['name']]): n['position'][a] += x * GROSS
        for k in n['children']: w(k)
    w(m); return m

# ---------------------------------------------------------------- Klänge: alles künstlich erzeugte Pupser und Platscher
SR = 44100; rng = np.random.default_rng(11); zeit = lambda s: np.arange(int(s * SR)) / SR
weich = lambda t: np.minimum(1, t / .01) * np.clip((t[-1] - t) / .04, 0, 1)
rausch = lambda n, k: np.convolve(rng.normal(size=n), np.ones(k) / math.sqrt(k), 'same')
def pups(dauer, f0, f1, flattern=9): # knatternder Ton, dessen Höhe zittert und wandert
    t = zeit(dauer); z = np.interp(t, np.linspace(0, dauer, max(3, int(dauer * 22))), rng.uniform(-.16, .16, max(3, int(dauer * 22)))); f = np.geomspace(f0, f1, t.size) * (1 + z + .07 * np.sin(2 * np.pi * flattern * t))
    ph = np.cumsum(f) / SR % 1; x = np.where(ph < .32, np.sin(np.pi * ph / .32), -.25 * np.exp(-(ph - .32) * 9)); x = np.convolve(x, np.ones(9) / 9, 'same') + .10 * rausch(t.size, 6) * (ph < .4)
    return x * weich(t)
def klatsch(dauer, tief): t = zeit(dauer); return (1.1 * np.sin(2 * np.pi * np.cumsum(tief * (1 + 2.5 * np.exp(-t * 30))) / SR) * np.exp(-t * 13) + .8 * rausch(t.size, 14) * np.exp(-t * 20) + .35 * rausch(t.size, 40) * np.exp(-((t - .09) / .03) ** 2)) * weich(t)
def mische(dauer, *teile):
    x = np.zeros(int(dauer * SR))
    for ab, y, laut in teile: a = int(ab * SR); e = min(x.size, a + y.size); x[a:e] += laut * y[:e - a]
    return x
b.snd('Rufen', mische(1.5, (0, pups(.9, 78, 150), 1), (.95, pups(.22, 190, 230), .8), (1.2, klatsch(.3, 70), .8))); b.snd('Wurf', pups(.26, 130, 260)); b.snd('Salve', mische(1.0, (0, pups(.62, 70, 170, 14), 1), (.62, pups(.3, 210, 110), 1)))
b.snd('Platsch', klatsch(.4, 95)); b.snd('Plumps', mische(.9, (0, klatsch(.5, 48), 1.2), (.12, pups(.55, 95, 60), .7))); b.snd('Hopser', klatsch(.28, 60)); b.snd('Aua', pups(.2, 240, 150)); b.snd('Ende', mische(2.4, (0, pups(1.7, 190, 42), 1), (1.75, klatsch(.4, 60), 1), (2.1, pups(.16, 260, 320), .6)))
