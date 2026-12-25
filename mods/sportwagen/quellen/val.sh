. ~/work/env.sh; cd ~/srv/run; rm -rf mods/Sportwagen; cp -r /home/user/build/Sportwagen mods/
timeout 90 java -jar ../Server-0.8.3.jar --assets ../stub --bare --disable-sentry --disable-file-watcher --auth-mode offline --validate-assets --shutdown-after-validate > out.log 2>&1; echo rc $?
sed 's/\x1b\[[0-9;]*m//g' out.log | grep -vE "SERR\] *(at |java.nio.file.NoSuch.*Cosmetics)|Enabled plugin|\sat |INFO" | cut -c1-420
