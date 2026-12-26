"""Erzeugt die Mod "Weapons" (Laser Blaster, Rainbow Laser und Water Cannon) in mods/laserblaster/inhalt und das Vorschaubild.
Aufruf: python3 mods/laserblaster/quellen/gen.py, danach pruefen.sh und werkzeuge/bauen.py. Braucht numpy, Pillow und ffmpeg.
Ordner und Name in manifest.json heissen weiter "Laserblaster", damit die Mod in bestehenden Welten angehakt bleibt.
Der Rainbow Laser steht in regenbogen.py, die Water Cannon in wasser.py; weitere Waffen kommen genauso als eigene Datei dazu."""
import json,os,math,subprocess,shutil,sys,tempfile,wave
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
VER='2.1.0'; HIER=os.path.dirname(os.path.abspath(__file__)); MOD=os.path.dirname(HIER)
R=MOD+'/inhalt'; shutil.rmtree(R,ignore_errors=True); TMP=tempfile.mkdtemp()
def out(p,o):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    if isinstance(o,str): open(p,'w',encoding='utf-8').write(o)
    else: json.dump(o,open(p,'w',encoding='utf-8'),indent=2,ensure_ascii=False)
def png(p,im):
    p=f'{R}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p)
V=lambda x,y,z:{'x':x,'y':y,'z':z}
Q={'x':0,'y':0,'z':0,'w':1}
# ---- texture: six 64x64 colour fields in a 192x128 sheet
FIELD={'dark':(0,0),'light':(64,0),'red':(128,0),'grip':(0,64),'cyan':(64,64),'orange':(128,64)}
COL={'dark':(44,48,62),'light':(214,220,232),'red':(255,38,48),'grip':(26,26,32),'cyan':(70,235,255),'orange':(255,140,26)}
tex=Image.new('RGBA',(192,128)); d=ImageDraw.Draw(tex)
for k,(ox,oy) in FIELD.items():
    c=COL[k]
    for y in range(64):
        for x in range(64):
            f=1.0
            if k in('dark','light','grip','orange'):
                f=1.07-0.03*(y%8)/2
                if y%16==0 or x%21==20: f=.84
            else: f=1.0 if (x+y)%7 else 1.12
            tex.putpixel((ox+x,oy+y),tuple(min(255,int(v*f)) for v in c)+(255,))
n=[0]
def node(name,pos,size,field,glow=False,rot=Q,kids=None):
    n[0]+=1
    ox,oy=FIELD.get(field,(0,0))
    s={'type':'box' if size else 'none','offset':V(0,0,0),'stretch':V(1,1,1),'settings':{'isPiece':False},'visible':True,'doubleSided':False,
       'shadingMode':'fullbright' if glow else 'flat','unwrapMode':'custom','textureLayout':{}}
    if size:
        s['settings']['size']=V(*size)
        s['textureLayout']={f:{'offset':{'x':ox,'y':oy},'mirror':{'x':False,'y':False},'angle':0} for f in('top','bottom','front','back','left','right')}
    r={'id':str(n[0]),'name':name,'position':V(*pos),'orientation':dict(rot),'shape':s}
    if kids: r['children']=kids
    return r
a=math.radians(18)/1; tilt={'x':round(math.sin(a/2),4),'y':0,'z':0,'w':round(math.cos(a/2),4)}
P=[('Grip',(0,-3,0),(5,14,6),'grip',0,tilt),('Body',(0,7,8),(9,10,30),'light',0,Q),('Under',(0,2,14),(7,3,18),'dark',0,Q),
('Stock',(0,6,-12),(6,8,12),'dark',0,Q),('StockPad',(0,5,-19),(7,11,3),'orange',0,Q),
('Barrel',(0,8,34),(5,5,24),'dark',0,Q),('Ring1',(0,8,26),(8,8,3),'red',1,Q),('Ring2',(0,8,33),(8,8,3),'red',1,Q),('Ring3',(0,8,40),(8,8,3),'red',1,Q),
('Muzzle',(0,8,47),(7,7,4),'orange',0,Q),('Lens',(0,8,49.5),(4,4,2),'red',1,Q),
('CellL',(5,7,8),(2,5,16),'cyan',1,Q),('CellR',(-5,7,8),(2,5,16),'cyan',1,Q),
('Scope',(0,15,8),(4,4,14),'dark',0,Q),('ScopeFoot',(0,12.5,8),(2,2,6),'dark',0,Q),('ScopeGlass',(0,15,15.5),(3,3,1),'cyan',1,Q)]
gun=[node(k,p,s,f,bool(g),r) for k,p,s,f,g,r in P]
out('Common/Items/Weapons/Laserblaster/Laserblaster.blockymodel',{'nodes':[node('R-Attachment',(0,0,0),None,'',kids=[node('Handle',(0,0,0),None,'',kids=gun)])],'format':'prop','lod':'auto'})
png('Common/Items/Weapons/Laserblaster/Laserblaster_Texture.png',tex)
for nm,core in(('Laser_Rot','red'),('Laser_Super','cyan')):
    k=1 if nm=='Laser_Rot' else 2.2
    n[0]=0
    out(f'Common/Items/Projectiles/Laserblaster/{nm}.blockymodel',{'nodes':[node('Handle',(0,0,0),None,'',kids=[
      node('Strahl',(0,0,0),(round(3*k),round(3*k),44),core,True)])],'format':'prop','lod':'off'})
