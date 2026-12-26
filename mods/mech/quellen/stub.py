# Platzhalter fuer Originaldateien des Spiels, damit der Server ohne Spieldaten startet (nur zur Pruefung)
import json,os,shutil,sys
S=os.path.expanduser('~/srv/stub'); shutil.rmtree(S,ignore_errors=True)
BILD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../inhalt/Common/Icons/ItemsGenerated/Vehicle_Mech.png')
def o(p,d):
    os.makedirs(os.path.dirname(f'{S}/{p}'),exist_ok=True); json.dump(d,open(f'{S}/{p}','w'))
o('manifest.json',{'Group':'Hytale','Name':'Hytale','Version':'0.8.3'}); os.makedirs(S+'/Common')
for s in 'SFX_Sleep_Success SFX_Sleep_Fail SFX_Sleep_Notification SFX_Sleep_Notification_Loop SFX_Attn_Moderate SFX_Attn_Loud'.split(): o(f'Server/Audio/SoundEvents/{s}.json',{'Layers':[{'Files':['Sounds/HytaleBuddy/Mech/Laser.ogg']}]})
for s in 'Item Effect_Death Impact_Critical Explosion_Medium Flamethrower'.split(): o(f'Server/Particles/{s}.particlesystem',{'Spawners':[{'SpawnerId':'Dummy'}]})
for s in 'Opaque Fence'.split(): o(f'Server/Item/Block/Sets/{s}.json',{}); o(f'Server/BlockTypeList/{s}.json',{'Blocks':[]})
o('Server/Entity/MovementConfig/Mount.json',{'BaseSpeed':9}); 
o('Server/Item/Items/Ingredient_Bar_Iron.json',{'MaxStack':100}); o('Server/Item/Qualities/Epic.json',{'QualityValue':3,'ItemTooltipTexture':'UI/ItemQualities/t.png','ItemTooltipArrowTexture':'UI/ItemQualities/t.png','SlotTexture':'UI/ItemQualities/t.png','BlockSlotTexture':'UI/ItemQualities/t.png','SpecialSlotTexture':'UI/ItemQualities/t.png','TextColor':'#ffffff','LocalizationKey':'x'}); o('Server/Item/Animations/Item.json',{'WiggleWeights':{}})
o('Server/NPC/Roles/Empty_Role.json',{'Type':'Generic','Appearance':'Mech','MaxHealth':100,'MotionControllerList':[{'Type':'Walk'}],'Instructions':[{}],'NameTranslationKey':'x'})
for c in 'Emotes EmotesInGame EyeColors GradientSets BodyCharacteristics'.split(): o(f'Cosmetics/CharacterCreator/{c}.json',[])

o('Server/Particles/Dummy.particlespawner',{'Particle':{'Texture':'Particles/t.png','Animation':{'0':{}}}})
import base64
for p in('UI/ItemQualities','Particles'):
    os.makedirs(f'{S}/Common/{p}',exist_ok=True); shutil.copy(BILD,f'{S}/Common/{p}/t.png')
o('Server/Environments/Env_Zone1_Plains.json',{'WeatherForecasts':{str(h):[{'WeatherId':'Unknown','Weight':1}] for h in range(24)}})
for c in('BlockTextures/Unknown.png','Items/Unknown.png'):
    os.makedirs(os.path.dirname(f'{S}/Common/{c}'),exist_ok=True); shutil.copy(BILD,f'{S}/Common/{c}')
o('Server/Item/Items/Teststein.json',{'MaxStack':100,'BlockType':{'Material':'Solid','DrawType':'Cube','Textures':[{'All':'BlockTextures/Unknown.png'}]}})
# Ein Block, der auf die Benutzen-Taste mit einer Nachricht antwortet
o('Server/Item/Items/Testknopf.json',{'MaxStack':100,'BlockType':{'Material':'Solid','DrawType':'Cube','Textures':[{'All':'BlockTextures/Unknown.png'}],'Interactions':{'Use':{'Interactions':[{'Type':'SendMessage','Key':'test.knopf'}]}}}})
for c in 'Command Drowning Environment Fall Fire OutOfWorld Physical Projectile Suffocation'.split(): o(f'Server/Entity/Damage/{c}.json',{})
for c in 'Ammo Health Mana Oxygen SignatureEnergy Stamina'.split(): o(f'Server/Entity/Stats/{c}.json',{'InitialValue':0 if c!='Health' else 100,'Min':0,'Max':100})
for m in 'NPC_Spawn_Marker Objective_Location_Marker Warp NPC_Path_Marker'.split(): o(f'Server/Models/{m}.json',{'Model':'NPC/HytaleBuddy/Mech/Model.blockymodel','Texture':'NPC/HytaleBuddy/Mech/Texture.png','HitBox':{'Min':{'X':0,'Y':0,'Z':0},'Max':{'X':1,'Y':1,'Z':1}}})
