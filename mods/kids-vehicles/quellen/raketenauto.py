"""Das Raketenauto: ein Rennwagen mit zwei Raketenwerfern und Düse. Aufgerufen von gen.py.
Es funktioniert wie der Mech: Wer einsteigt, wird selbst zum Auto und feuert mit dem Gegenstand in der Hand."""
import fahrer
from baukasten import *
neu('RocketCar')
BLUE=(28,62,150);NIGHT=(20,30,66);ORANGE=(255,128,24);DARK=(42,45,56);BLACK=(20,20,24);TIRE=(28,28,32);STEEL=(150,158,172);SEAT=(66,68,80)
WHITE=(236,240,246);RED=(226,40,34);LAMP=(190,240,255);TAIL=(255,40,40);FIRE=(255,150,40);KERN=(255,232,130)
FZ,RZ=80,-74
def wheel(name,x,z,r,b): # r: halbe Hoehe, b: Breite
    s=1 if x>0 else -1; h=int(r*.83)
    k=[node(f'{name}-Tire{i}',(s*.12*i,0,0),(b,2*r,h),TIRE,'tire',rotx(45*i)) for i in range(4)]
    k+=[node(f'{name}-Rim{i}',(s*(b/2-.3+.15*i),0,0),(2,int(r*1.2),5),STEEL,'',rotx(45*i)) for i in range(4)]
    k.append(node(f'{name}-Hub',(s*(b/2+.8),0,0),(2,8,8),ORANGE)); return node(name,(x,r,z),kids=k)
SEAT_TOP,WX,WY=50,56,72 # WX, WY: Mitte der Werfer, dort starten auch die Raketen
def werfer(s):
    n='L' if s>0 else 'R'
    k=[node(f'Kasten-{n}',(0,0,0),(28,26,64),NIGHT),node(f'Deckel-{n}',(0,14,0),(24,2,56),BLUE),node(f'Streifen-{n}',(s*14.5,0,-4),(1,8,48),ORANGE),
       node(f'Rahmen-{n}',(0,0,33),(30,28,4),STEEL),node(f'Schacht-{n}',(0,0,35),(24,22,1),BLACK),node(f'Abgas-{n}',(0,0,-33),(20,18,2),BLACK,'grille')]
    for x in(-6,6):
        for y in(-5,5): k+=[node(f'Rakete-{n}{x}{y}',(x,y,34),(8,8,6),WHITE),node(f'Spitze-{n}{x}{y}',(x,y,38),(6,6,4),RED),node(f'Nase-{n}{x}{y}',(x,y,41),(3,3,3),RED)]
    return node(f'Werfer-{n}',(s*WX,WY,-14),kids=k)
