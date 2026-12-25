#!/usr/bin/env bash
# Hytale-Mods verwalten: installieren, aktualisieren und entfernen.
# Läuft auf dem Steam Deck und auf Linux-PCs und braucht kein Passwort.
#
# Ohne Angaben erscheint ein Fenster mit allen Mods (im Terminal eine Liste mit Nummern).
# Beim ersten Mal kommt „Hytale-Mods“ auf den Desktop und ins Startmenü. Dieser Starter
# lädt jedes Mal die neueste Fassung dieses Skripts, es muss also nie neu geladen werden.
#
# Ohne Fragen installieren:   bash installieren.sh Laserblaster Traktor   oder   bash installieren.sh --alle
# Anderer Mods-Ordner:        HYTALE_MODS=/pfad/zu/Mods bash installieren.sh
# Fenster oder Terminal:      HYTALE_OBERFLAECHE=kdialog, zenity, text oder gross (Big Picture, mit Controller)
# In die Steam-Bibliothek:    bash installieren.sh --steam   (danach auch im Big-Picture- und Spielmodus zu starten)
set -euo pipefail

PROJEKT="${HYTALE_MODS_PROJEKT:-https://raw.githubusercontent.com/dixi1989/hytale-buddy/main/docs}"
TITEL='Hytale-Mods'

lade() { curl -fsSL --retry 2 --connect-timeout 20 "$1" -o "$2"; }

fehler() {
    case "${ui:-text}" in
        kdialog) kdialog --title "$TITEL" --error "$1" </dev/null >/dev/null 2>&1 || true ;;
        zenity) zenity --error --no-markup --title "$TITEL" --width 480 --text "$1" </dev/null >/dev/null 2>&1 || true ;;
        gross) grossbild meldung "$1" || true ;;
    esac
    printf '\nFehler: %s\n' "$1" >&2
    exit 1
}

abbruch() { printf '\nAbgebrochen. An deinen Mods wurde nichts geändert.\n'; exit 0; }

