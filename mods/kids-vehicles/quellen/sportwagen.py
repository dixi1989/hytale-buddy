"""Der Sportwagen, unverändert seit Sportwagen 1.0.1. Aufgerufen von gen.py."""
from baukasten import *
neu('Sportwagen')
RED=(214,20,28);DARK=(38,40,48);TIRE=(28,28,32);RIM=(206,212,222);SEAT=(58,60,72);BLACK=(20,20,24)
WHITE=(255,250,225);TAIL=(255,40,40);CHROME=(188,196,208);STRIPE=(244,244,248);FIRE=(255,150,40);AMBER=(255,170,40)
WHEEL_Y,FZ,RZ=20,78,-78
def wheel(name,x,z):
    s=1 if x>0 else -1; k=[]
    for i in range(4): k.append(node(f'{name}-Tire{i}',(s*.12*i,0,0),(16,40,17),TIRE,'tire',rotx(45*i)))
    for i in range(4): k.append(node(f'{name}-Rim{i}',(s*(7.6+.15*i),0,0),(2,24,5),RIM,'',rotx(45*i)))
    k.append(node(f'{name}-Hub',(s*8.6,0,0),(2,7,7),RED,''))
    return node(name,(x,WHEEL_Y,z),kids=k)
SEAT_TOP=50
body=[ box('Floor',-46,46,10,18,-46,54,DARK),
 box('Nose',-40,40,12,45,54,122,RED), box('Tail',-40,40,14,52,-122,-46,RED),
 node('Hood',(0,46.5,87),(78,8,70),RED,'stripe',rotx(7)),
 *both('Door',46,60,14,55,-50,56,RED), *both('Sill',58,63,10,17,-52,54,BLACK), *both('DoorTrim',44,58,55,58,-46,50,DARK),
 *both('Intake',59,62,28,46,-48,-30,BLACK,'grille'),
 *both('FenderF',38,61,41,52,50,108,RED), *both('FenderR',38,63,42,57,-108,-46,RED),
 *both('CornerF',40,61,14,42,100,122,RED), *both('CornerR',40,62,16,43,-122,-101,RED),
 box('BumperF',-58,58,10,24,116,128,RED), box('Splitter',-62,62,6,10,96,132,BLACK), box('Grille',-30,30,24,36,120,125,BLACK,'grille'),
 *both('HeadlightRim',36,60,33,44,119,124,BLACK), *both('Headlight',38,58,35,42,122,125,WHITE,'glow'),
 box('BumperR',-58,58,12,28,-128,-116,RED), box('Diffuser',-44,44,8,14,-130,-100,BLACK,'grille'),
 box('RearPanel',-58,58,30,46,-126,-120,BLACK), box('TailStrip',-54,54,38,42,-128,-124,TAIL,'glow'), *both('Blinker',44,54,33,37,-127,-124,AMBER,'glow'),
 *both('ExhaustPipe',14,24,16,24,-133,-126,CHROME), *both('ExhaustGlow',16,22,18,22,-134,-131,FIRE,'glow'),
 box('Deck',-40,40,52,57,-112,-46,RED,'stripe'), *both('Vent',24,36,57,59,-104,-60,BLACK,'grille'),
 *both('Hump',12,34,57,70,-86,-42,RED),
 box('Seat',-20,20,18,SEAT_TOP,-26,8,SEAT,'seat'), node('Backrest',(0,66,-32),(40,36,8),SEAT,'seat',rotx(-8)),
 box('BackWall',-46,46,18,56,-46,-38,DARK),
 box('Dash',-46,46,34,58,44,56,DARK,'dash'), box('Console',-46,46,18,30,40,54,DARK),
 node('Windshield',(0,68,46),(90,26,2),BLACK,'glass',rotx(-38)),
 *both('MirrorArm',58,66,56,58,38,42,BLACK), *both('Mirror',64,74,56,64,36,43,RED),
 *both('WingPost',34,38,56,80,-116,-106,BLACK), box('Wing',-62,62,80,84,-124,-100,RED,'stripe'), *both('WingEnd',61,64,74,88,-126,-98,BLACK),
 node('SteeringWheel',(0,62,35),rot=rotx(-25),kids=[
   node('SW-Top',(0,8,0),(16,3,3),BLACK),node('SW-Bottom',(0,-8,0),(16,3,3),BLACK),node('SW-L',(8,0,0),(3,14,3),BLACK),node('SW-R',(-8,0,0),(3,14,3),BLACK),
   node('SW-Hub',(0,0,0),(6,6,3),RED),node('SW-Column',(0,0,8),(4,4,14),DARK)]),
 # Sitzpunkt des Fahrers (Hytale 0.8 setzt den Reiter auf diesen Knoten)
 node('Mount-Attachment',(0,SEAT_TOP,-8)) ]
car=node('Car',(0,0,0),kids=[node('Body',(0,0,0),kids=body),
  wheel('Wheel-FL',52,FZ),wheel('Wheel-FR',-52,FZ),wheel('Wheel-RL',54,RZ),wheel('Wheel-RR',-54,RZ)])
modell(car,.12)
def takt(name,dur,rev,bob,back=False):
    N={}
    if rev:
        for w in('FL','FR','RL','RR'): N['Wheel-'+w]=spur(orientation=dreh(dur,rev,back))
    if bob: N['Body']=spur(position=[{'time':t,'delta':V(0,bob*math.sin(2*math.pi*t*3/dur),0),'interpolationType':'smooth'} for t in range(0,dur+1,dur//12)])
    anim(name,dur,N)
takt('Stand',60,0,0); takt('Langsam',60,60,.2); takt('Rueckwaerts',60,60,.2,True); takt('Fahren',60,20,.35); takt('Vollgas',60,12,.5)
rng=np.random.default_rng(2)
def motor(f):
    ph=2*np.pi*np.cumsum(f)/44100; x=sum(np.sin(k*ph+k*k)/k**.8 for k in(1,2,3,4,6,8)); x=np.tanh(1.3*x*(1+.35*np.sin(ph/2)))
    n=np.convolve(rng.normal(size=f.size),np.ones(24)/24,'same'); return x+.5*n
def rev(T,pts,fade=.25):
    t=np.arange(int(T*44100))/44100; f=np.interp(t,*zip(*pts)); g=np.minimum(1,t/.04)*np.minimum(1,(T-t)/fade); return motor(f)*g
snd('Motor_Start',rev(1.7,[(0,45),(.25,60),(.55,150),(.8,95),(1.1,175),(1.7,70)],.6))
snd('Motor_Fahren',rev(1.12,[(0,92),(.56,97),(1.12,92)],.12)); snd('Motor_Vollgas',rev(1.12,[(0,150),(.56,160),(1.12,150)],.12))
spieldaten('Sports Car','a',20,60,14,1.7,1.2,(.8,1.3),(-4,-14,-12)); symbol(car,28,28)
