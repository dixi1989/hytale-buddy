"""Erzeugt die Mod "Flugmech" (Modell, Texturen, Animationen, Klänge, Spieldaten, Programm) in mods/flugmech/inhalt und das Vorschaubild.
Aufruf: python3 mods/flugmech/quellen/gen.py, danach python3 werkzeuge/bauen.py für JAR und Übersichtsseite.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar. Zum Prüfen dienen pruefen.sh und FlugProbe.java in diesem Ordner.

Aufbau wie beim Mech: Der Effekt Flugmech_Drin gibt dem Spieler das Aussehen, die Waffe steckt in Flugmech_Waffe_...
Fliegen kann kein Effekt allein. Das schaltet das kleine Programm in java/ ein, solange der Spieler Flugmech_Drin hat.

Modellraum: Y oben, vorne = +Z, links = +X, 64 Einheiten = 1 Block, Ursprung am Boden unter der Mitte."""
import json,os,math,subprocess,shutil,wave,random,tempfile,glob
import numpy as np
from PIL import Image,ImageDraw
HIER=os.path.dirname(os.path.abspath(__file__)); MOD=os.path.dirname(HIER); R=f'{MOD}/inhalt'; VER='1.0.0'
B=tempfile.mkdtemp(prefix='flugmech-'); shutil.rmtree(R,ignore_errors=True)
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
CYAN=(80,232,255);RED=(226,48,40);FIRE=(255,150,40);YELLOW=(255,226,110);GRUEN=(46,176,104)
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
HUEFTE=62
def bein(s):
    n='L' if s>0 else 'R'
    schien=node(f'Schienbein-{n}',(0,-26,0),kids=[node(f'Wade-{n}',(0,-12,0),(18,26,20),WHITE,'panel'),node(f'Knie-{n}',(0,0,6),(16,14,14),STEEL),
        node(f'Fuss-{n}',(0,-26,0),kids=[node(f'Sohle-{n}',(0,-5,6),(22,10,38),NAVY,'panel'),node(f'Zehe-{n}',(0,-5,26),(18,8,6),GRUEN)])])
    return node(f'Bein-{n}',(s*17,0,0),kids=[node(f'Huefte-{n}',(0,0,0),(18,18,20),STEEL),node(f'Oberschenkel-{n}',(0,-13,0),(14,22,16),DARK),schien])
def arm(s):
    n='L' if s>0 else 'R'
    return node(f'MechArm-{n}',(s*36,36,2),kids=[node(f'Gelenk-{n}',(0,0,0),(14,18,18),STEEL),node(f'Schulter-{n}',(s*9,5,0),(22,18,30),GRUEN,'panel'),
        node(f'Oberarm-{n}',(s*8,-14,0),(12,18,14),DARK),node(f'Unterarm-{n}',(s*8,-24,16),(18,16,36),WHITE,'panel'),
        node(f'Laser-{n}',(s*8,-24,46),(8,8,30),DARK),node(f'LaserRing-{n}',(s*8,-24,50),(12,12,3),CYAN,'glow'),node(f'LaserLinse-{n}',(s*8,-24,62),(6,6,3),CYAN,'glow')])
def fluegel(s): # Rueckenfluegel: flach in der Ebene des Rumpfs, damit sie im Liegeflug waagerecht stehen
    n='L' if s>0 else 'R'
    return node(f'Fluegel-{n}',(s*20,38,-26),kids=[node(f'FluegelWurzel-{n}',(s*14,0,0),(30,40,8),NAVY,'panel'),node(f'FluegelMitte-{n}',(s*48,3,0),(42,32,6),WHITE,'panel'),
        node(f'FluegelKante-{n}',(s*48,20,0),(42,4,8),GRUEN),node(f'FluegelSpitze-{n}',(s*80,6,0),(24,24,5),GRUEN,'panel'),node(f'FluegelEnde-{n}',(s*93,2,-4),(4,36,18),NAVY,'panel'),
        node(f'Licht-{n}',(s*93,22,-4),(5,5,5),CYAN,'glow'),
        node(f'Triebwerk-{n}',(s*34,-6,-14),(20,46,20),DARK,'vent'),node(f'Einlass-{n}',(s*34,18,-14),(16,4,16),CYAN,'glow'),node(f'TriebwerkRing-{n}',(s*34,-27,-14),(23,6,23),ORANGE),
        node(f'Flamme-{n}',(s*34,-40,-14),(12,30,12),FIRE,'glow'),node(f'Flammenkern-{n}',(s*34,-36,-14),(7,34,7),YELLOW,'glow'),
        node(f'Werfer-{n}',(s*60,-10,8),kids=[node(f'Halter-{n}',(0,0,0),(6,12,12),STEEL),node(f'Rohr-{n}',(0,-8,2),(12,14,34),DARK,'panel',kids=[node(f'Raketenkopf-{n}',(0,0,18),(8,8,6),RED)])])])
