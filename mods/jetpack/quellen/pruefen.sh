#!/bin/bash
# Prüft das Jetpack ohne Spiel mit dem echten Hytale-Server, beides gleichzeitig (etwa 60 Sekunden):
# 1. alle Dateien laden, 2. Testwelt zusammen mit Mechs, Fahrzeugen, Drache und Drohne (JetpackProbe.java).
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/jetpack; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$MODS/mech/quellen/stub.py"; rm -rf "$P"; mkdir -p "$P"/{laden,probe}/mods "$P/k"
for s in Alerted Hurt Run; do echo '{"Layers":[{"Files":["Sounds/HytaleBuddy/Mech/Laser.ogg"]}]}' > "$SRV/stub/Server/Audio/SoundEvents/SFX_Tiger_Sabertooth_$s.json"; done
echo '{"MaxStack":1,"Armor":{"ArmorSlot":"Chest"}}' > $SRV/stub/Server/Item/Items/Testpanzer.json
(cd "$MODS/mech/inhalt"; zip -qr "$P/laden/mods/Mech.jar" .); (cd "$MODS/kids-vehicles/inhalt"; zip -qr "$P/laden/mods/Vehicles.jar" .); for m in riding-animals drone; do (cd "$MODS/$m/inhalt"; zip -qr "$P/laden/mods/$m.jar" .); done; (cd "$HIER/../inhalt"; zip -qr "$P/laden/mods/Jetpack.jar" .); cp "$P"/laden/mods/* "$P/probe/mods/"
javac -nowarn -cp "$J" -d "$P/k" "$HIER/JetpackProbe.java" 2>&1 | grep -A3 error && exit 1 || true
echo '{"Group":"HytaleBuddy","Name":"JetpackProbe","Version":"1.0.0","Main":"JetpackProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"; (cd "$P/k"; zip -qr "$P/probe/mods/JetpackProbe.jar" .)
echo '{"users":{},"groups":{}}' > "$P/probe/permissions.json"; OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd "$P/laden"; r=0; timeout 90 java -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
(cd "$P/probe"; timeout 130 java -jar "$J" $OPT --bind 127.0.0.1:5531 > out.log 2>&1 || true) &
wait
for f in laden probe; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused|hytalebuddy" | grep -vE "NoSuchFile|SERR\]\s+at [^h]|Knockback is deprecated|Failed to validate asset!|Listeners is empty|wrapInCompletion|Duplicated Asset|Enabled plugin" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-420 || true; done
