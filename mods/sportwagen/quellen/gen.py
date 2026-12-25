"""Erzeugt die Mod "Sportwagen" (Modell, Textur, Animationen, Klang, Spieldaten) und die ZIP-Datei.
Modellraum: Y oben, vorne = +Z, 64 Einheiten = 1 Block, Ursprung am Boden unter der Fahrzeugmitte."""
import json,os,math,subprocess,shutil,wave,zipfile,random
import numpy as np
from PIL import Image,ImageDraw
B='/home/user/build'; R=f'{B}/Sportwagen'; VER='1.0.0'; shutil.rmtree(R,ignore_errors=True); os.makedirs(B,exist_ok=True)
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
RED=(214,20,28);DARK=(38,40,48);TIRE=(28,28,32);RIM=(206,212,222);SEAT=(58,60,72);BLACK=(20,20,24)
WHITE=(255,250,225);TAIL=(255,40,40);CHROME=(188,196,208);STRIPE=(244,244,248);FIRE=(255,150,40);AMBER=(255,170,40)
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
    if style=='stripe' and face=='top':
        c=abs(xx-(w-1)/2); a[(c>3)&(c<11)]=(*STRIPE,255)
    if style=='seat' and face in('top','front','back'): f=np.where((xx if face!='top' else xx)%8==0,f*.78,f)
    if style=='grille' and face in('front','back','left','right'): f=np.where(yy%4<2,f*.6,f*1.5)
    if style=='tire' and face in('top','bottom','front','back'): f=np.where((xx+yy)%6<2,f*.7,f)
    a[...,:3]*=f[...,None]
    if style=='glass':
        a[...]=0
        d=(xx+yy*1.4)
        if face in('front','back'):
            m=((d%46)<5)|((d%46>8)&(d%46<10)); a[m]=(205,236,250,255); a[(e<3)]=(*BLACK,255)
        else: a[...]=(*BLACK,255)
    if style=='dash' and face=='back':
        for cx,rad in((w/2-13,8),(w/2+13,8)):
            q=np.hypot(xx-cx,yy-h/2+.5); a[q<rad]=(235,238,245,255); a[q<rad-2]=(24,26,34,255)
            a[(abs(yy-h/2+.5)<1)&(xx>=cx)&(xx<cx+rad-2)]=(255,70,40,255)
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
D='NPC/HytaleBuddy/Sportwagen'
out(f'Common/{D}/Model.blockymodel',{'nodes':[car],'format':'character','lod':'auto'})
used=shelf[1]+shelf[2]; AH2=next(h for h in(256,512,1024) if h>=used); T=Image.fromarray(atlas[:AH2]); png(f'Common/{D}/Texture.png',T)
# kleines Spielzeugauto fuer die Hand: gleiche Form, verkleinert (stretch laesst die Textur unveraendert)
def shrink(n,k):
    n=json.loads(json.dumps(n))
    def w(m):
        for a in'xyz': m['position'][a]=round(m['position'][a]*k,4); m['shape']['stretch'][a]=round(k,4)
        m['children']=[w(c) for c in m['children'] if c['name']!='Mount-Attachment']; return m
    return w(n)
