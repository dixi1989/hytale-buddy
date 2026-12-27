"""Das BMX-Rad: orange und klein, macht auf Knopfdruck Tricks. Aufgerufen von gen.py.
Es funktioniert wie der Mech: Wer aufsteigt, wird selbst zum Rad, und eine Figur mit dem Aussehen des Spielers steht auf den Pedalen (FahrerSystem.java).
Die Tricks sind Bewegungen für Rad und Figur mit gleicher Länge. Reihenfolge, Länge und Sprunghöhe stehen auch in Trick.java."""
import fahrer
from baukasten import *
from verwandlung import Verwandlung
neu('BMX')
ORANGE=(255,112,20);LIME=(176,240,40);BLACK=(24,24,28);TIRE=(30,30,34);CHROME=(196,204,214);DARK=(52,55,66);WHITE=(242,244,248);SEAT=(40,40,48);ROT=(255,48,48);LAMP=(255,250,225)
def rohr(name,a,b,dick,farbe,style=''): # Rohr von a nach b
    a,b=np.array(a,float),np.array(b,float); q=fahrer.von_nach(np.array([0,1.,0]),b-a)
    return node(name,tuple((a+b)/2),(dick,max(1,round(float(np.linalg.norm(b-a)))),dick),farbe,style,dict(zip('xyzw',(round(float(x),5) for x in q))))
RAD=17 # halbe Höhe der Räder
def wheel(name,z): # offenes Rad mit Speichen: zwölf Reifenstücke im Kreis
    k=[]
    for i in range(12):
        w=math.radians(30*i); y,zz=math.cos(w),math.sin(w)
        k+=[node(f'{name}-Tire{i}',(.03*(i%2),y*14.5,zz*14.5),(6,5,9),TIRE,'',rotx(30*i)),node(f'{name}-Rim{i}',(.03*(i%2),y*11.2,zz*11.2),(4,2,7),LIME,'',rotx(30*i))]
    k+=[node(f'{name}-Spoke{i}',(.05*i,0,0),(2,22,1),CHROME,'',rotx(36*i)) for i in range(5)]
    return node(name,(0,RAD,z),kids=[*k,node(f'{name}-Hub',(0,0,0),(10,5,5),CHROME)])
RZ,FZ=-36,42; TRET=(0,19,-4); OBEN=(0,58,27); UNTEN=(0,44,31) # Tretlager und Lenkkopf
SITZ=(0,46,-17); KURBEL=11; PX=13
frame=[ rohr('TopTube',(0,42,-13),(0,52,28),5,ORANGE), rohr('DownTube',TRET,(0,46,30),6,ORANGE), rohr('SeatTube',TRET,(0,44,-14),5,ORANGE),
 *[rohr(f'ChainStay{s}',(s*4,18,-5),(s*6,RAD,RZ),3,ORANGE) for s in(1,-1)], *[rohr(f'SeatStay{s}',(s*3,38,-13),(s*6,RAD,RZ),3,ORANGE) for s in(1,-1)],
 rohr('SeatPost',(0,43,-14),(0,49,-16),3,CHROME), node('Saddle',(0,50,-18),(9,4,17),SEAT,'',rotx(-10)), node('SaddleNose',(0,51,-7),(5,3,8),SEAT,'',rotx(-10)),
 node('TailLight',(0,44,-20),(5,4,3),ROT,'glow'),
 node('ChainRing',(-7,TRET[1],TRET[2]),kids=[node('ChainRing-A',(0,0,0),(2,12,12),CHROME),node('ChainRing-B',(.1,0,0),(2,12,12),CHROME,'',rotx(45))]),
 rohr('ChainTop',(-7,25,-5),(-7,20,RZ),1,DARK), rohr('ChainLow',(-7,13,-5),(-7,14,RZ),1,DARK), node('Cassette',(-7,RAD,RZ),(2,7,7),CHROME),
 *both('RearPeg',7,14,RAD-2,RAD+2,RZ-2,RZ+2,CHROME),
 # Pedale waagerecht: links vorn, rechts hinten
 node('Axle',TRET,(18,4,4),CHROME), box('Crank-L',7,9,17,21,-6,8,CHROME), box('Crank-R',-9,-7,17,21,-16,-2,CHROME),
 box('Pedal-L',9,19,18,21,TRET[2]+KURBEL-5,TRET[2]+KURBEL+5,LIME), box('Pedal-R',-19,-9,18,21,TRET[2]-KURBEL-5,TRET[2]-KURBEL+5,LIME), wheel('Wheel-R',RZ) ]
