#!/bin/bash
# Prüft die Mod ohne Spiel mit dem echten Hytale-Server: 1. alle Dateien laden, 2. Testwelt mit MechProbe.java.
# Braucht Java 25 und ~/srv/Server-0.8.3.jar (von maven.hytale.com).
set -e
HIER=$(cd "$(dirname "$0")" && pwd); SRV=~/srv; unset JAVA_TOOL_OPTIONS _JAVA_OPTIONS
export JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64; export PATH=$JAVA_HOME/bin:$PATH
python3 "$HIER/stub.py"
OPT="--assets ../stub --bare --disable-sentry --disable-file-watcher --auth-mode offline"
sauber() { sed 's/\x1b\[[0-9;]*m//g' "$1" | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|SERR\]\s+at|Enabled plugin|^\s+at |INFO" | cut -c1-420; }
laden() { rm -rf $SRV/run1; mkdir -p $SRV/run1/mods; cd $SRV/run1; cp -r "$HIER/../inhalt" mods/Mech; r=0
  timeout 90 java -jar ../Server-0.8.3.jar $OPT --validate-assets --shutdown-after-validate > out.log 2>&1 || r=$?; echo "== Laden: Ergebnis $r (0 = gut)"; sauber out.log; }
probe() { rm -rf $SRV/run2; mkdir -p $SRV/run2/mods $SRV/run2/k; cd $SRV/run2; cp -r "$HIER/../inhalt" mods/Mech; echo '{"users":{},"groups":{}}' > permissions.json
  javac -nowarn -cp ../Server-0.8.3.jar -d k "$HIER/MechProbe.java" 2>&1 | grep -A3 "error" || true
  echo '{"Group":"HytaleBuddy","Name":"MechProbe","Version":"1.0.0","Main":"MechProbe","ServerVersion":"^0.8.0"}' > k/manifest.json; (cd k; zip -qr ../mods/MechProbe.jar .)
  timeout 90 java -jar ../Server-0.8.3.jar $OPT > out.log 2>&1 || true; echo "== Testwelt"; sed 's/\x1b\[[0-9;]*m//g' out.log | grep -E "PROBE|SEVERE|WARN|Exception" | grep -vE "NoSuchFile|SERR\]\s+at " | cut -c1-330; }
# beide Prüfungen gleichzeitig
laden > /tmp/mech-laden.txt 2>&1 & a=$!
[ -f "$HIER/MechProbe.java" ] && probe > /tmp/mech-probe.txt 2>&1 & b=$!
wait $a || true; wait $b || true; cat /tmp/mech-laden.txt; cat /tmp/mech-probe.txt 2>/dev/null || true