waehle_oberflaeche() {
    local programm
    if [[ -n "${HYTALE_OBERFLAECHE:-}" ]]; then ui="$HYTALE_OBERFLAECHE"; return; fi
    ui=text
    if [[ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then return; fi
    # Zenity zuerst, auch unter KDE: Es zeigt echte Kästchen zum Anhaken, kdialog nur blau markierte Zeilen.
    for programm in zenity kdialog; do
        if command -v "$programm" >/dev/null; then ui="$programm"; break; fi
    done
    # Auf dem Steam Deck auch die Zeilen von kdialog so groß, dass man sie mit dem Finger trifft.
    if grep -qs '^ID=steamos' /etc/os-release; then export QT_SCALE_FACTOR=1.25; fi
}

# Die große Ansicht zeichnet ein Python-Programm, das mit Controller und Finger bedient wird.
grossbild() { python3 -I "$tmp/grossbild.py" "$@"; }

lade_grossbild() {
    if ! command -v python3 >/dev/null || ! lade "$PROJEKT/grossbild.py" "$tmp/grossbild.py"; then
        ui=text
        printf '\nDie große Ansicht ließ sich nicht laden. Ist das Internet verbunden?\nDas Fenster schließt sich gleich.\n'
        sleep 15
        exit 1
    fi
}

# --- Fragen an den Spieler. Jede gibt es als Fenster und im Terminal. ---

# auswahl TEXT KNOPF: zeigt die Zeilen aus "zeilen", vorausgewählt nach "an" (0/1), und schreibt die Antwort nach "an".
auswahl() {
    local text="$1" knopf="$2" antwort='' args=() i eingabe
    case "$ui" in
        kdialog)
            text+=$'\n''Antippen wechselt: Blau markiert heißt, der Haken ist gesetzt.'
            for i in "${!zeilen[@]}"; do
                args+=("$i" "${zeilen[i]}" "$( ((an[i])) && echo on || echo off)")
            done
            antwort="$(kdialog --title "$TITEL" --ok-label "$knopf" --cancel-label 'Abbrechen' --geometry 760x480 \
                --separate-output --checklist "$text" "${args[@]}" </dev/null 2>/dev/null)" || abbruch ;;
        zenity)
            for i in "${!zeilen[@]}"; do
                args+=("$( ((an[i])) && echo TRUE || echo FALSE)" "$i" "${zeilen[i]}")
            done
            antwort="$(zenity --list --checklist --title "$TITEL" --text "$text" --width 760 --height 480 \
                --ok-label "$knopf" --cancel-label 'Abbrechen' --separator $'\n' \
                --column 'Haken' --column 'Nr' --column 'Mod' --hide-column 2 --print-column 2 \
                "${args[@]}" </dev/null 2>/dev/null)" || abbruch ;;
        gross)
            for i in "${!zeilen[@]}"; do args+=("${an[i]}" "${zeilen[i]}"); done
            antwort="$(grossbild auswahl "$text" "$knopf" "${args[@]}")" || abbruch ;;
        *)
            while true; do
                printf '\n%s\n\n' "$text"
                for i in "${!zeilen[@]}"; do
                    printf '  %2d  [%s]  %s\n' "$((i + 1))" "$( ((an[i])) && echo x || echo ' ')" "${zeilen[i]}"
                done
                printf '\nNummer: Haken setzen oder wegnehmen.  Eingabetaste: %s.  q: Abbrechen.\n> ' "$knopf"
                read -r eingabe <&3 || abbruch
                if [[ -z "$eingabe" ]]; then return; fi
                if [[ "$eingabe" == [qQ] ]]; then abbruch; fi
                for i in ${eingabe//[!0-9]/ }; do
                    i=$((10#$i - 1))
                    if (( i >= 0 && i < ${#zeilen[@]} )); then an[i]=$((1 - an[i])); fi
                done
            done ;;
    esac
    for i in "${!zeilen[@]}"; do an[i]=0; done
    for i in $antwort; do an[i]=1; done
}

# frage TEXT JA NEIN: Erfolg heißt Ja.
frage() {
    local eingabe
    case "$ui" in
        kdialog) kdialog --title "$TITEL" --yes-label "$2" --no-label "$3" --warningyesno "$1" </dev/null >/dev/null 2>&1 ;;
        zenity) zenity --question --no-markup --title "$TITEL" --width 520 --ok-label "$2" --cancel-label "$3" --text "$1" </dev/null >/dev/null 2>&1 ;;
        gross) grossbild frage "$1" "$2" "$3" ;;
        *)
            printf '\n%s\n\n%s? [j/N] ' "$1" "$2"
            read -r eingabe <&3 && [[ "$eingabe" == [jJyY]* ]] ;;
    esac
}

melden() {
    printf '\n%s\n' "$1"
    case "$ui" in
        kdialog) kdialog --title "$TITEL" --msgbox "$1" </dev/null >/dev/null 2>&1 || true ;;
        zenity) zenity --info --no-markup --title "$TITEL" --width 520 --text "$1" </dev/null >/dev/null 2>&1 || true ;;
        gross) grossbild meldung "$1" || true ;;
    esac
}

# --- Mods-Ordner ---

finde_ordner() {
    local basis
    ordner=()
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
}

# dateien_von ORDNER NAME: alle Dateien dieser Mod, eine je Zeile. Andere Mods passen nie auf das Muster.
# Mods mit eigenem Programm sind .jar-Dateien, alle anderen .zip.
dateien_von() {
    local datei rest
    for datei in "$1/$2"-*.zip "$1/$2"-*.jar; do
        rest="${datei##*/"$2"-}"
        if [[ -f "$datei" && "$rest" =~ ^[0-9]+(\.[0-9]+)*\.(zip|jar)$ ]]; then printf '%s\n' "$datei"; fi
    done
}

# version_in ORDNER NAME: höchste installierte Version, leer wenn die Mod dort fehlt.
version_in() {
    dateien_von "$1" "$2" | sed 's/.*-\([0-9.]*\)\.[a-z]*$/\1/' | sort -V | tail -n 1
}

aelter() { [[ "$1" != "$2" && "$(printf '%s\n%s\n' "$1" "$2" | sort -V | head -n 1)" == "$1" ]]; }

