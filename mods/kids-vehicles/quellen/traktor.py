"""Der Traktor, unverändert seit Traktor 1.0.1. Aufgerufen von gen.py."""
from baukasten import *
neu('Traktor')
GREEN=(52,150,58);RED=(206,44,34);CREAM=(238,230,206);DARK=(44,46,52);TIRE=(30,30,33);SEAT=(74,56,42);BLACK=(22,22,25)
WHITE=(255,250,225);TAIL=(255,40,40);CHROME=(176,182,192);AMBER=(255,170,40);BOLT=(120,26,22)
# Raeder: hinten genau doppelt so gross wie vorne, darum drehen sich die vorderen doppelt so schnell
def wheel(name,x,y,z,r,b,rim): # r Radius, b Breite, rim Felgendurchmesser
    s=1 if x>0 else -1; k=[]; t=round(2*r*.4142); f=round(rim*.4142)
    for i in range(4): k.append(node(f'{name}-Tire{i}',(s*.12*i,0,0),(b,2*r,t),TIRE,'tire',rotx(45*i)))
    for i in range(4): k.append(node(f'{name}-Lug{i}',(s*(.6+.12*i),0,0),(b+1,2*r+(6 if r>30 else 4),r//5),BLACK,'',rotx(45*i)))
    for i in range(4): k.append(node(f'{name}-Rim{i}',(s*(b/2+.9+.12*i),0,0),(2,rim,f),RED,'',rotx(45*i)))
    for i in range(2): k.append(node(f'{name}-Bolt{i}',(s*(b/2+1.8+.12*i),0,0),(2,rim//2,3),BOLT,'',rotx(90*i+45)))
    k.append(node(f'{name}-Hub',(s*(b/2+2.6),0,0),(3,rim//4,rim//4),CREAM))
    return node(name,(x,y,z),kids=k)
SEAT_TOP,SZ=74,-30
def fender(s): # Kotfluegel als Bogen ueber dem Hinterrad
    n='L' if s>0 else 'R'; x=s*63
    return [node(f'FenderTop-{n}',(x,97,-56),(36,5,50),GREEN),node(f'FenderFront-{n}',(x,82,-17),(36,5,44),GREEN,'',rotx(45)),
            node(f'FenderBack-{n}',(x,82,-95),(36,5,44),GREEN,'',rotx(-45)),node(f'FenderWall-{n}',(s*45,66,-54),(4,60,60),GREEN),
            node(f'TailLight-{n}',(s*70,76,-109),(12,8,4),TAIL,'glow'),node(f'Blinker-{n}',(s*56,76,-109),(10,8,4),AMBER,'glow')]
body=[ box('Gearbox',-18,18,28,58,-84,-6,DARK), box('Engine',-15,15,24,46,-6,100,DARK,'grille'),
 box('Platform',-43,43,36,42,-48,24,DARK), *both('Step',43,56,22,26,-4,14,BLACK), *both('StepArm',44,48,26,37,2,8,BLACK),
 box('Hood',-21,21,45,84,25,104,GREEN), box('HoodTop',-17,17,84,90,25,101,GREEN), box('Stripe',-22,22,72,77,30,98,CREAM),
 *both('HoodVent',19,23,52,68,44,86,BLACK,'grille'), box('Grille',-15,15,48,70,102,107,BLACK,'grille'),
 *both('LampRim',4,19,71,84,103,108,CHROME), *both('Lamp',6,17,73,82,105,110,WHITE,'glow'),
 box('FrontAxle',-44,44,19,27,62,70,DARK), box('Weight',-17,17,28,44,101,117,RED), box('WeightHook',-4,4,44,48,106,114,CHROME),
 box('RearAxle',-50,50,40,52,-62,-50,DARK), box('Hitch',-6,6,30,36,-106,-82,CHROME), box('HitchPin',-3,3,36,43,-104,-98,CHROME),
 box('Dash',-20,20,41,98,17,25,DARK,'dash'),
 box('Seat',-16,16,57,SEAT_TOP,-48,-14,SEAT,'seat'), node('Backrest',(0,90,-52),(34,34,6),SEAT,'seat',rotx(-8)),
 *fender(1),*fender(-1),
 *both('PostF',39,43,41,171,16,20,BLACK), *both('PostR',40,44,94,171,-78,-74,BLACK),
 box('Roof',-50,50,170,178,-86,30,CREAM), box('RoofTop',-40,40,178,182,-74,18,CREAM),
 *both('RoofLampRim',24,40,163,171,24,29,BLACK), *both('RoofLamp',26,38,164,170,27,31,WHITE,'glow'),
 box('BeaconBase',-7,7,182,185,-35,-21,BLACK), box('Beacon',-5,5,185,195,-33,-23,AMBER,'glow'),
 box('ExhaustBow',-32,-20,56,62,58,66,CHROME), box('ExhaustPipe',-34,-28,58,132,59,65,CHROME), box('Muffler',-37,-25,74,106,56,68,BLACK),
 node('Klappe',(-31,133,59),kids=[node('KlappeBlech',(0,1,4),(8,2,9),CHROME)]),
 node('SteeringWheel',(0,99,4),rot=rotx(55),kids=[
   node('SW-Top',(0,9,0),(18,3,3),BLACK),node('SW-Bottom',(0,-9,0),(18,3,3),BLACK),node('SW-L',(9,0,0),(3,16,3),BLACK),node('SW-R',(-9,0,0),(3,16,3),BLACK),
   node('SW-Bar',(0,0,0),(16,3,2),CHROME),node('SW-Hub',(0,0,0),(5,5,3),RED),node('SW-Column',(0,0,10),(4,4,18),DARK)]),
 # Sitzpunkt des Fahrers (Hytale 0.8 setzt den Reiter auf diesen Knoten)
 node('Mount-Attachment',(0,SEAT_TOP,SZ)) ]
car=node('Traktor',(0,0,0),kids=[node('Body',(0,0,0),kids=body),
  wheel('Wheel-FL',50,23,66,21,16,24),wheel('Wheel-FR',-50,23,66,21,16,24),wheel('Wheel-RL',63,46,-56,43,26,52),wheel('Wheel-RR',-63,46,-56,43,26,52)])
modell(car,.11)
DUR=120
def takt(name,rev,bob,back=False): # rev: Bilder je Umdrehung der Hinterraeder
    N={}
    if rev:
        for w in('FL','FR'): N['Wheel-'+w]=spur(orientation=dreh(DUR,rev//2,back))
        for w in('RL','RR'): N['Wheel-'+w]=spur(orientation=dreh(DUR,rev,back))
        # Tuckern: kurzes Wippen, dazu klappert der Deckel auf dem Auspuff
        N['Body']=spur(position=[{'time':t,'delta':V(0,bob if t//5%2 else 0,0),'interpolationType':'smooth'} for t in range(0,DUR+1,5)])
        N['Klappe']=spur(orientation=[{'time':t,'delta':rotx(-50 if t//5%2 else -10),'interpolationType':'smooth'} for t in range(0,DUR+1,5)])
    anim(name,DUR,N)
takt('Stand',0,0); takt('Langsam',120,.4); takt('Rueckwaerts',120,.4,True); takt('Fahren',40,.6); takt('Vollgas',24,.8)
rng=np.random.default_rng(2)
def tuckern(T,schlaege,fade_in=.03,fade_out=.06): # einzelne Zuendungen: dumpfer Schlag plus Auspuffrauschen
    n=int(T*44100); x=np.zeros(n+44100)
    for i,(t0,staerke) in enumerate(schlaege):
        t=np.arange(int(.22*44100))/44100; f=62+70*np.exp(-t*40)+(4 if i%2 else 0)
        puff=np.convolve(rng.normal(size=t.size),np.ones(30)/30,'same')*np.exp(-t*30)*1.6
        k=int(t0*44100); x[k:k+t.size]+=staerke*(1 if i%2 else .82)*(np.sin(2*np.pi*np.cumsum(f)/44100)*np.exp(-t*19)+.35*np.sin(2*np.pi*205*t)*np.exp(-t*35)+puff)*np.minimum(1,t/.002)
    x=np.tanh(1.5*x[:n]); t=np.arange(n)/44100; return x*np.minimum(1,t/fade_in)*np.minimum(1,(T-t)/fade_out)
def takt(T,hz): return [(i/hz,1) for i in range(int(round(T*hz)))]
start=[];t0=.05
while t0<2.2: start.append((t0,min(1,.45+t0*.4))); t0+=max(.085,.30-.16*t0)
snd('Motor_Start',tuckern(2.5,start,.03,.5))
snd('Motor_Fahren',tuckern(2.06,takt(2,12))); snd('Motor_Vollgas',tuckern(2.06,takt(2,18)))
spieldaten('Tractor','a',15,80,7,1.5,1.8,(.8,2),(-4,-11,-10)); symbol(car,24,85)
