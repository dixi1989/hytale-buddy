"""Gemeinsame Bausteine für alle Fahrzeuge: Textur, Modell, Animationen, Klang, Spieldaten und Bilder. Aufgerufen von gen.py.
Jedes Fahrzeug beginnt mit neu(name) und ist danach mit seinem eigenen Texturblatt aktiv.
Modellraum: Y oben, vorne = +Z, 64 Einheiten = 1 Block, Ursprung am Boden unter der Fahrzeugmitte."""
import json,os,math,subprocess,wave,random,tempfile
import numpy as np
from PIL import Image
MOD=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R=f'{MOD}/inhalt'; B=tempfile.mkdtemp(prefix='fahrzeuge-')
def out(p,o):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p,'w',encoding='utf-8') as f:
        if isinstance(o,str): f.write(o)
        else: json.dump(o,f,indent=2,ensure_ascii=False)
def png(p,im):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p)
V=lambda x,y,z:{'x':round(x,4),'y':round(y,4),'z':round(z,4)}
def rotx(deg): a=math.radians(deg)/2; return {'x':round(math.sin(a),5),'y':0,'z':0,'w':round(math.cos(a),5)}
def rotz(deg): q=rotx(deg); return {**q,'x':0,'z':q['x']}
Q=rotx(0)
# ---------------------------------------------------------------- Textur-Atlas
AW,AH=1024,1024
atlas=None; shelf=[0,0,0]; cache={}; nid=[0]; NAME=''; TEXTE={}
def neu(name):
    global atlas,NAME
    NAME=name; atlas=np.zeros((AH,AW,4),np.uint8); shelf[:]=[0,0,0]; cache.clear(); nid[0]=0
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
        c=abs(xx-(w-1)/2); a[(c>3)&(c<11)]=(244,244,248,255)
    if style=='seat' and face in('top','front','back'): f=np.where((xx if face!='top' else xx)%8==0,f*.78,f)
    if style=='grille' and face in('front','back','left','right'): f=np.where(yy%4<2,f*.6,f*1.5)
    if style=='tire' and face in('top','bottom','front','back'): f=np.where((xx+yy)%6<2,f*.7,f)
    a[...,:3]*=f[...,None]
    if style=='glass':
        a[...]=0
        d=(xx+yy*1.4)
        if face in('front','back'):
            m=((d%46)<5)|((d%46>8)&(d%46<10)); a[m]=(205,236,250,255); a[(e<3)]=(20,20,24,255)
        else: a[...]=(20,20,24,255)
    if style=='dash' and face=='back':
        ab,rad,my=(10,7,12) if NAME=='Traktor' else (13,8,h/2-.5)
        for cx in(w/2-ab,w/2+ab):
            q=np.hypot(xx-cx,yy-my); a[q<rad]=(235,238,245,255); a[q<rad-2]=(24,26,34,255)
            a[(abs(yy-my)<1)&(xx>=cx)&(xx<cx+rad-2)]=(255,70,40,255)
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
# ---------------------------------------------------------------- Dateien
def shrink(n,k): # stretch laesst die Textur unveraendert
    n=json.loads(json.dumps(n))
    def w(m):
        for a in'xyz': m['position'][a]=round(m['position'][a]*k,4); m['shape']['stretch'][a]=round(k,4)
        m['children']=[w(c) for c in m['children'] if c['name']!='Mount-Attachment']; return m
    return w(n)
I_='Items/Vehicles/HytaleBuddy'
def modell(root,klein): # klein: Massstab des Spielzeugs in der Hand
    d=f'Common/NPC/HytaleBuddy/{NAME}'; out(f'{d}/Model.blockymodel',{'nodes':[root],'format':'character','lod':'auto'})
    used=shelf[1]+shelf[2]; T=Image.fromarray(atlas[:next(h for h in(256,512,1024) if h>=used)]); png(f'{d}/Texture.png',T)
    toy=shrink(root,klein); toy['position']['y']=-2
    hold=node('R-Attachment',(0,0,0),kids=[node('Handle',(0,0,0),kids=[toy])])
    out(f'Common/{I_}/{NAME}_Item.blockymodel',{'nodes':[hold],'format':'prop','lod':'auto'}); png(f'Common/{I_}/{NAME}_Item_Texture.png',T)
def geschoss(name,root): # eigenes Modell fuer Geschosse, mit der Textur des Fahrzeugs
    d=f'Common/Items/Projectiles/HytaleBuddy_{NAME}'; out(f'{d}/{name}.blockymodel',{'nodes':[root],'format':'prop','lod':'off'})
    png(f'{d}/Textur.png',Image.fromarray(atlas[:next(h for h in(256,512,1024) if h>=shelf[1]+shelf[2])]))
