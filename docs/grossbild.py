"""Große Ansicht der Mod-Verwaltung für den Big-Picture- und Spielmodus von Steam.

installieren.sh ruft dieses Programm für jede Frage einmal auf. Es zeichnet in das Terminal und
lässt sich mit Controller, Finger, Maus und Tastatur bedienen. Braucht nur Python 3 unter Linux.

  grossbild.py auswahl TEXT KNOPF [0|1 ZEILE]...   gibt die Nummern der angehakten Zeilen aus
  grossbild.py frage TEXT JA NEIN                  Ende mit 0 heißt Ja, mit 1 Nein
  grossbild.py meldung TEXT
"""
import fcntl
import os
import re
import select
import signal
import struct
import sys
import termios
import textwrap
import time
import tty

EINGABE = "/dev/input"
SYSTEM = "/sys/class/input"
# Ohne Eingabe schließt sich das Fenster, damit es nicht unbemerkt neben dem Spiel weiterläuft.
RUHE = 300

EREIGNIS = struct.Struct("llHHi")
TASTE, ACHSE = 1, 3
KNOEPFE = {304: "ok", 305: "zurueck", 544: "hoch", 545: "runter", 546: "links", 547: "rechts"}
RICHTUNGEN = {16: ("links", "rechts"), 17: ("hoch", "runter"), 0: ("links", "rechts"), 1: ("hoch", "runter")}
TASTATUR = {"\r": "ok", "\n": "ok", " ": "ok", "\x1b": "zurueck", "q": "zurueck", "\x03": "zurueck",
            "\x1b[A": "hoch", "\x1b[B": "runter", "\x1b[C": "rechts", "\x1b[D": "links",
            "\x1bOA": "hoch", "\x1bOB": "runter", "\x1bOC": "rechts", "\x1bOD": "links", "\t": "runter"}
