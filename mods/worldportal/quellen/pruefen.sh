#!/bin/bash
# Prüft das Weltportal ohne Spiel mit dem echten Hytale-Server (etwa 1 Minute), vier Server gleichzeitig:
# laden: alle Dateien aller Mods; reise: eine Spieler-Attrappe reist in alle Welten und zurück (PortalProbe.java);
# eine: nur die Rennstrecke und eine fremde Mod sind installiert; keine: keine Mod mit einer Welt.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/portal; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
rm -rf "$P"; mkdir -p "$P/k" "$P"/{laden,reise,eine,keine}/mods
python3 "$MODS/mech/quellen/stub.py"; python3 "$MODS/modspawner/quellen/stub_zusatz.py" $SRV/stub "$P/grosse"
for z in mecharena towerdefense; do python3 "$MODS/$z/quellen/stub_zusatz.py" $SRV/stub; done
cut -d' ' -f1 "$MODS/rennstrecke/quellen/farben.txt" | grep . > "$P/namen.txt"; python3 "$MODS/rennstrecke/quellen/stub_zusatz.py" $SRV/stub "$P/namen.txt"
packe() { if grep -q '"Main"' "$MODS/$1/inhalt/manifest.json"; then (cd "$MODS/$1/inhalt"; zip -qr "$P/$2/mods/$1.jar" .); else cp -r "$MODS/$1/inhalt" "$P/$2/mods/$1"; fi; }
for m in "$MODS"/*/; do packe "$(basename "$m")" laden; done; cp -r "$P/laden/mods/." "$P/reise/mods/"
for f in eine keine; do packe mech $f; done  # Die Platzhalter brauchen die Dateien der Mechs, eine Welt haben sie nicht
packe worldportal eine; packe rennstrecke eine; python3 "$HIER/stub_zusatz.py" "$P/eine/mods/Fremd" kaputt; packe worldportal keine
javac -nowarn -cp "$J" -d "$P/k" "$HIER/PortalProbe.java" 2>&1 | grep -A3 error && exit 1 || true
echo '{"Group":"HytaleBuddy","Name":"PortalProbe","Version":"1.0.0","Main":"PortalProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"; port=5560
(cd "$P/laden"; r=0; timeout 110 java -Xmx2g -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
for f in reise:5 eine:2 keine:0; do n=${f%:*}; port=$((port + 1)); (cd "$P/k"; zip -qr "$P/$n/mods/PortalProbe.jar" .); echo '{"users":{},"groups":{}}' > "$P/$n/permissions.json"
  (cd "$P/$n"; timeout 110 java -Xmx3g -Dfall=$n -Danzahl=${f#*:} -jar "$J" $OPT --bind 127.0.0.1:$port > out.log 2>&1 || true) & done; wait
for f in laden reise eine keine; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused" | grep -vE "NoSuchFile.*Cosmetics|SERR\]\s+at |system terminal|asset watcher|UpdateModule|Listeners is empty|Failed to create HytaleServer|\.\.\. [0-9]+ more|Exception in thread: Thread..3,main|wrapInCompletion|Task took|Took too long|Duplicated Asset|Knockback is deprecated|Failed to validate asset!|CosmeticsModule|bound must be positive|ClientReady|cannot inherit world settings" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-420 || true
  [ $f = laden ] || python3 "$HIER/pruefe_menue.py" "$P/$f/befehle.txt" || true; done
