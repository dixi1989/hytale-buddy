#!/bin/bash
# Baut die Mod mitsamt der Burgwelt neu. Danach pruefen.sh und werkzeuge/bauen.py.
# "ohne-welt" baut nur die Spieldateien. WELTEN="dunkel" baut nur die zweite Karte. Ändert sich eine Welt, braucht sie in gen.py einen neuen Schlüssel.
# Braucht Java 25, gcc, Python mit numpy und Pillow, ffmpeg und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
Q=$(cd "$(dirname "$0")" && pwd); A=${ARBEIT:-/tmp/td}; S=~/srv; J=$S/Server-0.8.3.jar; I=$Q/../inhalt/Server/Instances/HytaleBuddy_TowerDefense
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS; export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH; mkdir -p "$A"
BILDER="$A/bilder" python3 "$Q/gen.py"; [ "$1" = ohne-welt ] && exit 0
python3 "$Q/../../mech/quellen/stub.py"; python3 "$Q/stub_zusatz.py" "$S/stub"
rm -rf "$A/klassen"; mkdir -p "$A/klassen"; javac -nowarn -cp "$J" -d "$A/klassen" "$Q/Weltbau.java"
echo '{"Group":"HytaleBuddy","Name":"Weltbau","Version":"1.0.0","Main":"Weltbau","ServerVersion":"*"}' > "$A/klassen/manifest.json"
welt() {   # Skript, Arbeitsname, Ordner der Welt, Port
L=$A/lauf_$2; python3 "$Q/$1.py" "$A/daten_$2"; rm -rf "$L"; mkdir -p "$L/mods/TD"; (cd "$A/klassen"; zip -qr "$L/mods/Weltbau.jar" .)
# Nur die Blöcke laden, ohne Programm und ohne alte Welt
python3 - "$Q/../inhalt" "$L/mods/TD" <<'P'
import json, shutil, sys
from pathlib import Path
q, z = map(Path, sys.argv[1:]); shutil.copytree(q / "Common", z / "Common"); shutil.copytree(q / "Server/Languages", z / "Server/Languages")
for f in (q / "Server/Item/Items/HytaleBuddy").glob("HB_TD_*.json"):
    d = json.loads(f.read_text())
    if "BlockType" not in d: continue
    d["BlockType"].pop("Interactions", None); p = z / "Server/Item/Items" / f.name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))
m = json.loads((q / "manifest.json").read_text()); m.pop("Main"); (z / "manifest.json").write_text(json.dumps(m))
P
cp -r "$Q/../../mech/inhalt" "$L/mods/Mech"; echo '{"users":{},"groups":{}}' > "$L/permissions.json"
(cd "$L"; timeout 200 java -Xmx5g -Ddaten="$A/daten_$2" -jar "$J" --assets "$S/stub" --bare --disable-sentry --disable-file-watcher --auth-mode offline --bind 127.0.0.1:$4 > log.txt 2>&1 || true)
grep -a "BAU" "$L/log.txt"; rm -rf "$3/chunks"; cp -r "$L/bauwelt/chunks" "$3/chunks"; du -sh "$3/chunks"
}
for w in ${WELTEN:-hell dunkel}; do
  if [ $w = hell ]; then welt welt hell "$I" 5571 & else welt welt_dunkel dunkel "${I}_Dark" 5572 & fi
done; wait
# Vorschaubild
sed -E 's/#define N 512/#define N 256/;s/#define H 224/#define H 160/;s/#define O 256/#define O 128/;s/\.36\*\(1-ne\)/.80*(1-ne)/;s/\.60\*\(1-ne\)/.68*(1-ne)/;s/\.17\*\(1-ne\)/.46*(1-ne)/' "$Q/../../rennstrecke/quellen/bild.c" > "$A/bild.c"
gcc -O3 -march=native -fopenmp -w "$A/bild.c" -lm -o "$A/bild"; "$A/bild" "$A/daten_hell" "$Q/farben.txt" "$A/vorschau.ppm" 1200 900 -55 133 74 14 80 2 50
sed 's/91 158 40 0/63 90 76 0/' "$Q/farben.txt" > "$A/farben_dunkel.txt"; "$A/bild" "$A/daten_dunkel" "$A/farben_dunkel.txt" "$A/vorschau_dunkel.ppm" 1200 900 48 138 74 -22 80 2 50
python3 "$Q/vorschau.py" "$A" "$Q/../vorschau.png"
