"""Körperhaltungen des Spielers auf Motorrad, E-Scooter, BMX und im Raketenauto. Aufgerufen von den Dateien der Fahrzeuge.
Von selbst setzt Hytale jeden Reiter wie auf ein Pferd. Fahrzeuge.java spielt darum diese Haltungen ab, sobald jemand aufsteigt.
Die Maße unten sind die Gelenke der Spielerfigur. Der Ursprung ist der Knoten "Mount-Attachment" des Fahrzeugs."""
import math
import numpy as np
from baukasten import out,qm,node,box

def mal(a,b):
    ax,ay,az,aw=a;bx,by,bz,bw=b
    return np.array([aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz])
inv=lambda q:np.array([-q[0],-q[1],-q[2],q[3]])
def achse(i,grad): v=np.zeros(4);a=math.radians(grad)/2;v[i]=math.sin(a);v[3]=math.cos(a);return v
def dreh(x=0,y=0,z=0): return mal(mal(achse(1,y),achse(0,x)),achse(2,z))
M=lambda q:qm(dict(zip('xyzw',q)))
v=lambda *a:np.array(a,float)
def von_nach(a,b): # kürzeste Drehung von Richtung a nach b
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);q=np.r_[np.cross(a,b),1+a@b];return q/np.linalg.norm(q)

BECKEN_Y=51 # Höhe des Beckens im Stand
def glieder(s): # s=-1 rechts, 1 links: Hüfte, Oberschenkel, Unterschenkel, Schulter, Oberarm, Unterarm bis zur Handmitte
    return v(s*7.85,-.9,.27),v(s*1.5,-21.4,2),v(-s*2.1,-21.5,-5.7),v(s*16.4,11.8,-1.3),v(s*.8,-18.8,.5),v(s*.8,-21.2,.7)
ARM_RUHE=lambda s:v(.0027,s*.061,s*.0435,.9972)

def zwei(a,b,ziel,knick): # zwei Glieder a und b so drehen, dass das Ende auf ziel liegt; das Gelenk zeigt nach knick
    la,lb,d=np.linalg.norm(a),np.linalg.norm(b),np.linalg.norm(ziel);assert abs(la-lb)<d<la+lb,f'nicht erreichbar: {d:.1f} von {la+lb:.1f}'
    r=ziel/d;x=(la*la-lb*lb+d*d)/(2*d);k=knick-r*(knick@r);k/=np.linalg.norm(k);g=r*x+k*math.sqrt(la*la-x*x)
    qa=von_nach(a,g);return qa,mal(inv(qa),von_nach(b,ziel-g))

def haltung(becken,neigung,fuesse,haende,becken_y=0,knie=(0,.2,1),ellbogen=(.6,-.8,-.2),kopf=0,becken_x=0):
    """becken: Ort; neigung: Oberkörper nach vorn in Grad; becken_y: Drehung der Hüfte; becken_x: Neigung der Hüfte, ein Teil von neigung; fuesse und haende: Orte für die linke Seite und die rechte Seite."""
    qb=dreh(x=becken_x,y=becken_y);pb=v(*becken);D={'Pelvis':qb};pos={'Pelvis':pb-v(0,BECKEN_Y,0)}
    bauch=dreh(x=(neigung-becken_x)*.5,y=-becken_y*.5);D['Belly']=bauch;D['Chest']=bauch
    wb=mal(qb,bauch);p=pb+M(qb)@v(0,6,1);p=p+M(wb)@v(0,11,2);wc=mal(wb,bauch)
    D['Head']=dreh(x=kopf-neigung)
    for s,n in((1,'L'),(-1,'R')):
        hu,os,us,sch,oa,ua=glieder(s);fx,fy,fz,fdreh,fkipp=fuesse[n]
        qf=dreh(x=fkipp,y=fdreh);ziel=M(qb).T@(v(fx,fy,fz)-M(qf)@v(0,-6.8,6)-pb)-hu # Fußgelenk über der Sohlenmitte
        qa,qu=zwei(os,us,ziel,v(knie[0]*s,*knie[1:]));D[n+'-Thigh']=qa;D[n+'-Calf']=qu;D[n+'-Foot']=mal(inv(mal(qb,mal(qa,qu))),qf)
        ziel=M(wc).T@(v(*haende[n])-p)-sch
        qa,qu=zwei(oa,ua,ziel,M(wc).T@v(ellbogen[0]*s,*ellbogen[1:]));D[n+'-Arm']=mal(inv(ARM_RUHE(s)),qa);D[n+'-Forearm']=qu
    return D,pos
def spiegel(l,r=None): return {'L':l,'R':r or (-l[0],l[1],l[2],*(-x if i==0 else x for i,x in enumerate(l[3:])))}

