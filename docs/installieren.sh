#!/usr/bin/env bash
# Lädt die neuesten Hytale-Mods und legt sie in den Mods-Ordner.
# Läuft auf dem Steam Deck und auf Linux-PCs, braucht kein Passwort und ändert sonst nichts.
#
# Nur bestimmte Mods:   bash installieren.sh Laserblaster
# Anderer Mods-Ordner:  HYTALE_MODS=/pfad/zu/Mods bash installieren.sh
set -euo pipefail

QUELLE="${HYTALE_MODS_QUELLE:-https://raw.githubusercontent.com/dixi1989/hytale-buddy/main/docs/downloads}"

fehler() { printf '\nFehler: %s\n' "$1" >&2; exit 1; }
lade() { curl -fsSL --retry 2 --connect-timeout 20 "$1" -o "$2"; }

# Alles steht in einer Funktion, damit bei abgebrochenem Download nichts halb ausgeführt wird.
main() {
    printf 'Hytale-Mods installieren\n\n'

    local ordner=() basis
    if [[ -n "${HYTALE_MODS:-}" ]]; then
        ordner=("$HYTALE_MODS")
    else
        for basis in "$HOME/.var/app/com.hypixel.HytaleLauncher/data/Hytale" \
                     "${XDG_DATA_HOME:-$HOME/.local/share}/Hytale"; do
            if [[ -d "$basis" ]]; then ordner+=("$basis/UserData/Mods"); fi
        done
    fi
    if (( ${#ordner[@]} == 0 )); then
        fehler 'Hytale wurde nicht gefunden. Bitte Hytale einmal starten, wieder schließen und es noch einmal versuchen.'
    fi

    # Nicht "local": Der trap läuft erst beim Beenden des Skripts.
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT
    lade "$QUELLE/liste.txt" "$tmp/liste.txt" || fehler 'Die Mod-Liste ließ sich nicht laden. Ist das Internet verbunden?'

    # Erst alles laden und prüfen, danach kopieren.
    local summe name version datei gesucht passt
    local namen=() dateien=() versionen=()
    while read -r summe name version datei; do
        [[ "$name" =~ ^[A-Za-z0-9_]+$ && "$datei" =~ ^[A-Za-z0-9_.-]+\.zip$ ]] || fehler 'Die Mod-Liste ist beschädigt.'
        if (( $# > 0 )); then
            passt=0
            for gesucht in "$@"; do if [[ "${gesucht,,}" == "${name,,}" ]]; then passt=1; fi; done
            if (( ! passt )); then continue; fi
        fi
        lade "$QUELLE/$datei" "$tmp/$datei" || fehler "$name ließ sich nicht laden."
        printf '%s  %s\n' "$summe" "$tmp/$datei" | sha256sum --check --status || fehler "$name kam beschädigt an. Bitte noch einmal versuchen."
        namen+=("$name"); versionen+=("$version"); dateien+=("$datei")
    done < "$tmp/liste.txt"
    (( ${#namen[@]} > 0 )) || fehler 'Keine passende Mod gefunden.'

    local ziel i alt rest
    for ziel in "${ordner[@]}"; do
        mkdir -p "$ziel"
        for i in "${!namen[@]}"; do
            cp "$tmp/${dateien[i]}" "$ziel/${dateien[i]}"
            # Ältere Versionen derselben Mod entfernen, sonst lädt Hytale sie doppelt.
            for alt in "$ziel/${namen[i]}"-*.zip; do
                rest="${alt##*/"${namen[i]}"-}"
                if [[ -f "$alt" && "${alt##*/}" != "${dateien[i]}" && "$rest" =~ ^[0-9]+(\.[0-9]+)*\.zip$ ]]; then rm -- "$alt"; fi
            done
            printf '  ✓ %s %s\n' "${namen[i]}" "${versionen[i]}"
        done
        printf '\nOrdner: %s\n' "$ziel"
    done
    printf '\nFertig! Jetzt noch in Hytale die Mods bei deiner Welt anhaken:\n'
    printf 'Rechtsklick auf die Welt, Mod anhaken, "Save World Settings".\n'
}

main "$@"
