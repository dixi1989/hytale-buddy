#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server (etwa 100 Sekunden):
# 1. alle Dateien laden, 2. Testwelt mit allen Fahrzeugen und den Raketen, 3. Welt aus den alten Mods Sportwagen 1.0.1 und Traktor 1.0.1 mit der neuen Mod öffnen.
# pruefen.sh RocketCar prüft in der Testwelt nur dieses Fahrzeug, mehrere mit Komma.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); ALT=$HIER/../../../docs/downloads; SRV=~/srv; P=$SRV/fahrzeuge; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$HIER/stub.py"; rm -rf "$P"; mkdir -p "$P"/{laden,welt,alt}/mods "$P/k"; (cd "$HIER/../inhalt"; zip -qr "$P/Vehicles.jar" .)
javac -nowarn -cp "$SRV/Server-0.8.3.jar" -d "$P/k" "$HIER/FahrzeugProbe.java" 2>&1 | grep -A3 error || true
echo '{"Group":"HytaleBuddy","Name":"FahrzeugProbe","Version":"1.0.0","Main":"FahrzeugProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"; (cd "$P/k"; zip -qr ../Probe.jar .)
cp "$P/Vehicles.jar" "$P/laden/mods/"; cp "$P"/*.jar "$P/welt/mods/"; cp "$P/Probe.jar" "$ALT/Sportwagen-1.0.1.zip" "$ALT/Traktor-1.0.1.zip" "$P/alt/mods/"
for o in welt alt; do echo '{"users":{},"groups":{}}' > "$P/$o/permissions.json"; done
starte() { timeout 150 java $3 -jar $SRV/Server-0.8.3.jar --assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline $2 > "$1" 2>&1; }
(cd "$P/laden"; r=0; starte out.log "--validate-assets --shutdown-after-validate" || r=$?; echo "== Laden: Ergebnis $r (0 = gut)" > erg.txt) &
(cd "$P/welt"; starte out.log "--bind 127.0.0.1:5531" ${1:+-Dfahrzeuge=$1} || true) &
(cd "$P/alt"; starte out1.log "--bind 127.0.0.1:5532" -Dmodus=alt || true; rm mods/*.zip; cp "$P/Vehicles.jar" mods/; starte out2.log "--bind 127.0.0.1:5532" -Dmodus=neu || true) &
wait
cat "$P/laden/erg.txt"; sed 's/\x1b\[[0-9;]*m//g' "$P/laden/out.log" | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|SERR\]\s+at|Enabled plugin|^\s+at |INFO" | cut -c1-420 || true
for l in welt/out alt/out1 alt/out2; do echo "== $l"; sed 's/\x1b\[[0-9;]*m//g' "$P/$l.log" | grep -E "PROBE|SEVERE|WARN|Exception|hytalebuddy" | grep -vE "NoSuchFile|SERR\]\s+at [^h]|Failed to validate asset!|Duplicated Asset|Task took|dumb terminal|asset watcher|Update checker|ClientReady|Listeners is empty|wrapInCompletion" | cut -c1-520 || true; done
