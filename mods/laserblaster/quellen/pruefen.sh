#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server, beides gleichzeitig (etwa 75 Sekunden):
# 1. alle Dateien laden, 2. Testwelt, in der eine Spieler-Attrappe mit allen Waffen schießt (WaffenProbe.java).
# Der Mech lädt mit, weil die Platzhalter für die Originaldateien seine Bilder und Klänge benutzen.
# Nur die Water Cannon prüfen: NUR_WASSER=1 bash pruefen.sh
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); MODS=$HIER/../..; SRV=~/srv; P=$SRV/waffen; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export PATH=/usr/lib/jvm/java-25-openjdk-amd64/bin:$PATH
rm -rf "$P"; mkdir -p "$P/laden/mods" "$P/welt/mods" "$P/welt/k"
python3 "$MODS/mech/quellen/stub.py"; python3 "$MODS/modspawner/quellen/stub_zusatz.py" $SRV/stub "$P/unbenutzt"
(cd "$MODS/mech/inhalt"; zip -qr "$P/laden/mods/Mech.jar" .); (cd "$HIER/../inhalt"; zip -qr "$P/laden/mods/Laserblaster.zip" .)
cp "$P"/laden/mods/* "$P/welt/mods/"; echo '{"users":{},"groups":{}}' > "$P/welt/permissions.json"
javac -nowarn -cp "$SRV/Server-0.8.3.jar" -d "$P/welt/k" "$HIER/WaffenProbe.java" 2>&1 | grep -A3 error || true
echo '{"Group":"HytaleBuddy","Name":"WaffenProbe","Version":"1.0.0","Main":"WaffenProbe","ServerVersion":"^0.8.0"}' > "$P/welt/k/manifest.json"; (cd "$P/welt/k"; zip -qr ../mods/WaffenProbe.jar .)
OPT="--assets $SRV/stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
(cd "$P/laden"; r=0; timeout 90 java -jar $SRV/Server-0.8.3.jar $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "== Laden: Ergebnis $r (0 = gut)" > erg.txt) &
(cd "$P/welt"; timeout 150 java -jar $SRV/Server-0.8.3.jar $OPT --bind 127.0.0.1:5531 > out.log 2>&1 || true) &
wait
# Hinweise "Knockback is deprecated" sind harmlos: Die alte Schreibweise funktioniert im Spiel.
cat "$P/laden/erg.txt"; sed 's/\x1b\[[0-9;]*m//g' "$P/laden/out.log" | perl -0pe 's/\[[^\n]*Failed to validate asset!\n(?:(?!\[20)[^\n]*\n)*?Results:\n\tWARNING: \w+Knockback is deprecated[^\n]*\n//g' | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|SERR\]\s+at|Enabled plugin|^\s*at |^\s*$|INFO|Duplicated Asset|sent unexpected chainingIndex" | cut -c1-420 || true
echo "== Testwelt"; sed 's/\x1b\[[0-9;]*m//g' "$P/welt/out.log" | grep -E "PROBE|SEVERE|WARN|Exception" | grep -vE "NoSuchFile|SERR\]\s+at |Knockback is deprecated|Failed to validate asset!|Listeners is empty|Duplicated Asset|sent unexpected chainingIndex" | cut -c1-420 || true