lies_katalog() {
    local summe name version datei titel hinweis z v
    lade "$PROJEKT/downloads/katalog.txt" "$tmp/katalog.txt" || fehler 'Die Mod-Liste ließ sich nicht laden. Ist das Internet verbunden?'
    while IFS='|' read -r summe name version datei titel hinweis; do
        [[ "$summe" =~ ^[0-9a-f]{64}$ && "$name" =~ ^[A-Za-z0-9_]+$ && "$version" =~ ^[0-9]+(\.[0-9]+)*$ \
            && ( "$datei" == "$name-$version.zip" || "$datei" == "$name-$version.jar" ) && -n "$titel" ]] || fehler 'Die Mod-Liste ist beschädigt. Bitte später noch einmal versuchen.'
        summen+=("$summe"); namen+=("$name"); versionen+=("$version"); dateien+=("$datei"); titel_von+=("$titel"); hinweise+=("$hinweis")
        # Bei mehreren Mods-Ordnern zählt die älteste gefundene Version.
        v=''
        for z in "${ordner[@]}"; do
            z="$(version_in "$z" "$name")"
            if [[ -n "$z" ]] && { [[ -z "$v" ]] || aelter "$z" "$v"; }; then v="$z"; fi
        done
        installiert+=("$v")
    done < "$tmp/katalog.txt"
    (( ${#namen[@]} > 0 )) || fehler 'Die Mod-Liste ist leer. Bitte später noch einmal versuchen.'
}

# Fragt, was passieren soll, und füllt "holen" und "weg" mit den Nummern der Mods.
frage_nach_mods() {
    local i text erstes_mal=1 updates=() neu=() alt=()
    for i in "${!namen[@]}"; do if [[ -n "${installiert[i]}" ]]; then erstes_mal=0; fi; done

    zeilen=(); an=()
    for i in "${!namen[@]}"; do
        if [[ -z "${installiert[i]}" ]]; then
            zeilen+=("${titel_von[i]} ${versionen[i]}  (noch nicht installiert)"); an+=("$erstes_mal")
        elif aelter "${installiert[i]}" "${versionen[i]}"; then
            zeilen+=("${titel_von[i]} ${installiert[i]}  (neue Version ${versionen[i]} verfügbar)"); an+=(1)
        else
            zeilen+=("${titel_von[i]} ${installiert[i]}  (installiert, aktuell)"); an+=(1)
        fi
    done
    auswahl 'Welche Mods sollen im Spiel sein? Haken setzen: installieren. Haken wegnehmen: entfernen.' 'Weiter'
    for i in "${!namen[@]}"; do
        if (( an[i] )) && [[ -z "${installiert[i]}" ]]; then neu+=("$i")
        elif (( an[i] )) && aelter "${installiert[i]}" "${versionen[i]}"; then updates+=("$i")
        elif (( ! an[i] )) && [[ -n "${installiert[i]}" ]]; then weg+=("$i"); fi
    done

    if (( ${#updates[@]} > 0 )); then
        zeilen=(); an=()
        for i in "${updates[@]}"; do
            zeilen+=("${titel_von[i]}: ${installiert[i]} auf ${versionen[i]}"); an+=(1)
        done
        auswahl 'Für diese Mods gibt es eine neue Version. Welche sollen aktualisiert werden?' 'Weiter'
        for i in "${!updates[@]}"; do if (( an[i] )); then alt+=("${updates[i]}"); fi; done
    fi
    holen=("${neu[@]}" "${alt[@]}")

    if (( ${#weg[@]} > 0 )); then
        text='Diese Mods werden entfernt:'
        for i in "${weg[@]}"; do text+=$'\n\n'"• ${titel_von[i]}"; if [[ -n "${hinweise[i]}" ]]; then text+=$'\n'"${hinweise[i]}"; fi; done
        text+=$'\n\n''Am besten vorher in Hytale bei deinen Welten den Haken bei diesen Mods wegnehmen.'
        frage "$text" 'Entfernen' 'Abbrechen' || abbruch
    fi
}

# Erst alles laden und prüfen, danach Dateien ändern.
fuehre_aus() {
    local i z datei
    if (( ${#holen[@]} > 0 )); then
        printf '\nMods werden geladen ...\n'
        if [[ "$ui" == kdialog ]]; then (kdialog --title "$TITEL" --passivepopup 'Mods werden geladen ...' 4 </dev/null >/dev/null 2>&1 &); fi
    fi
    for i in "${holen[@]}"; do
        lade "$PROJEKT/downloads/${dateien[i]}" "$tmp/${dateien[i]}" || fehler "${titel_von[i]} ließ sich nicht laden. Es wurde nichts geändert."
        printf '%s  %s\n' "${summen[i]}" "$tmp/${dateien[i]}" | sha256sum --check --status \
            || fehler "${titel_von[i]} kam beschädigt an. Es wurde nichts geändert. Bitte in ein paar Minuten noch einmal versuchen."
    done
    for z in "${ordner[@]}"; do
        mkdir -p "$z" || fehler "Der Ordner $z ließ sich nicht anlegen."
        for i in "${holen[@]}"; do
            # Eine Aktualisierung nur dort, wo die Mod schon liegt.
            if [[ -n "${installiert[i]}" && -z "$(version_in "$z" "${namen[i]}")" ]]; then continue; fi
            { cp "$tmp/${dateien[i]}" "$z/${dateien[i]}.teil" && mv -f "$z/${dateien[i]}.teil" "$z/${dateien[i]}"; } \
                || fehler "${titel_von[i]} ließ sich nicht speichern. Ist noch genug Platz frei?"
            # Ältere Versionen derselben Mod entfernen, sonst lädt Hytale sie doppelt.
            while IFS= read -r datei; do
                if [[ "$datei" != "$z/${dateien[i]}" ]]; then rm -- "$datei"; fi
            done < <(dateien_von "$z" "${namen[i]}")
        done
        for i in "${weg[@]}"; do
            while IFS= read -r datei; do rm -- "$datei"; done < <(dateien_von "$z" "${namen[i]}")
        done
        printf 'Ordner: %s\n' "$z"
    done
}

ergebnis() {
    local i text=''
    for i in "${holen[@]}"; do
        if [[ -z "${installiert[i]}" ]]; then text+="Installiert: ${titel_von[i]} ${versionen[i]}"$'\n'
        else text+="Aktualisiert: ${titel_von[i]} ${versionen[i]}"$'\n'; fi
    done
    for i in "${weg[@]}"; do text+="Entfernt: ${titel_von[i]}"$'\n'; done
    if [[ -z "$text" ]]; then text='Es gab nichts zu ändern.'; else text="Fertig!"$'\n\n'"$text"; fi
    for i in "${holen[@]}"; do
        if [[ -z "${installiert[i]}" ]]; then
            text+=$'\n''Jetzt noch in Hytale einschalten: Rechtsklick auf die Welt, Mod anhaken, „Save World Settings“.'
            break
        fi
    done
    if (( neuer_starter )); then text+=$'\n\n''Ab jetzt findest du „Hytale-Mods“ auf dem Desktop und im Startmenü. Damit kannst du Mods jederzeit ändern.'; fi
    if (( neue_bilder )); then text+=$'\n\n''„Hytale-Mods“ hat jetzt Bilder in der Steam-Bibliothek. Sie erscheinen, sobald Steam neu gestartet wurde.'; fi
    melden "$text"
}

# --- Starter für den Desktop und das Startmenü ---

# Das eigene Symbol nur einmal laden. Ohne Internet bleibt es beim allgemeinen Spiele-Symbol.
hole_symbol() {
    local ziel="${XDG_DATA_HOME:-$HOME/.local/share}/hytale-mods/symbol.png"
    symbol=applications-games
    if [[ ! -s "$ziel" ]]; then
        { mkdir -p "${ziel%/*}" && lade "$PROJEKT/steam/symbol.png" "$tmp/symbol.png" && cp "$tmp/symbol.png" "$ziel"; } 2>/dev/null || return 0
    fi
    symbol="$ziel"
}

richte_starter_ein() {
    local daten="${XDG_DATA_HOME:-$HOME/.local/share}" skript eintrag desktop terminal=true
    skript="$daten/hytale-mods/starten.sh"
    eintrag="$daten/applications/hytale-mods.desktop"
    # Der Starter öffnet am Desktop Fenster. Nur wenn dafür kein Programm da ist, braucht er ein Terminal.
    if command -v zenity >/dev/null || command -v kdialog >/dev/null; then terminal=false; fi
    mkdir -p "$daten/hytale-mods" "$daten/applications" || return 0
    if [[ ! -e "$eintrag" ]]; then neuer_starter=1; fi

    cat > "$tmp/starten.sh" <<'STARTER'
#!/usr/bin/env bash
# Lädt die neueste Fassung der Mod-Verwaltung und startet sie. Von installieren.sh angelegt.
skript="$(mktemp)"
trap 'rm -f "$skript"' EXIT
gross=0
if [[ "${HYTALE_OBERFLAECHE:-}" == gross ]]; then gross=1; fi
if curl -fsSL --retry 2 --connect-timeout 20 "${HYTALE_MODS_PROJEKT:-https://raw.githubusercontent.com/dixi1989/hytale-buddy/main/docs}/installieren.sh" -o "$skript"; then
    bash "$skript" "$@"
else
    text='Die Mod-Verwaltung ließ sich nicht laden. Ist das Internet verbunden?'
    if ((gross)); then printf '\n  %s\n\n  Das Fenster schließt sich gleich.\n' "$text"; sleep 15; exit 1; fi
    kdialog --title 'Hytale-Mods' --error "$text" 2>/dev/null || zenity --error --title 'Hytale-Mods' --text "$text" 2>/dev/null || echo "$text"
fi
if ((!gross)) && [[ -t 0 && -t 1 ]]; then read -rp 'Zum Schließen die Eingabetaste drücken.'; fi
STARTER
    # Umbenennen statt überschreiben: Die alte Datei läuft vielleicht gerade.
    cp "$tmp/starten.sh" "$skript.neu" && chmod +x "$skript.neu" && mv -f "$skript.neu" "$skript" || return 0

    cat > "$tmp/hytale-mods.desktop" <<EINTRAG
[Desktop Entry]
Type=Application
Name=Hytale-Mods
Comment=Mods installieren, aktualisieren und entfernen
Exec=bash "$skript"
Icon=$symbol
Terminal=$terminal
StartupNotify=false
Categories=Game;
Actions=Steam;

[Desktop Action Steam]
Name=In die Steam-Bibliothek aufnehmen
Exec=bash "$skript" --steam
EINTRAG
    install -m 755 "$tmp/hytale-mods.desktop" "$eintrag" || return 0
    # Das Desktop-Symbol nur beim ersten Mal anlegen. Wer es löscht, will es nicht wiederhaben.
    desktop="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
    if [[ -z "$desktop" || "$desktop" == "$HOME" || "$desktop" == "$HOME/" ]]; then desktop="$HOME/Desktop"; fi
    if [[ -d "$desktop" ]] && { (( neuer_starter )) || [[ -e "$desktop/Hytale-Mods.desktop" ]]; }; then
        install -m 755 "$tmp/hytale-mods.desktop" "$desktop/Hytale-Mods.desktop" || true
    fi
}

# --- Eintrag in der Steam-Bibliothek, für den Big-Picture-Modus und den Spielmodus des Steam Decks ---

steam_eintrag_da() {
    local datei
    for datei in "${XDG_DATA_HOME:-$HOME/.local/share}"/Steam/userdata/*/config/shortcuts.vdf "$HOME"/.steam/steam/userdata/*/config/shortcuts.vdf; do
        if [[ -f "$datei" ]] && grep -qaF 'hytale-mods/steam.sh' "$datei"; then return 0; fi
    done
    return 1
}

# Startet die große Ansicht. Wird bei jedem Lauf erneuert, der Eintrag in Steam zeigt immer auf diese Datei.
schreibe_steam_starter() {
    local ziel="${XDG_DATA_HOME:-$HOME/.local/share}/hytale-mods"
    mkdir -p "$ziel" || return 1
    cat > "$tmp/steam.sh" <<'STEAM'
#!/usr/bin/env bash
# Startet die Mod-Verwaltung aus Steam heraus. Von installieren.sh angelegt.
# Steam gibt seinen Spielen Bibliotheken mit, die in anderen Programmen nur Fehlermeldungen erzeugen.
unset LD_PRELOAD
starten="$(dirname "$(readlink -f "$0")")/starten.sh"
if command -v konsole >/dev/null && command -v python3 >/dev/null; then
    exec konsole --separate --builtin-profile --fullscreen --notransparency --hide-menubar --hide-tabbar \
        -p 'Font=Monospace,20' -p ScrollBarPosition=2 -e env HYTALE_OBERFLAECHE=gross bash "$starten"
fi
exec bash "$starten"
STEAM
    cp "$tmp/steam.sh" "$ziel/steam.sh.neu" && chmod +x "$ziel/steam.sh.neu" && mv -f "$ziel/steam.sh.neu" "$ziel/steam.sh" || return 1
    cat > "$tmp/steam.desktop" <<EINTRAG
[Desktop Entry]
Type=Application
Name=Hytale-Mods
Comment=Mods installieren, aktualisieren und entfernen
Exec="$ziel/steam.sh"
Icon=$symbol
Terminal=false
Categories=Game;
EINTRAG
    install -m 755 "$tmp/steam.desktop" "$ziel/Hytale-Mods.desktop"
}

# Schreibt für jeden Steam-Benutzer mit unserem Eintrag eine Zeile: Bilderordner, Tabulator, Nummer des Eintrags.
steam_nummern() {
    python3 -I - "${XDG_DATA_HOME:-$HOME/.local/share}/Steam" "$HOME/.steam/steam" <<'PYTHON'
import glob, os, struct, sys

def text(daten, i):
    ende = daten.index(0, i)
    return daten[i:ende].decode(errors="replace"), ende + 1

def lies(daten, i):
    inhalt = {}
    while daten[i] != 8:
        art = daten[i]
        name, i = text(daten, i + 1)
        if art == 0:
            wert, i = lies(daten, i)
        elif art == 1:
            wert, i = text(daten, i)
        elif art == 2:
            wert, i = struct.unpack_from("<I", daten, i)[0], i + 4
        else:
            raise ValueError("unbekannte Art")
        inhalt[name.lower()] = wert
    return inhalt, i + 1

dateien = {os.path.realpath(d) for basis in sys.argv[1:] for d in glob.glob(glob.escape(basis) + "/userdata/*/config/shortcuts.vdf")}
for datei in sorted(dateien):
    try:
        with open(datei, "rb") as f:
            eintraege = lies(f.read(), 0)[0]["shortcuts"].values()
        for e in eintraege:
            if "hytale-mods/steam.sh" in e.get("exe", "") and e.get("appid"):
                print(os.path.join(os.path.dirname(datei), "grid"), e["appid"], sep="\t")
    except (OSError, ValueError, IndexError, KeyError, AttributeError, struct.error):
        pass
PYTHON
}

# Bilder für den Eintrag in der Steam-Bibliothek. Selbst ausgesuchte Bilder bleiben, wie sie sind.
setze_steam_bilder() {
    local ordner_bilder nummer paar bild ziel da
    if ! command -v python3 >/dev/null || ! steam_eintrag_da; then return 0; fi
    while IFS=$'\t' read -r ordner_bilder nummer; do
        for paar in 'p cover.jpg' ' breit.jpg' '_hero hintergrund.jpg' '_logo logo.png'; do
            bild="${paar#* }"
            ziel="$ordner_bilder/$nummer${paar%% *}"
            da="$(compgen -G "$ziel.*" | grep -v '\.json$' || true)"
            if [[ -n "$da" ]]; then continue; fi
            if [[ ! -s "$tmp/$bild" ]]; then lade "$PROJEKT/steam/$bild" "$tmp/$bild" 2>/dev/null || return 0; fi
            { mkdir -p "$ordner_bilder" && cp "$tmp/$bild" "$ziel.${bild##*.}"; } 2>/dev/null || return 0
            neue_bilder=1
        done
    done < <(steam_nummern)
}

# Derselbe Weg wie „Zu Steam hinzufügen“ auf dem Steam Deck (steamos-add-to-steam): Steam muss dabei laufen.
nimm_in_steam_auf() {
    local datei="${XDG_DATA_HOME:-$HOME/.local/share}/hytale-mods/Hytale-Mods.desktop" adresse i
    if steam_eintrag_da; then melden '„Hytale-Mods“ ist schon in deiner Steam-Bibliothek.'; return 0; fi
    if ! command -v steam >/dev/null || ! command -v python3 >/dev/null; then
        melden 'Steam wurde auf diesem Gerät nicht gefunden. „Hytale-Mods“ funktioniert trotzdem weiter über den Desktop.'; return 1
    fi
    if ! pgrep -x steam >/dev/null; then
        melden 'Bitte zuerst Steam starten und anmelden. Danach „Hytale-Mods“ noch einmal öffnen.'; return 1
    fi
    adresse="steam://addnonsteamgame/$(python3 -Ic 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$datei")"
    touch /tmp/addnonsteamgamefile
    (setsid steam "$adresse" </dev/null >/dev/null 2>&1 &)
    for ((i = 0; i < 10; i++)); do
        if steam_eintrag_da; then break; fi
        sleep 1
    done
    if (( i < 10 )); then i='„Hytale-Mods“ ist jetzt in deiner Steam-Bibliothek.'
    else i='Steam hat den Auftrag bekommen. Bitte schau in der Steam-Bibliothek nach, ob „Hytale-Mods“ dort steht.'; fi
    setze_steam_bilder
    if (( neue_bilder )); then i+=' Die Bilder dazu erscheinen, sobald Steam neu gestartet wurde.'; neue_bilder=0; fi
    melden "$i"$'\n\n''Im Big-Picture-Modus und im Spielmodus: Bibliothek öffnen, dann „Nicht-Steam“, dann „Hytale-Mods“ starten.'
}

# Einmal anbieten. Wer Nein sagt, wird nicht wieder gefragt und kann es später mit --steam nachholen.
biete_steam_an() {
    local merker="${XDG_DATA_HOME:-$HOME/.local/share}/hytale-mods/steam-gefragt"
    if [[ "$ui" == gross || -e "$merker" ]] || ! command -v steam >/dev/null || steam_eintrag_da; then return 0; fi
    if frage 'Soll „Hytale-Mods“ auch in deine Steam-Bibliothek? Dann kannst du Mods im Big-Picture-Modus und im Spielmodus des Steam Decks mit dem Controller installieren.' 'Aufnehmen' 'Nein'; then
        nimm_in_steam_auf || return 0
    fi
    touch "$merker" || true
}

# Alles steht in Funktionen, damit bei abgebrochenem Download nichts halb ausgeführt wird.
main() {
    local i gesucht gefunden
    summen=(); namen=(); versionen=(); dateien=(); titel_von=(); hinweise=(); installiert=(); holen=(); weg=()
    neuer_starter=0; neue_bilder=0
    if (( $# > 0 )) && [[ "$1" != --steam ]]; then ui=text; else waehle_oberflaeche; fi
    # Nicht "local": Der trap läuft erst beim Beenden des Skripts.
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT
    if [[ "$ui" == gross ]]; then printf '\n  Hytale-Mods wird geladen ...\n'; lade_grossbild; fi

    if [[ "${1:-}" == --steam ]]; then
        hole_symbol
        richte_starter_ein
        schreibe_steam_starter || fehler 'Der Starter für Steam ließ sich nicht anlegen. Ist noch genug Platz frei?'
        nimm_in_steam_auf || true
        setze_steam_bilder
        return
    fi
    finde_ordner
    lies_katalog

    if (( $# > 0 )); then
        for gesucht in "$@"; do
            gefunden=0
            for i in "${!namen[@]}"; do
                if [[ "$gesucht" == --alle || "${gesucht,,}" == "${namen[i],,}" ]]; then
                    gefunden=1
                    if [[ -z "${installiert[i]}" ]] || aelter "${installiert[i]}" "${versionen[i]}"; then holen+=("$i"); fi
                fi
            done
            (( gefunden )) || fehler "Die Mod „$gesucht“ gibt es nicht. Vorhanden: ${namen[*]}"
        done
    else
        if [[ "$ui" == text ]]; then
            # Bei „curl | bash“ ist die Standardeingabe das Skript selbst, darum direkt vom Terminal lesen.
            { exec 3</dev/tty; } 2>/dev/null || fehler 'Hier lässt sich nichts auswählen. Mit --alle werden alle Mods ohne Fragen installiert.'
        fi
        hole_symbol
        richte_starter_ein
        if schreibe_steam_starter; then biete_steam_an; fi
        setze_steam_bilder
        frage_nach_mods
    fi
    fuehre_aus
    ergebnis
}

main "$@"
