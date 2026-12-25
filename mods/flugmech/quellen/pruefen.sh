#!/bin/bash
# Prüft den Flug-Mech ohne Spiel mit dem echten Hytale-Server, zusammen mit dem Lauf-Mech (mods/mech):
# 1. alle Dateien laden, 2. Testwelt mit einer Spieler-Attrappe (FlugProbe.java), 3. Laden ohne den Lauf-Mech.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$MODS/mech/quellen/stub.py"
rm -rf $SRV/fm1 $SRV/fm2 $SRV/fm3; mkdir -p $SRV/fm1/mods $SRV/fm2/mods $SRV/fm2/k $SRV/fm3/mods
for n in 1 2 3; do (cd "$HIER/../inhalt"; zip -qr $SRV/fm$n/mods/Flugmech.jar .); done
cp -r "$MODS/mech/inhalt" $SRV/fm1/mods/Mech; cp -r "$MODS/mech/inhalt" $SRV/fm2/mods/Mech
# Die Platzhalter leihen sich Bilder und Klänge vom Lauf-Mech, ohne ihn brauchen sie eine Kopie.
mkdir -p $SRV/fm3/mods/Ersatz; cp -r "$MODS/mech/inhalt/Common" $SRV/fm3/mods/Ersatz/; mkdir -p $SRV/fm3/mods/Ersatz/Server/Models; cp "$MODS/mech/inhalt/Server/Models/HytaleBuddy/Mech.json" $SRV/fm3/mods/Ersatz/Server/Models/
cp -r "$MODS/mech/inhalt/Server/Audio" $SRV/fm3/mods/Ersatz/Server/; echo '{"Group":"Test","Name":"Ersatz","Version":"1.0.0","ServerVersion":"^0.8.0","IncludesAssetPack":true}' > $SRV/fm3/mods/Ersatz/manifest.json
echo '{"users":{},"groups":{}}' > $SRV/fm2/permissions.json
javac -nowarn -cp "$SRV/Server-0.8.3.jar" -d $SRV/fm2/k "$HIER/FlugProbe.java" 2>&1 | grep -A3 error || true
echo '{"Group":"HytaleBuddy","Name":"FlugProbe","Version":"1.0.0","Main":"FlugProbe","ServerVersion":"^0.8.0"}' > $SRV/fm2/k/manifest.json; (cd $SRV/fm2/k; zip -qr ../mods/FlugProbe.jar .)
OPT="--assets ../stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
laden() { cd $SRV/$1; r=0; timeout 90 java -jar ../Server-0.8.3.jar $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "== $2: Ergebnis $r (0 = gut)" > erg.txt; }
laden fm1 "Laden mit Lauf-Mech" & laden fm3 "Laden allein" &
(cd $SRV/fm2; timeout 100 java -jar ../Server-0.8.3.jar $OPT --bind 127.0.0.1:5522 > out.log 2>&1 || true) &
wait
sauber() { sed 's/\x1b\[[0-9;]*m//g' "$1" | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|SERR\]\s+at|Enabled plugin|^\s+at |INFO" | cut -c1-420; }
for n in 1 3; do cat $SRV/fm$n/erg.txt; sauber $SRV/fm$n/out.log || true; done
echo "== Testwelt"; sed 's/\x1b\[[0-9;]*m//g' $SRV/fm2/out.log | grep -E "PROBE|SEVERE|WARN|Exception|hytalebuddy" | grep -vE "NoSuchFile|SERR\]\s+at [^h]" | cut -c1-420 || true
