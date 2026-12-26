"""Erzeugt die Mod "Mech" (auf der Seite "Mechs": Lauf-Mech und Flug-Mech, mit Programm) in mods/mech/inhalt und das Vorschaubild.
Aufruf: python3 mods/mech/quellen/gen.py, danach python3 werkzeuge/bauen.py für JAR und Übersichtsseite.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar. Zum Prüfen dienen stub.py, pruefen.sh, MechProbe.java und FlugProbe.java.
Hier steht der Lauf-Mech, der Flug-Mech in flugmech.py, das Programm zum Fliegen in java/.

Warum kein Reittier wie beim Sportwagen: Seit Hytale 0.8 kann man im Sitzen keine Gegenstände benutzen, also auch nicht schießen.
Darum verschwindet beim Einsteigen der geparkte Mech, und ein Effekt (Mech_Drin) gibt dem Spieler das Aussehen des Mechs.
Die gewählte Waffe steckt in einem zweiten Effekt (Mech_Waffe_...), dessen Symbol in der Anzeige zu sehen ist.

Modellraum: Y oben, vorne = +Z, links = +X, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte."""
import json,os,math,subprocess,shutil,sys,wave,random,tempfile,glob
import numpy as np
from PIL import Image,ImageDraw
HIER=os.path.dirname(os.path.abspath(__file__)); MOD=os.path.dirname(HIER); R=f'{MOD}/inhalt'; VER='2.1.0'
B=tempfile.mkdtemp(prefix='mech-'); shutil.rmtree(R,ignore_errors=True)
def out(p,o):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8') as f:
        if isinstance(o,str): f.write(o)
        else: json.dump(o,f,indent=2,ensure_ascii=False)
def png(p,im):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p)
V=lambda x,y,z:{'x':round(x,4),'y':round(y,4),'z':round(z,4)}
def rot(x=0,y=0,z=0): # Drehung in Grad, zuerst um X, dann Y, dann Z
    a,b,c=(math.radians(t)/2 for t in(x,y,z)); (sx,cx),(sy,cy),(sz,cz)=((math.sin(t),math.cos(t)) for t in(a,b,c))
    return {'x':round(cz*cy*sx-sz*sy*cx,5),'y':round(cz*sy*cx+sz*cy*sx,5),'z':round(sz*cy*cx-cz*sy*sx,5),'w':round(cz*cy*cx+sz*sy*sx,5)}
Q=rot()
NAVY=(44,74,132);WHITE=(224,230,238);DARK=(46,50,60);BLACK=(26,27,32);ORANGE=(245,132,32);STEEL=(142,150,164)
CYAN=(80,232,255);RED=(226,48,40);FIRE=(255,150,40);YELLOW=(255,226,110)
# ---------------------------------------------------------------- Textur-Atlas
AW,AH=1024,1024
atlas=np.zeros((AH,AW,4),np.uint8); shelf=[0,0,0]; cache={}
def alloc(w,h):
    x,y,sh=shelf
    if x+w>AW: x=0; y+=sh; sh=0
    assert y+h<=AH,'Atlas voll'
    shelf[:]=[x+w,y,max(sh,h)]; return x,y
