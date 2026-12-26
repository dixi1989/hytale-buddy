#!/bin/bash
# Prüft die Drohne ohne Spiel mit dem echten Hytale-Server, alles gleichzeitig (etwa 50 Sekunden):
# 1. alle Dateien laden, 2. drei Testwelten zusammen mit Mechs, Fahrzeugen und Jetpack (DrohnenProbe.java, Teil 1 bis 3).
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/drone; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$MODS/mech/quellen/stub.py"; rm -rf "$P"; mkdir -p "$P"/{laden,teil1,teil2,teil3}/mods "$P/k"
for m in mech kids-vehicles jetpack drone; do (cd "$MODS/$m/inhalt"; zip -qr "$P/laden/mods/$m.jar" .); done
javac -nowarn -encoding UTF-8 -cp "$J" -d "$P/k" "$HIER/DrohnenProbe.java" 2>&1 | grep -A3 error && exit 1 || true
echo '{"Group":"HytaleBuddy","Name":"DrohnenProbe","Version":"1.0.0","Main":"DrohnenProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"; (cd "$P/k"; zip -qr "$P/DrohnenProbe.jar" .)
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd "$P/laden"; r=0; timeout 90 java -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
for t in 1 2 3; do
  cp "$P"/laden/mods/* "$P/DrohnenProbe.jar" "$P/teil$t/mods/"; echo '{"users":{},"groups":{}}' > "$P/teil$t/permissions.json"
  (cd "$P/teil$t"; timeout 120 java -Dteil=$t -jar "$J" $OPT --bind 127.0.0.1:554$t > out.log 2>&1 || true) &
done
wait
for f in laden teil1 teil2 teil3; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused|hytalebuddy" | grep -vE "NoSuchFile|SERR\]\s+at [^h]|Knockback is deprecated|Failed to validate asset!|Listeners is empty|wrapInCompletion|Duplicated Asset|Enabled plugin|ClientReady" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-420 || true; done