png('Common/Items/Projectiles/Laserblaster/Laser_Texture.png',tex)
# ---- icon: side view of the same boxes
S=8; W=78*S; im=Image.new('RGBA',(W,W)); glow=Image.new('RGBA',(W,W)); D=ImageDraw.Draw(im); G=ImageDraw.Draw(glow)
for k,p,s,f,g,r in sorted(P,key=lambda t:(t[0].startswith('Cell'),t[4])):
    ang=math.radians(18) if k=='Grip' else 0
    pts=[]
    for sz,sy in((-1,-1),(1,-1),(1,1),(-1,1)):
        z,y=sz*s[2]/2,sy*s[1]/2
        z,y=z*math.cos(ang)+y*math.sin(ang)*-1*-1*0-y*math.sin(ang)*1,y*math.cos(ang)+z*math.sin(ang)
        z+=p[2]-15; y+=p[1]-5
        t=math.radians(38); z,y=z*math.cos(t)-y*math.sin(t),z*math.sin(t)+y*math.cos(t)
        pts.append(((39+z)*S*1.0,(39-y)*S*1.0))
    D.polygon(pts,fill=COL[f]+(255,),outline=(12,12,18,255),width=S)
    if g: G.polygon(pts,fill=COL[f]+(255,))
glow=glow.filter(ImageFilter.GaussianBlur(3*S)); icon=Image.alpha_composite(glow,im)
png('Common/Icons/ItemsGenerated/Weapon_Laserblaster.png',icon.resize((64,64),Image.LANCZOS))
# ---- sounds
def snd(name,x):
    x=x/np.abs(x).max()*.8; w=wave.open(TMP+'/t.wav','wb'); w.setparams((1,2,44100,0,'NONE','')); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
    p=f'{R}/Common/Sounds/Weapons/Laserblaster/{name}.ogg'; os.makedirs(os.path.dirname(p),exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',TMP+'/t.wav','-ac','1','-c:a','libvorbis','-q:a','5','-map_metadata','-1',p],check=True)
def sweep(f0,f1,T,k,dec):
    t=np.arange(int(T*44100))/44100; f=f1+(f0-f1)*np.exp(-t*k); ph=2*np.pi*np.cumsum(f)/44100
    return (np.sin(ph)+.35*np.sign(np.sin(ph))+.2*np.sin(2*ph))*np.exp(-t*dec)*np.minimum(1,t*400)*np.minimum(1,(T-t)*100)
snd('Laser_Schuss',sweep(2600,240,.28,16,11))
rng=np.random.default_rng(1); b=sweep(1500,55,.9,6,3.5); snd('Laser_Super',b+.25*rng.normal(size=b.size)*np.exp(-np.arange(b.size)/44100*9))
for sid,f,par in(('SFX_Laserblaster_Schuss','Laser_Schuss','SFX_Attn_Moderate'),('SFX_Laserblaster_Super','Laser_Super','SFX_Attn_Loud')):
    out(f'Server/Audio/SoundEvents/SFX/Weapons/Laserblaster/{sid}.json',{'Parent':par,'Layers':[{'Files':[f'Sounds/Weapons/Laserblaster/{f}.ogg'],'RandomSettings':{'MinPitch':-1,'MaxPitch':1}}],'Volume':-3})
# ---- game data
out('manifest.json',{'Group':'HytaleBuddy','Name':'Laserblaster','Version':VER,'Description':'Powerful weapons: the Laser Blaster, the Rainbow Laser and the Water Cannon.','Authors':[{'Name':'Hytale-Buddy'}],'ServerVersion':'^0.8.0','IncludesAssetPack':True})
for mid,m,col in(('Laserblaster_Laser_Rot','Laser_Rot','#ff3040'),('Laserblaster_Laser_Super','Laser_Super','#46ebff')):
    h=.1 if m=='Laser_Rot' else .2
    out(f'Server/Models/Projectiles/Laserblaster/{mid}.json',{'Model':f'Items/Projectiles/Laserblaster/{m}.blockymodel','Texture':'Items/Projectiles/Laserblaster/Laser_Texture.png',
      'HitBox':{'Min':{'X':-h,'Y':-h,'Z':-h},'Max':{'X':h,'Y':h,'Z':h}},'MinScale':1,'MaxScale':1,'Light':{'Radius':3,'Color':col}})
rm={'Type':'RemoveEntity','Entity':'User'}
phys={'Type':'Standard','Gravity':0,'TerminalVelocityAir':120,'TerminalVelocityWater':120,'RotationMode':'Velocity','Bounciness':0.0,'SticksVertically':False,'ComputeYaw':True,'ComputePitch':True}
# Versatz im Blick des Spielers: x rechts, y oben, z nach HINTEN (vorne ist minus)
def cfg(i,model,snd_,force,hit,miss):
    out(f'Server/ProjectileConfigs/Laserblaster/{i}.json',{'Model':model,'Physics':phys,'LaunchForce':force,'SpawnOffset':{'X':0.2,'Y':-0.2,'Z':-0.8},
     'LaunchLocalSoundEventId':snd_,'LaunchWorldSoundEventId':snd_,'Interactions':{'ProjectileHit':{'Interactions':hit},'ProjectileMiss':{'Interactions':miss}}})
cfg('Projectile_Config_Laserblaster_Rot','Laserblaster_Laser_Rot','SFX_Laserblaster_Schuss',120,['Laserblaster_Schaden','Laserblaster_Strahl_Weg'],['Laserblaster_Strahl_Weg'])
cfg('Projectile_Config_Laserblaster_Super','Laserblaster_Laser_Super','SFX_Laserblaster_Super',90,['Laserblaster_Explosion','Laserblaster_Strahl_Weg'],['Laserblaster_Explosion','Laserblaster_Strahl_Weg'])
I='Server/Item/Interactions/Laserblaster/'
out(I+'Laserblaster_Strahl_Weg.json',rm)
out(I+'Laserblaster_Schaden.json',{'Type':'DamageEntity','DamageCalculator':{'BaseDamage':{'Projectile':40}},'DamageEffects':{'Knockback':{'Type':'Directional','Force':3,'RelativeZ':-3,'VelocityY':2},'WorldParticles':[{'SystemId':'Impact_Critical','Scale':1}]}})
out(I+'Laserblaster_Explosion.json',{'Type':'Explode','Config':{'DamageEntities':True,'DamageBlocks':False,'DetonateExplosiveBlocks':False,'EntityDamageRadius':5,'EntityDamage':150,'EntityDamageFalloff':0.5,'Knockback':{'Type':'Point','Force':12,'VelocityY':6},'Particles':[{'SystemId':'Explosion_Medium','Scale':1}]}})
for i,c,t in(('Laserblaster_Schiessen','Projectile_Config_Laserblaster_Rot',.15),('Laserblaster_Super_Schiessen','Projectile_Config_Laserblaster_Super',.4)):
    out(I+i+'.json',{'Type':'Projectile','Config':c,'Lifetime':3,'Effects':{'ItemAnimationId':'Shoot'},'Next':{'Type':'Simple','RunTime':t}})
RI='Server/Item/RootInteractions/Laserblaster/'
out(RI+'Root_Laserblaster_Schiessen.json',{'RequireNewClick':False,'Cooldown':{'Id':'Laserblaster_Schuss','Cooldown':0.2},'Interactions':['Laserblaster_Schiessen']})
out(RI+'Root_Laserblaster_Super.json',{'RequireNewClick':True,'Cooldown':{'Id':'Laserblaster_Super','Cooldown':3},'Interactions':['Laserblaster_Super_Schiessen']})
out('Server/Item/Items/Weapon/Laserblaster/Weapon_Laserblaster.json',{
 'TranslationProperties':{'Name':'server.items.Weapon_Laserblaster.name','Description':'server.items.Weapon_Laserblaster.description'},
 'Categories':['Items.Weapons'],'Quality':'Epic','ItemLevel':50,'MaxStack':1,'PlayerAnimationsId':'Rifle',
 'Model':'Items/Weapons/Laserblaster/Laserblaster.blockymodel','Texture':'Items/Weapons/Laserblaster/Laserblaster_Texture.png','Icon':'Icons/ItemsGenerated/Weapon_Laserblaster.png',
 'Light':{'Radius':2,'Color':'#ff3040'},'Tags':{'Type':['Weapon']},'Weapon':{},'ItemSoundSetId':'ISS_Weapons_Wood',
 'Interactions':{'Primary':'Root_Laserblaster_Schiessen','Secondary':'Root_Laserblaster_Super'},
 'Recipe':{'TimeSeconds':3,'KnowledgeRequired':False,'Input':[{'ItemId':'Ingredient_Bar_Iron','Quantity':10}],'BenchRequirement':[{'Type':'Crafting','Id':'Weapon_Bench','Categories':['Weapon_Sword']}]}})
TEXTE={'Weapon_Laserblaster':('Laser Blaster','Left click: laser. Right click: super beam with explosion.')}
import regenbogen,wasser
for waffe in(regenbogen,wasser): TEXTE.update(waffe.bauen(out,png,snd,R))
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
for l in('en-US','de-DE'): out(f'Server/Languages/{l}/server.lang',''.join(f'items.{k}.name = {n_}\nitems.{k}.description = {d_}\n' for k,(n_,d_) in TEXTE.items()))
wasser.vorschaubild(R,regenbogen.vorschaubild(R),MOD+'/vorschau.png'); shutil.rmtree(TMP)