body=[ box('Floor',-46,46,10,18,-46,54,DARK), box('Nose',-34,34,12,42,54,126,BLUE), box('Tail',-40,40,14,54,-116,-46,BLUE),
 node('Hood',(0,43,90),(66,8,76),BLUE,'stripe',rotx(8)), box('Scoop',-14,14,48,56,66,92,NIGHT), box('ScoopMouth',-11,11,49,54,91,94,BLACK,'grille'),
 *both('Door',46,58,14,54,-50,56,BLUE), *both('DoorStripe',58,59,30,37,-46,52,ORANGE), *both('Sill',56,63,8,16,-52,50,BLACK), *both('DoorTrim',44,57,54,57,-46,50,DARK),
 *both('FenderF',36,62,42,51,50,112,BLUE), *both('FenderR',38,66,50,60,-112,-40,BLUE), *both('CornerR',40,62,16,50,-122,-103,BLUE),
 *both('NoseSide',34,40,14,40,108,126,BLUE), box('Ram',-50,50,10,22,122,134,STEEL), *both('RamTooth',14,26,11,21,134,140,ORANGE), box('Splitter',-60,60,5,10,100,136,BLACK),
 box('Grille',-26,26,25,37,124,128,BLACK,'grille'), *both('HeadlightRim',38,60,30,42,106,114,BLACK), *both('Headlight',40,58,33,39,112,116,LAMP,'glow'),
 box('BumperR',-58,58,12,28,-126,-114,NIGHT), box('RearPanel',-58,58,30,48,-124,-118,BLACK), *both('TailLight',30,56,36,42,-126,-123,TAIL,'glow'),
 box('Deck',-38,38,54,59,-108,-46,BLUE,'stripe'), box('TurbineBase',-17,17,58,64,-104,-52,DARK),
 # Düse in der Mitte
 *[node(f'Turbine{i}',(0,74,-82),(34-i,14,60-2*i),STEEL if i%2 else DARK,'',rotz(45*i)) for i in range(4)],
 node('TurbineRing',(0,74,-114),(30,30,6),ORANGE), node('TurbineHole',(0,74,-117),(24,24,2),BLACK), node('TurbineIn',(0,74,-51),(24,24,2),BLACK,'grille'),
 node('Flamme',(0,74,-112),(16,16,30),FIRE,'glow'), node('Flammenkern',(0,74,-114),(9,9,34),KERN,'glow'),
 *both('Fin',50,54,60,86,-122,-92,BLUE), *both('FinTip',49,55,86,90,-124,-94,ORANGE),
 *both('ArmF',44,58,57,61,4,14,STEEL), *both('ArmR',44,58,57,61,-42,-32,STEEL), werfer(1), werfer(-1),
 box('Seat',-20,20,18,SEAT_TOP,-26,8,SEAT,'seat'), node('Backrest',(0,68,-32),(40,38,8),SEAT,'seat',rotx(-8)), box('BackWall',-46,46,18,56,-46,-38,DARK),
 box('Dash',-46,46,34,56,44,56,DARK,'dash'), box('Console',-46,46,18,30,40,54,DARK), node('Windshield',(0,66,48),(84,24,2),BLACK,'glass',rotx(-42)),
 node('SteeringWheel',(0,62,28),rot=rotx(-25),kids=[node('SW-Top',(0,8,0),(16,3,3),BLACK),node('SW-Bottom',(0,-8,0),(16,3,3),BLACK),node('SW-L',(8,0,0),(3,14,3),BLACK),node('SW-R',(-8,0,0),(3,14,3),BLACK),
   node('SW-Hub',(0,0,0),(6,6,3),RED),node('SW-Column',(0,0,8),(4,4,14),DARK)]),
 node('Mount-Attachment',(0,SEAT_TOP,-8)) ]
car=node('Car',(0,0,0),kids=[node('Body',(0,0,0),kids=body),wheel('Wheel-FL',52,FZ,21,18),wheel('Wheel-FR',-52,FZ,21,18),wheel('Wheel-RL',54,RZ,25,24),wheel('Wheel-RR',-54,RZ,25,24)])
modell(car,.12)
# Die Rakete selbst: Ursprung in der Mitte, vorne = +Z
rakete=node('Handle',(0,0,0),kids=[node('RKoerper',(0,0,0),(10,10,32),WHITE),node('RRing',(0,0,8),(11,11,4),BLUE),node('RSpitze',(0,0,18),(8,8,5),RED),node('RNase',(0,0,22),(4,4,4),RED),
    node('RFluegel1',(0,0,-12),(24,2,9),ORANGE),node('RFluegel2',(0,0,-12),(2,24,9),ORANGE),node('RFeuer',(0,0,-23),(8,8,16),FIRE,'glow'),node('RKern',(0,0,-28),(4,4,20),KERN,'glow')])