def spur(**k): return {'position':[],'orientation':[],'shapeStretch':[],'shapeVisible':[],'shapeUvOffset':[],**k}
def anim(name,dur,N): out(f'Common/NPC/HytaleBuddy/{NAME}/Animations/{name}.blockyanim',{'formatVersion':1,'duration':dur,'holdLastKeyframe':False,'nodeAnimations':N})
def dreh(dur,rev,back=False): # rev: Bilder je Umdrehung; ab der zweiten Umdrehung mit umgekehrtem Vorzeichen, damit nichts zurueckspringt
    st=rev//4; assert rev%4==0 and dur%rev==0; s=-1 if back else 1
    return [{'time':i*st,'delta':rotx(90*(i%4)*s) if i%8<4 else {a:-v for a,v in rotx(90*(i%4)*s).items()},'interpolationType':'linear'} for i in range(dur//st+1)]
def snd(name,x):
    x=x/np.abs(x).max()*.8
    with wave.open(f'{B}/t.wav','wb') as w: w.setparams((1,2,44100,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes())
    p=f'{R}/Common/Sounds/HytaleBuddy/{NAME}/{name}.ogg'; os.makedirs(os.path.dirname(p),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{B}/t.wav','-ac','1','-c:a','libvorbis','-q:a','5','-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact',p],check=True)
P=lambda x,y,z:{'X':x,'Y':y,'Z':z}
def spieldaten(titel,artikel,eisen,leben,tempo,sprint,augen,box,laut): # laut: Lautstaerke von Start, Fahren, Vollgas; box: halbe Breite und Hoehe in Bloecken
    N,k=NAME,NAME.lower(); D=f'NPC/HytaleBuddy/{N}'
    for f,vol in zip(('Start','Fahren','Vollgas'),laut):
        out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_{N}_{f}.json',{'Parent':'SFX_Attn_Moderate','Layers':[{'Files':[f'Sounds/HytaleBuddy/{N}/Motor_{f}.ogg']}],'Volume':vol})
    A=lambda n,snd=None,**k:{'Animations':[{'Animation':f'{D}/Animations/{n}.blockyanim','BlendingDuration':.15,**({'SoundEventId':snd} if snd else {}),**k}]}
    S={}
    for z in 'Idle Crouch Alerted Hurt Spawn SwimIdle SwimFloat SwimSink FluidIdle FlyIdle'.split(): S[z]=A('Stand')
    S['Death']=A('Stand',Looping=False)
    for z in 'Walk CrouchWalk Swim FluidWalk Fly'.split(): S[z]=A('Langsam')
    for z in 'WalkBackward RunBackward CrouchWalkBackward SwimBackward FluidWalkBackward FlyBackward'.split(): S[z]=A('Rueckwaerts')
    S['Run']=A('Fahren',f'SFX_{N}_Fahren'); S['Sprint']=A('Vollgas',f'SFX_{N}_Vollgas')
    for z in 'Jump JumpWalk JumpRun JumpFar Fall FallFar FluidRun SwimFast SwimJump FlyFast'.split(): S[z]=A('Fahren')
    out(f'Server/Models/HytaleBuddy/{N}.json',{'Model':f'{D}/Model.blockymodel','Texture':f'{D}/Texture.png','EyeHeight':augen,'MinScale':1,'MaxScale':1,
      'HitBox':{'Min':P(-box[0],0,-box[0]),'Max':P(box[0],box[1],box[0])},'AnimationSets':S,'Light':{'Radius':4,'Color':'#ffe9b0'}})
    out(f'Server/Entity/MovementConfig/{N}_Fahren.json',{'Parent':'Mount','BaseSpeed':tempo,'ForwardRunSpeedMultiplier':1.0,'ForwardSprintSpeedMultiplier':sprint,'BackwardRunSpeedMultiplier':.5,'Fly':'Disabled'})
    out(f'Server/NPC/Roles/HytaleBuddy/{N}.json',{'Type':'Generic','Appearance':N,'MaxHealth':leben,'KnockbackScale':0,'BreathesInWater':True,
      'DefaultPlayerAttitude':'Neutral','DefaultNPCAttitude':'Ignore','StartState':'Idle','MotionControllerList':[{'Type':'Walk'}],
      'Instructions':[{'Sensor':{'Type':'State','State':'Idle'},'BodyMotion':{'Type':'Nothing'}}],
      'InteractionInstruction':{'Instructions':[
        {'Continue':True,'Sensor':{'Type':'Any'},'Actions':[{'Type':'SetInteractable','Interactable':True,'Hint':f'server.interactionHints.{k}'}]},
        {'Sensor':{'Type':'HasInteracted'},'Actions':[{'Type':'PlaySound','SoundEventId':f'SFX_{N}_Start'},{'Type':'Mount','AnchorNodeName':'Mount-Attachment','MovementConfig':f'{N}_Fahren'}]}]},
      'NameTranslationKey':f'server.npcRoles.{N}.name'})
    out(f'Server/Item/Interactions/HytaleBuddy/{N}_Hinstellen.json',{'Type':'SpawnNPC','EntityId':N,'SpawnOffset':P(0,.5,0),'AlternateSpawnMaxSearchDistance':4,'RequireFullCubeClearance':False,'RunTime':.3,'Effects':{'WorldSoundEventId':f'SFX_{N}_Start'}})
    out(f'Server/Item/RootInteractions/HytaleBuddy/Root_{N}_Hinstellen.json',{'RequireNewClick':True,'Cooldown':{'Id':f'{N}_Hinstellen','Cooldown':2},'Interactions':[f'{N}_Hinstellen']})
    out(f'Server/Item/Items/HytaleBuddy/Vehicle_{N}.json',{'TranslationProperties':{'Name':f'server.items.Vehicle_{N}.name','Description':f'server.items.Vehicle_{N}.description'},
      'Categories':['Items.Tools'],'Quality':'Epic','ItemLevel':50,'MaxStack':1,'PlayerAnimationsId':'Item','Model':f'{I_}/{N}_Item.blockymodel','Texture':f'{I_}/{N}_Item_Texture.png',
      'Icon':f'Icons/ItemsGenerated/Vehicle_{N}.png','Interactions':{'Secondary':f'Root_{N}_Hinstellen'},
      'Recipe':{'TimeSeconds':5,'KnowledgeRequired':False,'Input':[{'ItemId':'Ingredient_Bar_Iron','Quantity':eisen}],'BenchRequirement':[{'Type':'Crafting','Id':'Workbench','Categories':['Workbench_Survival']}]}})
    TEXTE.update({f'items.Vehicle_{N}.name':titel,f'items.Vehicle_{N}.description':f'Right click the ground to park {artikel} {titel.lower()} there. You can use this again and again.',
      f'npcRoles.{N}.name':titel,f'interactionHints.{k}':'Press [{key}] to drive'})
# ---------------------------------------------------------------- Vorschau und Symbol (einfacher Tiefenpuffer)
def qm(q):
    x,y,z,w=q['x'],q['y'],q['z'],q['w']; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def render(szene,W,H,scale,yaw,pitch,cx=0,cy=0):
    y,p=math.radians(yaw),math.radians(pitch)
    cam=np.array([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]])@np.array([[math.cos(y),0,-math.sin(y)],[0,1,0],[math.sin(y),0,math.cos(y)]])
    img=np.zeros((H,W,4),np.uint8); zb=np.full((H,W),-1e9)
    F={'top':((1,0,0),(0,0,1),(0,1,0)),'bottom':((1,0,0),(0,0,1),(0,-1,0)),'front':((1,0,0),(0,-1,0),(0,0,1)),'back':((-1,0,0),(0,-1,0),(0,0,-1)),'left':((0,0,-1),(0,-1,0),(1,0,0)),'right':((0,0,1),(0,-1,0),(-1,0,0))}
    def draw(n,M,t,TX):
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
        for c in n['children']: draw(c,M,t,TX)
    for n,TX in szene: draw(n,np.eye(3),np.zeros(3),TX)
    return Image.fromarray(img)
def symbol(root,neig,mitte): # mitte: Hoehe der Bildmitte
    ic=render([(root,atlas)],900,900,3.1,35,neig,0,mitte); ic=ic.crop(ic.getbbox()); s=max(ic.size); c=Image.new('RGBA',(s,s)); c.paste(ic,((s-ic.width)//2,(s-ic.height)//2))
    png(f'Common/Icons/ItemsGenerated/Vehicle_{NAME}.png',c.resize((60,60),Image.LANCZOS).crop((-2,-2,62,62)))
HIMMEL=(150,198,226,255)
def bild(*a): im=render(*a); return Image.alpha_composite(Image.new('RGBA',im.size,HIMMEL),im).convert('RGB')
