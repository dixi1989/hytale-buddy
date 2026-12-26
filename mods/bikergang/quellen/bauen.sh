#!/bin/bash
# Baut die Mod mitsamt der Welt neu. "ohne-welt" = nur die Spieldateien. Danach pruefen.sh und werkzeuge/bauen.py.
# Braucht Java 25, gcc, Python mit numpy und Pillow, ffmpeg und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
# Weltbau.java und bild.c gehören der Mech-Arena und der Rennstrecke, die Welt hat dieselbe Größe wie die Arena.
set -e
Q=$(cd "$(dirname "$0")" && pwd); M=$Q/../..; A=${ARBEIT:-/tmp/bikergang}; S=~/srv; J=$S/Server-0.8.3.jar; I=$Q/../inhalt/Server/Instances/HytaleBuddy_BikerGang
unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS; export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH; mkdir -p "$A"
python3 "$Q/welt.py" "$A/daten"; python3 "$Q/gen.py"; [ "$1" = ohne-welt ] && exit 0
python3 "$M/mech/quellen/stub.py"; python3 "$M/mecharena/quellen/stub_zusatz.py" "$S/stub"; python3 "$Q/stub_zusatz.py" "$S/stub"
rm -rf "$A/klassen" "$A/lauf"; mkdir -p "$A/klassen" "$A/lauf/mods/BikerGang"; javac -nowarn -cp "$J" -d "$A/klassen" "$M/mecharena/quellen/Weltbau.java"
echo '{"Group":"HytaleBuddy","Name":"Weltbau","Version":"1.0.0","Main":"Weltbau","ServerVersion":"*"}' > "$A/klassen/manifest.json"; (cd "$A/klassen"; zip -qr "$A/lauf/mods/Weltbau.jar" .)
# Nur die Blöcke laden, ohne Programm und ohne alte Welt
python3 - "$Q/../inhalt" "$A/lauf/mods/BikerGang" <<'P'
import json, shutil, sys
from pathlib import Path
q, z = map(Path, sys.argv[1:]); shutil.copytree(q / "Common", z / "Common"); shutil.copytree(q / "Server/Languages", z / "Server/Languages")
for f in (q / "Server/Item/Items/HytaleBuddy").glob("HB_Biker_*.json"):
    d = json.loads(f.read_text())
    if "BlockType" not in d: continue
    d["BlockType"].pop("Interactions", None); p = z / "Server/Item/Items" / f.name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d))
m = json.loads((q / "manifest.json").read_text()); m.pop("Main"); (z / "manifest.json").write_text(json.dumps(m))
P
cp -r "$M/mech/inhalt" "$A/lauf/mods/Mech"; echo '{"users":{},"groups":{}}' > "$A/lauf/permissions.json"
(cd "$A/lauf"; timeout 200 java -Xmx6g -Ddaten="$A/daten" -jar "$J" --assets "$S/stub" --bare --disable-sentry --disable-file-watcher --auth-mode offline > log.txt 2>&1 || true)
grep -a "BAU" "$A/lauf/log.txt"; rm -rf "$I/chunks"; cp -r "$A/lauf/bauwelt/chunks" "$I/chunks"; du -sh "$I/chunks"
# Vorschaubild
sed -E 's/#define N 512/#define N 256/;s/#define H 224/#define H 160/;s/#define O 256/#define O 128/' "$M/rennstrecke/quellen/bild.c" > "$A/bild.c"
gcc -O3 -march=native -fopenmp -w "$A/bild.c" -lm -o "$A/bild"; "$A/bild" "$A/daten" "$Q/farben.txt" "$A/vorschau.ppm" 1200 900 6 112 38 2 80 -32 70
BILD="$A/vorschau.ppm" python3 "$Q/gen.py"
