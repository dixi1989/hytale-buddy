"""Builds the ZIP and JAR files, the download page (docs/) and the list in README.md from the mods/ folder.

Run from the repository root: python3 werkzeuge/bauen.py
Needs only Python 3, plus Pillow for the images.

Hytale loads mods with their own program ("Main" in manifest.json) only as .jar, all others become .zip.
A file is only built if there is none yet for the version in inhalt/manifest.json.
So after changing a mod, raise its version there first.

"ersetzt" in mod.json lists the manifest names of older mods that are now part of this one. The mod manager then removes their files.

All texts in mod.json are English. The mod manager (docs/installieren.sh) shows "name" and "vor_entfernen" (hint before uninstalling).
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

# Categories in page order. mod.json holds the key, for example "kategorie": "fahrzeuge".
# The page only shows categories that already have mods.
KATEGORIEN = {
    "mechs": "Mechs",
    "fahrzeuge": "Vehicles",
    "waffen": "Weapons",
    "welten": "Worlds and landscapes",
    "geraete": "Devices for your base",
}


def zip_bauen(inhalt, ziel):
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        for datei in sorted(p for p in inhalt.rglob("*") if p.is_file()):
            eintrag = zipfile.ZipInfo(datei.relative_to(inhalt).as_posix(), (2026, 1, 1, 0, 0, 0))
            eintrag.compress_type = zipfile.ZIP_DEFLATED
            eintrag.external_attr = 0o644 << 16
            z.writestr(eintrag, datei.read_bytes())


def pruefe_zip(inhalt, ziel):
    """Stops the build if a mod was changed without raising its version."""
    with zipfile.ZipFile(ziel) as z:
        im_zip = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    im_ordner = {p.relative_to(inhalt).as_posix(): p.read_bytes() for p in inhalt.rglob("*") if p.is_file()}
    if im_zip != im_ordner:
        raise SystemExit(f"{ziel.name} does not match the folder {inhalt}. Please raise the version in manifest.json.")


def lade_mods():
    mods = []
    for beschreibung in (HAUPT / "mods").glob("*/mod.json"):
        ordner = beschreibung.parent
        mod = json.loads(beschreibung.read_text(encoding="utf-8"))
        manifest = json.loads((ordner / "inhalt/manifest.json").read_text(encoding="utf-8"))
        mod.update(id=ordner.name, mod_name=manifest["Name"], version=manifest["Version"])
        if mod.get("kategorie") not in KATEGORIEN:
            raise SystemExit(f"{beschreibung}: \"kategorie\" must be one of: {', '.join(KATEGORIEN)}")
        mod["zip"] = f"{manifest['Name']}-{manifest['Version']}.{'jar' if 'Main' in manifest else 'zip'}"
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
    return sorted(mods, key=lambda m: (list(KATEGORIEN).index(m["kategorie"]), m["reihenfolge"], m["name"]))


PFEIL = ('<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3v9M6 8.5l4 4 4-4M4 17h12"/></svg>')


def abschnitt(m):
    bedienung = "".join(f"<dt>{e(t)}</dt><dd>{e(x)}</dd>" for t, x in m["bedienung"])
    hinweise = "".join(f"<p>{e(x)}</p>" for x in m["hinweise"])
    return f"""
<article class="mod" id="{m['id']}" style="--f:{e(m['farbe'])}">
  <div class="bild"><img src="bilder/{m['id']}.webp" width="{m['breite']}" height="{m['hoehe']}" alt="{e(m['bildtext'])}"></div>
  <div>
    <h4>{e(m['name'])}</h4>
    <p class="kurz">{e(m['kurz'])}</p>
    <a class="knopf" href="downloads/{e(m['zip'])}" download>{PFEIL}Download {e(m['name'])}</a>
    <p class="klein" style="margin-top:10px">Latest version {e(m['version'])}, {m['kb']} KB. {e(m['status'])}.</p>
    <h5>Controls</h5>
    <dl>{bedienung}</dl>
    {hinweise}
    <h5>How to get it in the game</h5>
    <ul>
      <li><b>Creative Mode:</b> {e(m['kreativ'])}</li>
      <li><b>With a command:</b> open the chat and type <code>{e(m['befehl'])}</code>. If you do not have permission, type <code>/op self</code> first.</li>
      <li><b>Craft it:</b> {e(m['bauen'])}</li>
    </ul>
    <h5>Remove it</h5>
    <p>{e(m['entfernen'])}</p>
  </div>
</article>"""


def gruppen(mods):
    """Mods by category, without empty categories: [(key, title, mods), ...]"""
    alle = [(k, titel, [m for m in mods if m["kategorie"] == k]) for k, titel in KATEGORIEN.items()]
    return [g for g in alle if g[2]]


def main():
    for ordner in ("downloads", "bilder"):
        (DOCS / ordner).mkdir(parents=True, exist_ok=True)
    mods = lade_mods()
    summen = {m["id"]: hashlib.sha256((DOCS / "downloads" / m["zip"]).read_bytes()).hexdigest() for m in mods}
    # Catalog for docs/installieren.sh: checksum|name|version|file|title|hint before uninstalling|names of replaced mods
    katalog = [[summen[m["id"]], m["mod_name"], m["version"], m["zip"], m["name"], m.get("vor_entfernen", ""), " ".join(m.get("ersetzt", []))] for m in mods]
    if any(re.search(r"[|\n]", feld) for zeile in katalog for feld in zeile):
        raise SystemExit("name and vor_entfernen in mod.json must not contain | or a line break.")
    (DOCS / "downloads/katalog.txt").write_text("".join("|".join(z) + "\n" for z in katalog), encoding="utf-8")
    # The same list for older saved copies of the installer, which only know ZIP files
    (DOCS / "downloads/liste.txt").write_text("".join(" ".join(z[:4]) + "\n" for z in katalog if z[3].endswith(".zip")), encoding="utf-8")
    seite = (HAUPT / "werkzeuge/seite.html").read_text(encoding="utf-8")
    seite = seite.replace("<!--MODS-->", "".join(
        f'\n<section class="gruppe" id="{k}" aria-labelledby="t-{k}"><h3 id="t-{k}">{e(titel)}</h3>{"".join(map(abschnitt, liste))}</section>'
        for k, titel, liste in gruppen(mods)))
    seite = seite.replace("<!--KATEGORIEN-->", "".join(
        f'<li><a href="#{k}">{e(titel)} <span>({len(liste)})</span></a></li>' for k, titel, liste in gruppen(mods)))
    seite = seite.replace("<!--PFEIL-->", PFEIL)
    (DOCS / "index.html").write_text(seite, encoding="utf-8")

    zeilen = ["| Category | Mod | What it does | Status | Download |", "| --- | --- | --- | --- | --- |"]
    zeilen += [f"| {KATEGORIEN[m['kategorie']]} | [{m['name']}](mods/{m['id']}) | {m['kurz']} | {m['status']} | [{m['zip']}](docs/downloads/{m['zip']}) |" for m in mods]
    readme = HAUPT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"(<!-- MODS -->\n).*?(<!-- /MODS -->)", lambda t: t[1] + "\n".join(zeilen) + "\n" + t[2], text, flags=re.S)
    readme.write_text(text, encoding="utf-8")
    print("Done:", ", ".join(f"{m['name']} {m['version']}" for m in mods))


if __name__ == "__main__":
    main()
