# Hytale-Mods

Selbst gemachte Mods für Hytale 0.8, jeweils mit fertiger Datei zum Herunterladen und dem Code dazu.

<!-- MODS -->
| Kategorie | Mod | Was sie macht | Stand | Download |
| --- | --- | --- | --- | --- |
| Fahrzeuge | [Sportwagen](mods/sportwagen) | Ein roter Sportwagen, mit dem du durch die Welt fahren kannst. | Neu, im Spiel noch nicht getestet | [Sportwagen-1.0.0.zip](docs/downloads/Sportwagen-1.0.0.zip) |
| Fahrzeuge | [Traktor](mods/traktor) | Ein grüner Traktor mit riesigen Hinterrädern, der gemütlich durch die Welt tuckert. | Neu, im Spiel noch nicht getestet | [Traktor-1.0.0.zip](docs/downloads/Traktor-1.0.0.zip) |
| Fahrzeuge | [Mech](mods/mech) | Ein über drei Blöcke hoher Kampfmech zum Einsteigen, mit vier Waffen und Düsensprung. | Im Spiel getestet, neuer Ausstieg aus 1.2.0 noch nicht | [Mech-1.2.0.zip](docs/downloads/Mech-1.2.0.zip) |
| Fahrzeuge | [Flug-Mech](mods/flugmech) | Ein Mech mit Flügeln und Düsen: einsteigen, frei fliegen und mit Laser, Raketen und Bomben schießen. | Neu, im Spiel noch nicht getestet | [Flugmech-1.0.0.jar](docs/downloads/Flugmech-1.0.0.jar) |
| Waffen | [Laserblaster](mods/laserblaster) | Eine starke Laserwaffe, die keine Munition braucht. | Im Spiel getestet | [Laserblaster-1.0.0.zip](docs/downloads/Laserblaster-1.0.0.zip) |
| Welten und Landschaften | [Rennstrecke](mods/rennstrecke) | Eine eigene Welt mit Rennstrecke, hohen Bergen, Wasserfällen, Feldern und einer großen Villa mit Pool und Palmen. | Neu, im Spiel noch nicht getestet | [Rennstrecke-1.0.0.zip](docs/downloads/Rennstrecke-1.0.0.zip) |
| Geräte für die Basis | [Mod-Spawner](mods/modspawner) | Ein Gerät für deine Basis, das dir Gegenstände aus allen deinen Mods gibt, ganz ohne Kreativmodus. | Neu, im Spiel noch nicht getestet | [ModSpawner-1.0.0.jar](docs/downloads/ModSpawner-1.0.0.jar) |
<!-- /MODS -->

**Am einfachsten:** über die [Übersichtsseite](https://dixi1989.github.io/hytale-buddy/). Auf dem Steam Deck und auf Linux-PCs zeigt dieser Befehl alle Mods zum Installieren, Aktualisieren und Entfernen:

```bash
curl -fsSL https://raw.githubusercontent.com/dixi1989/hytale-buddy/main/docs/installieren.sh | bash
```

Er ist nur einmal nötig. Danach liegt der Starter „Hytale-Mods“ auf dem Desktop und im Startmenü. Er lädt jedes Mal die neueste Fassung. Ohne Fragen geht es mit `| bash -s -- --alle`. Auf Wunsch kommt der Starter auch in die Steam-Bibliothek und läuft dann im Big-Picture- und Spielmodus mit dem Controller.

**Einzeln herunterladen:** In der Tabelle auf die Datei klicken, dann rechts auf das Symbol „Download raw file“. Die Datei nicht entpacken.

**Von Hand installieren:** Die Datei in den Ordner `UserData/Mods` von Hytale legen und die Mod in den Einstellungen der Welt anhaken.

## Was liegt wo?

| Ordner | Inhalt |
| --- | --- |
| `mods/<mod>/inhalt/` | Der Code der Mod, so wie Hytale ihn liest |
| `mods/<mod>/mod.json` | Texte und Farben für die Übersichtsseite |
| `mods/<mod>/quellen/` | Skripte, die Modelle, Texturen, Klänge und Spieldaten erzeugen und prüfen |
| `docs/` | Die Übersichtsseite mit den fertigen Downloads |
| `docs/installieren.sh` | Die Mod-Verwaltung für Steam Deck und Linux-PC, liest `docs/downloads/katalog.txt` |
| `docs/grossbild.py` | Ihre große Ansicht für den Big-Picture-Modus, mit Controller-Steuerung |
| `docs/steam/` | Bilder für den Eintrag in der Steam-Bibliothek, gezeichnet von `werkzeuge/steambilder.py` |
| `werkzeuge/` | Baut die fertigen Mod-Dateien, Vorschaubilder und die Übersichtsseite |

Die Skripte in `quellen/` sind Arbeitsskripte, meist mit festen Pfaden (`/home/user/build`). Zum Bauen der fertigen Dateien und der Seite werden sie nicht gebraucht.

## Neue Mod hinzufügen

1. Ordner `mods/<name>/` anlegen, den Mod-Inhalt nach `inhalt/` legen und eine `mod.json` nach dem Muster der anderen Mods schreiben. `"vor_entfernen"` ist ein Hinweis, den die Mod-Verwaltung vor dem Entfernen zeigt (optional). `"kategorie"` ist `fahrzeuge`, `waffen` oder `welten`. Weitere Kategorien kommen in `KATEGORIEN` oben in `werkzeuge/bauen.py` dazu.
2. Vorschaubild erzeugen: `python3 werkzeuge/vorschau.py MODELL TEXTUR mods/<name>/vorschau.png`
3. Alles bauen: `python3 werkzeuge/bauen.py`

Ändert sich eine Mod, zuerst die Version in `inhalt/manifest.json` erhöhen. `bauen.py` meldet sich, wenn das vergessen wurde.

---

Inoffizielles Fan-Projekt. Es gehört nicht zu Hypixel Studios. Die Schrift „Figtree“ steht unter der SIL Open Font License (`docs/schrift/LICENSE.txt`).