geschoss('Rakete',rakete)
def takt(name,dur,rev,bob,schub,back=False): # schub: 0 = Flamme steckt unsichtbar in der Düse
    N={}
    if rev:
        for w in('FL','FR','RL','RR'): N['Wheel-'+w]=spur(orientation=dreh(dur,rev,back))
    zeiten=range(0,dur+1,dur//12)
    if bob: N['Body']=spur(position=[{'time':t,'delta':V(0,bob*math.sin(2*math.pi*t*3/dur),0),'interpolationType':'smooth'} for t in zeiten])
    for teil,weit,s in(('Flamme',30,1),('Flammenkern',44,-1)): # Flamme nach hinten schieben und flackern lassen
        N[teil]=spur(position=[{'time':t,'delta':V(0,0,-weit*schub+(3*s*math.sin(2*math.pi*t*4/dur) if schub else 0)),'interpolationType':'smooth'} for t in zeiten])
    anim(name,dur,N)
takt('Stand',60,0,0,0); takt('Langsam',60,60,.2,0); takt('Rueckwaerts',60,60,.2,0,True); takt('Fahren',60,20,.35,.45); takt('Vollgas',60,12,.5,1)
rng=np.random.default_rng(11); SR=44100
def rausch(n,k): return np.convolve(rng.normal(size=n),np.ones(k)/math.sqrt(k),'same')
def motor(T,pts,fade,luft): # tiefer Motor mit Düsenrauschen
    t=np.arange(int(T*SR))/SR; ph=2*np.pi*np.cumsum(np.interp(t,*zip(*pts)))/SR
    x=np.tanh(1.3*sum(np.sin(k*ph+k*k)/k**.8 for k in(1,2,3,4,6))*(1+.35*np.sin(ph/2)))
    return (x+luft*rausch(t.size,14))*np.minimum(1,t/.04)*np.minimum(1,(T-t)/fade)
snd('Motor_Start',motor(1.8,[(0,40),(.3,55),(.7,130),(1,80),(1.3,150),(1.8,60)],.6,.35))
snd('Motor_Fahren',motor(1.12,[(0,78),(.56,83),(1.12,78)],.12,.35)); snd('Motor_Vollgas',motor(1.12,[(0,125),(.56,133),(1.12,125)],.12,.9))
ton=lambda f:np.sin(2*np.pi*np.cumsum(f)/SR)
def huelle(t,T,aus): return np.minimum(1,t/.004)*np.clip((T-t)/aus,0,1)
t=np.arange(int(.8*SR))/SR; snd('Rakete',(rausch(t.size,10)*(np.exp(-t*4)+.9*np.exp(-t*30))+.6*ton(60+170*np.exp(-t*8))*np.exp(-t*7))*huelle(t,.8,.3))
t=np.arange(int(1.4*SR))/SR; snd('Explosion',np.tanh(1.7*(1.4*ton(34+90*np.exp(-t*13))*np.exp(-t*3.6)+rausch(t.size,40)*np.exp(-t*4.5)+.5*rausch(t.size,6)*np.exp(-t*16)))*huelle(t,1.4,.4))
snd('Turbo',motor(1.6,[(0,90),(.35,190),(1.6,120)],.7,1.6))
spieldaten('Rocket Car','a',30,120,14.5,1.7,1.2,(.8,1.3),(-4,-13,-11)); symbol(car,28,36)
# ---------------------------------------------------------------- Raketen
for f,par,vol in(('Rakete','Moderate',-5),('Explosion','Loud',-3),('Turbo','Moderate',-5)):
    out(f'Server/Audio/SoundEvents/SFX/HytaleBuddy/SFX_RocketCar_{f}.json',{'Parent':f'SFX_Attn_{par}','Layers':[{'Files':[f'Sounds/HytaleBuddy/RocketCar/{f}.ogg'],'RandomSettings':{'MinPitch':-1,'MaxPitch':1}}],'Volume':vol})
out('Server/Models/Projectiles/HytaleBuddy/RocketCar_Rakete.json',{'Model':'Items/Projectiles/HytaleBuddy_RocketCar/Rakete.blockymodel','Texture':'Items/Projectiles/HytaleBuddy_RocketCar/Textur.png',
  'HitBox':{'Min':P(-.15,-.15,-.15),'Max':P(.15,.15,.15)},'MinScale':1,'MaxScale':1,'Light':{'Radius':4,'Color':'#ff9628'}})
IA='Server/Item/Interactions/HytaleBuddy/RocketCar_'
out(IA+'Rakete_Weg.json',{'Type':'RemoveEntity','Entity':'User'})
# Raketen machen keine Blöcke kaputt, damit die Bauten der Kinder heil bleiben.
out(IA+'Explosion.json',{'Type':'Explode','Config':{'DamageEntities':True,'DamageBlocks':False,'DetonateExplosiveBlocks':False,'EntityDamageRadius':4,'EntityDamage':60,'EntityDamageFalloff':.5,
  'Knockback':{'Type':'Radial','Force':9,'VelocityY':5},'Particles':[{'SystemId':'Explosion_Medium','Scale':.8}],'SoundEventId':'SFX_RocketCar_Explosion'}})
treffer={'Interactions':['RocketCar_Explosion','RocketCar_Rakete_Weg']}
# ---------------------------------------------------------------- Fahren wie im Mech: Der Effekt RocketCar_Drin macht den Spieler zum Auto (RaketenautoSystem.java)
AUGEN,HALTEN=2.15,.6 # Augenhöhe beim Fahren: knapp über dem Kopf der Figur am Lenkrad, damit sie in der Ich-Ansicht nicht im Weg ist. HALTEN: so viele Sekunden rechts drücken zum Aussteigen
auto=json.load(open(f'{R}/Server/Models/HytaleBuddy/RocketCar.json')); auto['EyeHeight']=AUGEN; auto['HitBox']['Max']['Y']=1.9; auto['AnimationSets']['CrouchSlide']=auto['AnimationSets']['Run']
out('Server/Models/HytaleBuddy/RocketCar_Fahrt.json',auto)
os.remove(f'{R}/Server/Entity/MovementConfig/RocketCar_Fahren.json') # Das Raketenauto ist kein Reittier, sein Tempo steht in RaketenautoSystem.java.
E='Server/Entity/Effects/HytaleBuddy/RocketCar_'; schutz=lambda a:[{'CalculationType':'Percent','Amount':a}]; toene=lambda s:{'LocalSoundEventId':'SFX_RocketCar_'+s,'WorldSoundEventId':'SFX_RocketCar_'+s}
out(E+'Drin.json',{'Name':'server.npcRoles.RocketCar.name','Infinite':True,'ModelChange':'RocketCar_Fahrt','StatusEffectIcon':'Icons/ItemsGenerated/Vehicle_RocketCar.png',
  'DamageResistance':{'Physical':schutz(.5),'Projectile':schutz(.5),'Fire':schutz(.5),'Environment':schutz(.5),'Fall':schutz(1.0)},'ApplicationEffects':{'KnockbackMultiplier':0,**toene('Start')}})
out(E+'Turbo.json',{'Name':'server.rocketcar.turbo','Duration':2.5,'OverlapBehavior':'Overwrite','ApplicationEffects':toene('Turbo')})
out(E+'Raus.json',{'Name':'server.npcRoles.RocketCar.name','Duration':.5,'OverlapBehavior':'Overwrite'}) # Zeichen an RaketenautoSystem: Der Fahrer hat die Benutzen-Taste gedrückt.
out(E+'Fallschutz.json',{'Name':'server.rocketcar.fallschutz','Duration':15,'OverlapBehavior':'Overwrite','DamageResistance':{'Fall':schutz(1.0)}})
# Je Werfer eine Rakete, vom Blick des Fahrers aus: x rechts, y oben, z nach HINTEN. Sie kreuzen die Blicklinie nach ungefähr 22 Blöcken.
# Sie starten noch innerhalb des Autos (halbe Breite .8), sonst flögen sie durch eine Wand, die direkt vor dem Auto steht.
ziel=lambda x,y:{'Yaw':round(math.degrees(math.atan(x/22)),2),'Pitch':round(-math.degrees(math.atan(y/22)),2),'Roll':0}
for n,s in(('L',-1),('R',1)):
    x,y=s*WX/64,WY/64-AUGEN
    out(f'Server/ProjectileConfigs/HytaleBuddy/RocketCar_Rakete_{n}.json',{'Model':'RocketCar_Rakete','Physics':{'Type':'Standard','Gravity':0,'TerminalVelocityAir':150,'TerminalVelocityWater':150,'RotationMode':'Velocity','Bounciness':0.0,'SticksVertically':False,'ComputeYaw':True,'ComputePitch':True},
      'LaunchForce':70,'HitSphere':{'Radius':.4},'SpawnOffset':P(x,y,-.6),'SpawnRotationOffset':ziel(x,y),'LaunchLocalSoundEventId':'SFX_RocketCar_Rakete','LaunchWorldSoundEventId':'SFX_RocketCar_Rakete','Interactions':{'ProjectileHit':treffer,'ProjectileMiss':treffer}})
warte=lambda t:{'Type':'Simple','RunTime':t}
reihe=lambda *x:{'Type':'Serial','Interactions':list(x)}
drin=lambda ja,nein=None:{'Type':'EffectCondition','EntityEffectIds':['RocketCar_Drin'],'Match':'All','Entity':'User','Next':ja,**({'Failed':nein} if nein else {})}
sag=lambda k:{'Type':'SendMessage','Key':f'server.rocketcar.{k}'}
gib=lambda e:{'Type':'ApplyEffect','EffectId':f'RocketCar_{e}','Entity':'User'}
nimm=lambda e:{'Type':'ClearEntityEffect','EntityEffectId':f'RocketCar_{e}','Entity':'User'}
schuss=lambda n,pause:{'Type':'Projectile','Config':f'RocketCar_Rakete_{n}','Lifetime':4,'Next':warte(pause)}
out(IA+'Feuern.json',drin(reihe(schuss('L',.15),schuss('R',.65)),sag('hinweis')))
stell=json.load(open(f'{R}/{IA}Hinstellen.json')); del stell['RunTime'],stell['Effects']
# Aussteigen klappt immer: zuerst zurückverwandeln, danach das Auto auf den angeschauten Block stellen. Geht das nicht, bleibt es als Gegenstand in der Hand.
out(IA+'Aussteigen.json',reihe({'Type':'Simple','Effects':toene('Start')},gib('Fallschutz'),nimm('Turbo'),nimm('Drin'),{**stell,'Failed':sag('eingepackt')}))
out(IA+'Rechtsklick.json',drin({'Type':'Condition','Crouching':True,'Next':'RocketCar_Aussteigen','Failed':
  {'Type':'Charging','AllowIndefiniteHold':False,'DisplayProgress':True,'FailOnDamage':False,'Next':{'0':sag('start'),str(HALTEN):'RocketCar_Aussteigen'}}},'RocketCar_Hinstellen'))
out(IA+'Turbo_Start.json',drin(reihe(gib('Turbo'),warte(.2))))
# Benutzen-Taste mit dem Auto in der Hand: zuerst wie im Spiel Türen, Knöpfe und andere Dinge. Ist da nichts, steigt der Fahrer aus. BreakBlock ist der letzte Schritt des Spiels selbst.
out(IA+'Benutzen.json',{'Type':'UseBlock','Failed':{'Type':'UseEntity','Failed':drin(gib('Raus'),{'Type':'BreakBlock','Harvest':True})}})
for n,neu_,pause in(('Feuern',False,.05),('Rechtsklick',True,.6),('Turbo_Start',True,6),('Benutzen',True,.3)):
    out(f'Server/Item/RootInteractions/HytaleBuddy/Root_RocketCar_{n}.json',{'RequireNewClick':neu_,'Cooldown':{'Id':f'RocketCar_{n}','Cooldown':pause},'Interactions':[f'RocketCar_{n}']})
ding=json.load(open(f'{R}/Server/Item/Items/HytaleBuddy/Vehicle_RocketCar.json'))
ding.update(Tags={'Type':['Weapon']},Weapon={},Interactions={'Primary':'Root_RocketCar_Feuern','Secondary':'Root_RocketCar_Rechtsklick','Ability1':'Root_RocketCar_Turbo_Start','Use':'Root_RocketCar_Benutzen'})
out('Server/Item/Items/HytaleBuddy/Vehicle_RocketCar.json',ding)
TEXTE.update({'rocketcar.start':'Rocket Car: left click fires rockets, Q is turbo. To get out: press the use button again, hold right click, or take another item in your hand.','rocketcar.turbo':'Turbo','rocketcar.fallschutz':'Safe Landing',
  'rocketcar.hinweis':'Right click the ground to park the Rocket Car, then get in.','rocketcar.eingepackt':'The Rocket Car is back in your hand. Right click the ground to park it again.',
  'rocketcar.weggelegt':'You are getting out. To stay in, take the Rocket Car in your hand again.','rocketcar.voll':'Make room in your inventory first, then get in.',
  'interactionHints.rocketcar':'Press [{key}] to get in',
  'items.Vehicle_RocketCar.description':'Right click the ground to park it, then get in. Inside: left click fires rockets, Q is turbo. To get out: press the use button again, hold right click, or take another item in your hand.'})
# ---------------------------------------------------------------- Figur am Lenkrad (FahrerSystem.java)
def am_steuer(b): return fahrer.haltung((0,6+b,-1),12,fahrer.spiegel((10,-32,24,6,0)),fahrer.spiegel((9,13,33)),knie=(.2,1,.4),kopf=4)
sitzen=[am_steuer(.35*math.sin(2*math.pi*i/8)) for i in range(8)]
fahrer.schreibe('RocketCar_Fahren',240,sitzen); PROBEN=[(car,fahrer.puppe((0,SEAT_TOP,-8),sitzen[0])),(car,None)]
