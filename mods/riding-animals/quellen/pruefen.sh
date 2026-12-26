#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server, alles gleichzeitig (etwa 110 Sekunden):
# 1. alle Dateien laden, 2. Testwelt für den Tiger (TierProbe.java), 3. Testwelt für den Drachen (DrachenProbe.java), zusammen mit Jetpack, Mechs und Drohne.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/tiere; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$MODS/mech/quellen/stub.py"; rm -rf "$P"; mkdir -p "$P/laden/mods"
# Die Platzhalter brauchen Bilder und Klänge der Mechs. Dazu kommen die Tigergeräusche des Spiels, die nur dort vorhanden sind.
for s in Alerted Hurt Run; do echo '{"Layers":[{"Files":["Sounds/HytaleBuddy/Mech/Laser.ogg"]}]}' > "$SRV/stub/Server/Audio/SoundEvents/SFX_Tiger_Sabertooth_$s.json"; done
# Die Spielerfigur, damit der Reiter auf dem Drachen entsteht.
echo '{"Model":"NPC/HytaleBuddy/Mech/Model.blockymodel","Texture":"NPC/HytaleBuddy/Mech/Texture.png","EyeHeight":1.6,"HitBox":{"Min":{"X":-0.3,"Y":0,"Z":-0.3},"Max":{"X":0.3,"Y":1.8,"Z":0.3}},"AnimationSets":{"Idle":{"Animations":[{"Animation":"NPC/HytaleBuddy/Mech/Animations/Ducken.blockyanim"}]},"Fly":{"Animations":[{"Animation":"NPC/HytaleBuddy/Mech/Animations/Ducken.blockyanim"}]}}}' > "$SRV/stub/Server/Models/Player.json"
(cd "$MODS/mech/inhalt"; zip -qr "$P/laden/mods/Mech.jar" .); (cd "$MODS/jetpack/inhalt"; zip -qr "$P/laden/mods/Jetpack.jar" .); (cd "$MODS/drone/inhalt"; zip -qr "$P/laden/mods/Drone.jar" .); (cd "$HIER/../inhalt"; zip -qr "$P/laden/mods/Riding-Animals.jar" .)
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd "$P/laden"; r=0; timeout 90 java -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
port=5531
for n in TierProbe DrachenProbe; do
  mkdir -p "$P/$n/mods" "$P/$n/k"; cp "$P"/laden/mods/* "$P/$n/mods/"; echo '{"users":{},"groups":{}}' > "$P/$n/permissions.json"
  javac -nowarn -cp "$J" -d "$P/$n/k" "$HIER/$n.java" 2>&1 | grep -A3 error && exit 1 || true
  echo "{\"Group\":\"HytaleBuddy\",\"Name\":\"$n\",\"Version\":\"1.0.0\",\"Main\":\"$n\",\"ServerVersion\":\"^0.8.0\"}" > "$P/$n/k/manifest.json"; (cd "$P/$n/k"; zip -qr "../mods/$n.jar" .)
  port=$((port + 1)); (cd "$P/$n"; timeout 160 java -jar "$J" $OPT --bind 127.0.0.1:$port > out.log 2>&1 || true) &
done; wait
for f in laden TierProbe DrachenProbe; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused|HB_Tiger|HB_Dragon|hytalebuddy" | grep -vE "NoSuchFile|SERR\]\s+at [^h]|Knockback is deprecated|^(Id|Path): |Failed to validate asset!|Listeners is empty|wrapInCompletion|Duplicated Asset|Enabled plugin|dumb terminal|asset watcher|Update checker|Task took|ClientReady|Failed to create HytaleServer|... 7 more|Thread\[#3,main" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-480 || true; done
