#!/bin/bash
# Prueft den Fahrzeug-Automaten auf dem echten Server: in einer Rennwelt aus Version 1.0.1 (wie bei einem Update) und in einer neuen Welt ohne Fahrzeug-Mods.
# Braucht dasselbe wie pruefen.sh, dauert etwa 45 Sekunden.
set -e
Q=$(cd "$(dirname "$0")" && pwd); A=${ARBEIT:-/tmp/rennstrecke}/automat; S=${SRV:-$HOME/srv}; J=$S/Server-0.8.3.jar; M=$Q/../..
python3 "$M/mech/quellen/stub.py"; python3 "$Q/stub_zusatz.py" "$S/stub" "${ARBEIT:-/tmp/rennstrecke}/daten/namen.txt"
rm -rf "$A"; mkdir -p "$A/pk" "$A/update/mods" "$A/leer/mods"; javac -nowarn -cp "$J" -d "$A/pk" "$Q/AutomatProbe.java" 2>&1 | (! grep -A3 error)
echo '{"Group":"HytaleBuddy","Name":"AutomatProbe","Version":"1.0.0","Main":"AutomatProbe","ServerVersion":"*"}' > "$A/pk/manifest.json"
packe() { (cd "$1" && zip -qr "$2" .); }
for l in update leer; do echo '{"users":{},"groups":{}}' > "$A/$l/permissions.json"; packe "$A/pk" "$A/$l/mods/Probe.jar"; done
packe "$Q/../inhalt" "$A/neu.jar"; cp "$A/neu.jar" "$A/leer/mods/Rennstrecke.jar"
cp "$M/../docs/downloads/Rennstrecke-1.0.1.zip" "$A/update/mods/Rennstrecke.zip"
# Die Platzhalter aus stub.py brauchen Modell und Klaenge des Mechs. Ohne Fahrzeug-Mods bekommen sie nur diese, keine Gegenstaende.
K=$A/leer/mods/Platzhalter; mkdir -p "$K/Server"; cp -r "$M/mech/inhalt/Common" "$K/"; cp -r "$M/mech/inhalt/Server/Models" "$K/Server/"
echo '{"Group":"HytaleBuddy","Name":"Platzhalter","Version":"1.0.0","ServerVersion":"*","IncludesAssetPack":true}' > "$K/manifest.json"
for m in kids-vehicles mech; do packe "$M/$m/inhalt" "$A/update/mods/$m.jar"; done
lauf() { (cd "$A/$1"; timeout 100 java -Xmx3g -Dlauf=$2 -jar "$J" --assets "$S/stub" --bare --disable-sentry --disable-file-watcher --auth-mode offline --bind 127.0.0.1:$3 > "log_$2.txt" 2>&1 || true); }
lauf leer leer 5531 & 
lauf update alt 5532
rm "$A/update/mods/Rennstrecke.zip"; cp "$A/neu.jar" "$A/update/mods/Rennstrecke.jar"
lauf update neu 5532; wait
for f in "$A/update/log_alt.txt" "$A/update/log_neu.txt" "$A/leer/log_leer.txt"; do echo "== $(basename "$f")"; sed 's/\x1b\[[0-9;]*m//g' "$f" | grep -aE "PROBE|SEVERE|WARN|Exception" | grep -avE "terminal|asset watcher|Duplicated Asset|Knockback|Interaction\] Failed|UpdateModule|ClientReady|HytaleServer$|CompletableFuture|main,5,main|7 more|NoSuchFile|SERR\]\s+at |Listeners is empty|ServerManager" | cut -c1-900; done
