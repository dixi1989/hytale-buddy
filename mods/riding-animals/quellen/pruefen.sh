#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server, beides gleichzeitig (etwa 30 Sekunden):
# 1. alle Dateien laden, 2. Testwelt (TierProbe.java): rufen, aufsteigen, reiten, springen, absteigen.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/tiere; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$HIER/../../kids-vehicles/quellen/stub.py"; rm -rf "$P"; mkdir -p "$P"/{laden,probe}/mods "$P/k"
# Die Platzhalter brauchen das Modell des Sportwagens. Dazu kommen die Tigergeräusche des Spiels, die nur dort vorhanden sind.
for s in Alerted Hurt Run; do echo '{"Layers":[{"Files":["Sounds/HytaleBuddy/Sportwagen/Motor_Start.ogg"]}]}' > "$SRV/stub/Server/Audio/SoundEvents/SFX_Tiger_Sabertooth_$s.json"; done
(cd "$HIER/../../kids-vehicles/inhalt"; zip -qr "$P/laden/mods/Kids-Vehicles.jar" .); (cd "$HIER/../inhalt"; zip -qr "$P/laden/mods/Riding-Animals.zip" .); cp "$P"/laden/mods/* "$P/probe/mods/"
javac -nowarn -cp "$J" -d "$P/k" "$HIER/TierProbe.java" 2>&1 | grep -A3 error && exit 1 || true
echo '{"Group":"HytaleBuddy","Name":"TierProbe","Version":"1.0.0","Main":"TierProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"; (cd "$P/k"; zip -qr "$P/probe/mods/TierProbe.jar" .)
echo '{"users":{},"groups":{}}' > "$P/probe/permissions.json"; OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd "$P/laden"; r=0; timeout 90 java -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
(cd "$P/probe"; timeout 90 java -jar "$J" $OPT --bind 127.0.0.1:5531 > out.log 2>&1 || true) &
wait
for f in laden probe; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused|HB_Tiger" | grep -vE "NoSuchFile|SERR\]\s+at |Failed to validate asset!|Listeners is empty|wrapInCompletion|Duplicated Asset|Enabled plugin|dumb terminal|asset watcher|Update checker|Task took|ClientReady|Failed to create HytaleServer|... 7 more|Thread\[#3,main" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-420 || true; done
