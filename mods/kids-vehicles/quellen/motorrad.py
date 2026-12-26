"""Das Motorrad: blau, schnell und schmal. Der Fahrer beugt sich vor und greift an den Lenker. Aufgerufen von gen.py."""
from baukasten import *
import fahrer
from fahrer import spiegel
neu('Motorcycle')
BLUE=(28,104,226);WHITE2=(238,240,244);DARK=(40,42,50);TIRE=(28,28,32);SEAT=(52,50,58);BLACK=(20,20,24)
WHITE=(255,250,225);TAIL=(255,40,40);CHROME=(186,194,206);GOLD=(232,176,52);AMBER=(255,170,40)
def wheel(name,z,b): # beide Seiten gleich, darum gehen Felge und Nabe durch den Reifen hindurch
    k=[node(f'{name}-Tire{i}',(.12*i,0,0),(b,48,20),TIRE,'tire',rotx(45*i)) for i in range(4)]
    k+=[node(f'{name}-Rim{i}',(.12*i,0,0),(b+2,30,12),DARK,'',rotx(45*i)) for i in range(4)]
    k+=[node(f'{name}-Spoke{i}',(.1*i,0,0),(b+4,30,4),GOLD,'',rotx(60*i)) for i in range(3)]
    k.append(node(f'{name}-Hub',(0,0,0),(b+8,8,8),CHROME)); return node(name,(0,24,z),kids=k)
SEAT_TOP,SZ=50,-14
body=[ box('Engine',-13,13,18,38,-20,16,DARK,'grille'), box('EngineTop',-10,10,36,46,-14,12,CHROME,'grille'), box('Belly',-11,11,11,19,-24,22,BLUE),
 *both('Clutch',12,16,20,32,-12,0,CHROME), box('Frame',-7,7,36,46,-46,30,BLACK),
 box('Tank',-12,12,46,64,2,36,BLUE), box('TankSide',-15,15,48,60,5,33,BLUE), box('TankStripe',-4,4,64,65,3,35,WHITE2), box('TankCap',-3,3,65,67,20,26,CHROME),
 *both('SidePanel',11,14,20,44,18,38,BLUE), *both('SideStripe',14,15,26,30,18,38,WHITE2),
 box('Seat',-11,11,43,SEAT_TOP,-34,4,SEAT,'seat'), node('Tail',(0,55,-50),(20,9,38),BLUE,'',rotx(14)), node('TailStripe',(0,60,-51),(8,1,34),WHITE2,'',rotx(14)),
 box('TailLight',-8,8,57,62,-71,-68,TAIL,'glow'), *both('BlinkerR',10,16,54,58,-66,-62,AMBER,'glow'),
 node('PlateArm',(0,42,-72),(4,24,3),BLACK,'',rotx(24)), node('Plate',(0,34,-78),(16,10,2),WHITE2,'',rotx(14)),
 *both('Swingarm',10,13,20,27,-56,-14,CHROME), node('Shock',(0,34,-32),(6,20,6),GOLD,'grille',rotx(-24)),
 node('RearFender',(0,49,-58),(14,3,26),BLACK,'',rotx(-14)),
 node('ExhaustPipe',(-16,18,0),(5,5,44),CHROME), node('Muffler',(-18,26,-46),(9,9,42),BLACK,'',rotx(14)), node('MufflerTip',(-18,31,-68),(7,7,4),CHROME,'',rotx(14)),
 *both('Peg',13,23,17,20,-26,-20,BLACK),
 # Gabel: von der Achse schräg nach hinten zum Lenker
 *[node(f'Fork-{n}',(s*11,49,47),(4,56,5),CHROME,'',rotx(-20)) for n,s in(('L',1),('R',-1))],
 *[node(f'ForkLower-{n}',(s*11,34,53),(6,22,7),GOLD,'',rotx(-20)) for n,s in(('L',1),('R',-1))],
 node('FrontFender',(0,50,56),(18,3,26),BLUE,'',rotx(6)), node('FrontFenderBack',(0,45,40),(18,3,14),BLUE,'',rotx(-40)),
 box('Fairing',-15,15,54,76,38,54,BLUE), box('FairingNose',-11,11,56,71,54,60,BLUE), box('Mask',-10,10,57,69,59,61,BLACK), *both('Headlight',2,9,59,67,60,62,WHITE,'glow'),
 *both('BlinkerF',15,21,60,64,44,48,AMBER,'glow'), node('Windscreen',(0,84,44),(26,20,2),BLACK,'glass',rotx(-35)),
 box('Dash',-10,10,72,80,34,38,DARK,'dash'), box('Bar',-28,28,74,77,28,31,BLACK), *both('Grip',18,30,73,78,27,32,DARK),
 *both('MirrorArm',22,24,77,90,29,31,BLACK), *both('Mirror',19,31,88,96,28,31,BLUE), *both('MirrorGlass',20,30,89,95,27,28,(190,220,236)),
 node('Kickstand',(12,18,-16),rot=rotx(0),kids=[node('Kickstand-Leg',(3,-9,0),(3,19,4),CHROME)]),
 node('Mount-Attachment',(0,SEAT_TOP,SZ)) ]