kopf=node('Mechkopf',(0,60,6),kids=[node('Hals',(0,-2,-2),(14,8,14),DARK),node('Helm',(0,10,0),(26,20,28),WHITE,'panel'),node('Visier',(0,10,14),(20,7,4),CYAN,'glow'),
    node('Kamm',(0,22,-5),(5,8,26),GRUEN),*[node(f'Ohr{i}',(i*14.5,12,-6),(4,20,10),NAVY) for i in(1,-1)]])
rumpf=node('Rumpf',(0,6,0),kids=[node('Taille',(0,2,0),(28,14,24),DARK,'vent'),node('Bauch',(0,14,2),(36,14,30),NAVY,'panel'),node('Brust',(0,36,0),(56,34,38),WHITE,'panel'),
    node('Brustplatte',(0,49,2),(58,10,40),GRUEN,'panel'),node('Kanzel',(0,34,20),(30,20,6),CYAN,'glass'),node('KanzelRahmen',(0,34,18),(36,26,6),DARK),
    node('Ruecken',(0,36,-22),(34,36,8),DARK,'vent'),node('Bombenschacht',(0,14,18),(16,10,4),ORANGE,'hazard'),kopf,arm(1),arm(-1),fluegel(1),fluegel(-1),node('R-Attachment',(0,32,0))])
becken=node('Becken',(0,HUEFTE,0),kids=[node('BeckenBlock',(0,0,0),(26,16,22),DARK),bein(1),bein(-1),rumpf])
mech=node('Mech',(0,0,0),kids=[becken])
strahl=node('Handle',(0,0,0),kids=[node('Strahl',(0,0,0),(5,5,60),CYAN,'glow'),node('StrahlKern',(0,0,2),(3,3,64),WHITE,'glow')])
rakete=node('Handle',(0,0,0),kids=[node('RKoerper',(0,0,0),(9,9,30),WHITE),node('RSpitze',(0,0,17),(7,7,6),RED),node('RFluegel1',(0,0,-12),(20,2,8),NAVY),node('RFluegel2',(0,0,-12),(2,20,8),NAVY),
    node('RFeuer',(0,0,-21),(7,7,14),FIRE,'glow'),node('RKern',(0,0,-26),(4,4,16),YELLOW,'glow')])
bombe=node('Handle',(0,0,0),kids=[node('BKoerper',(0,0,0),(18,18,28),DARK,'panel'),node('BRing',(0,0,4),(20,20,5),ORANGE,'hazard'),node('BSpitze',(0,0,16),(12,12,6),RED),node('BFluegel1',(0,0,-17),(24,3,8),STEEL),node('BFluegel2',(0,0,-17),(3,24,8),STEEL)])
D='NPC/HytaleBuddy/Flugmech'; I_='Items/Vehicles/HytaleBuddy'; G_='Items/Projectiles/HytaleBuddy_Flugmech'
used=shelf[1]+shelf[2]; AH2=next(h for h in(256,512,1024) if h>=used); T=Image.fromarray(atlas[:AH2])
out(f'Common/{D}/Model.blockymodel',{'nodes':[mech],'format':'character','lod':'auto'}); png(f'Common/{D}/Texture.png',T)
for n,m in(('Laser',strahl),('Rakete',rakete),('Bombe',bombe)): out(f'Common/{G_}/{n}.blockymodel',{'nodes':[m],'format':'prop','lod':'off'})
png(f'Common/{G_}/Textur.png',T)
def shrink(n,k): # kleiner Spielzeugmech fuer die Hand
    n=json.loads(json.dumps(n))
    def w(m):
        for a in'xyz': m['position'][a]=round(m['position'][a]*k,4); m['shape']['stretch'][a]=round(k,4)
        m['children']=[w(c) for c in m['children'] if c['name']!='R-Attachment']; return m
    return w(n)
toy=shrink(mech,.15); toy['position']['y']=-6
out(f'Common/{I_}/Flugmech_Item.blockymodel',{'nodes':[node('R-Attachment',(0,0,0),kids=[node('Handle',(0,0,0),kids=[toy])])],'format':'prop','lod':'auto'}); png(f'Common/{I_}/Flugmech_Item_Textur.png',T)
# ---------------------------------------------------------------- Animationen (60 Bilder pro Sekunde)
def anim(pfad,dur,N,hold=False):
    leer=lambda:{k:[] for k in('position','orientation','shapeStretch','shapeVisible','shapeUvOffset')}
    A={}
    for n,(p,o) in N.items():
        A[n]=leer(); A[n]['position']=[{'time':t,'delta':V(*d),'interpolationType':'smooth'} for t,d in p]; A[n]['orientation']=[{'time':t,'delta':rot(*d),'interpolationType':'smooth'} for t,d in o]
    out(f'Common/{pfad}.blockyanim',{'formatVersion':1,'duration':dur,'holdLastKeyframe':hold,'nodeAnimations':A})
