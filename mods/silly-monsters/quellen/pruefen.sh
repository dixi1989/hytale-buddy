#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server, alles gleichzeitig (etwa 50 Sekunden):
# 1. alle Dateien laden, 2. fünf Testwelten mit einer Spieler-Attrappe (MonsterProbe.java). Beliebige Auswahl: pruefen.sh laden fern
# Flugbahnen anzeigen: SPUR=-Dspur=1 bash pruefen.sh fern
# Der Mech lädt mit, weil die Platzhalter für die Originaldateien seine Bilder und Klänge benutzen.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/monster; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH; FAELLE=${*:-laden nah mittel fern ruhe sieg}
python3 "$MODS/mech/quellen/stub.py"; rm -rf "$P"; mkdir -p "$P/k" "$P/mods"
(cd "$MODS/mech/inhalt"; zip -qr "$P/mods/Mech.jar" .); (cd "$HIER/../inhalt"; zip -qr "$P/mods/Silly-Monsters.zip" .)
javac -nowarn -cp "$J" -d "$P/k" "$HIER/MonsterProbe.java" 2>&1 | grep -A3 error && exit 1 || true
echo '{"Group":"HytaleBuddy","Name":"MonsterProbe","Version":"1.0.0","Main":"MonsterProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"; (cd "$P/k"; zip -qr "$P/MonsterProbe.jar" .)
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"; port=5541
for f in $FAELLE; do
  mkdir -p "$P/$f"; cp -r "$P/mods" "$P/$f/mods"; echo '{"users":{},"groups":{}}' > "$P/$f/permissions.json"
  if [ $f = laden ]; then (cd "$P/$f"; r=0; timeout 90 java -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
  else cp "$P/MonsterProbe.jar" "$P/$f/mods/"; port=$((port + 1)); (cd "$P/$f"; timeout 110 java -Xmx1500m -Dfall=$f $SPUR -jar "$J" $OPT --bind 127.0.0.1:$port > out.log 2>&1 || true) & fi
done; wait
# Hinweise "Knockback is deprecated" sind harmlos: Die alte Schreibweise funktioniert im Spiel.
for f in $FAELLE; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused|HB_Poop" | grep -vE "NoSuchFile|SERR\]\s+at |Knockback is deprecated|^(Id|Path): |Failed to validate asset!|Listeners is empty|wrapInCompletion|Duplicated Asset|dumb terminal|asset watcher|Update checker|UpdateModule|system terminal|Task took|Took too long|ClientReady|Failed to create HytaleServer|\.\.\. [0-9]+ more|Thread\[#3,main|Exception in thread: Thread..3" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-600 || true; done
