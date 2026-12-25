"""Erzeugt die Mod "Traktor" (Modell, Textur, Animationen, Klang, Spieldaten) in mods/traktor/inhalt und das Vorschaubild.
Aufruf: python3 mods/traktor/quellen/gen.py, danach python3 werkzeuge/bauen.py für ZIP und Übersichtsseite.
Braucht numpy, Pillow und ffmpeg. Aufgebaut wie der Sportwagen; zum Prüfen dienen die Skripte in mods/sportwagen/quellen.
Modellraum: Y oben, vorne = +Z, 64 Einheiten = 1 Block, Ursprung am Boden unter der Fahrzeugmitte."""
import json,os,math,subprocess,shutil,wave,random,tempfile
import numpy as np
from PIL import Image
MOD=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R=f'{MOD}/inhalt'; VER='1.0.0'
B=tempfile.mkdtemp(prefix='traktor-'); shutil.rmtree(R,ignore_errors=True)
def out(p,o):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8') as f:
        if isinstance(o,str): f.write(o)
        else: json.dump(o,f,indent=2,ensure_ascii=False)
def png(p,im):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p)
V=lambda x,y,z:{'x':round(x,4),'y':round(y,4),'z':round(z,4)}
def rotx(deg): a=math.radians(deg)/2; return {'x':round(math.sin(a),5),'y':0,'z':0,'w':round(math.cos(a),5)}
Q=rotx(0)
GREEN=(52,150,58);RED=(206,44,34);CREAM=(238,230,206);DARK=(44,46,52);TIRE=(30,30,33);SEAT=(74,56,42);BLACK=(22,22,25)
WHITE=(255,250,225);TAIL=(255,40,40);CHROME=(176,182,192);AMBER=(255,170,40);BOLT=(120,26,22)
# ---------------------------------------------------------------- Textur-Atlas
AW,AH=1024,1024
atlas=np.zeros((AH,AW,4),np.uint8); shelf=[0,0,0]; cache={}
def alloc(w,h):
    x,y,sh=shelf
    if x+w>AW: x=0; y+=sh; sh=0
    assert y+h<=AH,'Atlas voll'
    shelf[:]=[x+w,y,max(sh,h)]; return x,y