def flug(name,lage,beine,arme,fuss=0,hoch=0,zurueck=0,schub=1.0,wackeln=1.0,falten=0): # lage = Neigung nach vorne in Grad; Kopf und Arme gleichen sie aus, damit sie nach vorne zeigen
    DUR=120; N={x:([],[]) for x in('Becken','Mechkopf',*(f'{g}-{n}' for g in('MechArm','Bein','Schienbein','Fuss','Werfer','Fluegel','Flamme','Flammenkern') for n in'LR'))}
    for t in range(0,DUR+1,10):
        w=2*math.pi*t/DUR
        N['Becken'][0].append((t,(0,hoch+2.5*wackeln*math.sin(w),-zurueck))); N['Becken'][1].append((t,(lage,0,1.5*wackeln*math.sin(w))))
        N['Mechkopf'][1].append((t,(-lage*.85,0,0)))
        for n,s in(('L',1),('R',-1)):
            N[f'MechArm-{n}'][1].append((t,(-lage+arme+1.5*wackeln*math.sin(w+s),0,0)))
            N[f'Bein-{n}'][1].append((t,(beine[0]+2*wackeln*math.sin(w+s),0,0))); N[f'Schienbein-{n}'][1].append((t,(beine[1],0,0)))
            N[f'Fuss-{n}'][1].append((t,(fuss,0,0))); N[f'Werfer-{n}'][1].append((t,(-lage*.9,0,0)))
            N[f'Fluegel-{n}'][1].append((t,(0,s*falten,s*2*wackeln*math.sin(w))))
            z=3*math.sin(4*w+s) if schub else 0 # Flamme schiebt sich aus dem Triebwerk, ohne Schub steckt sie unsichtbar darin
            N[f'Flamme-{n}'][0].append((t,(0,32*(1-schub)+z,0))); N[f'Flammenkern-{n}'][0].append((t,(0,30*(1-schub)-z,0)))
    anim(f'{D}/Animations/{name}',DUR,N)
flug('Schweben',8,(-14,30),0,fuss=10,hoch=6,schub=.7); flug('Fliegen',48,(10,14),0,fuss=45,hoch=26,zurueck=22); flug('Schnellflug',76,(6,6),0,fuss=60,hoch=34,zurueck=40,schub=1.25,wackeln=.5)
flug('Rueckwaerts',-14,(-20,24),0,hoch=6,schub=.8); flug('Geparkt',0,(0,0),24,schub=0,wackeln=0,falten=38)
W_='Characters/Animations/HytaleBuddy/Flugmech'
def rueckstoss(z=-9): return ([(0,(0,0,0)),(2,(0,0,z)),(10,(0,0,0))],[])
for n in'LR': anim(f'{W_}/Laser_{n}',12,{f'LaserRing-{n}':rueckstoss(-6),f'Laser-{n}':rueckstoss()})
anim(f'{W_}/Raketen',24,{f'Rohr-{n}':([(0,(0,0,0)),(a,(0,0,0)),(a+2,(0,0,-8)),(a+10,(0,0,0)),(24,(0,0,0))],[]) for n,a in(('L',1),('R',9))})
anim(f'{W_}/Bomben',18,{'Bombenschacht':([(0,(0,0,0)),(3,(0,-6,0)),(12,(0,-6,0)),(18,(0,0,0))],[])})
out('Server/Item/Animations/HytaleBuddy_Flugmech.json',{'Parent':'Item','Animations':{n:{'ThirdPerson':f'{W_}/{n}.blockyanim','ThirdPersonMoving':f'{W_}/{n}.blockyanim','Speed':1,'BlendingDuration':.04,'Looping':False,'KeepPreviousFirstPersonAnimation':True}
    for n in('Laser_L','Laser_R','Raketen','Bomben')}})
