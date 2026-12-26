"""Erzeugt die Mod "Kids-Vehicles" mit Sportwagen, Traktor, Motorrad und E-Scooter in mods/kids-vehicles/inhalt und das Vorschaubild.
Aufruf: python3 mods/kids-vehicles/quellen/gen.py, danach pruefen.sh und werkzeuge/bauen.py.
Braucht numpy, Pillow, ffmpeg, Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
Die Kennungen Vehicle_Sportwagen und Vehicle_Traktor bleiben, damit alte Welten ihre geparkten Fahrzeuge und Gegenstände behalten."""
import json,os,shutil,subprocess
from PIL import Image
import baukasten as b
VER='2.0.0'; HIER=os.path.dirname(os.path.abspath(__file__)); shutil.rmtree(b.R,ignore_errors=True)
import sportwagen; auto=(sportwagen.car,b.atlas)
import traktor; trak=(traktor.car,b.atlas)
import motorrad; rad=(motorrad.bike,b.atlas); proben=[(m,p,b.atlas) for m,p in motorrad.PROBEN]
import escooter; roller=(escooter.scooter,b.atlas); proben+=[(m,p,b.atlas) for m,p in escooter.PROBEN]
import fahrer; fahrer.fertig()
# Die Texte sind in jeder Sprache Englisch, damit die Kinder es lernen.
for l in('en-US','de-DE'): b.out(f'Server/Languages/{l}/server.lang',''.join(f'{k} = {t}\n' for k,t in b.TEXTE.items()))
b.out('manifest.json',{'Group':'HytaleBuddy','Name':'Kids-Vehicles','Version':VER,'Description':'Vehicles you can drive: sports car, tractor, motorcycle and e-scooter.','Authors':[{'Name':'Hytale-Buddy'}],
  'Main':'hytalebuddy.fahrzeuge.Fahrzeuge','ServerVersion':'^0.8.0','IncludesAssetPack':True})
java='/usr/lib/jvm/java-25-openjdk-amd64/bin/javac'; quellen=[os.path.join(o,f) for o,_,fs in os.walk(f'{HIER}/java') for f in sorted(fs)]
subprocess.run([java,'--release','25','-Xlint:deprecation','-cp',os.path.expanduser('~/srv/Server-0.8.3.jar'),'-d',b.R,*quellen],check=True)
# Vorschau: alle vier nebeneinander auf einer Fläche
def setz(f,x,z): m=json.loads(json.dumps(f[0])); m['position']=b.V(x,0,z); return m,f[1]
b.bild([setz(auto,40,60),setz(trak,-150,-60),setz(rad,190,40),setz(roller,-60,190)],1400,800,2.2,28,20,-1,88).save(f'{b.MOD}/vorschau.png')
tafel=Image.new('RGB',(2000,2000))
for i,(m,p,t) in enumerate(proben):
    szene=[(m,t)]+([(p,t)] if p else [])
    for j,(yaw,pit) in enumerate(((35,16),(90,4))): tafel.paste(b.bild(szene,500,500,2.6,yaw,pit,0,72),((i%2)*1000+j*500,(i//2)*500))
tafel.save(f'{b.B}/pruefbild.png'); print('Prüfbild',f'{b.B}/pruefbild.png')
