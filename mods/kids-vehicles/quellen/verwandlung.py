"""Spieldaten für Fahrzeuge, die wie der Mech funktionieren: Wer einsteigt, bekommt den Effekt <Name>_Drin und wird selbst zum Fahrzeug.
Nur so lassen sich beim Fahren Gegenstände benutzen. Den Rest macht SelbstfahrSystem.java. Aufgerufen von raketenauto.py und bmx.py."""
import json,os
from baukasten import *
HALTEN=.6 # so viele Sekunden rechts drücken zum Aussteigen
E='Server/Entity/Effects/HytaleBuddy/'; IA='Server/Item/Interactions/HytaleBuddy/'
schutz=lambda a:[{'CalculationType':'Percent','Amount':a}]
warte=lambda t:{'Type':'Simple','RunTime':t}
reihe=lambda *x:{'Type':'Serial','Interactions':list(x)}
class Verwandlung:
    def __init__(s,N): s.N=N; s.k=N.lower()
    def toene(s,n): return {'LocalSoundEventId':f'SFX_{s.N}_{n}','WorldSoundEventId':f'SFX_{s.N}_{n}'}
    def drin(s,ja,nein=None): return {'Type':'EffectCondition','EntityEffectIds':[f'{s.N}_Drin'],'Match':'All','Entity':'User','Next':ja,**({'Failed':nein} if nein else {})}
    def sag(s,k): return {'Type':'SendMessage','Key':f'server.{s.k}.{k}'}
    def gib(s,e): return {'Type':'ApplyEffect','EffectId':f'{s.N}_{e}','Entity':'User'}
    def nimm(s,e): return {'Type':'ClearEntityEffect','EntityEffectId':f'{s.N}_{e}','Entity':'User'}
    def zeichen(s,e,dauer): # kurzer Effekt als Zeichen an SelbstfahrSystem.java: Der Fahrer hat eine Taste gedrückt.
        out(E+f'{s.N}_{e}.json',{'Name':f'server.npcRoles.{s.N}.name','Duration':dauer,'OverlapBehavior':'Overwrite'})
    def baue(s,titel,augen,hoehe,widerstand,klick,klick_name,klick_pause,klick_tut,item_tut):
        """augen, hoehe: Augen und Trefferbox beim Fahren; widerstand: weniger Schaden (Fallen tut nie weh); klick: Aktion der linken Maustaste, solange man drin ist."""
        N,k=s.N,s.k
        m=json.load(open(f'{R}/Server/Models/HytaleBuddy/{N}.json')); m['EyeHeight']=augen; m['HitBox']['Max']['Y']=hoehe; m['AnimationSets']['CrouchSlide']=m['AnimationSets']['Run']
        out(f'Server/Models/HytaleBuddy/{N}_Fahrt.json',m)
        os.remove(f'{R}/Server/Entity/MovementConfig/{N}_Fahren.json') # Kein Reittier, das Tempo steht in Selbstfahrer.java.
        out(E+f'{N}_Drin.json',{'Name':f'server.npcRoles.{N}.name','Infinite':True,'ModelChange':f'{N}_Fahrt','StatusEffectIcon':f'Icons/ItemsGenerated/Vehicle_{N}.png',
          'DamageResistance':{**{a:schutz(widerstand) for a in('Physical','Projectile','Fire','Environment') if widerstand},'Fall':schutz(1.0)},'ApplicationEffects':{'KnockbackMultiplier':0,**s.toene('Start')}})
        out(E+f'{N}_Turbo.json',{'Name':f'server.{k}.turbo','Duration':2.5,'OverlapBehavior':'Overwrite','ApplicationEffects':s.toene('Turbo')})
        s.zeichen('Raus',.5)
        out(E+f'{N}_Fallschutz.json',{'Name':f'server.{k}.fallschutz','Duration':15,'OverlapBehavior':'Overwrite','DamageResistance':{'Fall':schutz(1.0)}})
        out(IA+f'{N}_{klick_name}.json',s.drin(klick,s.sag('hinweis')))
        stell=json.load(open(f'{R}/{IA}{N}_Hinstellen.json')); del stell['RunTime'],stell['Effects']
        # Aussteigen klappt immer: zuerst zurückverwandeln, danach das Fahrzeug auf den angeschauten Block stellen. Geht das nicht, bleibt es als Gegenstand in der Hand.
        out(IA+f'{N}_Aussteigen.json',reihe({'Type':'Simple','Effects':s.toene('Start')},s.gib('Fallschutz'),s.nimm('Turbo'),s.nimm('Drin'),{**stell,'Failed':s.sag('eingepackt')}))
        out(IA+f'{N}_Rechtsklick.json',s.drin({'Type':'Condition','Crouching':True,'Next':f'{N}_Aussteigen','Failed':
          {'Type':'Charging','AllowIndefiniteHold':False,'DisplayProgress':True,'FailOnDamage':False,'Next':{'0':s.sag('start'),str(HALTEN):f'{N}_Aussteigen'}}},f'{N}_Hinstellen'))
        out(IA+f'{N}_Turbo_Start.json',s.drin(reihe(s.gib('Turbo'),warte(.2))))
        # Benutzen-Taste mit dem Fahrzeug in der Hand: zuerst wie im Spiel Türen, Knöpfe und andere Dinge. Ist da nichts, steigt der Fahrer aus. BreakBlock ist der letzte Schritt des Spiels selbst.
        out(IA+f'{N}_Benutzen.json',{'Type':'UseBlock','Failed':{'Type':'UseEntity','Failed':s.drin(s.gib('Raus'),{'Type':'BreakBlock','Harvest':True})}})
        for n,neu_,pause in((klick_name,False,klick_pause),('Rechtsklick',True,.6),('Turbo_Start',True,6),('Benutzen',True,.3)):
            out(f'Server/Item/RootInteractions/HytaleBuddy/Root_{N}_{n}.json',{'RequireNewClick':neu_,'Cooldown':{'Id':f'{N}_{n}','Cooldown':pause},'Interactions':[f'{N}_{n}']})
        ding=json.load(open(f'{R}/Server/Item/Items/HytaleBuddy/Vehicle_{N}.json'))
        ding.update(Tags={'Type':['Weapon']},Weapon={},Interactions={'Primary':f'Root_{N}_{klick_name}','Secondary':f'Root_{N}_Rechtsklick','Ability1':f'Root_{N}_Turbo_Start','Use':f'Root_{N}_Benutzen'})
        out(f'Server/Item/Items/HytaleBuddy/Vehicle_{N}.json',ding)
        raus='To get out: press the use button again, hold right click, or take another item in your hand.'
        TEXTE.update({f'{k}.start':f'{titel}: {klick_tut}, Q is turbo. {raus}',f'{k}.turbo':'Turbo',f'{k}.fallschutz':'Safe Landing',
          f'{k}.hinweis':f'Right click the ground to park the {titel}, then get in.',f'{k}.eingepackt':f'The {titel} is back in your hand. Right click the ground to park it again.',
          f'{k}.weggelegt':f'You are getting out. To stay in, take the {titel} in your hand again.',f'{k}.voll':'Make room in your inventory first, then get in.',
          f'interactionHints.{k}':'Press [{key}] to get in',
          f'items.Vehicle_{N}.description':f'Right click the ground to park it, then get in. {item_tut}: {klick_tut}, Q is turbo. {raus}'})