SHADE={'top':1.10,'left':.94,'right':.94,'front':1.0,'back':.92,'bottom':.62}
def paint(w,h,col,face,style):
    a=np.empty((h,w,4),float); a[...,:3]=col; a[...,3]=255
    yy,xx=np.mgrid[0:h,0:w]
    if style=='glow': a[...,:3]=col; return a
    f=np.full((h,w),SHADE[face])
    if face!='top' and face!='bottom': f*=1.06-.20*yy/max(h-1,1)
    e=np.minimum.reduce([xx,yy,w-1-xx,h-1-yy])
    if min(w,h)>=6 and style!='tire': f=np.where(e==0,f*.80,f); f=np.where(e==1,f*1.09,f)
    r=random.Random(f'{w}{h}{col}{face}{style}'); n=np.array([[r.random() for _ in range(w//2+1)] for _ in range(h//2+1)])
    f*=.975+.05*np.kron(n,np.ones((2,2)))[:h,:w]
    if style=='seat' and face in('top','front','back'): f=np.where((xx if face!='top' else xx)%8==0,f*.78,f)
    if style=='grille' and face in('front','back','left','right'): f=np.where(yy%4<2,f*.6,f*1.5)
    if style=='tire' and face in('top','bottom','front','back'): f=np.where((xx+yy)%6<2,f*.7,f)
    a[...,:3]*=f[...,None]
    if style=='dash' and face=='back':
        for cx,rad in((w/2-10,7),(w/2+10,7)):
            q=np.hypot(xx-cx,yy-12); a[q<rad]=(235,238,245,255); a[q<rad-2]=(24,26,34,255)
            a[(abs(yy-12)<1)&(xx>=cx)&(xx<cx+rad-2)]=(255,70,40,255)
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
    s={'type':'box' if size else 'none','offset':V(0,0,0),'stretch':V(1,1,1),'settings':{'isPiece':False},'textureLayout':tex(size,col,style) if size else {},
       'unwrapMode':'custom','visible':True,'doubleSided':False,'shadingMode':'fullbright' if style=='glow' else 'flat'}
    if size: s['settings']['size']={'x':int(size[0]),'y':int(size[1]),'z':int(size[2])}
    return {'id':str(nid[0]),'name':name,'position':V(*pos),'orientation':dict(rot or Q),'shape':s,'children':list(kids)}
def box(name,x0,x1,y0,y1,z0,z1,col,style='',rot=None): # Kasten aus Kanten
    return node(name,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),col,style,rot)
def both(name,x0,x1,*a,**k): # links und rechts gespiegelt
    return [box(name+'-L',x0,x1,*a,**k),box(name+'-R',-x1,-x0,*a,**k)]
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
D='NPC/HytaleBuddy/Traktor'
out(f'Common/{D}/Model.blockymodel',{'nodes':[car],'format':'character','lod':'auto'})
used=shelf[1]+shelf[2]; AH2=next(h for h in(256,512,1024) if h>=used); T=Image.fromarray(atlas[:AH2]); png(f'Common/{D}/Texture.png',T)
# kleines Spielzeugtraktor fuer die Hand: gleiche Form, verkleinert (stretch laesst die Textur unveraendert)
def shrink(n,k):
    n=json.loads(json.dumps(n))
    def w(m):
        for a in'xyz': m['position'][a]=round(m['position'][a]*k,4); m['shape']['stretch'][a]=round(k,4)
        m['children']=[w(c) for c in m['children'] if c['name']!='Mount-Attachment']; return m
    return w(n)
I_='Items/Vehicles/HytaleBuddy'
toy=shrink(car,.11); toy['position']['y']=-2
hold=node('R-Attachment',(0,0,0),kids=[node('Handle',(0,0,0),kids=[toy])])
out(f'Common/{I_}/Traktor_Item.blockymodel',{'nodes':[hold],'format':'prop','lod':'auto'})
png(f'Common/{I_}/Traktor_Item_Texture.png',T)
# ---------------------------------------------------------------- Animationen (60 Bilder pro Sekunde)
DUR=120
def anim(name,rev,bob,back=False): # rev: Bilder je Umdrehung der Hinterraeder
    N={}; tr=lambda **k:{'position':[],'orientation':[],'shapeStretch':[],'shapeVisible':[],'shapeUvOffset':[],**k}
    def spin(st): return [{'time':i*st,'delta':rotx(90*(i%4)*(-1 if back else 1)) if i%8<4 else {a:-v for a,v in rotx(90*(i%4)*(-1 if back else 1)).items()},'interpolationType':'linear'} for i in range(DUR//st+1)]
    if rev:
        assert rev%8==0 and DUR%rev==0
        for w in('FL','FR'): N['Wheel-'+w]=tr(orientation=spin(rev//8))
        for w in('RL','RR'): N['Wheel-'+w]=tr(orientation=spin(rev//4))
        # Tuckern: kurzes Wippen, dazu klappert der Deckel auf dem Auspuff
        N['Body']=tr(position=[{'time':t,'delta':V(0,bob if t//5%2 else 0,0),'interpolationType':'smooth'} for t in range(0,DUR+1,5)])
        N['Klappe']=tr(orientation=[{'time':t,'delta':rotx(-50 if t//5%2 else -10),'interpolationType':'smooth'} for t in range(0,DUR+1,5)])
    out(f'Common/{D}/Animations/{name}.blockyanim',{'formatVersion':1,'duration':DUR,'holdLastKeyframe':False,'nodeAnimations':N})
anim('Stand',0,0); anim('Langsam',120,.4); anim('Rueckwaerts',120,.4,True); anim('Fahren',40,.6); anim('Vollgas',24,.8)
# ---------------------------------------------------------------- Klang
def snd(name,x):
    x=x/np.abs(x).max()*.8
    with wave.open(f'{B}/t.wav','wb') as w: w.setparams((1,2,44100,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes())
    p=f'{R}/Common/Sounds/HytaleBuddy/Traktor/{name}.ogg'; os.makedirs(os.path.dirname(p),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{B}/t.wav','-ac','1','-c:a','libvorbis','-q:a','5','-map_metadata','-1',p],check=True)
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
for sid,f,vol in(('SFX_Traktor_Start','Motor_Start',-4),('SFX_Traktor_Fahren','Motor_Fahren',-11),('SFX_Traktor_Vollgas','Motor_Vollgas',-10)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/{sid}.json',{'Parent':'SFX_Attn_Moderate','Layers':[{'Files':[f'Sounds/HytaleBuddy/Traktor/{f}.ogg']}],'Volume':vol})
# ---------------------------------------------------------------- Spieldaten
out('manifest.json',{'Group':'HytaleBuddy','Name':'Traktor','Version':VER,'Description':'Ein grüner Traktor zum Fahren.','Authors':[{'Name':'Hytale-Buddy'}],'ServerVersion':'^0.8.0','IncludesAssetPack':True})
A=lambda n,snd=None,**k:{'Animations':[{'Animation':f'{D}/Animations/{n}.blockyanim','BlendingDuration':.15,**({'SoundEventId':snd} if snd else {}),**k}]}
S={}
for k in 'Idle Crouch Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle'.split(): S[k]=A('Stand')
S['Death']=A('Stand',Looping=False)
for k in 'Walk CrouchWalk Swim FluidWalk Fly'.split(): S[k]=A('Langsam')
for k in 'WalkBackward RunBackward CrouchWalkBackward SwimBackward FluidWalkBackward FlyBackward'.split(): S[k]=A('Rueckwaerts')
S['Run']=A('Fahren','SFX_Traktor_Fahren'); S['Sprint']=A('Vollgas','SFX_Traktor_Vollgas')
for k in 'Jump JumpWalk JumpRun JumpFar Fall FallFar FluidRun SwimFast SwimJump FlyFast'.split(): S[k]=A('Fahren')
P=lambda x,y,z:{'X':x,'Y':y,'Z':z}
out('Server/Models/HytaleBuddy/Traktor.json',{'Model':f'{D}/Model.blockymodel','Texture':f'{D}/Texture.png','EyeHeight':1.8,'MinScale':1,'MaxScale':1,
  'HitBox':{'Min':P(-.8,0,-.8),'Max':P(.8,2,.8)},'AnimationSets':S,'Light':{'Radius':4,'Color':'#ffe9b0'}})
out('Server/Entity/MovementConfig/Traktor_Fahren.json',{'Parent':'Mount','BaseSpeed':7,'ForwardRunSpeedMultiplier':1.0,'ForwardSprintSpeedMultiplier':1.5,'BackwardRunSpeedMultiplier':.5,'Fly':'Disabled'})
out('Server/NPC/Roles/HytaleBuddy/Traktor.json',{'Type':'Generic','Appearance':'Traktor','MaxHealth':80,'KnockbackScale':0,'BreathesInWater':True,
  'DefaultPlayerAttitude':'Neutral','DefaultNPCAttitude':'Ignore','StartState':'Idle','MotionControllerList':[{'Type':'Walk'}],
  'Instructions':[{'Sensor':{'Type':'State','State':'Idle'},'BodyMotion':{'Type':'Nothing'}}],
  'InteractionInstruction':{'Instructions':[
    {'Continue':True,'Sensor':{'Type':'Any'},'Actions':[{'Type':'SetInteractable','Interactable':True,'Hint':'server.interactionHints.traktor'}]},
    {'Sensor':{'Type':'HasInteracted'},'Actions':[{'Type':'PlaySound','SoundEventId':'SFX_Traktor_Start'},{'Type':'Mount','AnchorNodeName':'Mount-Attachment','MovementConfig':'Traktor_Fahren'}]}]},
  'NameTranslationKey':'server.npcRoles.Traktor.name'})
out('Server/Item/Interactions/HytaleBuddy/Traktor_Hinstellen.json',{'Type':'SpawnNPC','EntityId':'Traktor','SpawnOffset':P(0,.5,0),'AlternateSpawnMaxSearchDistance':4,'RequireFullCubeClearance':False,'RunTime':.3,'Effects':{'WorldSoundEventId':'SFX_Traktor_Start'}})
out('Server/Item/RootInteractions/HytaleBuddy/Root_Traktor_Hinstellen.json',{'RequireNewClick':True,'Cooldown':{'Id':'Traktor_Hinstellen','Cooldown':2},'Interactions':['Traktor_Hinstellen']})
out('Server/Item/Items/HytaleBuddy/Vehicle_Traktor.json',{'TranslationProperties':{'Name':'server.items.Vehicle_Traktor.name','Description':'server.items.Vehicle_Traktor.description'},
  'Categories':['Items.Tools'],'Quality':'Epic','ItemLevel':50,'MaxStack':1,'PlayerAnimationsId':'Item','Model':f'{I_}/Traktor_Item.blockymodel','Texture':f'{I_}/Traktor_Item_Texture.png',
  'Icon':'Icons/ItemsGenerated/Vehicle_Traktor.png','Interactions':{'Secondary':'Root_Traktor_Hinstellen'},
  'Recipe':{'TimeSeconds':5,'KnowledgeRequired':False,'Input':[{'ItemId':'Ingredient_Bar_Iron','Quantity':15}],'BenchRequirement':[{'Type':'Crafting','Id':'Workbench','Categories':['Workbench_Survival']}]}})
for l,nm,ds,h in(('en-US','Tractor','Right click the ground to park a tractor there. You can use this again and again.','Press [{key}] to drive'),
                 ('de-DE','Traktor','Rechtsklick auf den Boden stellt einen Traktor hin. Kann immer wieder benutzt werden.','[{key}] drücken zum Einsteigen')):
    out(f'Server/Languages/{l}/server.lang',f'items.Vehicle_Traktor.name = {nm}\nitems.Vehicle_Traktor.description = {ds}\nnpcRoles.Traktor.name = {nm}\ninteractionHints.traktor = {h}\n')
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
ic=render(car,900,900,3.1,35,24,0,85); ic=ic.crop(ic.getbbox()); s=max(ic.size); c=Image.new('RGBA',(s,s)); c.paste(ic,((s-ic.width)//2,(s-ic.height)//2))
png('Common/Icons/ItemsGenerated/Vehicle_Traktor.png',c.resize((60,60),Image.LANCZOS).crop((-2,-2,62,62)))
HIMMEL=(150,198,226,255)
def bild(*a): im=render(*a); return Image.alpha_composite(Image.new('RGBA',im.size,HIMMEL),im).convert('RGB')
bild(car,1000,700,2.75,35,18,0,85).save(f'{MOD}/vorschau.png')
# Pruefbild mit Fahrer-Attrappe nach den Massen der Reithaltung: Sitz +0, Fuesse -33, Knie +-35 breit und +39 vorn, Augen +57
SK=(150,120,96);SH=(70,110,190);y0,z0=SEAT_TOP,SZ
dr=[box('t',-14,14,y0+4,y0+36,z0-8,z0+8,SH),box('h',-16,16,y0+38,y0+72,z0-15,z0+15,SK)]+[q for s in(1,-1) for q in(box('th',min(s*8,s*32),max(s*8,s*32),y0-4,y0+8,z0+2,z0+36,DARK),box('c',min(s*24,s*35),max(s*24,s*35),y0-32,y0+2,z0+26,z0+38,DARK),box('a',min(s*12,s*20),max(s*12,s*20),y0+18,y0+26,z0,z0+36,SK))]
TX=atlas; tafel=Image.new('RGB',(2000,1400))
for i,(yaw,pit) in enumerate(((35,18),(215,22),(90,4),(0,5))): tafel.paste(bild(car,1000,700,2.75,yaw,pit,0,85,dr),((i%2)*1000,(i//2)*700))
tafel.save(f'{B}/pruefbild.png')
print('Knoten',nid[0],'Atlas',used,AH2,'Pruefbild',f'{B}/pruefbild.png')