I_='Items/Vehicles/HytaleBuddy'
toy=shrink(car,.12); toy['position']['y']=-2
hold=node('R-Attachment',(0,0,0),kids=[node('Handle',(0,0,0),kids=[toy])])
out(f'Common/{I_}/Sportwagen_Item.blockymodel',{'nodes':[hold],'format':'prop','lod':'auto'})
png(f'Common/{I_}/Sportwagen_Item_Texture.png',T)
# ---------------------------------------------------------------- Animationen (60 Bilder pro Sekunde)
def anim(name,dur,rev,bob,back=False):
    N={}
    if rev:
        st=rev//4; keys=[]
        for i in range(dur//st+1):
            a=math.radians(90*i*(-1 if back else 1))/2; keys.append({'time':i*st,'delta':{'x':round(math.sin(a),5),'y':0,'z':0,'w':round(math.cos(a),5)},'interpolationType':'linear'})
        for w in('FL','FR','RL','RR'): N['Wheel-'+w]={'position':[],'orientation':keys,'shapeStretch':[],'shapeVisible':[],'shapeUvOffset':[]}
    if bob: N['Body']={'position':[{'time':t,'delta':V(0,bob*math.sin(2*math.pi*t*3/dur),0),'interpolationType':'smooth'} for t in range(0,dur+1,dur//12)],'orientation':[],'shapeStretch':[],'shapeVisible':[],'shapeUvOffset':[]}
    out(f'Common/{D}/Animations/{name}.blockyanim',{'formatVersion':1,'duration':dur,'holdLastKeyframe':False,'nodeAnimations':N})
anim('Stand',60,0,0); anim('Langsam',60,60,.2); anim('Rueckwaerts',60,60,.2,True); anim('Fahren',60,20,.35); anim('Vollgas',60,12,.5)
# ---------------------------------------------------------------- Klang
def snd(name,x):
    x=x/np.abs(x).max()*.8
    with wave.open(f'{B}/t.wav','wb') as w: w.setparams((1,2,44100,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes())
    p=f'{R}/Common/Sounds/HytaleBuddy/Sportwagen/{name}.ogg'; os.makedirs(os.path.dirname(p),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{B}/t.wav','-ac','1','-c:a','libvorbis','-q:a','5','-map_metadata','-1',p],check=True)
rng=np.random.default_rng(2)
def motor(f):
    ph=2*np.pi*np.cumsum(f)/44100; x=sum(np.sin(k*ph+k*k)/k**.8 for k in(1,2,3,4,6,8)); x=np.tanh(1.3*x*(1+.35*np.sin(ph/2)))
    n=np.convolve(rng.normal(size=f.size),np.ones(24)/24,'same'); return x+.5*n
def rev(T,pts,fade=.25):
    t=np.arange(int(T*44100))/44100; f=np.interp(t,*zip(*pts)); g=np.minimum(1,t/.04)*np.minimum(1,(T-t)/fade); return motor(f)*g
snd('Motor_Start',rev(1.7,[(0,45),(.25,60),(.55,150),(.8,95),(1.1,175),(1.7,70)],.6))
snd('Motor_Fahren',rev(1.12,[(0,92),(.56,97),(1.12,92)],.12)); snd('Motor_Vollgas',rev(1.12,[(0,150),(.56,160),(1.12,150)],.12))
for sid,f,par,vol in(('SFX_Sportwagen_Start','Motor_Start','SFX_Attn_Moderate',-4),('SFX_Sportwagen_Fahren','Motor_Fahren','SFX_Attn_Moderate',-14),('SFX_Sportwagen_Vollgas','Motor_Vollgas','SFX_Attn_Moderate',-12)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/{sid}.json',{'Parent':par,'Layers':[{'Files':[f'Sounds/HytaleBuddy/Sportwagen/{f}.ogg']}],'Volume':vol})
# ---------------------------------------------------------------- Spieldaten
out('manifest.json',{'Group':'HytaleBuddy','Name':'Sportwagen','Version':VER,'Description':'Ein roter Sportwagen zum Fahren.','Authors':[{'Name':'Hytale-Buddy'}],'ServerVersion':'^0.8.0','IncludesAssetPack':True})
A=lambda n,snd=None,**k:{'Animations':[{'Animation':f'{D}/Animations/{n}.blockyanim','BlendingDuration':.15,**({'SoundEventId':snd} if snd else {}),**k}]}
S={}
for k in 'Idle Crouch Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle'.split(): S[k]=A('Stand')
S['Death']=A('Stand',Looping=False)
for k in 'Walk CrouchWalk Swim FluidWalk Fly'.split(): S[k]=A('Langsam')
for k in 'WalkBackward RunBackward CrouchWalkBackward SwimBackward FluidWalkBackward FlyBackward'.split(): S[k]=A('Rueckwaerts')
S['Run']=A('Fahren','SFX_Sportwagen_Fahren'); S['Sprint']=A('Vollgas','SFX_Sportwagen_Vollgas')
for k in 'Jump JumpWalk JumpRun JumpFar Fall FallFar FluidRun SwimFast SwimJump FlyFast'.split(): S[k]=A('Fahren')
P=lambda x,y,z:{'X':x,'Y':y,'Z':z}
out('Server/Models/HytaleBuddy/Sportwagen.json',{'Model':f'{D}/Model.blockymodel','Texture':f'{D}/Texture.png','EyeHeight':1.2,'MinScale':1,'MaxScale':1,
  'HitBox':{'Min':P(-.8,0,-.8),'Max':P(.8,1.3,.8)},'AnimationSets':S,'Light':{'Radius':4,'Color':'#ffe9b0'}})
out('Server/Entity/MovementConfig/Sportwagen_Fahren.json',{'Parent':'Mount','BaseSpeed':14,'ForwardRunSpeedMultiplier':1.0,'ForwardSprintSpeedMultiplier':1.7,'BackwardRunSpeedMultiplier':.5,'Fly':'Disabled'})
out('Server/NPC/Roles/HytaleBuddy/Sportwagen.json',{'Type':'Generic','Appearance':'Sportwagen','MaxHealth':60,'KnockbackScale':0,'BreathesInWater':True,
  'DefaultPlayerAttitude':'Neutral','DefaultNPCAttitude':'Ignore','StartState':'Idle','MotionControllerList':[{'Type':'Walk'}],
  'Instructions':[{'Sensor':{'Type':'State','State':'Idle'},'BodyMotion':{'Type':'Nothing'}}],
  'InteractionInstruction':{'Instructions':[
    {'Continue':True,'Sensor':{'Type':'Any'},'Actions':[{'Type':'SetInteractable','Interactable':True,'Hint':'server.interactionHints.sportwagen'}]},
    {'Sensor':{'Type':'HasInteracted'},'Actions':[{'Type':'PlaySound','SoundEventId':'SFX_Sportwagen_Start'},{'Type':'Mount','AnchorNodeName':'Mount-Attachment','MovementConfig':'Sportwagen_Fahren'}]}]},
  'NameTranslationKey':'server.npcRoles.Sportwagen.name'})
out('Server/Item/Interactions/HytaleBuddy/Sportwagen_Hinstellen.json',{'Type':'SpawnNPC','EntityId':'Sportwagen','SpawnOffset':P(0,.5,0),'AlternateSpawnMaxSearchDistance':4,'RequireFullCubeClearance':False,'RunTime':.3,'Effects':{'WorldSoundEventId':'SFX_Sportwagen_Start'}})
out('Server/Item/RootInteractions/HytaleBuddy/Root_Sportwagen_Hinstellen.json',{'RequireNewClick':True,'Cooldown':{'Id':'Sportwagen_Hinstellen','Cooldown':2},'Interactions':['Sportwagen_Hinstellen']})
out('Server/Item/Items/HytaleBuddy/Vehicle_Sportwagen.json',{'TranslationProperties':{'Name':'server.items.Vehicle_Sportwagen.name','Description':'server.items.Vehicle_Sportwagen.description'},
  'Categories':['Items.Tools'],'Quality':'Epic','ItemLevel':50,'MaxStack':1,'PlayerAnimationsId':'Item','Model':f'{I_}/Sportwagen_Item.blockymodel','Texture':f'{I_}/Sportwagen_Item_Texture.png',
  'Icon':'Icons/ItemsGenerated/Vehicle_Sportwagen.png','Interactions':{'Secondary':'Root_Sportwagen_Hinstellen'},
  'Recipe':{'TimeSeconds':5,'KnowledgeRequired':False,'Input':[{'ItemId':'Ingredient_Bar_Iron','Quantity':20}],'BenchRequirement':[{'Type':'Crafting','Id':'Workbench','Categories':['Workbench_Survival']}]}})
for l,nm,ds,h in(('en-US','Sports Car','Right click the ground to park a sports car there. You can use this again and again.','Press [{key}] to drive'),
                 ('de-DE','Sportwagen','Rechtsklick auf den Boden stellt einen Sportwagen hin. Kann immer wieder benutzt werden.','[{key}] drücken zum Einsteigen')):
    out(f'Server/Languages/{l}/server.lang',f'items.Vehicle_Sportwagen.name = {nm}\nitems.Vehicle_Sportwagen.description = {ds}\nnpcRoles.Sportwagen.name = {nm}\ninteractionHints.sportwagen = {h}\n')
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
ic=render(car,900,900,3.1,35,28,0,28); ic=ic.crop(ic.getbbox()); s=max(ic.size); c=Image.new('RGBA',(s,s)); c.paste(ic,((s-ic.width)//2,(s-ic.height)//2))
png('Common/Icons/ItemsGenerated/Vehicle_Sportwagen.png',c.resize((60,60),Image.LANCZOS).crop((-2,-2,62,62))); c.resize((256,256)).save(f'{B}/icon.png')
SK=(150,120,96);SH=(70,110,190)
# Fahrer-Attrappe nach den Massen der Reithaltung: Sitz +0, Fuesse -33, Knie +-35 breit und +39 vorn, Augen +57
y0,z0=SEAT_TOP,-8
save=shelf[:]; G=atlas
dr=[box('t',-14,14,y0+4,y0+36,z0-8,z0+8,SH),box('h',-16,16,y0+38,y0+72,z0-15,z0+15,SK)]+[q for s in(1,-1) for q in(box('th',min(s*8,s*32),max(s*8,s*32),y0-4,y0+8,z0+2,z0+36,DARK),box('c',min(s*24,s*35),max(s*24,s*35),y0-32,y0+2,z0+26,z0+38,DARK),box('a',min(s*12,s*20),max(s*12,s*20),y0+18,y0+26,z0,z0+36,SK))]
TX=atlas
for nm,yaw,pit in(('vorn',35,22),('hinten',215,24),('seite',90,4),('oben',0,80)):
    im=render(car,1000,700,3.0,yaw,pit,0,40 if pit<60 else 0,dr if nm!='oben' else ()); bg=Image.new('RGBA',im.size,(120,170,120,255)); Image.alpha_composite(bg,im).convert('RGB').save(f'{B}/v_{nm}.png')
png_t=Image.new('RGB',(2000,1400)); [png_t.paste(Image.open(f'{B}/v_{n}.png'),((i%2)*1000,(i//2)*700)) for i,n in enumerate(('vorn','hinten','seite','oben'))]; png_t.save(f'{B}/vorschau.png')
bg=Image.new('RGBA',(1000,700),(134,176,120,255)); Image.alpha_composite(bg,render(car,1000,700,3.0,35,22,0,40)).convert('RGB').save(f'{B}/Sportwagen-Vorschau.png')
with zipfile.ZipFile(f'{B}/Sportwagen-{VER}.zip','w',zipfile.ZIP_DEFLATED) as z:
    for b_,_,fs in sorted(os.walk(R)):
        for f in sorted(fs): p=os.path.join(b_,f); z.write(p,os.path.relpath(p,R))
print('Knoten',nid[0],'Atlas',used,AH2)
