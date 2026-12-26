#!/bin/bash
# Baut die Rennwelt komplett neu. Braucht Java 25, Python mit numpy und Pillow und den Hytale-Server (SRV zeigt auf den Ordner mit der JAR-Datei und stub/).
set -e
Q=$(cd "$(dirname "$0")" && pwd); A=${ARBEIT:-/tmp/rennstrecke}; S=${SRV:-$HOME/srv}; J=$S/Server-0.8.3.jar
mkdir -p "$A"; python3 "$Q/welt.py" "$A/daten"; python3 "$Q/pruefe_welt.py" "$A/daten"; python3 "$Q/gen.py" "$Q/../inhalt"
python3 "$Q/stub_zusatz.py" "$S/stub" "$A/daten/namen.txt"
rm -rf "$A/klassen" "$A/lauf"; mkdir -p "$A/klassen" "$A/lauf/mods"; javac -nowarn -cp "$J" -d "$A/klassen" "$Q/Weltbau.java"
echo '{"Group":"HytaleBuddy","Name":"Weltbau","Version":"1.0.0","Main":"Weltbau","ServerVersion":"*"}' > "$A/klassen/manifest.json"
(cd "$A/klassen" && zip -qr "$A/lauf/mods/Weltbau.jar" .); mkdir "$A/lauf/mods/Rennstrecke"; cp -r "$Q/../inhalt/Common" "$Q/../inhalt/manifest.json" "$A/lauf/mods/Rennstrecke/"
mkdir "$A/lauf/mods/Rennstrecke/Server"; cp -r "$Q/../inhalt/Server/Item" "$Q/../inhalt/Server/Languages" "$A/lauf/mods/Rennstrecke/Server/"
I="$Q/../inhalt/Server/Instances/HytaleBuddy_Rennstrecke"
mkdir -p "$A/lauf/mods/Rennstrecke/Server/Instances/HytaleBuddy_Rennstrecke"; cp "$I/instance.bson" "$A/lauf/mods/Rennstrecke/Server/Instances/HytaleBuddy_Rennstrecke/"
(cd "$Q/../../kids-vehicles/inhalt" && zip -qr "$A/lauf/mods/Kids-Vehicles.jar" .)     # die Platzhalter aus stub.py brauchen dessen Modell
echo "{}" > "$A/lauf/permissions.json"; cd "$A/lauf"; timeout 280 java -Xmx6g -Ddaten="$A/daten" -jar "$J" --assets "$S/stub" --bare --disable-sentry --disable-file-watcher --auth-mode offline > log.txt 2>&1 || true
grep -a "BAU" log.txt; rm -rf "$I/chunks"; cp -r bauwelt/chunks "$I/chunks"; du -sh "$I/chunks"
