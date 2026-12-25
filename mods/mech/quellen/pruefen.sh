#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server, alles gleichzeitig (etwa 50 Sekunden):
# 1. alle Dateien laden, 2. Testwelt für den Lauf-Mech (MechProbe.java), 3. Testwelt für den Flug-Mech (FlugProbe.java).
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); SRV=~/srv; P=$SRV/mech; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
python3 "$HIER/stub.py"; rm -rf "$P"; mkdir -p "$P/laden/mods"; (cd "$HIER/../inhalt"; zip -qr "$P/laden/mods/Mech.jar" .)
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd "$P/laden"; r=0; timeout 90 java -jar $SRV/Server-0.8.3.jar $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "== Laden: Ergebnis $r (0 = gut)" > erg.txt) &
port=5522
for n in MechProbe FlugProbe; do
  mkdir -p "$P/$n/mods" "$P/$n/k"; cp "$P/laden/mods/Mech.jar" "$P/$n/mods/"; echo '{"users":{},"groups":{}}' > "$P/$n/permissions.json"
  javac -nowarn -cp "$SRV/Server-0.8.3.jar" -d "$P/$n/k" "$HIER/$n.java" 2>&1 | grep -A3 error || true
  echo "{\"Group\":\"HytaleBuddy\",\"Name\":\"$n\",\"Version\":\"1.0.0\",\"Main\":\"$n\",\"ServerVersion\":\"^0.8.0\"}" > "$P/$n/k/manifest.json"; (cd "$P/$n/k"; zip -qr "../mods/$n.jar" .)
  port=$((port + 1)); (cd "$P/$n"; timeout 100 java -jar $SRV/Server-0.8.3.jar $OPT --bind 127.0.0.1:$port > out.log 2>&1 || true) &
done; wait
cat "$P/laden/erg.txt"; sed 's/\x1b\[[0-9;]*m//g' "$P/laden/out.log" | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|SERR\]\s+at|Enabled plugin|^\s+at |INFO" | cut -c1-420 || true
for n in MechProbe FlugProbe; do echo "== Testwelt $n"; sed 's/\x1b\[[0-9;]*m//g' "$P/$n/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|hytalebuddy" | grep -vE "NoSuchFile|SERR\]\s+at [^h]|Knockback is deprecated|Failed to validate asset!|Listeners is empty|wrapInCompletion|Duplicated Asset" | cut -c1-420 || true; done
