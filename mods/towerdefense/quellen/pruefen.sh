#!/bin/bash
# Prüft die fertige Burgverteidigung ohne Spiel mit dem echten Hytale-Server, zusammen mit allen anderen Mods (nach bauen.sh aufrufen):
# 1. alle Dateien laden, 2. Testspiele mit einer Spieler-Attrappe (TdProbe.java). Beliebige Auswahl: pruefen.sh laden menue
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; J=$SRV/Server-0.8.3.jar; P=$SRV/tdp; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH; FAELLE=${*:-laden menue luft kraft gepaeck kombi anfang mitte ende verlieren umbau dunkel dunkel1 dunkel2 dunkel3 dunkel4 dunkelohne}
rm -rf "$P"; mkdir -p "$P/k" "$P/mods"; python3 "$MODS/mech/quellen/stub.py"; python3 "$MODS/modspawner/quellen/stub_zusatz.py" $SRV/stub "$P/fremd"; python3 "$HIER/stub_zusatz.py" $SRV/stub
packe() { if grep -q '"Main"' "$1/inhalt/manifest.json"; then (cd "$1/inhalt"; zip -qr "$P/mods/$(basename "$1").jar" .); else cp -r "$1/inhalt" "$P/mods/$(basename "$1")"; fi; }
for m in "$MODS"/*/ $ZUSATZ; do packe "${m%/}"; done
if [ -f "$HIER/../../rennstrecke/quellen/stub_zusatz.py" ]; then python3 - "$P/namen.txt" "$MODS" <<'E2'
import sys
open(sys.argv[1], "w").write("\n".join(n.split()[0] for n in open(sys.argv[2] + "/rennstrecke/quellen/farben.txt") if n.strip()))
E2
python3 "$MODS/rennstrecke/quellen/stub_zusatz.py" $SRV/stub "$P/namen.txt"; fi
javac -nowarn -cp "$J" -d "$P/k" "$HIER/TdProbe.java" 2>&1 | grep -A3 error || true
echo '{"Group":"HytaleBuddy","Name":"TdProbe","Version":"1.0.0","Main":"TdProbe","ServerVersion":"^0.8.0"}' > "$P/k/manifest.json"; (cd "$P/k"; zip -qr "$P/TdProbe.jar" .)
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"; port=5541
for f in $FAELLE; do
  mkdir -p "$P/$f"; cp -r "$P/mods" "$P/$f/mods"; echo '{"users":{},"groups":{}}' > "$P/$f/permissions.json"
  if [ $f = laden ]; then (cd "$P/$f"; r=0; timeout 120 java -jar "$J" $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "Ergebnis $r (0 = gut)" > erg.txt) &
  else while [ $(jobs -rp | wc -l) -ge 4 ]; do sleep 1; done; cp "$P/TdProbe.jar" "$P/$f/mods/"; port=$((port + 1)); (cd "$P/$f"; timeout 560 java -Xmx2g $EXTRA -Dfall=$f -Dplan="$HIER/plan_dunkel.txt" -jar "$J" $OPT --bind 127.0.0.1:$port > out.log 2>&1 || true) & fi
done; wait
for f in $FAELLE; do echo "== $f"; cat "$P/$f/erg.txt" 2>/dev/null || true; sed 's/\x1b\[[0-9;]*m//g' "$P/$f/out.log" | grep -E "PROBE|SEVERE|WARN|Exception|Caused" | grep -vE "NoSuchFile.*Cosmetics|SERR\]\s+at |system terminal|asset watcher|UpdateModule|Listeners is empty|Failed to create HytaleServer|ClientReady|\\.\\.\\. [0-9]+ more|Exception in thread: Thread..3,main|wrapInCompletion|Task took|Took too long|DrainPlayerFromWorldEvent|InstanceEntityConfig|Duplicated Asset|Knockback is deprecated|Failed to validate asset!|CosmeticsModule|bound must be positive" | sed 's/^.*\[SOUT\] PROBE//' | cut -c1-900 || true; done
ls "$P"/*/befehle.txt > /dev/null 2>&1 && python3 "$HIER/pruefe_menue.py" "$P"/*/befehle.txt