bike=node('Motorcycle',(0,0,0),kids=[node('Body',(0,0,0),kids=body),wheel('Wheel-F',57,12),wheel('Wheel-R',-54,16)])
modell(bike,.17)
def takt(name,dur,rev=0,bob=0,back=False):
    N={}
    if rev:
        for w in'FR': N['Wheel-'+w]=spur(orientation=dreh(dur,rev,back))
        N['Body']=spur(position=[{'time':t,'delta':V(0,bob*math.sin(2*math.pi*t*3/dur),0),'interpolationType':'smooth'} for t in range(0,dur+1,dur//12)])
        N['Kickstand']=spur(orientation=[{'time':t,'delta':rotx(78),'interpolationType':'linear'} for t in(0,dur)]) # eingeklappt
    anim(name,dur,N)
takt('Stand',60); takt('Langsam',60,60,.2); takt('Rueckwaerts',60,60,.2,True); takt('Fahren',60,20,.35); takt('Vollgas',60,12,.5)
# Zweizylinder: ungleiche Zündungen geben das Blubbern im Stand, bei Vollgas wird es ein Heulen
rng=np.random.default_rng(5)
def motor(T,pts,ein=.03,aus=.12):
    n=int(T*44100); t=np.arange(n)/44100; ph=np.cumsum(np.interp(t,*zip(*pts)))/44100; x=np.zeros(n)
    for versatz,kraft in((0,1),(.42,.85)):
        p=(ph+versatz)%1; x+=kraft*np.exp(-p*7)*np.sin(2*np.pi*p*4.2)
    x+=.35*np.sin(2*np.pi*ph*2)+.18*np.sin(2*np.pi*ph*5)+.35*np.convolve(rng.normal(size=n),np.ones(20)/20,'same')*(.6+.4*np.sin(2*np.pi*ph))
    return np.tanh(2*x)*np.minimum(1,t/ein)*np.minimum(1,(T-t)/aus)
snd('Motor_Start',motor(2,[(0,14),(.3,26),(.55,95),(.85,40),(1.1,120),(1.4,45),(2,30)],aus=.5))
snd('Motor_Fahren',motor(1.12,[(0,74),(.56,79),(1.12,74)])); snd('Motor_Vollgas',motor(1.12,[(0,132),(.56,141),(1.12,132)]))
spieldaten('Motorcycle','a',18,50,15,1.8,1.2,(.45,1.3),(-4,-12,-10)); symbol(bike,18,48)
# Haltungen. Orte vom Sitz aus: Griffe bei x 24, y 76-50, z 30+14; Rasten bei y 20-50, z -23+14
griff=spiegel((23,27,43)); raste=spiegel((17,-30,-8,10,12))
def fahrt(neig,b): return fahrer.haltung((0,7.5+b,-2),neig,raste,griff,knie=(.35,.3,1),kopf=6)
stand=[fahrt(26+b,0) for b in(0,.8)]; fahren=[fahrt(33,b) for b in(0,.3,0,-.3)]; vollgas=[fahrt(42,b) for b in(0,.35,0,-.35)]
fahrer.schreibe('Motorcycle_Stand',120,stand); fahrer.schreibe('Motorcycle_Fahren',60,fahren); fahrer.schreibe('Motorcycle_Vollgas',40,vollgas)
PROBEN=[(bike,None),(bike,fahrer.puppe((0,SEAT_TOP,SZ),stand[0])),(bike,fahrer.puppe((0,SEAT_TOP,SZ),fahren[0])),(bike,fahrer.puppe((0,SEAT_TOP,SZ),vollgas[0]))]
