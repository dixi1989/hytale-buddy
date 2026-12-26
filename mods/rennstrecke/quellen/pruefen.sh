#!/bin/bash
# Prueft die fertige Mod als JAR auf dem echten Server (nach bauen.sh aufrufen, gleiche Umgebung).
set -e
Q=$(cd "$(dirname "$0")" && pwd); A=${ARBEIT:-/tmp/rennstrecke}; S=${SRV:-$HOME/srv}; J=$S/Server-0.8.3.jar; L=$A/pruef
python3 "$Q/../../kids-vehicles/quellen/stub.py"; python3 "$Q/stub_zusatz.py" "$S/stub" "$A/daten/namen.txt"
rm -rf "$L" "$A/pk"; mkdir -p "$L/mods" "$A/pk"; javac -nowarn -cp "$J" -d "$A/pk" "$Q/Pruefung.java" 2>&1 | grep -v "^Note" || true
echo '{"Group":"HytaleBuddy","Name":"Pruefung","Version":"1.0.0","Main":"Pruefung","ServerVersion":"*"}' > "$A/pk/manifest.json"; (cd "$A/pk" && zip -qr "$L/mods/Pruefung.jar" .)
(cd "$Q/../inhalt" && zip -qr "$L/mods/Rennstrecke.jar" .); (cd "$Q/../../kids-vehicles/inhalt" && zip -qr "$L/mods/Kids-Vehicles.jar" .); echo '{}' > "$L/permissions.json"; cd "$L"
for z in false true; do timeout 150 java -Xmx6g -Dzweiter=$z -Ddaten="$A/daten" -jar "$J" --assets "$S/stub" --bare --disable-sentry --disable-file-watcher --auth-mode offline > log_$z.txt 2>&1 || true; grep -ao "PRUEF .*" log_$z.txt; done
