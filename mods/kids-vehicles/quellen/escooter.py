"""Der E-Scooter: leise, klein und wendig. Der Fahrer steht auf dem Trittbrett und hält den Lenker. Aufgerufen von gen.py."""
from baukasten import *
import fahrer
from fahrer import spiegel
neu('EScooter')
MINT=(38,206,178);DARK=(48,51,60);TIRE=(28,28,32);BLACK=(20,20,24);GRIP=(70,74,86);LED=(90,255,226)
WHITE=(255,250,225);TAIL=(255,40,40);CHROME=(190,198,208);LIGHTS=(232,236,240)
def wheel(name,z):
    k=[node(f'{name}-Tire{i}',(.1*i,0,0),(7,20,8),TIRE,'',rotx(45*i)) for i in range(4)]
    k+=[node(f'{name}-Rim{i}',(.1*i,0,0),(8,12,4),MINT,'',rotx(45*i)) for i in range(4)]
    k.append(node(f'{name}-Hub',(0,0,0),(10,4,4),CHROME)); return node(name,(0,10,z),kids=k)
DECK,SZ=16,-6
body=[ box('Deck',-13,13,10,15,-38,30,DARK), box('DeckGrip',-11,11,15,DECK,-36,28,GRIP,'tire'), *both('Led',13,14,11,13,-36,28,LED,'glow'),
 *both('RearArm',5,8,8,14,-52,-36,CHROME), node('RearFender',(0,22,-50),(10,2,18),MINT,'',rotx(-14)), node('RearFenderMount',(0,18,-41),(10,2,12),MINT,'',rotx(-50)),
 box('TailLight',-4,4,19,22,-61,-58,TAIL,'glow'),
 node('Neck',(0,18,34),(12,8,16),MINT,'',rotx(-30)), node('Stem',(0,46,40),(8,64,8),DARK,'',rotx(-9)), node('StemStripe',(0,46,44),(4,54,1),MINT,'',rotx(-9)),
 *both('Fork',5,8,8,26,42,48,CHROME), node('FrontFender',(0,22,47),(10,2,16),MINT,'',rotx(10)),
 box('Lamp',-5,5,60,68,40,46,BLACK), box('Headlight',-4,4,61,67,45,47,WHITE,'glow'),
 box('BarClamp',-6,6,73,80,30,40,DARK), box('Display',-5,5,80,81,30,39,LED,'glow'), box('Bar',-26,26,75,78,32,35,BLACK), *both('Grip',14,28,74,79,31,36,MINT),
 *both('Brake',12,24,75,77,38,40,CHROME), node('Bell',(-10,80,34),(4,4,4),CHROME),
 node('Kickstand',(12,11,-14),kids=[node('Kickstand-Leg',(2,-5,0),(2,12,3),CHROME)]),
 node('Mount-Attachment',(0,DECK,SZ)) ]
scooter=node('EScooter',(0,0,0),kids=[node('Body',(0,0,0),kids=body),wheel('Wheel-F',45),wheel('Wheel-R',-48)])
modell(scooter,.2)
def takt(name,dur,rev=0,bob=0,back=False):
    N={}
    if rev:
        for w in'FR': N['Wheel-'+w]=spur(orientation=dreh(dur,rev,back))
        N['Body']=spur(position=[{'time':t,'delta':V(0,bob*math.sin(2*math.pi*t*2/dur),0),'interpolationType':'smooth'} for t in range(0,dur+1,dur//12)])
        N['Kickstand']=spur(orientation=[{'time':t,'delta':rotx(80),'interpolationType':'linear'} for t in(0,dur)]) # eingeklappt
    anim(name,dur,N)
takt('Stand',60); takt('Langsam',60,20,.1); takt('Rueckwaerts',60,20,.1,True); takt('Fahren',60,12,.2); takt('Vollgas',72,8,.25)
rng=np.random.default_rng(8)
def summen(T,pts,ein=.08,aus=.12): # Elektromotor: heller Ton mit etwas Rollgeräusch
    n=int(T*44100); t=np.arange(n)/44100; ph=2*np.pi*np.cumsum(np.interp(t,*zip(*pts)))/44100
    x=np.sin(ph)+.45*np.sin(2*ph+.4)+.2*np.sin(3.02*ph)+.12*np.sin(6*ph); r=np.convolve(rng.normal(size=n),np.ones(40)/40,'same')
    return (x*(1+.08*np.sin(2*np.pi*11*t))+3*r)*np.minimum(1,t/ein)*np.minimum(1,(T-t)/aus)
t=np.arange(int(.9*44100))/44100; ton=lambda f,a,d:np.sin(2*np.pi*f*t)*((t>a)&(t<a+d))*np.minimum(1,np.maximum(0,t-a)/.01)*np.minimum(1,np.maximum(0,a+d-t)/.05)
snd('Motor_Start',ton(660,0,.16)+ton(880,.18,.16)+ton(1320,.36,.4))
snd('Motor_Fahren',summen(1.12,[(0,210),(.56,216),(1.12,210)])); snd('Motor_Vollgas',summen(1.12,[(0,310),(.56,320),(1.12,310)]))
spieldaten('E-Scooter','an',8,40,8.5,1.5,1.2,(.4,1.2),(-8,-20,-18)); symbol(scooter,18,40)
# Haltungen. Orte vom Trittbrett aus: Griffe bei x 21, y 76-16, z 33+6; linker Fuß vorn, rechter hinten
griff=spiegel((21,61,38)); fuss={'L':(4,0,12,8,0),'R':(-4,0,-13,-24,0)}
def steh(b,neig,z=0): return fahrer.haltung((0,46.5+b,-2+z),neig,fuss,griff,becken_y=-20,knie=(.25,0,1),ellbogen=(.8,-.6,-.2),kopf=2)
stand=[steh(b,8) for b in(0,.3)]; fahren=[steh(b-1,12) for b in(0,.3,0,-.3)]; vollgas=[steh(b-4,20,-3) for b in(0,.4,0,-.4)]
fahrer.schreibe('EScooter_Stand',120,stand); fahrer.schreibe('EScooter_Fahren',60,fahren); fahrer.schreibe('EScooter_Vollgas',48,vollgas)
PROBEN=[(scooter,None),*[(scooter,fahrer.puppe((0,DECK,SZ),h[0])) for h in(stand,fahren,vollgas)]]