FOLGE = re.compile(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])|\x1b\[[0-9;?]*[A-Za-z~]|\x1bO[A-Z]|.", re.S)


def lies(pfad):
    try:
        with open(pfad) as datei:
            return datei.read().strip()
    except OSError:
        return ""


def finde_controller():
    """Alle Geräte mit A-Knopf. Gibt es Steams eigene virtuelle Controller, dann nur diese,
    sonst käme jeder Druck doppelt an: einmal vom echten und einmal vom virtuellen."""
    virtuell, echt = [], []
    try:
        namen = sorted(n for n in os.listdir(EINGABE) if n.startswith("event"))
    except OSError:
        return []
    for name in namen:
        # Die Bits stehen in 64-Bit-Gruppen, die niedrigsten zuletzt.
        gruppen = [int(g, 16) for g in lies(f"{SYSTEM}/{name}/device/capabilities/key").split()][::-1]
        if len(gruppen) <= 304 // 64 or not gruppen[304 // 64] >> 304 % 64 & 1:
            continue
        kennung = lies(f"{SYSTEM}/{name}/device/id/vendor"), lies(f"{SYSTEM}/{name}/device/id/product")
        (virtuell if kennung == ("28de", "11ff") else echt).append(f"{EINGABE}/{name}")
    return virtuell or echt


class Controller:
    def __init__(self, pfad):
        self.fd = os.open(pfad, os.O_RDONLY | os.O_NONBLOCK)
        self.bereich, self.stand = {}, {}
        for achse in (0, 1):
            werte = bytearray(24)
            try:
                fcntl.ioctl(self.fd, 0x80184540 + achse, werte)
                _, klein, gross = struct.unpack("3i", werte[:12])
            except OSError:
                klein, gross = -32768, 32767
            self.bereich[achse] = (klein, gross) if gross > klein else (-32768, 32767)

    def lies(self):
        """Liefert (Taste, gedrückt) für jede Änderung."""
        daten = os.read(self.fd, EREIGNIS.size * 64)
        if not daten:
            raise OSError("Controller getrennt")
        for stelle in range(0, len(daten) - EREIGNIS.size + 1, EREIGNIS.size):
            _, _, art, nummer, wert = EREIGNIS.unpack_from(daten, stelle)
            if art == TASTE and nummer in KNOEPFE and wert in (0, 1):
                yield KNOEPFE[nummer], bool(wert)
            elif art == ACHSE and nummer in RICHTUNGEN:
                if nummer in self.bereich:
                    klein, gross = self.bereich[nummer]
                    lage = (wert - klein) / (gross - klein) * 2 - 1
                    # Erst ab gut der Hälfte auslösen und erst nahe der Mitte wieder loslassen.
                    grenze = 0.35 if self.stand.get(nummer) else 0.6
                    neu = 0 if abs(lage) < grenze else (1 if lage > 0 else -1)
                else:
                    neu = (wert > 0) - (wert < 0)
                alt = self.stand.get(nummer, 0)
                if neu != alt:
                    self.stand[nummer] = neu
                    if alt:
                        yield RICHTUNGEN[nummer][alt > 0], False
                    if neu:
                        yield RICHTUNGEN[nummer][neu > 0], True


class Bildschirm:
    def __init__(self):
        self.tty = os.open("/dev/tty", os.O_RDWR)
        self.controller = []
        self.gesucht = 0
        self.gehalten, self.wieder = None, 0
        self.aktiv = True
        self.groesse_neu = False

    def __enter__(self):
        self.vorher = termios.tcgetattr(self.tty)
        tty.setraw(self.tty)
        signal.signal(signal.SIGWINCH, lambda *_: setattr(self, "groesse_neu", True))
        for ende in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(ende, lambda *_: sys.exit(1))
        # Eigener Bildschirm, kein Cursor, Maus- und Fokusmeldungen an.
        self.schreibe("\x1b[?1049h\x1b[?25l\x1b[?1000h\x1b[?1006h\x1b[?1004h")
        return self

    def __exit__(self, *_):
        self.schreibe("\x1b[?1004l\x1b[?1006l\x1b[?1000l\x1b[?25h\x1b[?1049l")
        termios.tcsetattr(self.tty, termios.TCSAFLUSH, self.vorher)

    def schreibe(self, text):
        daten = text.encode()
        while daten:
            daten = daten[os.write(self.tty, daten):]

    def groesse(self):
        spalten, zeilen = os.get_terminal_size(self.tty)
        return max(spalten, 30), max(zeilen, 10)

    def suche_controller(self):
        """Alle zwei Sekunden, damit auch ein später eingeschalteter Controller funktioniert."""
        if time.monotonic() < self.gesucht:
            return
        self.gesucht = time.monotonic() + 2
        pfade = finde_controller()
        for pfad, geraet in list(self.controller):
            if pfad not in pfade:
                self.trenne(pfad, geraet)
        offen = [p for p, _ in self.controller]
        for pfad in pfade:
            if pfad not in offen:
                try:
                    self.controller.append((pfad, Controller(pfad)))
                except OSError:
                    pass

    def trenne(self, pfad, geraet):
        os.close(geraet.fd)
        self.controller.remove((pfad, geraet))
        self.gehalten = None

    def warte(self):
        """Wartet auf die nächste Eingabe: ("taste", Name), ("tippen", Spalte, Zeile), ("neu",) oder ("ruhe",)."""
        ende = time.monotonic() + RUHE
        while True:
            if self.groesse_neu:
                self.groesse_neu = False
                return [("neu",)]
            self.suche_controller()
            jetzt = time.monotonic()
            if jetzt > ende:
                return [("ruhe",)]
            if self.gehalten and jetzt >= self.wieder:
                self.wieder = jetzt + 0.12
                return [("taste", self.gehalten)]
            pause = min(1, self.wieder - jetzt) if self.gehalten else 1
            bereit = select.select([self.tty] + [g.fd for _, g in self.controller], [], [], max(0, pause))[0]
            ereignisse = []
            for pfad, geraet in list(self.controller):
                if geraet.fd not in bereit:
                    continue
                try:
                    for taste, gedrueckt in geraet.lies():
                        if not gedrueckt:
                            if self.gehalten == taste:
                                self.gehalten = None
                        elif self.aktiv:
                            ereignisse.append(("taste", taste))
                            if taste in ("hoch", "runter"):
                                self.gehalten, self.wieder = taste, time.monotonic() + 0.4
                except OSError:
                    self.trenne(pfad, geraet)
            if self.tty in bereit:
                roh = os.read(self.tty, 1024)
                if not roh:
                    return [("ruhe",)]
                for treffer in FOLGE.finditer(roh.decode(errors="ignore")):
                    folge = treffer[0]
                    if folge in ("\x1b[I", "\x1b[O"):
                        # Ist ein anderes Fenster vorn, gehört der Controller dem Spiel.
                        self.aktiv = folge == "\x1b[I"
                        self.gehalten = None
                    elif treffer[4]:
                        if treffer[4] == "M" and treffer[1] == "0":
                            ereignisse.append(("tippen", int(treffer[2]) - 1, int(treffer[3]) - 1))
                        elif treffer[1] in ("64", "65"):
                            ereignisse.append(("taste", "hoch" if treffer[1] == "64" else "runter"))
                    elif folge in TASTATUR:
                        ereignisse.append(("taste", TASTATUR[folge]))
            if ereignisse:
                return ereignisse


NORMAL, KOPF, HELL, KNOPF, LEISE = "\x1b[0;97;48;5;235m", "\x1b[0;1;97;48;5;24m", "\x1b[0;1;38;5;16;48;5;220m", "\x1b[0;97;48;5;239m", "\x1b[0;38;5;250;48;5;235m"


def umbrich(text, breite):
    zeilen = []
    for absatz in text.split("\n"):
        zeilen += textwrap.wrap(absatz, breite) or [""]
    return zeilen


def zeige(bild, text, zeilen, an, knoepfe, tippe):
    """Zeigt Text, Zeilen zum Anhaken und Knöpfe. Liefert die Nummer des Knopfes, bei Abbruch None."""
    # Marke: 0 bis n-1 sind die Zeilen, danach kommen die Knöpfe.
    # Bei einer Frage ist zuerst der letzte, ungefährliche Knopf gewählt.
    marke, oben = 0 if zeilen else len(knoepfe) - 1, 0
    while True:
        breite, hoehe = bild.groesse()
        innen = breite - 4
        kopf = umbrich(text, innen)
        # Mittlerer Bereich: zwischen Titel (2 Zeilen) und Knöpfen mit Hilfe (5 Zeilen).
        if zeilen:
            platz = max(1, hoehe - 7 - len(kopf) - 1)
            abstand = 2 if len(zeilen) * 2 <= platz + 1 else 1
            sichtbar = max(1, (platz + abstand - 1) // abstand)
            if marke < len(zeilen):
                oben = min(max(oben, marke - sichtbar + 1), marke)
            oben = max(0, min(oben, len(zeilen) - sichtbar))
        else:
            sichtbar = max(1, hoehe - 7)
            oben = max(0, min(oben, len(kopf) - sichtbar))

        bildzeilen = {0: (KOPF, "  Hytale-Mods")}
        flaechen = []
        if zeilen:
            for i, zeile in enumerate(kopf):
                bildzeilen[2 + i] = (NORMAL, "  " + zeile)
            anfang = 3 + len(kopf)
            for i in range(oben, min(len(zeilen), oben + sichtbar)):
                y = anfang + (i - oben) * abstand
                inhalt = f"  {'▶' if i == marke else ' '} [{'x' if an[i] else ' '}]  {zeilen[i]}"
                bildzeilen[y] = (HELL if i == marke else NORMAL, inhalt)
                flaechen.append((0, breite, y, y + abstand - 1, i))
            mehr = len(zeilen) > oben + sichtbar, oben > 0
        else:
            for i, zeile in enumerate(kopf[oben:oben + sichtbar]):
                bildzeilen[2 + i] = (NORMAL, "  " + zeile)
            mehr = len(kopf) > oben + sichtbar, oben > 0
        if any(mehr):
            hinweis = " und ".join(w for w, da in (("oben", mehr[1]), ("unten", mehr[0])) if da)
            bildzeilen[hoehe - 5] = (LEISE, f"  Weiter nach {hinweis}")

        aus = []
        for y in range(hoehe):
            farbe, inhalt = bildzeilen.get(y, (NORMAL, ""))
            aus.append(f"\x1b[{y + 1};1H{farbe}{inhalt[:breite].ljust(breite)}")
        x = 2
        for i, knopf in enumerate(knoepfe):
            beschriftung = f"   {knopf}   "
            farbe = HELL if marke == len(zeilen) + i else KNOPF
            for y in (hoehe - 4, hoehe - 3, hoehe - 2):
                aus.append(f"\x1b[{y + 1};{x + 1}H{farbe}{beschriftung if y == hoehe - 3 else ' ' * len(beschriftung)}")
            flaechen.append((x, x + len(beschriftung), hoehe - 4, hoehe - 2, len(zeilen) + i))
            x += len(beschriftung) + 3
        aus.append(f"\x1b[{hoehe};1H{LEISE}{('  ' + tippe)[:breite].ljust(breite)}")
        bild.schreibe("".join(aus))

        for ereignis in bild.warte():
            if ereignis[0] == "ruhe":
                return None
            gewaehlt = None
            if ereignis[0] == "tippen":
                for links, rechts, von, bis, nummer in flaechen:
                    if links <= ereignis[1] < rechts and von <= ereignis[2] <= bis:
                        marke = gewaehlt = nummer
            elif ereignis[0] == "taste":
                taste = ereignis[1]
                letzte = len(zeilen) + len(knoepfe) - 1
                if taste == "zurueck":
                    return None
                if taste == "ok":
                    gewaehlt = marke
                elif not zeilen and taste in ("hoch", "runter"):
                    oben += 1 if taste == "runter" else -1
                elif taste == "hoch":
                    # Von den Knöpfen geht es immer zurück in die Liste.
                    marke = len(zeilen) - 1 if marke >= len(zeilen) else max(0, marke - 1)
                elif taste == "runter":
                    marke = marke if marke >= len(zeilen) else marke + 1
                elif marke >= len(zeilen):
                    marke = min(letzte, marke + 1) if taste == "rechts" else max(len(zeilen), marke - 1)
            if gewaehlt is not None:
                if gewaehlt >= len(zeilen):
                    return gewaehlt - len(zeilen)
                an[gewaehlt] = not an[gewaehlt]


def main():
    art, text, *rest = sys.argv[1:]
    with Bildschirm() as bild:
        if art == "auswahl":
            knopf, *paare = rest
            an, zeilen = [w == "1" for w in paare[::2]], paare[1::2]
            wahl = zeige(bild, text, zeilen, an, [knopf, "Abbrechen"], "Steuerkreuz: bewegen   A: Haken setzen oder drücken   B: abbrechen")
        elif art == "frage":
            wahl = zeige(bild, text, [], [], rest, "Links/rechts: Knopf wählen   A: drücken   B: abbrechen")
        else:
            wahl = zeige(bild, text, [], [], ["Schließen"], "A oder B: schließen")
    if wahl != 0:
        sys.exit(1)
    if art == "auswahl":
        print("\n".join(str(i) for i, haken in enumerate(an) if haken))


if __name__ == "__main__":
    main()