SHADE={'top':1.12,'left':.94,'right':.94,'front':1.0,'back':.9,'bottom':.6}
def paint(w,h,col,face,style):
    a=np.empty((h,w,4),float); a[...,:3]=col; a[...,3]=255
    yy,xx=np.mgrid[0:h,0:w]
    if style=='glow': return a
    if style=='glass': # leuchtende Scheibe mit hellem Streifen
        a[...,:3]*=(.72+.28*(1-yy/max(h-1,1)))[...,None]; a[((xx+yy)%23)<4,:3]=(205,250,255); return a
    f=np.full((h,w),SHADE[face])
    if face not in('top','bottom'): f*=1.06-.20*yy/max(h-1,1)
    e=np.minimum.reduce([xx,yy,w-1-xx,h-1-yy])
    if min(w,h)>=6: f=np.where(e==0,f*.74,f); f=np.where(e==1,f*1.12,f)
    r=random.Random(f'{w}{h}{col}{face}{style}'); n=np.array([[r.random() for _ in range(w//2+1)] for _ in range(h//2+1)])
    f*=.97+.06*np.kron(n,np.ones((2,2)))[:h,:w]
    if style=='panel' and min(w,h)>=18: # Fugen und Nieten
        f=np.where((yy==h//2)&(e>1),f*.72,f); f=np.where((xx==w//3)&(yy>h//2)&(e>1),f*.72,f)
        for cx in(4,w-5):
            for cy in(4,h-5): f=np.where((abs(xx-cx)<1)&(abs(yy-cy)<1),f*.6,f)
    if style=='vent' and face not in('top','bottom'): f=np.where(yy%5<2,f*.5,f)
    a[...,:3]*=f[...,None]
    if style=='hazard': a[((xx+yy)%14)<7,:3]=np.array((30,30,34))
    return a
def tex(size,col,style):
    x,y,z=(int(round(s)) for s in size); lay={}
    for face,(w,h) in {'top':(x,z),'bottom':(x,z),'front':(x,y),'back':(x,y),'left':(z,y),'right':(z,y)}.items():
        k=(w,h,col,'side' if face in('left','right') else face,style)
        if k not in cache:
            cache[k]=alloc(w,h); ox,oy=cache[k]
            atlas[oy:oy+h,ox:ox+w]=np.clip(paint(w,h,col,face,style),0,255).astype(np.uint8)
        lay[face]={'offset':{'x':cache[k][0],'y':cache[k][1]},'mirror':{'x':False,'y':False},'angle':0}
    return lay
# ---------------------------------------------------------------- Modell
nid=[0]
def node(name,pos,size=None,col=None,style='',rot=None,kids=()):
    nid[0]+=1
    if size: assert all(float(s).is_integer() and s>=1 for s in size),name
    hell=style in('glow','glass')
    s={'type':'box' if size else 'none','offset':V(0,0,0),'stretch':V(1,1,1),'settings':{'isPiece':False},'textureLayout':tex(size,col,style) if size else {},
       'unwrapMode':'custom','visible':True,'doubleSided':False,'shadingMode':'fullbright' if hell else 'flat'}
    if size: s['settings']['size']={'x':int(size[0]),'y':int(size[1]),'z':int(size[2])}
    return {'id':str(nid[0]),'name':name,'position':V(*pos),'orientation':dict(rot or Q),'shape':s,'children':list(kids)}
# Beinmasse: Huefte bei HUEFTE, Oberschenkel L1, Unterschenkel L2, Knoechelhoehe FUSS
L1,L2,FUSS=48,48,18; HUEFTE=L1+L2+FUSS
def bein(s):
    n='L' if s>0 else 'R'
    fuss=node(f'Fuss-{n}',(0,-L2,0),kids=[node(f'FussBlock-{n}',(0,-8,8),(36,14,58),NAVY,'panel'),node(f'Sohle-{n}',(0,-16.5,8),(40,3,64),BLACK),
        node(f'Zehe-{n}',(0,-8,40),(30,12,8),ORANGE,'hazard'),node(f'Ferse-{n}',(0,-6,-24),(26,12,8),DARK),node(f'Knoechel-{n}',(0,0,0),(24,14,18),DARK)])
    schien=node(f'Schienbein-{n}',(0,-L1,0),kids=[node(f'Wade-{n}',(0,-26,-3),(20,40,22),DARK,'vent'),node(f'Schiene-{n}',(0,-26,11),(28,42,12),WHITE,'panel'),
        node(f'SchieneSeite-{n}',(s*14,-26,-2),(6,36,24),NAVY,'panel'),node(f'Knie-{n}',(0,0,3),(26,20,26),STEEL),node(f'KnieKappe-{n}',(0,2,18),(20,18,6),ORANGE),
        node(f'Kolben-{n}',(0,-24,-17),(6,34,6),STEEL),fuss])
    return node(f'Bein-{n}',(s*27,0,0),kids=[node(f'Huefte-{n}',(0,0,0),(24,24,28),STEEL),node(f'Oberschenkel-{n}',(0,-22,0),(24,34,26),DARK),
        node(f'Schenkelplatte-{n}',(s*4,-19,4),(26,32,28),NAVY,'panel'),schien])
def arm(s):
    n='L' if s>0 else 'R'; k=[
        node(f'Gelenk-{n}',(s*-4,0,0),(18,22,22),STEEL),
        node(f'Schulterplatte-{n}',(s*12,8,0),(40,30,46),NAVY,'panel'),node(f'Schulterkante-{n}',(s*12,-9,0),(42,5,48),ORANGE),
        node(f'Oberarm-{n}',(s*12,-22,0),(18,26,20),DARK),node(f'Ellbogen-{n}',(s*12,-38,2),(24,18,24),STEEL),
        node(f'Unterarm-{n}',(s*12,-40,30),(30,28,46),WHITE,'panel'),node(f'UnterarmBand-{n}',(s*12,-40,40),(32,30,8),NAVY),
        node(f'Laser-{n}',(s*12,-34,66),(12,12,40),DARK),*[node(f'LaserRing{i}-{n}',(s*12,-34,58+i*10),(16,16,3),CYAN,'glow') for i in range(3)],
        node(f'LaserLinse-{n}',(s*12,-34,87),(8,8,3),CYAN,'glow')]
    if s<0: k+=[node('Flammenrohr',(-12,-51,64),(10,8,36),STEEL),node('Flammenduese',(-12,-51,83),(14,12,8),BLACK),node('Zuendflamme',(-12,-51,88),(6,5,3),FIRE,'glow'),
        node('Tank',(-31,-40,26),(12,18,36),RED,'panel'),node('Tankband',(-31,-40,26),(14,20,6),DARK)]
    else: k+=[node('Generator',(31,-40,26),(12,20,34),DARK,'vent'),node('GeneratorLicht',(38,-40,26),(2,8,24),CYAN,'glow')]
    return node(f'MechArm-{n}',(s*50,44,0),kids=k)
def raketen(s):
    n='L' if s>0 else 'R'; k=[node(f'Kasten-{n}',(0,0,0),(30,30,44),DARK,'panel'),node(f'KastenDeckel-{n}',(0,17,-2),(32,4,40),ORANGE)]
    for i in range(4): k.append(node(f'Rakete{i}-{n}',((-7,7)[i%2],(-7,7)[i//2],22),(9,9,4),RED))
    for i in range(4): k.append(node(f'Spitze{i}-{n}',((-7,7)[i%2],(-7,7)[i//2],25),(5,5,4),WHITE))
    return node(f'Werfer-{n}',(s*32,86,-10),rot=rot(-6),kids=k)
def duese(s):
    n='L' if s>0 else 'R'
    return node(f'Duese-{n}',(s*18,36,-40),rot=rot(14),kids=[node(f'DuesenKoerper-{n}',(0,0,0),(24,44,20),STEEL,'vent'),node(f'DuesenKappe-{n}',(0,24,0),(20,6,16),ORANGE),
        node(f'DuesenRohr-{n}',(0,-26,0),(18,10,16),BLACK),node(f'DuesenGlut-{n}',(0,-31.5,0),(12,3,10),CYAN,'glow')])
kopf=node('Mechkopf',(0,78,8),kids=[node('Hals',(0,-4,-2),(20,8,18),DARK),node('Helm',(0,10,0),(34,24,32),WHITE,'panel'),node('Visier',(0,10,15.5),(26,8,4),CYAN,'glow'),
    node('Kinn',(0,1,15),(18,7,6),NAVY),node('Kamm',(0,24,-4),(6,8,28),ORANGE),*[node(f'Ohr{i}',(i*18.5,11,-2),(4,16,14),NAVY) for i in(1,-1)],
    node('Antenne',(17,30,-6),(2,28,2),STEEL),node('AntennenLicht',(17,45,-6),(4,4,4),RED,'glow')])
# Der Knoten R-Attachment sitzt mitten im Rumpf: dort verschwindet der Gegenstand, den der Spieler in der Hand haelt.
rumpf=node('Rumpf',(0,14,0),kids=[node('Taille',(0,4,0),(40,20,32),DARK,'vent'),node('Bauch',(0,18,4),(56,16,44),NAVY,'panel'),
    node('Brust',(0,48,0),(80,48,54),WHITE,'panel'),node('Brustplatte',(0,64,3),(84,14,54),NAVY,'panel'),node('Ruecken',(0,46,-29),(60,44,8),DARK,'vent'),
    node('KanzelRahmen',(0,44,27),(48,36,8),DARK),node('Kanzel',(0,44,31),(40,28,6),CYAN,'glass'),node('KanzelSteg',(0,44,34),(4,28,3),NAVY),
    node('Reaktor',(0,18,27),(14,10,4),CYAN,'glow'),*[node(f'Warnkante{i}',(i*33,34,27),(12,16,4),ORANGE,'hazard') for i in(1,-1)],
    *[node(f'Scheinwerfer{i}',(i*32,58,30),(12,10,4),YELLOW,'glow') for i in(1,-1)],
    kopf,arm(1),arm(-1),raketen(1),raketen(-1),duese(1),duese(-1),node('R-Attachment',(0,44,0))])
becken=node('Becken',(0,HUEFTE,0),kids=[node('BeckenBlock',(0,0,0),(36,22,30),DARK),node('BeckenFront',(0,2,16),(24,22,6),ORANGE,'hazard'),bein(1),bein(-1),rumpf])
mech=node('Mech',(0,0,0),kids=[becken])
# Geschosse
strahl=node('Handle',(0,0,0),kids=[node('Strahl',(0,0,0),(5,5,60),CYAN,'glow'),node('StrahlKern',(0,0,2),(3,3,64),WHITE,'glow')])
rakete=node('Handle',(0,0,0),kids=[node('RKoerper',(0,0,0),(8,8,28),WHITE),node('RSpitze',(0,0,16),(6,6,6),RED),node('RRing',(0,0,6),(9,9,3),ORANGE),
    node('RFluegel1',(0,0,-11),(18,2,8),NAVY),node('RFluegel2',(0,0,-11),(2,18,8),NAVY),node('RFeuer',(0,0,-19),(6,6,12),FIRE,'glow'),node('RKern',(0,0,-24),(4,4,14),YELLOW,'glow')])
# Das sichtbare Feuer kommt aus dem Partikelsystem "Flamethrower" des Spiels, das Geschoss selbst ist nur ein Funke.
flamme=node('Handle',(0,0,0),kids=[node('Funke',(0,0,0),(2,2,2),FIRE,'glow')])
D='NPC/HytaleBuddy/Mech'; I_='Items/Vehicles/HytaleBuddy'; G_='Items/Projectiles/HytaleBuddy_Mech'
used=shelf[1]+shelf[2]; AH2=next(h for h in(256,512,1024) if h>=used); T=Image.fromarray(atlas[:AH2])
out(f'Common/{D}/Model.blockymodel',{'nodes':[mech],'format':'character','lod':'auto'}); png(f'Common/{D}/Texture.png',T)
for n,m in(('Laser',strahl),('Rakete',rakete),('Flamme',flamme)): out(f'Common/{G_}/{n}.blockymodel',{'nodes':[m],'format':'prop','lod':'off'})
png(f'Common/{G_}/Textur.png',T)
def shrink(n,k): # kleiner Spielzeugmech fuer die Hand
    n=json.loads(json.dumps(n))
    def w(m):
        for a in'xyz': m['position'][a]=round(m['position'][a]*k,4); m['shape']['stretch'][a]=round(k,4)
        m['children']=[w(c) for c in m['children'] if c['name']!='R-Attachment']; return m
    return w(n)
toy=shrink(mech,.12); toy['position']['y']=-6
out(f'Common/{I_}/Mech_Item.blockymodel',{'nodes':[node('R-Attachment',(0,0,0),kids=[node('Handle',(0,0,0),kids=[toy])])],'format':'prop','lod':'auto'}); png(f'Common/{I_}/Mech_Item_Textur.png',T)
# ---------------------------------------------------------------- Animationen (60 Bilder pro Sekunde)
def anim(pfad,dur,N,hold=False):
    leer=lambda:{k:[] for k in('position','orientation','shapeStretch','shapeVisible','shapeUvOffset')}
    A={}
    for n,(p,o) in N.items():
        A[n]=leer(); A[n]['position']=[{'time':t,'delta':V(*d),'interpolationType':'smooth'} for t,d in p]; A[n]['orientation']=[{'time':t,'delta':rot(*d),'interpolationType':'smooth'} for t,d in o]
    out(f'Common/{pfad}.blockyanim',{'formatVersion':1,'duration':dur,'holdLastKeyframe':hold,'nodeAnimations':A})
def beine(h): # h: {'L':(Huefte,Knie),'R':...} in Grad, vorwaerts und Beugung positiv -> Drehungen und Absenkung, damit der tiefere Fuss am Boden steht
    tief=max(L1*math.cos(math.radians(a))+L2*math.cos(math.radians(a-b)) for a,b in h.values())
    return tief-L1-L2,{n:((-a,0,0),(b,0,0),(a-b,0,0)) for n,(a,b) in h.items()}
def gang(name,T,A,K,basis=0,wippen=1,rueck=False,lehne=0): # Schrittfolge: A Schrittweite, K Anheben, basis Grundbeugung
    DUR=120; assert DUR%T==0; st=T//10
    N={x:([],[]) for x in('Becken','Rumpf','MechArm-L','MechArm-R',*(f'{g}-{n}' for g in('Bein','Schienbein','Fuss') for n in'LR'))}
    for t in range(0,DUR+1,st):
        w=2*math.pi*t/T*(-1 if rueck else 1); h={}
        for n,p in(('L',w),('R',w+math.pi)): h[n]=(A*math.sin(p)+basis+K*.45*max(0,math.cos(p)),2*basis+4+K*max(0,math.cos(p)))
        dy,G=beine(h)
        N['Becken'][0].append((t,(0,dy,0))); N['Becken'][1].append((t,(0,4*wippen*math.sin(w),0)))
        N['Rumpf'][1].append((t,(lehne,-5*wippen*math.sin(w),1.5*wippen*math.sin(w))))
        for n,s in(('L',1),('R',-1)): N[f'MechArm-{n}'][1].append((t,(5*wippen*s*math.sin(w),0,0)))
        for n in'LR':
            for g,d in zip(('Bein','Schienbein','Fuss'),G[n]): N[f'{g}-{n}'][1].append((t,d))
    anim(f'{D}/Animations/{name}',DUR,N)
def pose(name,hl,hr,extra=None,atmen=1.0,dy=None,hold=False,lehne=0): # stehende Haltung, leicht atmend
    d,G=beine({'L':hl,'R':hr}); d=d if dy is None else dy; Z=((0,0),(60,1),(120,0))
    N={'Becken':([(t,(0,d,0)) for t,_ in Z],[]),'Rumpf':([(t,(0,atmen*k,0)) for t,k in Z],[(t,(lehne+atmen*k,0,0)) for t,k in Z])}
    for n,s in(('L',1),('R',-1)):
        N[f'MechArm-{n}']=([],[(t,(atmen*1.5*k+(extra or 0),0,0)) for t,k in Z])
        for g,x in zip(('Bein','Schienbein','Fuss'),G[n]): N[f'{g}-{n}']=([],[(t,x) for t,_ in Z])
    anim(f'{D}/Animations/{name}',120,N)
pose('Stand',(6,12),(6,12)); pose('Ducken',(48,92),(48,92),lehne=6); pose('Geparkt',(50,100),(50,100),extra=26,atmen=0,lehne=8)
pose('Sprung',(38,70),(16,58),extra=-8,dy=0,lehne=8); pose('Fallen',(18,34),(6,40),extra=-22,dy=0)
gang('Gehen',60,20,34); gang('Rueckwaerts',60,18,30,rueck=True); gang('Laufen',40,30,52,lehne=6); gang('Sprint',30,38,64,wippen=1.2,lehne=12); gang('Schleichen',60,16,26,basis=42,wippen=.5,lehne=6)
# Waffenbewegungen (laufen ueber den Gegenstand in der Hand, treffen aber nur die Knoten des Mechs)
W_='Characters/Animations/HytaleBuddy/Mech'
def rueckstoss(n,z=-14): return ([(0,(0,0,0)),(2,(0,0,z)),(10,(0,0,0))],[(0,(0,0,0)),(2,(-4,0,0)),(10,(0,0,0))])
anim(f'{W_}/Laser_L',12,{'MechArm-L':rueckstoss('L')}); anim(f'{W_}/Laser_R',12,{'MechArm-R':rueckstoss('R')})
anim(f'{W_}/Raketen',36,{f'Werfer-{n}':([(0,(0,0,0)),(a,(0,0,0)),(a+2,(0,0,-10)),(a+8,(0,0,0)),(a+16,(0,0,0)),(a+18,(0,0,-10)),(a+24,(0,0,0)),(36,(0,0,0))],[]) for n,a in(('L',1),('R',9))}|
    {'Rumpf':([],[(0,(0,0,0)),(6,(-5,0,0)),(24,(-5,0,0)),(36,(0,0,0))])})
anim(f'{W_}/Flammen',12,{'MechArm-R':([(0,(0,0,0)),(3,(0,1,-3)),(6,(0,-1,-1)),(9,(0,1,-3)),(12,(0,0,0))],[])})
def stampfen():
    N={x:([],[]) for x in('Becken','Rumpf','MechArm-L','MechArm-R','Bein-R','Schienbein-R','Fuss-R','Bein-L','Schienbein-L','Fuss-L')}
    for t,(hl,hr,arme) in((0,((6,12),(6,12),0)),(12,((10,20),(75,105),-35)),(18,((10,20),(70,95),-35)),(23,((26,52),(26,52),30)),(34,((22,44),(22,44),20)),(48,((6,12),(6,12),0))):
        d,G=beine({'L':hl,'R':hr}); N['Becken'][0].append((t,(0,d,0)))
        for n in'LR':
            N[f'MechArm-{n}'][1].append((t,(arme,0,0)))
            for g,x in zip(('Bein','Schienbein','Fuss'),G[n]): N[f'{g}-{n}'][1].append((t,x))
    anim(f'{W_}/Stampfen',48,{k:v for k,v in N.items() if v!=([],[])})
stampfen()
out('Server/Item/Animations/HytaleBuddy_Mech.json',{'Parent':'Item','Animations':{n:{'ThirdPerson':f'{W_}/{n}.blockyanim','ThirdPersonMoving':f'{W_}/{n}.blockyanim','Speed':1,'BlendingDuration':.04,'Looping':False,'KeepPreviousFirstPersonAnimation':True}
    for n in('Laser_L','Laser_R','Raketen','Flammen','Stampfen')}})
# ---------------------------------------------------------------- Klang
SR=44100
def snd(name,x):
    x=x/np.abs(x).max()*.8
    with wave.open(f'{B}/t.wav','wb') as w: w.setparams((1,2,SR,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes())
    p=f'{R}/Common/Sounds/HytaleBuddy/Mech/{name}.ogg'; os.makedirs(os.path.dirname(p),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{B}/t.wav','-ac','1','-c:a','libvorbis','-q:a','5','-map_metadata','-1',p],check=True)
rng=np.random.default_rng(3)
zeit=lambda T:np.arange(int(T*SR))/SR
ton=lambda f:np.sin(2*np.pi*np.cumsum(f)/SR)
def rausch(n,k): return np.convolve(rng.normal(size=n),np.ones(k)/math.sqrt(k),'same')
def huelle(t,T,an=.004,aus=.05): return np.minimum(1,t/an)*np.clip((T-t)/aus,0,1)
def stampf(st=1): # schwerer Metalltritt
    t=zeit(.45); return st*(1.2*ton(48+70*np.exp(-t*30))*np.exp(-t*11)+.5*rausch(t.size,24)*np.exp(-t*28)+.18*(ton(0*t+311)+ton(0*t+467))*np.exp(-t*22))*np.minimum(1,t/.002)
def schritte(T,n):
    x=np.zeros(int(T*SR)); s=stampf()
    for i in range(n): # am Ende nach vorne umgebrochen, damit die Schleife nahtlos ist
        k=(np.arange(s.size)+int((i+.25)*T/n*SR))%x.size; x[k]+=s*(1 if i%2 else .85)
    return x
snd('Gehen',schritte(2,4)); snd('Laufen',schritte(2,6)); snd('Sprint',schritte(2,8))
t=zeit(.22); f=300+2300*np.exp(-t*20); snd('Laser',(ton(f)+.4*np.sign(ton(f))+.25*ton(f*1.5))*np.exp(-t*13)*huelle(t,.22))
t=zeit(.8); snd('Rakete',(rausch(t.size,10)*(np.exp(-t*4)+.8*np.exp(-t*30))+.5*ton(70+160*np.exp(-t*8))*np.exp(-t*7))*huelle(t,.8,aus=.3))
t=zeit(1.3); snd('Explosion',np.tanh(1.6*(1.3*ton(38+90*np.exp(-t*14))*np.exp(-t*4)+rausch(t.size,40)*np.exp(-t*5)+.5*rausch(t.size,6)*np.exp(-t*16)))*huelle(t,1.3,aus=.4))
t=zeit(.4); snd('Flamme',rausch(t.size,18)*(.8+.2*np.sin(2*np.pi*23*t))*huelle(t,.4,.05,.2))
t=zeit(1.4); snd('Schockwelle',np.tanh(1.8*(1.4*ton(30+110*np.exp(-t*9))*np.exp(-t*3.2)+.7*rausch(t.size,50)*np.exp(-t*4)+.3*ton(900*np.exp(-t*5)+80)*np.exp(-t*6)))*huelle(t,1.4,aus=.4))
t=zeit(1.6); snd('Einsteigen',(ton(60+240*np.minimum(1,t/1.1)**2)+.4*ton(120+480*np.minimum(1,t/1.1)**2)+.3*rausch(t.size,30)*np.exp(-((t-.1)/.05)**2)*4)*huelle(t,1.6,.02,.3)*.6+np.where(t>1.15,.5*ton(0*t+880)*np.exp(-np.maximum(0,t-1.15)*9),0))
t=zeit(1.2); snd('Aussteigen',(ton(60+240*np.exp(-t*2.6))+.35*ton(120+480*np.exp(-t*2.6))+.35*rausch(t.size,12)*np.exp(-((t-.75)/.18)**2))*huelle(t,1.2,.02,.4))
t=zeit(.28); snd('Wechseln',(rausch(t.size,3)*np.exp(-t*90)+.6*ton(np.where(t<.12,520.,780.))*np.where(t<.12,np.exp(-t*14),np.exp(-(t-.12)*16)))*huelle(t,.28))
t=zeit(.9); snd('Duesen',(rausch(t.size,14)*(1-.5*t/.9)+.4*ton(90+60*t))*huelle(t,.9,.02,.45))
S_='SFX_HytaleBuddy_Mech_'
for n,par,vol in(('Gehen','Moderate',-9),('Laufen','Moderate',-8),('Sprint','Moderate',-7),('Laser','Moderate',-8),('Rakete','Moderate',-4),('Explosion','Loud',-2),('Flamme','Moderate',-9),
    ('Schockwelle','Loud',-1),('Einsteigen','Moderate',-5),('Aussteigen','Moderate',-5),('Wechseln','Moderate',-6),('Duesen','Moderate',-5)):
    L={'Files':[f'Sounds/HytaleBuddy/Mech/{n}.ogg']}
    if n in('Laser','Rakete','Explosion','Flamme'): L['RandomSettings']={'MinPitch':-1,'MaxPitch':1}
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/Mech/{S_}{n}.json',{'Parent':f'SFX_Attn_{par}','Layers':[L],'Volume':vol})
# ---------------------------------------------------------------- Spieldaten: Modelle
out('manifest.json',{'Group':'HytaleBuddy','Name':'Mech','Version':VER,'Description':'Mechs to climb into: one that walks and one that flies, both with several weapons.','Authors':[{'Name':'Hytale-Buddy'}],'Main':'hytalebuddy.mech.Mechs','ServerVersion':'^0.8.0','IncludesAssetPack':True})
P=lambda x,y,z:{'X':x,'Y':y,'Z':z}
def A(n,snd=None,**k): return {'Animations':[{'Animation':f'{D}/Animations/{n}.blockyanim','BlendingDuration':.15,**({'SoundEventId':S_+snd} if snd else {}),**k}]}
SETS={'Stand':'Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle','Ducken':'Crouch CrouchSlide','Schleichen':'CrouchWalk CrouchWalkBackward','Sprung':'Jump JumpWalk JumpRun JumpFar SwimJump','Fallen':'Fall FallFar Fly FlyFast FlyBackward'}
S={k:A(n) for n,ks in SETS.items() for k in ks.split()}; S['Death']=A('Geparkt',Looping=False)
for k in 'Walk Swim FluidWalk'.split(): S[k]=A('Gehen','Gehen')
for k in 'WalkBackward RunBackward SwimBackward FluidWalkBackward'.split(): S[k]=A('Rueckwaerts','Gehen')
S['Run']=A('Laufen','Laufen'); S['FluidRun']=A('Laufen'); S['Sprint']=A('Sprint','Sprint'); S['SwimFast']=A('Sprint')
BOX={'Min':P(-.8,0,-.8),'Max':P(.8,3.4,.8)}
modell=lambda sets,**k:{'Model':f'{D}/Model.blockymodel','Texture':f'{D}/Texture.png','EyeHeight':3.0,'CrouchOffset':-.7,'MinScale':1,'MaxScale':1,'HitBox':BOX,'AnimationSets':sets,'Light':{'Radius':5,'Color':'#8fe8ff'},**k}
out('Server/Models/HytaleBuddy/Mech.json',modell(S))
out('Server/Models/HytaleBuddy/Mech_Geparkt.json',modell({k:A('Geparkt') for k in(*S,)}))
def geschossmodell(i,n,h,**k): out(f'Server/Models/Projectiles/HytaleBuddy/{i}.json',{'Model':f'{G_}/{n}.blockymodel','Texture':f'{G_}/Textur.png','HitBox':{'Min':P(-h,-h,-h),'Max':P(h,h,h)},'MinScale':1,'MaxScale':1,**k})
geschossmodell('Mech_Laser','Laser',.1,Light={'Radius':4,'Color':'#50e8ff'})
geschossmodell('Mech_Rakete','Rakete',.15,Light={'Radius':4,'Color':'#ff9628'})
geschossmodell('Mech_Flamme','Flamme',.15)
# Feuerstrahl des offiziellen Flammenwerfers. Er zeigt von sich aus nach hinten, deshalb die halbe Drehung.
geschossmodell('Mech_Flammenstrahl','Flamme',.05,Light={'Radius':6,'Color':'#ff9628'},
    Particles=[{'SystemId':'Flamethrower','TargetEntityPart':'Entity','TargetNodeName':'Handle','RotationOffset':{'Yaw':180,'Pitch':0,'Roll':0},'Scale':1.25}])
# ---------------------------------------------------------------- Spieldaten: Effekte
def symbol(n): # Waffensymbole fuer die Anzeige
    im=Image.new('RGBA',(256,256)); d=ImageDraw.Draw(im); d.rounded_rectangle((8,8,247,247),44,fill=(24,34,58,255),outline=ORANGE+(255,),width=12)
    if n=='Laser':
        for y in(92,164): d.line((44,y+18,212,y-18),fill=CYAN+(255,),width=26); d.line((44,y+18,212,y-18),fill=(255,255,255,255),width=9)
    if n=='Raketen':
        for x in(66,128,190): d.polygon([(x,44),(x+20,84),(x-20,84)],fill=RED+(255,)); d.rectangle((x-20,84,x+20,160),fill=WHITE+(255,)); d.polygon([(x-16,164),(x+16,164),(x,214)],fill=FIRE+(255,))
    if n=='Flammen':
        d.polygon([(128,36),(176,96),(196,152),(172,204),(128,220),(84,204),(60,152),(90,118),(100,134)],fill=FIRE+(255,)); d.polygon([(130,112),(160,160),(148,198),(128,206),(106,196),(98,164)],fill=YELLOW+(255,))
    if n=='Schockwelle':
        for r,c in((92,NAVY),(64,CYAN),(34,WHITE)): d.ellipse((128-r,150-r*.55,128+r,150+r*.55),outline=c+(255,),width=13)
        d.polygon([(110,44),(146,44),(146,96),(166,96),(128,142),(90,96),(110,96)],fill=ORANGE+(255,))
    return im.resize((64,64),Image.LANCZOS)
WAFFEN=('Laser','Raketen','Flammen','Schockwelle')
for w in WAFFEN:
    png(f'Common/Icons/ItemsGenerated/HytaleBuddy_Mech_{w}.png',symbol(w))
    out(f'Server/Entity/Effects/HytaleBuddy/Mech_Waffe_{w}.json',{'Name':f'server.mech.waffe.{w}','Infinite':True,'StatusEffectIcon':f'Icons/ItemsGenerated/HytaleBuddy_Mech_{w}.png'})
schutz=lambda a:[{'CalculationType':'Percent','Amount':a}]
out('Server/Entity/Effects/HytaleBuddy/Mech_Drin.json',{'Name':'server.npcRoles.Mech.name','Infinite':True,'ModelChange':'Mech',
    'DamageResistance':{'Physical':schutz(.75),'Projectile':schutz(.75),'Fire':schutz(1.0),'Environment':schutz(.75),'Fall':schutz(1.0)},
    'ApplicationEffects':{'HorizontalSpeedMultiplier':1.25,'KnockbackMultiplier':.2,'LocalSoundEventId':S_+'Einsteigen','WorldSoundEventId':S_+'Einsteigen'}})
out('Server/Entity/Effects/HytaleBuddy/Mech_Brand.json',{'Name':'server.mech.brand','Duration':3,'OverlapBehavior':'Overwrite','Debuff':True,'DamageCalculatorCooldown':1,'DamageCalculator':{'BaseDamage':{'Fire':6}},
    'ApplicationEffects':{'EntityBottomTint':'#ff5a00','EntityTopTint':'#ffb040'}})
# ---------------------------------------------------------------- Spieldaten: Geschosse und Waffen
I='Server/Item/Interactions/HytaleBuddy/Mech/'; RI='Server/Item/RootInteractions/HytaleBuddy/Mech/'
WEG={'Type':'RemoveEntity','Entity':'User'}
out(I+'Mech_Geschoss_Weg.json',WEG)
def geschoss(i,modell,snd_,tempo,versatz,dreh,treffer,daneben,kugel):
    out(f'Server/ProjectileConfigs/HytaleBuddy/{i}.json',{'Model':modell,'Physics':{'Type':'Standard','Gravity':0,'TerminalVelocityAir':150,'TerminalVelocityWater':150,'RotationMode':'Velocity','Bounciness':0.0,'SticksVertically':False,'ComputeYaw':True,'ComputePitch':True},
     'LaunchForce':tempo,'HitSphere':{'Radius':kugel},'SpawnOffset':P(*versatz),'SpawnRotationOffset':{'Yaw':dreh[0],'Pitch':dreh[1],'Roll':0},**({'LaunchLocalSoundEventId':snd_,'LaunchWorldSoundEventId':snd_} if snd_ else {}),
     'Interactions':{'ProjectileHit':{'Interactions':[*treffer,'Mech_Geschoss_Weg']},'ProjectileMiss':{'Interactions':[*daneben,'Mech_Geschoss_Weg']}}})
# Versatz im Blick des Spielers: x rechts, y oben, z nach HINTEN (vorne ist minus). Drehung: Yaw positiv = links, Pitch positiv = hoch. Die Arme sitzen fast einen Block neben der Blickrichtung,
# deshalb zielen die Geschosse leicht nach innen und kreuzen die Blicklinie nach ungefaehr ZIEL Bloecken.
ZIEL=22
def ziel(x,y): return (round(math.degrees(math.atan(x/ZIEL)),2),round(-math.degrees(math.atan(y/ZIEL)),2))
for n,s in(('L',-1),('R',1)):
    geschoss(f'Mech_Laser_{n}','Mech_Laser',S_+'Laser',120,(s*.95,-.45,-1.4),ziel(s*.95,-.45),['Mech_Laser_Schaden'],[],.35)
for i,(s,dy,dp) in enumerate(((1,1.4,1.2),(-1,-1.4,1.2),(1,-1.0,-1.0),(-1,1.0,-1.0))):
    y,p=ziel(s*.5,.35); geschoss(f'Mech_Rakete_{i+1}','Mech_Rakete',S_+'Rakete',48,(s*.5,.35,-.9),(round(y+dy,2),round(p+dp,2)),['Mech_Raketen_Explosion'],['Mech_Raketen_Explosion'],.4)
for i,(dy,dp) in enumerate(((0,0),(5,2.5),(-5,1),(2.5,-3))):
    y,p=ziel(.95,-.7); geschoss(f'Mech_Flamme_{i+1}','Mech_Flamme',S_+'Flamme' if i%2==0 else '',20,(.95,-.7,-1.5),(round(y+dy,2),round(p+dp,2)),['Mech_Flammen_Schaden','Mech_Anzuenden'],[],.7)
# Fast stehendes, kurzlebiges Geschoss an der Duese: Es richtet den Feuerstrahl nach dem Blick aus, auch nach oben und unten. Schaden machen die Mech_Flamme_*.
geschoss('Mech_Flammenstrahl','Mech_Flammenstrahl','',2,(.95,-.7,-1.5),ziel(.95,-.7),[],[],.05)
out(I+'Mech_Laser_Schaden.json',{'Type':'DamageEntity','DamageCalculator':{'BaseDamage':{'Projectile':25}},'DamageEffects':{'Knockback':{'Type':'Directional','Force':2,'RelativeZ':-2,'VelocityY':1},'WorldParticles':[{'SystemId':'Impact_Critical','Scale':1}]}})
out(I+'Mech_Flammen_Schaden.json',{'Type':'DamageEntity','DamageCalculator':{'BaseDamage':{'Fire':9}}})
out(I+'Mech_Anzuenden.json',{'Type':'ApplyEffect','EffectId':'Mech_Brand','Entity':'Target'})
out(I+'Mech_Raketen_Explosion.json',{'Type':'Explode','Config':{'DamageEntities':True,'DamageBlocks':False,'DetonateExplosiveBlocks':False,'EntityDamageRadius':4,'EntityDamage':70,'EntityDamageFalloff':.5,
    'Knockback':{'Type':'Point','Force':9,'VelocityY':5},'Particles':[{'SystemId':'Explosion_Medium','Scale':.8}],'SoundEventId':S_+'Explosion'}})
out(I+'Mech_Schock_Schaden.json',{'Type':'DamageEntity','DamageCalculator':{'BaseDamage':{'Physical':90}},'DamageEffects':{'Knockback':{'Type':'Point','Force':16,'VelocityY':9},'WorldParticles':[{'SystemId':'Impact_Critical','Scale':1}]}})
warte=lambda t,a=None:{'Type':'Simple','RunTime':t,**({'Effects':{'ItemAnimationId':a}} if a else {})}
def schuss(c,leben,pause,a=None): return {'Type':'Projectile','Config':c,'Lifetime':leben,**({'Effects':{'ItemAnimationId':a}} if a else {}),'Next':warte(pause)}
reihe=lambda *x:{'Type':'Serial','Interactions':list(x)}
STRAHL={'Type':'Projectile','Config':'Mech_Flammenstrahl','Lifetime':.22}
FEUER={'Laser':reihe(schuss('Mech_Laser_L',3,.12,'Laser_L'),schuss('Mech_Laser_R',3,.12,'Laser_R')),
 'Raketen':reihe(schuss('Mech_Rakete_1',4,.13,'Raketen'),schuss('Mech_Rakete_2',4,.13),schuss('Mech_Rakete_3',4,.13),schuss('Mech_Rakete_4',4,1.4)),
 'Flammen':reihe(STRAHL,schuss('Mech_Flamme_1',.45,.07,'Flammen'),schuss('Mech_Flamme_2',.45,.07),STRAHL,schuss('Mech_Flamme_3',.45,.07),schuss('Mech_Flamme_4',.45,.07)),
 'Schockwelle':reihe(warte(.36,'Stampfen'),
   {'Type':'Explode','Config':{'DamageEntities':False,'DamageBlocks':False,'DetonateExplosiveBlocks':False,'Particles':[{'SystemId':'Explosion_Medium','Scale':2}],'SoundEventId':S_+'Schockwelle'}},
   {'Type':'Selector','RunTime':.1,'Selector':{'Id':'AOECircle','Range':7},'HitEntity':{'Interactions':['Mech_Schock_Schaden']}},warte(1.2))}
for w in WAFFEN: out(I+f'Mech_Feuer_{w}.json',FEUER[w])
hat=lambda e,ja,nein=None:{'Type':'EffectCondition','EntityEffectIds':[e],'Match':'All','Entity':'User','Next':ja,**({'Failed':nein} if nein else {})}
sag=lambda k:{'Type':'SendMessage','Key':f'server.mech.{k}'}
def kette(bau,ende): # erste passende Waffe gewinnt
    r=ende
    for w in reversed(WAFFEN): r=hat(f'Mech_Waffe_{w}',bau(w),r)
    return r
klang=lambda s,**k:{'Type':'Simple','Effects':{'WorldSoundEventId':S_+s,'LocalSoundEventId':S_+s},**k}
gib=lambda e:{'Type':'ApplyEffect','EffectId':e,'Entity':'User'}
nimm=lambda e:{'Type':'ClearEntityEffect','EntityEffectId':e,'Entity':'User'}
out(I+'Mech_Feuern.json',hat('Mech_Drin',kette(lambda w:f'Mech_Feuer_{w}',gib('Mech_Waffe_Laser')),sag('hinweis')))
# Mech_Drin wird beim Wechseln neu gesetzt: Nach dem Neuladen der Welt gibt das dem Spieler das Aussehen des Mechs zurueck.
out(I+'Mech_Wechseln.json',reihe(klang('Wechseln'),gib('Mech_Drin'),kette(lambda w:reihe(nimm(f'Mech_Waffe_{w}'),gib(f'Mech_Waffe_{WAFFEN[(WAFFEN.index(w)+1)%4]}')),gib('Mech_Waffe_Laser'))))
stell=lambda **k:{'Type':'SpawnNPC','EntityId':'Mech','SpawnOffset':P(0,.5,0),'AlternateSpawnMaxSearchDistance':4,'RequireFullCubeClearance':False,**k}
# Aussteigen klappt immer: zuerst zurueckverwandeln, danach den Mech auf den angeschauten Block stellen. Geht das nicht, bleibt er als Gegenstand in der Hand.
out(I+'Mech_Aussteigen.json',reihe(klang('Aussteigen'),*[nimm(f'Mech_Waffe_{w}') for w in WAFFEN],nimm('Mech_Drin'),stell(Failed=sag('eingepackt'))))
out(I+'Mech_Hinstellen.json',stell(RunTime=.3,Effects={'WorldSoundEventId':S_+'Aussteigen','LocalSoundEventId':S_+'Aussteigen'}))
# Im Mech: kurz druecken wechselt die Waffe, HALTEN Sekunden gedrueckt halten steigt aus.
HALTEN=.6
out(I+'Mech_Rechtsklick.json',hat('Mech_Drin',{'Type':'Charging','AllowIndefiniteHold':False,'DisplayProgress':True,'FailOnDamage':False,'Next':{'0':'Mech_Wechseln',str(HALTEN):'Mech_Aussteigen'}},'Mech_Hinstellen'))
# Benutzen-Taste mit einem der beiden Mechs in der Hand: wie im Spiel zuerst Block, dann Lebewesen benutzen. Ist da nichts, steigt man aus (MechSystem.java). Wer in keinem Mech sitzt, erntet damit wie sonst auch.
out('Server/Entity/Effects/HytaleBuddy/Mech_Raus.json',{'Name':'server.npcRoles.Mech.name','Duration':.5,'OverlapBehavior':'Overwrite'})
raus=lambda nein:hat('Mech_Drin',gib('Mech_Raus'),hat('Flugmech_Drin',gib('Mech_Raus'),nein))
out(RI+'Root_Mech_Benutzen.json',{'RequireNewClick':True,'Interactions':[{'Type':'UseBlock','Failed':{'Type':'UseEntity','Failed':raus({'Type':'BreakBlock','Harvest':True})}}]})
out(I+'Mech_Duesensprung.json',hat('Mech_Drin',{'Type':'ApplyForce','Direction':P(0,1,0),'Force':17,'ChangeVelocityType':'Set','Effects':{'WorldSoundEventId':S_+'Duesen','LocalSoundEventId':S_+'Duesen'},'Next':warte(.2)}))
out(RI+'Root_Mech_Feuern.json',{'RequireNewClick':False,'Cooldown':{'Id':'Mech_Feuern','Cooldown':.05},'Interactions':['Mech_Feuern']})
out(RI+'Root_Mech_Rechtsklick.json',{'RequireNewClick':True,'Cooldown':{'Id':'Mech_Rechtsklick','Cooldown':.6},'Interactions':['Mech_Rechtsklick']})
out(RI+'Root_Mech_Duesensprung.json',{'RequireNewClick':True,'Cooldown':{'Id':'Mech_Duesen','Cooldown':1.5},'Interactions':['Mech_Duesensprung']})
# ---------------------------------------------------------------- Spieldaten: geparkter Mech und Gegenstand
out('Server/NPC/Roles/HytaleBuddy/Mech.json',{'Type':'Generic','Appearance':'Mech_Geparkt','MaxHealth':200,'KnockbackScale':0,'BreathesInWater':True,
  'DefaultPlayerAttitude':'Neutral','DefaultNPCAttitude':'Ignore','StartState':'Idle','MotionControllerList':[{'Type':'Walk'}],
  'Instructions':[{'Sensor':{'Type':'State','State':'Idle'},'BodyMotion':{'Type':'Nothing'}}],
  # Einsteigen: ParkSystem.java und Einsteigen.java. Die NPC-Aktionen bemerken im Kreativmodus keinen Spieler.
  'NameTranslationKey':'server.npcRoles.Mech.name'})
out('Server/Item/Items/HytaleBuddy/Vehicle_Mech.json',{'TranslationProperties':{'Name':'server.items.Vehicle_Mech.name','Description':'server.items.Vehicle_Mech.description'},
  'Categories':['Items.Weapons'],'Quality':'Epic','ItemLevel':60,'MaxStack':1,'PlayerAnimationsId':'HytaleBuddy_Mech','Model':f'{I_}/Mech_Item.blockymodel','Texture':f'{I_}/Mech_Item_Textur.png',
  'Icon':'Icons/ItemsGenerated/Vehicle_Mech.png','Tags':{'Type':['Weapon']},'Weapon':{},'Interactions':{'Primary':'Root_Mech_Feuern','Secondary':'Root_Mech_Rechtsklick','Ability1':'Root_Mech_Duesensprung','Use':'Root_Mech_Benutzen'},
  'Recipe':{'TimeSeconds':8,'KnowledgeRequired':False,'Input':[{'ItemId':'Ingredient_Bar_Iron','Quantity':25}],'BenchRequirement':[{'Type':'Crafting','Id':'Workbench','Categories':['Workbench_Survival']}]}})
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen. Ohne die deutsche Datei waeren sie bei deutscher Spieleinstellung vielleicht leer.
TEXTE={'items.Vehicle_Mech.name':'Mech','items.Vehicle_Mech.description':'Right click the ground to park it, then get in. Inside: left click fires, right click switches weapons, Q jumps with the jets. To get out: press the use button again, hold right click, or take another item in your hand.',
 'mech.weggelegt':'You are getting out. To stay in, take the mech in your hand again.','flugmech.landet':'Landing to let you out. To keep flying, press the use button again.','flugmech.weiter':'You keep flying.','mech.voll':'Make room in your inventory first, then get in.','flugmech.weggelegt':'Going down to let you out. To keep flying, take the mech in your hand again.',
 'npcRoles.Mech.name':'Mech','interactionHints.mech':'Press [{key}] to get in, and again to get out.','mech.waffe.Laser':'Twin Laser','mech.waffe.Raketen':'Rockets','mech.waffe.Flammen':'Flamethrower','mech.waffe.Schockwelle':'Shockwave','mech.brand':'Burning',
 'mech.hinweis':'Right click the ground to park the mech, then get in.','mech.eingepackt':'The mech is back in your hand. Right click the ground to park it again.',
 'items.Vehicle_Flugmech.name':'Flying Mech','items.Vehicle_Flugmech.description':'Right click the ground to park it, then get in. Inside: jump to go up, crouch (controller: B) to go down, left click fires, right click switches weapons, Q makes it faster. To get out: press the use button again, hold right click, or take another item in your hand.',
 'npcRoles.Flugmech.name':'Flying Mech','interactionHints.flugmech':'Press [{key}] to get in, and again to land and get out.','flugmech.waffe.Laser':'Twin Laser','flugmech.waffe.Raketen':'Rockets','flugmech.waffe.Bomben':'Bombs',
 'flugmech.turbo':'Turbo','flugmech.fallschutz':'Safe Landing','flugmech.hinweis':'Right click the ground to park the flying mech, then get in.','flugmech.eingepackt':'The flying mech is back in your hand. Right click the ground to park it again.',
 'flugmech.start':'Go up: jump. Go down: hold crouch, or B on a controller. To land and get out: press the use button again.','flugmech.taste.name':'Flying Mech: go down','flugmech.taste.text':'Hold to go down. Keep holding on the ground to get out.'}
for l in('en-US','de-DE'): out(f'Server/Languages/{l}/server.lang',''.join(f'{k} = {v}\n' for k,v in TEXTE.items()))
# Benutzen-Taste an einem geparkten Mech (Einsteigen.java)
out('Server/Item/Interactions/HytaleBuddy/Mech_Einsteigen.json',{'Type':'HB_MechMount'})
out('Server/Item/RootInteractions/HytaleBuddy/Root_Mech_Einsteigen.json',{'RequireNewClick':True,'Cooldown':{'Id':'Mech_Einsteigen','Cooldown':.3},'Interactions':['Mech_Einsteigen']})
# ---------------------------------------------------------------- Flug-Mech und Programm
subprocess.run([sys.executable,f'{HIER}/flugmech.py',B],check=True)
umgebung={k:v for k,v in os.environ.items() if k not in('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS')}
subprocess.run(['/usr/lib/jvm/java-25-openjdk-amd64/bin/javac','--release','25','-Xlint:deprecation','-cp',os.path.expanduser('~/srv/Server-0.8.3.jar'),'-d',R,*sorted(glob.glob(f'{HIER}/java/**/*.java',recursive=True))],check=True,env=umgebung)
# ---------------------------------------------------------------- Vorschau und Symbol (einfacher Tiefenpuffer)
TX=np.asarray(T)
def qm(q): 
    x,y,z,w=q['x'],q['y'],q['z'],q['w']; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def render(root,W,H,scale,yaw,pitch,cx=0,cy=0,extra=()):
    y,p=math.radians(yaw),math.radians(pitch)
    cam=np.array([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]])@np.array([[math.cos(y),0,-math.sin(y)],[0,1,0],[math.sin(y),0,math.cos(y)]])
    img=np.zeros((H,W,4),np.uint8); zb=np.full((H,W),-1e9)
    F={'top':((1,0,0),(0,0,1),(0,1,0)),'bottom':((1,0,0),(0,0,1),(0,-1,0)),'front':((1,0,0),(0,-1,0),(0,0,1)),'back':((-1,0,0),(0,-1,0),(0,0,-1)),'left':((0,0,-1),(0,-1,0),(1,0,0)),'right':((0,0,1),(0,-1,0),(-1,0,0))}
    def draw(n,M,t):
        q=n['position']; t=t+M@np.array([q['x'],q['y'],q['z']]); M=M@qm(n['orientation']); s=n['shape']
        if s['type']=='box':
            sz=s['settings']['size']; sv=np.array([sz['x'],sz['y'],sz['z']],float)
            for f,(u,v,nn) in F.items():
                u,v,nn=(np.array(a,float) for a in(u,v,nn)); N=cam@M@nn
                if N[2]<=1e-6: continue
                w,h=int(abs(u)@sv),int(abs(v)@sv); o=s['textureLayout'][f]['offset']; m=max(1,math.ceil(scale*1.5))
                a,b=np.meshgrid((np.arange(w*m)+.5)/m,(np.arange(h*m)+.5)/m); a=a.ravel();b=b.ravel()
                c=TX[o['y']+b.astype(int),o['x']+a.astype(int)]
                pt=(nn*sv/2)[:,None]+u[:,None]*(a-w/2)+v[:,None]*(b-h/2); pt=cam@(M@pt+t[:,None])
                X=(W/2+(pt[0]-cx)*scale).astype(int); Y=(H/2-(pt[1]-cy)*scale).astype(int); ok=(X>=0)&(X<W)&(Y>=0)&(Y<H)&(c[:,3]>0)
                X,Y,Z,c=X[ok],Y[ok],pt[2][ok],c[ok]; od=np.argsort(Z); X,Y,Z,c=X[od],Y[od],Z[od],c[od]
                k=Z>=zb[Y,X]; zb[Y[k],X[k]]=Z[k]; img[Y[k],X[k]]=c[k]
        for c in n['children']: draw(c,M,t)
    for r in(root,*extra): draw(r,np.eye(3),np.zeros(3))
    return Image.fromarray(img)
def gestellt(root,pfad,zeit): # Modell mit angewandter Animation zu einem Zeitpunkt (Bild), nur fuer Bilder
    m=json.loads(json.dumps(root)); N=json.load(open(f'{R}/Common/{pfad}.blockyanim'))['nodeAnimations']
    def bei(keys):
        a=[k for k in keys if k['time']<=zeit][-1]; b=next((k for k in keys if k['time']>=zeit),a); f=0 if a is b else (zeit-a['time'])/(b['time']-a['time'])
        return {c:a['delta'][c]*(1-f)+b['delta'][c]*f for c in a['delta']}
    def mal(p,q): (a,b,c,w),(x,y,z,v)=((t['x'],t['y'],t['z'],t['w']) for t in(p,q)); return {'x':w*x+a*v+b*z-c*y,'y':w*y-a*z+b*v+c*x,'z':w*z+a*y-b*x+c*v,'w':w*v-a*x-b*y-c*z}
    def g(n):
        t=N.get(n['name'])
        if t:
            if t['position']: d=bei(t['position']); n['position']={c:n['position'][c]+d[c] for c in'xyz'}
            if t['orientation']: n['orientation']=mal(n['orientation'],bei(t['orientation']))
        for c in n['children']: g(c)
    g(m); return m
ic=render(mech,1000,1000,3.4,32,14,0,115); ic=ic.crop(ic.getbbox()); s=max(ic.size); c=Image.new('RGBA',(s,s)); c.paste(ic,((s-ic.width)//2,(s-ic.height)//2))
png('Common/Icons/ItemsGenerated/Vehicle_Mech.png',c.resize((60,60),Image.LANCZOS).crop((-2,-2,62,62)))
HIMMEL=(150,198,226,255)
def bild(root,W=1000,H=700,sc=2.35,yaw=33,pit=12,cx=0,cy=112,extra=()): im=render(root,W,H,sc,yaw,pit,cx,cy,extra); return Image.alpha_composite(Image.new('RGBA',im.size,HIMMEL),im).convert('RGB')
def setz(n,x,y,z): n=json.loads(json.dumps(n)); n['position']=V(x,y,z); return n
AN=f'{D}/Animations/'
schuesse=[setz(strahl,62,163,170),setz(strahl,62,163,290),setz(strahl,-62,163,230),setz(rakete,32,216,150),setz(rakete,-32,222,190)]
beide=Image.new('RGB',(1400,800)); beide.paste(bild(gestellt(mech,AN+'Laufen',5),W=700,H=800,sc=2.4,yaw=38,cx=-45,extra=schuesse),(0,0))
beide.paste(Image.open(f'{B}/flugmech.png'),(700,0)); beide.save(f'{MOD}/vorschau.png')
felder=[(AN+'Stand',0,35,12),(AN+'Stand',0,215,18),(AN+'Stand',0,90,4),(AN+'Geparkt',0,35,12),(AN+'Gehen',0,90,4),(AN+'Gehen',12,90,4),(AN+'Laufen',5,90,4),(AN+'Laufen',15,90,4),(AN+'Sprint',6,90,4),(AN+'Sprung',0,60,8),(W_+'/Stampfen',12,60,8),(W_+'/Stampfen',23,60,8)]
tafel=Image.new('RGB',(2000,1500))
for i,(p,z,yaw,pit) in enumerate(felder): tafel.paste(bild(gestellt(mech,p,z),500,500,1.7,yaw,pit),((i%4)*500,(i//4)*500))
tafel.save(f'{B}/pruefbild.png')
print('Knoten',nid[0],'Atlas',used,AH2,'Pruefbild',f'{B}/pruefbild.png')