LENK_Y,LENK_Z=76,25
front=[ rohr('HeadTube',UNTEN,OBEN,7,DARK), *[rohr(f'Fork{s}',(s*6,42,32),(s*6,RAD,FZ),4,BLACK) for s in(1,-1)], node('ForkCrown',(0,42,32),(16,4,6),BLACK),
 node('Stem',(0,60,29),(6,5,11),CHROME), *[rohr(f'BarUp{s}',(s*3,60,31),(s*13,LENK_Y,27),3,BLACK) for s in(1,-1)], box('CrossBar',-9,9,68,70,28,30,BLACK),
 box('PlateNumber',-8,8,61,72,31,32,WHITE), box('PlateStripe',-8,8,65,68,32,33,ORANGE), box('Lamp',-3,3,54,59,31,34,LAMP,'glow'),
 *both('BarEnd',12,24,LENK_Y-1,LENK_Y+2,LENK_Z,LENK_Z+3,BLACK), *both('Grip',16,27,LENK_Y-2,LENK_Y+3,LENK_Z-1,LENK_Z+4,LIME),
 *both('FrontPeg',7,14,RAD-2,RAD+2,FZ-2,FZ+2,CHROME), wheel('Wheel-F',FZ) ]
# Der Knoten "Trick" dreht alles samt Fahrer, "Frame" nur den Rahmen, "Front" nur Lenker und Vorderrad
bike=node('BMX',(0,0,0),kids=[node('Body',(0,0,0),kids=[node('Trick',(0,0,0),kids=[node('Frame',(0,0,0),kids=frame),node('Front',(0,0,0),kids=front),node('Mount-Attachment',SITZ)])])])
modell(bike,.24)
def takt(name,dur,rev=0,bob=0,back=False,schief=0):
    N={}
    if rev:
        for w in'FR': N['Wheel-'+w]=spur(orientation=dreh(dur,rev,back))
        N['Body']=spur(position=[{'time':t,'delta':V(0,bob*math.sin(2*math.pi*t*2/dur),0),'interpolationType':'smooth'} for t in range(0,dur+1,dur//12)])
    if schief: # geparkt: zur Seite gelehnt, bis das Pedal fast am Boden ist, Lenker eingeschlagen
        N['Body']=spur(orientation=[{'time':t,'delta':rotz(schief),'interpolationType':'linear'} for t in(0,dur)])
        q,p=um(LENKACHSE,28); N['Front']=spur(orientation=[{'time':t,'delta':dict(zip('xyzw',(round(float(x),5) for x in q))),'interpolationType':'linear'} for t in(0,dur)],position=[{'time':t,'delta':V(*p),'interpolationType':'linear'} for t in(0,dur)])
    anim(name,dur,N)
def um(achse,grad): # Drehung um eine Achse (Punkt, Richtung): Drehung und Verschiebung eines Knotens, der im Ursprung sitzt
    c,r=(np.array(a,float) for a in achse); r=r/np.linalg.norm(r); w=math.radians(grad)/2; q=np.r_[r*math.sin(w),math.cos(w)]
    return q,c-fahrer.M(q)@c
LENKACHSE=(OBEN,np.array(OBEN,float)-UNTEN); X,Y=(1,0,0),(0,1,0)
takt('Parken',60,schief=-24); takt('Stand',60); takt('Langsam',60,20,.15); takt('Rueckwaerts',60,20,.15,True); takt('Fahren',60,12,.3); takt('Vollgas',72,8,.4)
# ---------------------------------------------------------------- Klang
SR=44100; rng=np.random.default_rng(20)
def freilauf(T,takt_,laut): # Klicken des Freilaufs und etwas Rollen
    n=int(T*SR); x=.12*np.convolve(rng.normal(size=n),np.ones(60)/8,'same')*laut
    for k in range(int(round(T*takt_))):
        i=int(k/takt_*SR); m=min(n-i,900); t=np.arange(m)/SR; x[i:i+m]+=np.exp(-t*420)*(np.sin(2*np.pi*3100*t)+.6*np.sin(2*np.pi*4700*t))*(1 if k%2 else .8)
    return x*np.minimum(1,np.arange(n)/SR/.01)*np.minimum(1,(T-np.arange(n)/SR)/.02)
def klingel(T,schlaege):
    t=np.arange(int(T*SR))/SR; x=np.zeros(t.size)
    for a in schlaege: d=np.maximum(0,t-a); x+=(t>=a)*np.exp(-d*7)*(np.sin(2*np.pi*2093*d)+.5*np.sin(2*np.pi*4186*d*1.01)+.3*np.sin(2*np.pi*5650*d))
    return x*np.minimum(1,(T-t)/.1)
def sausen(T,von,bis): # Luft rauscht vorbei: Rauschen, erst dumpf, dann hell, dann wieder dumpf
    n=int(T*SR); t=np.arange(n)/SR; r=rng.normal(size=n); hell=np.convolve(r,np.ones(6)/2.4,'same'); dumpf=np.convolve(r,np.ones(40)/6.3,'same'); w=np.sin(np.pi*t/T)**2
    return (dumpf*(1-w)*.6+hell*w)*w+.25*np.sin(2*np.pi*np.cumsum(von+(bis-von)*w)/SR)*w
snd('Motor_Start',klingel(1.1,(0,.09,.18,.42,.51,.6)))
snd('Motor_Fahren',freilauf(1,14,1)); snd('Motor_Vollgas',freilauf(1,24,2)); snd('Turbo',sausen(1.4,180,520)); snd('Trick',sausen(.8,260,760))
spieldaten('BMX Bike','a',6,40,10,1.4,1.2,(.35,1.15),(-6,-16,-14)); symbol(bike,16,40)
for f,vol in(('Turbo',-6),('Trick',-4)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_BMX_{f}.json',{'Parent':'SFX_Attn_Moderate','Layers':[{'Files':[f'Sounds/HytaleBuddy/BMX/{f}.ogg'],'RandomSettings':{'MinPitch':-1,'MaxPitch':1}}],'Volume':vol})
v=Verwandlung('BMX')
v.zeichen('Trick',.25) # Zeichen an SelbstfahrSystem: Der Fahrer will einen Trick.
v.baue('BMX Bike',2.05,1.85,0,v.gib('Trick'),'Trick_Los',.3,'left click does a trick','On it')
geparkt=f'{R}/Server/Models/HytaleBuddy/BMX.json'; t=open(geparkt).read().replace('/Stand.blockyanim','/Parken.blockyanim'); out('Server/Models/HytaleBuddy/BMX.json',t)
# ---------------------------------------------------------------- Haltungen der Figur. Orte vom Sattel aus (Mount-Attachment)
S=np.array(SITZ,float); vom=lambda x,y,z:tuple(np.array((x,y,z),float)-S)
GRUND=dict(becken=(0,66,-19),neig=30,bx=0,links=(PX+1,21,TRET[2]+KURBEL-3,4,0),rechts=(-PX-1,21,TRET[2]-KURBEL-3,-4,6),hand=(21,LENK_Y+2,LENK_Z-1),kopf=4,ell=(.9,-.4,-.3),knie=(.35,.2,1))
def pose(**k):
    g={**GRUND,**k}; hl=g['hand']; hr=(-hl[0],*hl[1:])
    return fahrer.haltung(vom(*g['becken']),g['neig'],{'L':(*vom(*g['links'][:3]),*g['links'][3:]),'R':(*vom(*g['rechts'][:3]),*g['rechts'][3:])},{'L':vom(*hl),'R':vom(*hr)},knie=g['knie'],ellbogen=g['ell'],kopf=g['kopf'],becken_x=g['bx'])
def misch(w,**ziel): # zwischen Grundhaltung und Trickhaltung
    m=lambda a,b:tuple(x+(y-x)*w for x,y in zip(a,b)) if isinstance(a,tuple) else a+(b-a)*w
    return pose(**{k:m(GRUND[k],z) for k,z in ziel.items()})
weich=lambda x:(lambda x:x*x*(3-2*x))(min(1,max(0,x)))
def huegel(t,auf,ab): return weich(t/auf)*weich((1-t)/(1-ab)) # 0 bis 1 bis 0, t von 0 bis 1
wippen=[pose(becken=(0,66+.5*math.sin(2*math.pi*i/8),-19)) for i in range(8)]
fahrer.schreibe('BMX_Fahren',96,wippen)
# ---------------------------------------------------------------- Tricks: (Name, Bilder bei 60 je Sekunde, Rad(t), Figur(t)), t von 0 bis 1
MITTE=(0,52,-8); dreher=lambda t:weich((t-.06)/.86)
TRICKS=[
 ('Wheelie',84,lambda t:{'Trick':um(((0,RAD,RZ),X),-44*huegel(t,.28,.72)+3*math.sin(t*25)*huegel(t,.4,.6))},lambda t:misch(huegel(t,.28,.72),becken=(0,63,-21),neig=24.,kopf=26.)),
 ('Spin360',54,lambda t:{'Trick':um((MITTE,Y),360*dreher(t))},lambda t:misch(huegel(t,.3,.7),becken=(0,61,-19),neig=36.)),
 ('Backflip',54,lambda t:{'Trick':um((MITTE,X),-360*dreher(t))},lambda t:misch(huegel(t,.3,.7),becken=(0,60,-20),neig=40.,kopf=-18.)),
 ('Tailwhip',54,lambda t:{'Frame':um(LENKACHSE,360*dreher(t))},lambda t:misch(huegel(t,.2,.8),becken=(0,82,-16),neig=44.,links=(9.,58.,-2.,4.,20.),rechts=(-9.,56.,-12.,-4.,24.))),
 ('Barspin',54,lambda t:{'Front':um(LENKACHSE,360*dreher(t))},lambda t:misch(huegel(t,.16,.84),becken=(0,64,-24),neig=2.,hand=(49.,108.,-14.),ell=(.3,-1.,-.3),kopf=8.)),
 ('Superman',66,lambda t:{'Trick':um((MITTE,X),10*huegel(t,.3,.7))},lambda t:misch(huegel(t,.3,.7),becken=(0,88,-34),neig=78.,bx=70.,links=(6.,92.,-76.,0.,82.),rechts=(-6.,90.,-74.,0.,82.),knie=(.2,-1.,.4))),
]
import re # Trick.java muss dieselben Tricks in derselben Reihenfolge und Länge haben
JAVA=re.findall(r'\("(\w+)", (\d+), \w+\)',open(f'{MOD}/quellen/java/hytalebuddy/fahrzeuge/Trick.java',encoding='utf-8').read())
assert JAVA==[(n,str(d)) for n,d,*_ in TRICKS],'Trick.java passt nicht'
PROBEN=[(bike,None)]
def gestellt(bewegung,figur): # Rad und Figur in einem Augenblick, für die Prüfbilder
    m=json.loads(json.dumps(bike)); trick=m['children'][0]['children'][0]
    for n in(trick,*trick['children']):
        if n['name'] in bewegung: q,p=bewegung[n['name']]; n['orientation']=dict(zip('xyzw',map(float,q))); n['position']=V(*p)
    if figur: trick['children'].append(fahrer.puppe(SITZ,figur))
    return m
PROBEN.append((gestellt({},wippen[0]),None)); STREIFEN=[]
for name,dauer,rad,figur in TRICKS:
    n=dauer//3; zeit=[i/n for i in range(n+1)]; b=[({k:q for k,(q,_) in rad(t).items()},{k:p for k,(_,p) in rad(t).items()}) for t in zeit]
    fahrer.schreibe('BMX_Rad_'+name,dauer,b,True,'linear'); fahrer.schreibe('BMX_'+name,dauer,[figur(t) for t in zeit],True)
    STREIFEN.append((name,[gestellt(rad(t),figur(t)) for t in(.12,.3,.5,.7,.88)]))
WHEELIE=gestellt(TRICKS[0][2](.2),None) # für das Vorschaubild
TEXTE.update({'bmx.trick.Wheelie':'Wheelie!','bmx.trick.Spin360':'360 Spin!','bmx.trick.Backflip':'Backflip!','bmx.trick.Tailwhip':'Tailwhip!','bmx.trick.Barspin':'Barspin!','bmx.trick.Superman':'Superman!'})