# ---------------------------------------------------------------- Klang
SR=44100
def snd(name,x):
    x=x/np.abs(x).max()*.8
    with wave.open(f'{B}/t.wav','wb') as w: w.setparams((1,2,SR,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes())
    p=f'{R}/Common/Sounds/HytaleBuddy/Flugmech/{name}.ogg'; os.makedirs(os.path.dirname(p),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{B}/t.wav','-ac','1','-c:a','libvorbis','-q:a','5','-map_metadata','-1',p],check=True)
rng=np.random.default_rng(3)
zeit=lambda T:np.arange(int(T*SR))/SR
ton=lambda f:np.sin(2*np.pi*np.cumsum(f)/SR)
def rausch(n,k): return np.convolve(rng.normal(size=n),np.ones(k)/math.sqrt(k),'same')
def huelle(t,T,an=.004,aus=.05): return np.minimum(1,t/an)*np.clip((T-t)/aus,0,1)
t=zeit(2); g=np.convolve(np.tile(rng.normal(size=t.size),3),np.ones(26)/5,'same')[t.size:2*t.size] # nahtlose Schleife
snd('Flug',g*(.85+.15*np.sin(2*np.pi*4*t))+.35*np.sin(2*np.pi*70*t)+.2*np.sin(2*np.pi*140*t))
t=zeit(.2); f=420+2600*np.exp(-t*22); snd('Laser',(ton(f)+.4*np.sign(ton(f))+.25*ton(f*1.5))*np.exp(-t*14)*huelle(t,.2))
t=zeit(.8); snd('Rakete',(rausch(t.size,10)*(np.exp(-t*4)+.8*np.exp(-t*30))+.5*ton(70+160*np.exp(-t*8))*np.exp(-t*7))*huelle(t,.8,aus=.3))
t=zeit(.9); snd('Bombe',(ton(1300-900*t/.9)*.5+.15*rausch(t.size,8))*huelle(t,.9,.03,.3))
t=zeit(1.4); snd('Explosion',np.tanh(1.7*(1.4*ton(34+90*np.exp(-t*13))*np.exp(-t*3.6)+rausch(t.size,40)*np.exp(-t*4.5)+.5*rausch(t.size,6)*np.exp(-t*16)))*huelle(t,1.4,aus=.4))
t=zeit(1.6); snd('Einsteigen',(.5*ton(90+420*np.minimum(1,t/1.2)**2)+.35*rausch(t.size,18)*np.minimum(1,t/1.2)**2)*huelle(t,1.6,.02,.3))
t=zeit(1.2); snd('Aussteigen',(.5*ton(90+420*np.exp(-t*2.6))+.35*rausch(t.size,18)*np.exp(-t*2.2))*huelle(t,1.2,.02,.4))
t=zeit(.28); snd('Wechseln',(rausch(t.size,3)*np.exp(-t*90)+.6*ton(np.where(t<.12,620.,930.))*np.where(t<.12,np.exp(-t*14),np.exp(-(t-.12)*16)))*huelle(t,.28))
t=zeit(1.6); snd('Turbo',(rausch(t.size,12)*(np.exp(-t*1.4)+np.exp(-t*20))+.5*ton(110+220*np.exp(-t*2)))*huelle(t,1.6,.02,.7))
S_='SFX_HytaleBuddy_Flugmech_'
for n,par,vol in(('Flug','Moderate',-13),('Laser','Moderate',-8),('Rakete','Moderate',-4),('Bombe','Moderate',-7),('Explosion','Loud',-2),('Einsteigen','Moderate',-5),('Aussteigen','Moderate',-5),('Wechseln','Moderate',-6),('Turbo','Moderate',-4)):
    L={'Files':[f'Sounds/HytaleBuddy/Flugmech/{n}.ogg']}
    if n in('Laser','Rakete','Bombe','Explosion'): L['RandomSettings']={'MinPitch':-1,'MaxPitch':1}
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/Flugmech/{S_}{n}.json',{'Parent':f'SFX_Attn_{par}','Layers':[L],'Volume':vol})
# ---------------------------------------------------------------- Spieldaten: Modelle
out('manifest.json',{'Group':'HytaleBuddy','Name':'Flugmech','Version':VER,'Description':'Ein Mech zum Einsteigen und Fliegen, mit Laser, Raketen und Bomben.','Authors':[{'Name':'Hytale-Buddy'}],'Main':'hytalebuddy.flugmech.Flugmech','ServerVersion':'^0.8.0','IncludesAssetPack':True})
P=lambda x,y,z:{'X':x,'Y':y,'Z':z}
def A(n,snd=None,**k): return {'Animations':[{'Animation':f'{D}/Animations/{n}.blockyanim','BlendingDuration':.25,**({'SoundEventId':S_+snd} if snd else {}),**k}]}
SETS={'Schweben':'Idle Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle Crouch CrouchSlide CrouchWalk CrouchWalkBackward Jump JumpWalk JumpRun JumpFar SwimJump Fall FallFar',
    'Fliegen':'Walk Swim FluidWalk Run FluidRun Fly','Rueckwaerts':'WalkBackward RunBackward SwimBackward FluidWalkBackward FlyBackward','Schnellflug':'Sprint SwimFast FlyFast'}
S={k:A(n,'Flug' if n!='Schweben' else None) for n,ks in SETS.items() for k in ks.split()}; S['Death']=A('Geparkt',Looping=False)
BOX={'Min':P(-.7,0,-.7),'Max':P(.7,2.5,.7)}
modell=lambda sets,**k:{'Model':f'{D}/Model.blockymodel','Texture':f'{D}/Texture.png','EyeHeight':2.2,'CrouchOffset':0,'MinScale':1,'MaxScale':1,'HitBox':BOX,'AnimationSets':sets,'Light':{'Radius':6,'Color':'#ffb060'},**k}
out('Server/Models/HytaleBuddy/Flugmech.json',modell(S))
out('Server/Models/HytaleBuddy/Flugmech_Geparkt.json',modell({k:A('Geparkt') for k in(*S,)}))
def geschossmodell(i,n,h,**k): out(f'Server/Models/Projectiles/HytaleBuddy/{i}.json',{'Model':f'{G_}/{n}.blockymodel','Texture':f'{G_}/Textur.png','HitBox':{'Min':P(-h,-h,-h),'Max':P(h,h,h)},'MinScale':1,'MaxScale':1,**k})
geschossmodell('Flugmech_Laser','Laser',.1,Light={'Radius':4,'Color':'#50e8ff'}); geschossmodell('Flugmech_Rakete','Rakete',.15,Light={'Radius':4,'Color':'#ff9628'}); geschossmodell('Flugmech_Bombe','Bombe',.2)
# ---------------------------------------------------------------- Spieldaten: Effekte
def symbol(n): # Waffensymbole fuer die Anzeige
    im=Image.new('RGBA',(256,256)); d=ImageDraw.Draw(im); d.rounded_rectangle((8,8,247,247),44,fill=(24,34,58,255),outline=GRUEN+(255,),width=12)
    if n=='Laser':
        for y in(92,164): d.line((44,y+18,212,y-18),fill=CYAN+(255,),width=26); d.line((44,y+18,212,y-18),fill=(255,255,255,255),width=9)
    if n=='Raketen':
        for x in(86,170): d.polygon([(x,38),(x+24,84),(x-24,84)],fill=RED+(255,)); d.rectangle((x-24,84,x+24,164),fill=WHITE+(255,)); d.polygon([(x-18,168),(x+18,168),(x,222)],fill=FIRE+(255,))
    if n=='Bomben':
        d.ellipse((66,84,190,208),fill=(86,94,112,255)); d.ellipse((88,104,120,136),fill=(190,198,212,255)); d.rectangle((114,62,142,92),fill=ORANGE+(255,)); d.line((128,62,160,40),fill=WHITE+(255,),width=9); d.ellipse((152,26,180,54),fill=YELLOW+(255,))
    return im.resize((64,64),Image.LANCZOS)
WAFFEN=('Laser','Raketen','Bomben')
E_='Server/Entity/Effects/HytaleBuddy/'
for w in WAFFEN:
    png(f'Common/Icons/ItemsGenerated/HytaleBuddy_Flugmech_{w}.png',symbol(w))
    out(f'{E_}Flugmech_Waffe_{w}.json',{'Name':f'server.flugmech.waffe.{w}','Infinite':True,'StatusEffectIcon':f'Icons/ItemsGenerated/HytaleBuddy_Flugmech_{w}.png'})
schutz=lambda a:[{'CalculationType':'Percent','Amount':a}]
klangeffekt=lambda n:{'LocalSoundEventId':S_+n,'WorldSoundEventId':S_+n}
out(f'{E_}Flugmech_Drin.json',{'Name':'server.npcRoles.Flugmech.name','Infinite':True,'ModelChange':'Flugmech',
    'DamageResistance':{'Physical':schutz(.6),'Projectile':schutz(.6),'Fire':schutz(1.0),'Environment':schutz(.75),'Fall':schutz(1.0)},'ApplicationEffects':{'KnockbackMultiplier':.3,**klangeffekt('Einsteigen')}})
# Tempo und Dauer des Turbos: Das Programm schaltet die Fluggeschwindigkeit hoch, solange dieser Effekt laeuft.
out(f'{E_}Flugmech_Turbo.json',{'Name':'server.flugmech.turbo','Duration':2.5,'OverlapBehavior':'Overwrite','ApplicationEffects':klangeffekt('Turbo')})
# Wer hoch oben aussteigt, faellt unverletzt.
out(f'{E_}Flugmech_Fallschutz.json',{'Name':'server.flugmech.fallschutz','Duration':15,'OverlapBehavior':'Overwrite','DamageResistance':{'Fall':schutz(1.0)}})
# ---------------------------------------------------------------- Spieldaten: Geschosse und Waffen
I='Server/Item/Interactions/HytaleBuddy/Flugmech/'; RI='Server/Item/RootInteractions/HytaleBuddy/Flugmech/'
out(I+'Flugmech_Geschoss_Weg.json',{'Type':'RemoveEntity','Entity':'User'})
def geschoss(i,modell,snd_,tempo,versatz,dreh,treffer,daneben,kugel,fall=0):
    out(f'Server/ProjectileConfigs/HytaleBuddy/{i}.json',{'Model':modell,'Physics':{'Type':'Standard','Gravity':fall,'TerminalVelocityAir':150,'TerminalVelocityWater':150,'RotationMode':'Velocity','Bounciness':0.0,'SticksVertically':False,'ComputeYaw':True,'ComputePitch':True},
     'LaunchForce':tempo,'HitSphere':{'Radius':kugel},'SpawnOffset':P(*versatz),'SpawnRotationOffset':{'Yaw':dreh[0],'Pitch':dreh[1],'Roll':0},'LaunchLocalSoundEventId':snd_,'LaunchWorldSoundEventId':snd_,
     'Interactions':{'ProjectileHit':{'Interactions':[*treffer,'Flugmech_Geschoss_Weg']},'ProjectileMiss':{'Interactions':[*daneben,'Flugmech_Geschoss_Weg']}}})
# Versatz im Blick des Spielers: x rechts, y oben, z nach HINTEN (vorne ist minus). Drehung: Yaw positiv = links, Pitch positiv = hoch. Die Geschosse kreuzen die Blicklinie nach ungefaehr ZIEL Bloecken.
ZIEL=26
def ziel(x,y): return (round(math.degrees(math.atan(x/ZIEL)),2),round(-math.degrees(math.atan(y/ZIEL)),2))
for n,s in(('L',-1),('R',1)):
    geschoss(f'Flugmech_Laser_{n}','Flugmech_Laser',S_+'Laser',130,(s*.7,-.6,-1.3),ziel(s*.7,-.6),['Flugmech_Laser_Schaden'],[],.35)
    geschoss(f'Flugmech_Rakete_{n}','Flugmech_Rakete',S_+'Rakete',55,(s*1.2,-.3,-.9),ziel(s*1.2,-.3),['Flugmech_Raketen_Explosion'],['Flugmech_Raketen_Explosion'],.4)
geschoss('Flugmech_Bombe','Flugmech_Bombe',S_+'Bombe',7,(0,-2.4,-.6),(0,0),['Flugmech_Bomben_Explosion'],['Flugmech_Bomben_Explosion'],.4,fall=22)
out(I+'Flugmech_Laser_Schaden.json',{'Type':'DamageEntity','DamageCalculator':{'BaseDamage':{'Projectile':18}},'DamageEffects':{'WorldParticles':[{'SystemId':'Impact_Critical','Scale':1}]}})
def knall(n,radius,schaden,gross): out(I+f'Flugmech_{n}_Explosion.json',{'Type':'Explode','Config':{'DamageEntities':True,'DamageBlocks':False,'DetonateExplosiveBlocks':False,'EntityDamageRadius':radius,'EntityDamage':schaden,'EntityDamageFalloff':.5,
    'Knockback':{'Type':'Point','Force':9,'VelocityY':5},'Particles':[{'SystemId':'Explosion_Medium','Scale':gross}],'SoundEventId':S_+'Explosion'}})
knall('Raketen',4,60,.8); knall('Bomben',6,100,1.5)
warte=lambda t,a=None:{'Type':'Simple','RunTime':t,**({'Effects':{'ItemAnimationId':a}} if a else {})}
def schuss(c,leben,pause,a=None): return {'Type':'Projectile','Config':c,'Lifetime':leben,**({'Effects':{'ItemAnimationId':a}} if a else {}),'Next':warte(pause)}
reihe=lambda *x:{'Type':'Serial','Interactions':list(x)}
FEUER={'Laser':reihe(schuss('Flugmech_Laser_L',3,.1,'Laser_L'),schuss('Flugmech_Laser_R',3,.1,'Laser_R')),
 'Raketen':reihe(schuss('Flugmech_Rakete_L',4,.13,'Raketen'),schuss('Flugmech_Rakete_R',4,1.1)),
 'Bomben':schuss('Flugmech_Bombe',12,.55,'Bomben')}
for w in WAFFEN: out(I+f'Flugmech_Feuer_{w}.json',FEUER[w])
hat=lambda e,ja,nein=None:{'Type':'EffectCondition','EntityEffectIds':[e],'Match':'All','Entity':'User','Next':ja,**({'Failed':nein} if nein else {})}
sag=lambda k:{'Type':'SendMessage','Key':f'server.flugmech.{k}'}
def kette(bau,ende): # erste passende Waffe gewinnt
    r=ende
    for w in reversed(WAFFEN): r=hat(f'Flugmech_Waffe_{w}',bau(w),r)
    return r
klang=lambda s,**k:{'Type':'Simple','Effects':{'WorldSoundEventId':S_+s,'LocalSoundEventId':S_+s},**k}
gib=lambda e:{'Type':'ApplyEffect','EffectId':e,'Entity':'User'}
nimm=lambda e:{'Type':'ClearEntityEffect','EntityEffectId':e,'Entity':'User'}
out(I+'Flugmech_Feuern.json',hat('Flugmech_Drin',kette(lambda w:f'Flugmech_Feuer_{w}',gib('Flugmech_Waffe_Laser')),sag('hinweis')))
out(I+'Flugmech_Wechseln.json',reihe(klang('Wechseln'),kette(lambda w:reihe(nimm(f'Flugmech_Waffe_{w}'),gib(f'Flugmech_Waffe_{WAFFEN[(WAFFEN.index(w)+1)%len(WAFFEN)]}')),gib('Flugmech_Waffe_Laser'))))
stell=lambda **k:{'Type':'SpawnNPC','EntityId':'Flugmech','SpawnOffset':P(0,.5,0),'AlternateSpawnMaxSearchDistance':4,'RequireFullCubeClearance':False,**k}
# Aussteigen klappt immer: zuerst zurueckverwandeln, danach den Mech auf den angeschauten Block stellen. Geht das nicht, bleibt er als Gegenstand in der Hand.
out(I+'Flugmech_Aussteigen.json',reihe(klang('Aussteigen'),gib('Flugmech_Fallschutz'),*[nimm(f'Flugmech_Waffe_{w}') for w in WAFFEN],nimm('Flugmech_Turbo'),nimm('Flugmech_Drin'),stell(Failed=sag('eingepackt'))))
out(I+'Flugmech_Hinstellen.json',stell(RunTime=.3,Effects={'WorldSoundEventId':S_+'Aussteigen','LocalSoundEventId':S_+'Aussteigen'}))
# Kurz druecken wechselt die Waffe, HALTEN Sekunden gedrueckt halten steigt aus. Ducken hat hier keine Bedeutung, damit sinkt man.
HALTEN=.6
out(I+'Flugmech_Rechtsklick.json',hat('Flugmech_Drin',{'Type':'Charging','AllowIndefiniteHold':False,'DisplayProgress':True,'FailOnDamage':False,'Next':{'0':'Flugmech_Wechseln',str(HALTEN):'Flugmech_Aussteigen'}},'Flugmech_Hinstellen'))
out(I+'Flugmech_Turbo.json',hat('Flugmech_Drin',reihe(gib('Flugmech_Turbo'),warte(.2))))
out(RI+'Root_Flugmech_Feuern.json',{'RequireNewClick':False,'Cooldown':{'Id':'Flugmech_Feuern','Cooldown':.05},'Interactions':['Flugmech_Feuern']})
out(RI+'Root_Flugmech_Rechtsklick.json',{'RequireNewClick':True,'Cooldown':{'Id':'Flugmech_Rechtsklick','Cooldown':.6},'Interactions':['Flugmech_Rechtsklick']})
out(RI+'Root_Flugmech_Turbo.json',{'RequireNewClick':True,'Cooldown':{'Id':'Flugmech_Turbo','Cooldown':6},'Interactions':['Flugmech_Turbo']})
# ---------------------------------------------------------------- Spieldaten: geparkter Mech und Gegenstand
ZIELPERSON=lambda *f:{'Type':'Target','TargetSlot':'Pilot','Range':12,'Filters':list(f)}
DRAUSSEN={'Type':'Not','Filter':{'Type':'EntityEffect','EffectId':'Flugmech_Drin'}}
out('Server/NPC/Roles/HytaleBuddy/Flugmech.json',{'Type':'Generic','Appearance':'Flugmech_Geparkt','MaxHealth':200,'KnockbackScale':0,'BreathesInWater':True,
  'DefaultPlayerAttitude':'Neutral','DefaultNPCAttitude':'Ignore','StartState':'Idle','MotionControllerList':[{'Type':'Walk'}],
  'Instructions':[{'Sensor':{'Type':'State','State':'Idle'},'BodyMotion':{'Type':'Nothing'}}],
  'InteractionInstruction':{'Instructions':[
    {'Continue':True,'Sensor':{'Type':'Any'},'Actions':[{'Type':'SetInteractable','Interactable':True,'Hint':'server.interactionHints.flugmech'}]},
    {'Sensor':{'Type':'HasInteracted'},'Instructions':[
      {'Continue':True,'Actions':[{'Type':'LockOnInteractionTarget','TargetSlot':'Pilot'}]},
      # Despawn statt Remove: sofortiges Entfernen mitten in der Aktion bringt die Welt zum Absturz.
      {'Continue':True,'Sensor':ZIELPERSON(DRAUSSEN,{'Type':'Inventory','Items':['Vehicle_Flugmech'],'CountRange':[0,0]}),'Actions':[{'Type':'Inventory','Operation':'Add','Item':'Vehicle_Flugmech','Count':1,'UseTarget':True}]},
      {'Sensor':ZIELPERSON(DRAUSSEN),'Actions':[
        {'Type':'ApplyEntityEffect','EntityEffect':'Flugmech_Drin','UseTarget':True},{'Type':'ApplyEntityEffect','EntityEffect':'Flugmech_Waffe_Laser','UseTarget':True},{'Type':'Despawn'}]}]}]},
  'NameTranslationKey':'server.npcRoles.Flugmech.name'})
out('Server/Item/Items/HytaleBuddy/Vehicle_Flugmech.json',{'TranslationProperties':{'Name':'server.items.Vehicle_Flugmech.name','Description':'server.items.Vehicle_Flugmech.description'},
  'Categories':['Items.Weapons'],'Quality':'Epic','ItemLevel':60,'MaxStack':1,'PlayerAnimationsId':'HytaleBuddy_Flugmech','Model':f'{I_}/Flugmech_Item.blockymodel','Texture':f'{I_}/Flugmech_Item_Textur.png',
  'Icon':'Icons/ItemsGenerated/Vehicle_Flugmech.png','Tags':{'Type':['Weapon']},'Weapon':{},'Interactions':{'Primary':'Root_Flugmech_Feuern','Secondary':'Root_Flugmech_Rechtsklick','Ability1':'Root_Flugmech_Turbo'},
  'Recipe':{'TimeSeconds':8,'KnowledgeRequired':False,'Input':[{'ItemId':'Ingredient_Bar_Iron','Quantity':30}],'BenchRequirement':[{'Type':'Crafting','Id':'Workbench','Categories':['Workbench_Survival']}]}})
TEXTE={'en-US':{'items.Vehicle_Flugmech.name':'Flying mech','items.Vehicle_Flugmech.description':'Right click the ground to park it, then get in. Inside: jump to rise, crouch to sink, left click fires, right click switches weapons, hold right click to get out.',
  'npcRoles.Flugmech.name':'Flying mech','interactionHints.flugmech':'Press [{key}] to get in. To get out, hold right click.','flugmech.waffe.Laser':'Twin laser','flugmech.waffe.Raketen':'Rockets','flugmech.waffe.Bomben':'Bombs',
  'flugmech.turbo':'Turbo','flugmech.fallschutz':'Safe landing','flugmech.hinweis':'Right click the ground to park the flying mech, then get in.','flugmech.eingepackt':'The flying mech is back in your hand. Right click the ground to park it again.'},
 'de-DE':{'items.Vehicle_Flugmech.name':'Flug-Mech','items.Vehicle_Flugmech.description':'Mit Rechtsklick auf den Boden stellen und einsteigen. Drinnen: Springen steigt, Ducken sinkt, Linksklick schießt, Rechtsklick wechselt die Waffe, Rechtsklick halten steigt aus.',
  'npcRoles.Flugmech.name':'Flug-Mech','interactionHints.flugmech':'[{key}] drücken zum Einsteigen. Aussteigen: Rechtsklick halten.','flugmech.waffe.Laser':'Doppellaser','flugmech.waffe.Raketen':'Raketen','flugmech.waffe.Bomben':'Bomben',
  'flugmech.turbo':'Turbo','flugmech.fallschutz':'Sichere Landung','flugmech.hinweis':'Stell den Flug-Mech mit Rechtsklick auf den Boden und steig dann ein.','flugmech.eingepackt':'Der Flug-Mech ist wieder in deiner Hand. Mit Rechtsklick auf den Boden stellst du ihn neu hin.'}}
for l,x in TEXTE.items(): out(f'Server/Languages/{l}/server.lang',''.join(f'{k} = {v}\n' for k,v in x.items()))
# ---------------------------------------------------------------- Programm
JAVA='/usr/lib/jvm/java-25-openjdk-amd64/bin/javac'
umgebung={k:v for k,v in os.environ.items() if k not in('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS')}
subprocess.run([JAVA,'--release','25','-Xlint:deprecation','-cp',os.path.expanduser('~/srv/Server-0.8.3.jar'),'-d',R,*sorted(glob.glob(f'{HIER}/java/**/*.java',recursive=True))],check=True,env=umgebung)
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
HIMMEL=(150,198,226,255); AN=f'{D}/Animations/'
ic=render(gestellt(mech,AN+'Schweben',0),1000,1000,3.6,32,14,0,85); ic=ic.crop(ic.getbbox()); s=max(ic.size); c=Image.new('RGBA',(s,s)); c.paste(ic,((s-ic.width)//2,(s-ic.height)//2))
png('Common/Icons/ItemsGenerated/Vehicle_Flugmech.png',c.resize((60,60),Image.LANCZOS).crop((-2,-2,62,62)))
def bild(root,W=1000,H=700,sc=3.6,yaw=33,pit=12,cx=0,cy=85): im=render(root,W,H,sc,yaw,pit,cx,cy); return Image.alpha_composite(Image.new('RGBA',im.size,HIMMEL),im).convert('RGB')
bild(gestellt(mech,AN+'Fliegen',0),sc=3.9,yaw=38,pit=8,cx=12,cy=96).save(f'{MOD}/vorschau.png')
k=Image.new('RGB',(1500,1400)) # Pruefbild
for i,(a,y,p) in enumerate((('Geparkt',30,12),('Schweben',30,12),('Schweben',205,15),('Fliegen',90,5),('Schnellflug',35,20),('Schnellflug',200,30))): k.paste(bild(gestellt(mech,AN+a,0),750,466,2.6,y,p,0,80),((i%2)*750,(i//2)*467))
k.save(f'{B}/pruefbild.png'); print('Knoten',nid[0],'Atlas',used,AH2,'Pruefbild',f'{B}/pruefbild.png')