ORDNER='Characters/Animations/HytaleBuddy/Fahrzeuge'
LISTE={}
def spuren(knoten,dauer,bilder,art): # bilder: gleichmäßig verteilt, je Bild {Knoten: Drehung} und {Knoten: Ort}
    n=len(bilder)-1;assert dauer%n==0
    for i,(D,pos) in enumerate(bilder):
        for was,werte,ach in(('orientation',D,'xyzw'),('position',pos,'xyz')):
            for k,w in werte.items():
                t=knoten.setdefault(k,{'position':[],'orientation':[],'shapeStretch':[],'shapeVisible':[],'shapeUvOffset':[]})
                t[was].append({'time':i*dauer//n,'delta':{a:round(float(x),5) for a,x in zip(ach,w)},'interpolationType':art})
    return knoten
def schreibe(name,dauer,bilder,einmal=False,art='smooth'):
    """bilder: gleichmäßig verteilte Haltungen. Sie wiederholen sich, die letzte Haltung ist dann wieder die erste. Mit einmal=True laufen sie nur ein Mal bis zum letzten Bild."""
    d=f'{ORDNER}/{name}.blockyanim'
    out('Common/'+d,{'formatVersion':1,'duration':dauer,'holdLastKeyframe':einmal,'nodeAnimations':spuren({},dauer,bilder if einmal else [*bilder,bilder[0]],art)})
    LISTE[name]={'ThirdPerson':d,'ThirdPersonMoving':d,'Looping':not einmal,'Speed':1,'BlendingDuration':.1 if einmal else .18,'KeepPreviousFirstPersonAnimation':True}
def fertig(datei='HytaleBuddy_Fahrer'):
    w=lambda:{'AngleRange':{'Max':45,'Min':-45},'TargetNodes':['Head']}
    out(f'Server/Item/Animations/{datei}.json',{'Animations':LISTE,'Camera':{'Pitch':w(),'Yaw':w()},
        'WiggleWeights':{**{k:g for k,g in(('X',3),('Y',.1),('Z',.1),('Pitch',2),('Roll',.1))},**{k+'Deceleration':.1 for k in('X','Y','Z','Pitch','Roll')}}})

def puppe(sitz,bild,farben=((186,140,108),(150,90,170),(60,66,90),(240,240,240))): # Attrappe für die Prüfbilder und die Biker der Mod Biker Gang, mit denselben Gelenken und Drehungen wie im Spiel
    D,pos=bild;q=lambda n,ruhe=v(0,0,0,1):dict(zip('xyzw',mal(ruhe,D.get(n,v(0,0,0,1)))))
    HAUT,HEMD,HOSE,SCHUH=farben
    def glied(name,ort,vek,dick,farbe,rot,kids=()): # Kasten entlang vek; das nächste Gelenk sitzt an dessen Ende
        k=node(name+'-K',tuple(vek/2),(dick,round(float(np.linalg.norm(vek))),dick),farbe,'',dict(zip('xyzw',von_nach(v(0,1,0),vek))))
        return node(name,tuple(ort),rot=rot,kids=[k,*kids])
    beine,arme=[],[]
    for s,n in((1,'L'),(-1,'R')):
        hu,os,us,sch,oa,ua=glieder(s)
        fuss=node(n+'Fuss',tuple(us),rot=q(n+'-Foot'),kids=[box(n+'Schuh',-6,6,-7,1,-4,16,SCHUH)])
        beine.append(glied(n+'OS',hu,os,10,HOSE,q(n+'-Thigh'),[glied(n+'US',os,us,9,HOSE,q(n+'-Calf'),[fuss])]))
        arme.append(glied(n+'OA',sch,oa,8,HEMD,q(n+'-Arm',ARM_RUHE(s)),[glied(n+'UA',oa,ua,8,HAUT,q(n+'-Forearm'))]))
    kopf=node('Kopf',(0,16.5,0),rot=q('Head'),kids=[box('Schaedel',-15,15,0,28,-13,15,HAUT),*[box(f'Auge{s}',min(s*4,s*10),max(s*4,s*10),10,18,15,16,(20,20,30)) for s in(1,-1)]])
    brust=node('Brust',(0,11,2),rot=q('Chest'),kids=[box('Rumpf',-13,13,-3,17,-9,7,HEMD),kopf,*arme])
    return node('Becken',tuple(v(*sitz)+pos['Pelvis']+v(0,BECKEN_Y,0)),rot=q('Pelvis'),kids=[box('Huefte',-12,12,-6,6,-8,8,HOSE),node('Bauch',(0,6,1),rot=q('Belly'),kids=[box('Bauch-K',-11,11,0,13,-8,6,HEMD),brust]),*beine])
