"""Baut aus dem Ordner mods/ die ZIP-Dateien, die Übersichtsseite (docs/) und die Liste in der README.

Aufruf im Hauptordner: python3 werkzeuge/bauen.py
Braucht nur Python 3, für die Bilder zusätzlich Pillow.

Eine ZIP-Datei wird nur gebaut, wenn es für die Version in inhalt/manifest.json noch keine gibt.
Nach einer Änderung an einer Mod also zuerst dort die Version erhöhen.
"""
import hashlib
import html
import json
import re
import zipfile
from pathlib import Path

from PIL import Image

HAUPT = Path(__file__).resolve().parent.parent
DOCS = HAUPT / "docs"
e = html.escape


def zip_bauen(inhalt, ziel):
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        for datei in sorted(p for p in inhalt.rglob("*") if p.is_file()):
            eintrag = zipfile.ZipInfo(datei.relative_to(inhalt).as_posix(), (2026, 1, 1, 0, 0, 0))
            eintrag.compress_type = zipfile.ZIP_DEFLATED
            eintrag.external_attr = 0o644 << 16
            z.writestr(eintrag, datei.read_bytes())


def pruefe_zip(inhalt, ziel):
    """Meldet, wenn der Code geändert wurde, ohne die Version zu erhöhen."""
    with zipfile.ZipFile(ziel) as z:
        im_zip = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    im_ordner = {p.relative_to(inhalt).as_posix(): p.read_bytes() for p in inhalt.rglob("*") if p.is_file()}
    if im_zip != im_ordner:
        raise SystemExit(f"{ziel.name} passt nicht zum Ordner {inhalt}. Bitte die Version in manifest.json erhöhen.")


def lade_mods():
    mods = []
    for beschreibung in (HAUPT / "mods").glob("*/mod.json"):
        ordner = beschreibung.parent
        mod = json.loads(beschreibung.read_text(encoding="utf-8"))
        manifest = json.loads((ordner / "inhalt/manifest.json").read_text(encoding="utf-8"))
        mod.update(id=ordner.name, mod_name=manifest["Name"], version=manifest["Version"])
        mod["zip"] = f"{manifest['Name']}-{manifest['Version']}.zip"
        ziel = DOCS / "downloads" / mod["zip"]
        if ziel.exists():
            pruefe_zip(ordner / "inhalt", ziel)
        else:
            zip_bauen(ordner / "inhalt", ziel)
        mod["kb"] = round(ziel.stat().st_size / 1000)
        bild = Image.open(ordner / "vorschau.png")
        bild.save(DOCS / "bilder" / f"{ordner.name}.webp", quality=88)
        mod["breite"], mod["hoehe"] = bild.size
        mods.append(mod)
    return sorted(mods, key=lambda m: (m["reihenfolge"], m["name"]))


PFEIL = ('<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3v9M6 8.5l4 4 4-4M4 17h12"/></svg>')


def abschnitt(m):
    bedienung = "".join(f"<dt>{e(t)}</dt><dd>{e(x)}</dd>" for t, x in m["bedienung"])
    hinweise = "".join(f"<p>{e(x)}</p>" for x in m["hinweise"])
    return f"""
<article class="mod" id="{m['id']}" style="--f:{e(m['farbe'])}">
  <div class="bild"><img src="bilder/{m['id']}.webp" width="{m['breite']}" height="{m['hoehe']}" alt="{e(m['bildtext'])}"></div>
  <div class="text">
    <h3 style="font-size:1.75rem">{e(m['name'])}</h3>
    <p class="kurz">{e(m['kurz'])}</p>
    <p class="klein stand">Neueste Version {e(m['version'])}, {m['kb']} KB. {e(m['status'])}.</p>
    <a class="knopf" href="downloads/{e(m['zip'])}" download>{PFEIL}{e(m['name'])} herunterladen</a>
    <details><summary>Steuerung</summary><dl>{bedienung}</dl>{hinweise}</details>
    <details><summary>So bekommst du das im Spiel</summary>
      <p><b>Kreativmodus:</b> {e(m['kreativ'])}</p>
      <p><b>Mit Befehl:</b> Chat öffnen und <code>{e(m['befehl'])}</code> eingeben. Fehlen die Rechte, vorher <code>/op self</code> eingeben.</p>
      <p><b>Selbst bauen:</b> {e(m['bauen'])}</p>
    </details>
    <details><summary>Wieder entfernen</summary><p>{e(m['entfernen'])}</p></details>
  </div>
</article>"""


def main():
    for ordner in ("downloads", "bilder"):
        (DOCS / ordner).mkdir(parents=True, exist_ok=True)
    mods = lade_mods()
    # Liste für docs/installieren.sh: Prüfsumme, Name, Version, Datei
    (DOCS / "downloads/liste.txt").write_text("".join(
        f"{hashlib.sha256((DOCS / 'downloads' / m['zip']).read_bytes()).hexdigest()} {m['mod_name']} {m['version']} {m['zip']}\n"
        for m in mods), encoding="utf-8")
    seite = (HAUPT / "werkzeuge/seite.html").read_text(encoding="utf-8")
    seite = seite.replace("<!--MODS-->", "".join(map(abschnitt, mods)))
    seite = seite.replace("<!--PFEIL-->", PFEIL)
    (DOCS / "index.html").write_text(seite, encoding="utf-8")

    zeilen = ["| Mod | Was sie macht | Stand | Download |", "| --- | --- | --- | --- |"]
    zeilen += [f"| [{m['name']}](mods/{m['id']}) | {m['kurz']} | {m['status']} | [{m['zip']}](docs/downloads/{m['zip']}) |" for m in mods]
    readme = HAUPT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"(<!-- MODS -->\n).*?(<!-- /MODS -->)", lambda t: t[1] + "\n".join(zeilen) + "\n" + t[2], text, flags=re.S)
    readme.write_text(text, encoding="utf-8")
    print("Fertig:", ", ".join(f"{m['name']} {m['version']}" for m in mods))


if __name__ == "__main__":
    main()
