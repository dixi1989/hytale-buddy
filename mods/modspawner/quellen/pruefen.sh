#!/bin/bash
# Prüft den Mod-Spawner ohne Spiel mit dem echten Hytale-Server, zusammen mit allen anderen Mods aus diesem Projekt:
# 1. alle Dateien laden, 2. Testwelt, in der eine Spieler-Attrappe das Gerät hinstellt und bedient (SpawnerProbe.java).
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
rm -rf $SRV/ms1 $SRV/ms2; mkdir -p $SRV/ms1/mods $SRV/ms2/mods $SRV/ms2/k
python3 "$MODS/mech/quellen/stub.py"; python3 "$HIER/stub_zusatz.py" $SRV/stub $SRV/ms1/mods/Grosse_Mod
for m in "$MODS"/*/; do n=$(basename "$m"); if [ $n = modspawner ]; then continue; fi
  # Mods mit eigenem Programm laden nur als JAR
  if grep -q '"Main"' "$m/inhalt/manifest.json"; then (cd "$m/inhalt"; zip -qr "$SRV/ms1/mods/$n.jar" .); else cp -r "$m/inhalt" "$SRV/ms1/mods/$n"; fi; done
# Tigergeräusche des Spiels, die nur dort vorhanden sind (für Riding Animals)
for s in Alerted Hurt Run; do echo '{"Layers":[{"Files":["Sounds/HytaleBuddy/Mech/Laser.ogg"]}]}' > "$SRV/stub/Server/Audio/SoundEvents/SFX_Tiger_Sabertooth_$s.json"; done
for z in mecharena towerdefense; do python3 "$MODS/$z/quellen/stub_zusatz.py" $SRV/stub; done
(cd "$HIER/../inhalt"; zip -qr $SRV/ms1/mods/ModSpawner-Test.jar .)
cp -r $SRV/ms1/mods/. $SRV/ms2/mods/; echo '{"users":{},"groups":{}}' > $SRV/ms2/permissions.json
javac -nowarn -cp "$SRV/Server-0.8.3.jar" -d $SRV/ms2/k "$HIER/SpawnerProbe.java" 2>&1 | grep -A3 error || true
echo '{"Group":"HytaleBuddy","Name":"SpawnerProbe","Version":"1.0.0","Main":"SpawnerProbe","ServerVersion":"^0.8.0"}' > $SRV/ms2/k/manifest.json; (cd $SRV/ms2/k; zip -qr ../mods/SpawnerProbe.jar .)
OPT="--assets ../stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd $SRV/ms1; r=0; timeout 100 java -jar ../Server-0.8.3.jar $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "== Laden: Ergebnis $r (0 = gut)" > erg.txt) &
(cd $SRV/ms2; timeout 100 java -jar ../Server-0.8.3.jar $OPT --bind 127.0.0.1:5521 > out.log 2>&1 || true) &
wait
cat $SRV/ms1/erg.txt; sed 's/\x1b\[[0-9;]*m//g' $SRV/ms1/out.log | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|SERR\]\s+at|Enabled plugin|^\s+at |INFO" | cut -c1-420 || true
echo "== Testwelt"; sed 's/\x1b\[[0-9;]*m//g' $SRV/ms2/out.log | grep -E "PROBE|SEVERE|WARN|Exception" | grep -vE "NoSuchFile|SERR\]\s+at " | cut -c1-900 || true
python3 "$HIER/pruefe_menue.py" $SRV/ms2/befehle.txt
