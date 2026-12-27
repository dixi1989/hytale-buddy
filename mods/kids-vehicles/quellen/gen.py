"""Erzeugt die Mod "Kids-Vehicles" mit Sportwagen, Traktor, Motorrad, E-Scooter, Raketenauto und BMX-Rad in mods/kids-vehicles/inhalt und das Vorschaubild.
Aufruf: python3 mods/kids-vehicles/quellen/gen.py, danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Die Kennungen Vehicle_Sportwagen und Vehicle_Traktor bleiben, damit alte Welten ihre geparkten Fahrzeuge und Gegenstände behalten."""
import json,os,shutil,subprocess
from PIL import Image
import baukasten as b
VER='2.3.0'; HIER=os.path.dirname(os.path.abspath(__file__)); shutil.rmtree(b.R,ignore_errors=True)
import sportwagen; auto=(sportwagen.car,b.atlas)
import traktor; trak=(traktor.car,b.atlas)
import motorrad; rad=(motorrad.bike,b.atlas); proben=[(m,p,b.atlas) for m,p in motorrad.PROBEN]
import escooter; roller=(escooter.scooter,b.atlas); proben+=[(m,p,b.atlas) for m,p in escooter.PROBEN]
import raketenauto; rakauto=(raketenauto.car,b.atlas); proben+=[(m,p,b.atlas) for m,p in raketenauto.PROBEN]
import bmx; bmxrad=(bmx.bike,b.atlas); proben+=[(m,p,b.atlas) for m,p in bmx.PROBEN]; streifen=[(n,l,b.atlas) for n,l in bmx.STREIFEN]
import fahrer; fahrer.fertig()
# Benutzen-Taste an einem geparkten Fahrzeug (Einsteigen.java)
b.out('Server/Item/Interactions/HytaleBuddy/Fahrzeug_Einsteigen.json',{'Type':'HB_VehicleMount'})
b.out('Server/Item/RootInteractions/HytaleBuddy/Root_Fahrzeug_Einsteigen.json',{'RequireNewClick':True,'Cooldown':{'Id':'Fahrzeug_Einsteigen','Cooldown':.3},'Interactions':['Fahrzeug_Einsteigen']})
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
for l in('en-US','de-DE'): b.out(f'Server/Languages/{l}/server.lang',''.join(f'{k} = {t}\n' for k,t in b.TEXTE.items()))
b.out('manifest.json',{'Group':'HytaleBuddy','Name':'Kids-Vehicles','Version':VER,'Description':'Vehicles you can drive: sports car, tractor, motorcycle, e-scooter, a BMX bike that does tricks and a rocket car that fires rockets.','Authors':[{'Name':'Hytale-Buddy'}],
  'Main':'hytalebuddy.fahrzeuge.Fahrzeuge','ServerVersion':'^0.8.0','IncludesAssetPack':True})
java='/usr/lib/jvm/java-25-openjdk-amd64/bin/javac'; quellen=[os.path.join(o,f) for o,_,fs in os.walk(f'{HIER}/java') for f in sorted(fs)]
subprocess.run([java,'--release','25','-Xlint:deprecation','-cp',os.path.expanduser('~/srv/Server-0.8.3.jar'),'-d',b.R,*quellen],check=True)
# Vorschau: alle nebeneinander auf einer Fläche
def setz(f,x,z): m=json.loads(json.dumps(f[0])); m['position']=b.V(x,0,z); return m,f[1]
b.bild([setz(rakauto,20,110),setz(auto,215,-110),setz(trak,-190,-90),setz(rad,330,60),setz(roller,-150,190),setz((bmx.WHEELIE,bmxrad[1]),160,190)],1400,800,2,28,20,45,70).save(f'{b.MOD}/vorschau.png')
tafel=Image.new('RGB',(2000,500*((len(proben)+1)//2)))
for i,(m,p,t) in enumerate(proben):
    szene=[(m,t)]+([(p,t)] if p else [])
    for j,(yaw,pit) in enumerate(((35,16),(90,4))): tafel.paste(b.bild(szene,500,500,2.6,yaw,pit,0,72),((i%2)*1000+j*500,(i//2)*500))
tafel.save(f'{b.B}/pruefbild.png'); print('Prüfbild',f'{b.B}/pruefbild.png')
# Die Tricks als Bilderreihen
reihen=Image.new('RGB',(5*360,len(streifen)*360))
for i,(n,l,t) in enumerate(streifen):
    for j,m in enumerate(l): reihen.paste(b.bild([(m,t)],360,360,1.75,70,8,0,66),(j*360,i*360))
reihen.save(f'{b.B}/tricks.png'); print('Tricks',f'{b.B}/tricks.png')
