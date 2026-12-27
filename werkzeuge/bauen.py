"""Builds the ZIP and JAR files, the download pages (docs/) and the list in README.md from the mods/ folder.

Run from the repository root: python3 werkzeuge/bauen.py
Needs only Python 3, plus Pillow for the images.

Hytale loads mods with their own program ("Main" in manifest.json) only as .jar, all others become .zip.
A file is only built if there is none yet for the version in inhalt/manifest.json.
So after changing a mod, raise its version there first.

"ersetzt" in mod.json lists the manifest names of older mods that are now part of this one. The mod manager then removes their files,
and links to their old pages lead to this mod.

"gegenstaende" in mod.json (optional) lists the items of a mod that has several: [{"name": ..., "text": ..., "befehl": "/give ITEM"}, ...].
The icon comes from inhalt/Common/Icons/ItemsGenerated/ITEM.png.

The page: werkzeuge/seite/ holds the templates, docs/stil.css and docs/seite.js are edited by hand.
The list "What we may build next" on the start page comes from werkzeuge/ideen.json. Remove an idea there once its mod is online.
docs/index.html, docs/installation/ and docs/mods/ are generated, so do not edit them.

All texts in mod.json are English. The mod manager (docs/installieren.sh) shows "name" and "vor_entfernen" (hint before uninstalling).
"""
import hashlib
import html
import json
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image

HAUPT = Path(__file__).resolve().parent.parent
DOCS = HAUPT / "docs"
VORLAGEN = HAUPT / "werkzeuge/seite"
e = html.escape

# Categories in page order. mod.json holds the key, for example "kategorie": "fahrzeuge".
# The page only shows categories that already have mods.
KATEGORIEN = {
    "mechs": "Mechs",
    "fahrzeuge": "Vehicles and flying",
    "tiere": "Animals to ride",
    "waffen": "Weapons",
    "helfer": "Friends and helpers",
    "gegner": "Enemies",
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
        # Cut-out pictures get a colored background with some space, full scenes fill the frame
        ecken = {bild.convert("RGBA").getpixel((x, y)) for x in (0, bild.width - 1) for y in (0, bild.height - 1)}
        ecke = ecken.pop()
        mod["art"] = "voll" if ecken else "frei" if ecke[3] < 255 else "einfarbig"
        if mod["art"] == "einfarbig":  # Pictures on a plain color continue in that color
            mod["farbe"] = "#%02x%02x%02x" % ecke[:3]
        mods.append(mod)
    return sorted(mods, key=lambda m: (list(KATEGORIEN).index(m["kategorie"]), m["reihenfolge"], m["name"]))


PFEIL = ('<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 3v9M6 8.5l4 4 4-4M4 17h12"/></svg>')


def fuelle(vorlage, **werte):
    """Replaces every {{NAME}} in a template and stops if one is left over."""
    return re.sub(r"\{\{(\w+)\}\}", lambda t: werte[t[1]], (VORLAGEN / vorlage).read_text(encoding="utf-8"))


def schreibe_seite(pfad, titel, beschreibung, bild, inhalt):
    """Writes docs/<pfad>/index.html with the shared header and footer."""
    ziel = DOCS / pfad / "index.html"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    # The checksum makes browsers load a changed stylesheet or script right away
    stand = hashlib.sha256((DOCS / "stil.css").read_bytes() + (DOCS / "seite.js").read_bytes()).hexdigest()[:8]
    ziel.write_text(fuelle("rahmen.html", W="../" * len(Path(pfad).parts) or "./", TITEL=e(titel), BESCHREIBUNG=e(beschreibung),
                           BILD=bild, STAND=stand, INHALT=inhalt), encoding="utf-8")


def bild(m, w, alt=""):
    return (f'<div class="bild {m["art"]}" style="--f:{e(m["farbe"])}">'
            f'<img src="{w}bilder/{m["id"]}.webp" width="{m["breite"]}" height="{m["hoehe"]}" alt="{e(alt)}"></div>')


def karte(m, w):
    return f"""
<li class="karte" id="{m['id']}" data-k="{m['kategorie']}">
  {bild(m, w)}
  <div class="text">
    <h3><a href="{w}mods/{m['id']}/">{e(m['name'])}</a></h3>
    <p>{e(m['kurz'])}</p>
    <div class="fuss"><span class="klein">{e(KATEGORIEN[m['kategorie']])}</span><a class="laden" href="{w}downloads/{e(m['zip'])}" download aria-label="Download {e(m['name'])}">{PFEIL}Download</a></div>
  </div>
</li>"""


def groesse(kb):
    return f"{kb / 1000:.1f} MB" if kb >= 1000 else f"{kb} KB"


def gegenstaende(m, w):
    """The items of a mod with their icons, for mods with several items."""
    zeilen = ""
    for g in m.get("gegenstaende", []):
        icon = HAUPT / "mods" / m["id"] / "inhalt/Common/Icons/ItemsGenerated" / f"{g['befehl'].split()[1]}.png"
        symbol = ""
        if icon.exists():
            (DOCS / "bilder/gegenstaende").mkdir(exist_ok=True)
            shutil.copyfile(icon, DOCS / "bilder/gegenstaende" / icon.name)
            symbol = f'<img src="{w}bilder/gegenstaende/{e(icon.name)}" width="64" height="64" alt="">'
        zeilen += f"<li>{symbol}<div><h3>{e(g['name'])}</h3><p>{e(g['text'])}</p><code>{e(g['befehl'])}</code></div></li>"
    return f'<h2>What’s inside</h2><ul class="teile">{zeilen}</ul>' if zeilen else ""


def modseite(m, mods):
    w = "../../"
    kategorie = e(KATEGORIEN[m["kategorie"]])
    bedienung = "".join(f"<dt>{e(t)}</dt><dd>{e(x)}</dd>" for t, x in m["bedienung"])
    hinweise = "".join(f"<li>{e(x)}</li>" for x in m["hinweise"])
    befehl = "use one of the commands listed under “What’s inside”" if m.get("gegenstaende") else f"type <code>{e(m['befehl'])}</code>"
    # Same category first, then the others in page order
    weitere = sorted((x for x in mods if x is not m), key=lambda x: x["kategorie"] != m["kategorie"])[:3]
    return f"""<div class="innen">
<nav class="pfad" aria-label="Breadcrumb"><ol><li><a href="{w}#mods">Mods</a></li><li><a href="{w}#category-{m['kategorie']}">{kategorie}</a></li><li aria-current="page">{e(m['name'])}</li></ol></nav>
<article class="modseite">
  <header class="kopf">
    <h1>{e(m['name'])}</h1>
    <p>{e(m['kurz'])}</p>
    {bild(m, w, m['bildtext'])}
  </header>
  <aside class="seitenspalte" aria-label="Download and details">
    <div class="kasten">
      <a class="knopf" href="{w}downloads/{e(m['zip'])}" download>{PFEIL}Download</a>
      <a class="knopf" href="{w}installation/">How to install</a>
      <dl>
        <dt>Version</dt><dd>{e(m['version'])}</dd>
        <dt>Game</dt><dd>Hytale 0.8</dd>
        <dt>File</dt><dd>.{m['zip'].rsplit('.', 1)[1]}, {groesse(m['kb'])}</dd>
        <dt>Status</dt><dd>{e(m['status'])}</dd>
      </dl>
    </div>
    <a class="werbung" href="{w}installation/"><img src="{w}bilder/gaming-mode.webp" width="1280" height="800" alt=""><b>Even easier with Hytale-Mods</b> Tick {e(m['name'])} with your controller in Gaming Mode, and it is installed.</a>
  </aside>
  <div class="modtext">
    {gegenstaende(m, w)}
    <h2>Controls</h2>
    <dl>{bedienung}</dl>
    <h2>How to get it in the game</h2>
    <ul>
      <li><b>Creative Mode:</b> {e(m['kreativ'])}</li>
      <li><b>With a command:</b> open the chat and {befehl}. If you do not have permission, type <code>/op self</code> first.</li>
      <li><b>Craft it:</b> {e(m['bauen'])}</li>
    </ul>
    <h2>Good to know</h2>
    <ul>{hinweise}</ul>
    <h2>Remove it</h2>
    <p>{e(m['entfernen'])}</p>
  </div>
</article>
</div>
<section class="band grau weitere"><div class="innen"><h2>More mods</h2><ul class="karten">{"".join(karte(x, w) for x in weitere)}</ul></div></section>"""


def gruppen(mods):
    """Mods by category, without empty categories: [(key, title, mods), ...]"""
    alle = [(k, titel, [m for m in mods if m["kategorie"] == k]) for k, titel in KATEGORIEN.items()]
    return [g for g in alle if g[2]]


def ideen():
    """The section with mods that may come next, by category. Without ideas the page has no such section."""
    gruppen = json.loads((HAUPT / "werkzeuge/ideen.json").read_text(encoding="utf-8"))
    liste = "".join(f"<div><h3>{e(g['titel'])}</h3><ul>" + "".join(f"<li><b>{e(i['name'])}</b> {e(i['text'])}</li>" for i in g["ideen"]) + "</ul></div>"
                    for g in gruppen if g["ideen"])
    return fuelle("ideen.html", LISTE=liste) if liste else ""


def seiten_bauen(mods):
    shutil.rmtree(DOCS / "mods", ignore_errors=True)
    shutil.rmtree(DOCS / "bilder/gegenstaende", ignore_errors=True)
    for m in mods:
        schreibe_seite(f"mods/{m['id']}", f"{m['name']} – Hytale Mods", m["kurz"], f"{m['id']}.webp", modseite(m, mods))
    # Old addresses: mods that are now part of another one
    adressen = {name.lower(): m["id"] for m in mods for name in m.get("ersetzt", [])}
    adressen.update((m["id"], m["id"]) for m in mods)
    for alt, neu in adressen.items():
        if alt != neu:
            (DOCS / "mods" / alt).mkdir()
            (DOCS / "mods" / alt / "index.html").write_text(
                f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Moved</title><meta http-equiv="refresh" content="0;url=../{neu}/">'
                f'<p>This mod has moved: <a href="../{neu}/">open the new page</a>.</p></html>\n', encoding="utf-8")

    gruppe = [("", "All", mods)] + gruppen(mods)
    start = fuelle(
        "start.html",
        FILTER="".join(f'<label><input type="radio" name="kategorie" id="category-{k or "all"}"{"" if k else " checked"}>{e(titel)} <span>{len(liste)}</span></label>'
                       for k, titel, liste in gruppe),
        FILTERREGELN="".join(f':root:has(#category-{k}:checked) .karte:not([data-k="{k}"]){{display:none}}' for k, _, _ in gruppe if k),
        KARTEN="".join(karte(m, "") for m in mods),
        IDEEN=ideen(),
        ALTE_MODS=json.dumps(adressen))
    schreibe_seite("", "Hytale mods to download", "Homemade mods for Hytale 0.8: download the latest version or install them automatically on Steam Deck and Linux PC.",
                   "start-auto.webp", start)
    anleitung = fuelle("installation.html", W="../", PFEIL=PFEIL)
    schreibe_seite("installation", "Installation and help – Hytale Mods", "How to install, update and remove our Hytale mods on Steam Deck and Linux PC.",
                   "start-auto.webp", anleitung)


def main():
    for ordner in ("downloads", "bilder"):
        (DOCS / ordner).mkdir(parents=True, exist_ok=True)
    mods = lade_mods()
    summen = {m["id"]: hashlib.sha256((DOCS / "downloads" / m["zip"]).read_bytes()).hexdigest() for m in mods}
    # Catalog for docs/installieren.sh: checksum|name|version|file|title|hint before uninstalling|names of replaced mods
    katalog = [[summen[m["id"]], m["mod_name"], m["version"], m["zip"], m["name"], m.get("vor_entfernen", ""), " ".join(m.get("ersetzt", []))] for m in mods]
    if any(re.search(r"[|\n]", feld) for zeile in katalog for feld in zeile):
        raise SystemExit("name and vor_entfernen in mod.json must not contain | or a line break.")
    # docs/installieren.sh refuses the whole catalog if a single name has other characters
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+", name) for zeile in katalog for name in [zeile[1], *zeile[6].split()]):
        raise SystemExit("Mod names (manifest and ersetzt) may only contain letters, digits, _ and -.")
    (DOCS / "downloads/katalog.txt").write_text("".join("|".join(z) + "\n" for z in katalog), encoding="utf-8")
    # The same list for older saved copies of the installer, which only know ZIP files
    (DOCS / "downloads/liste.txt").write_text("".join(" ".join(z[:4]) + "\n" for z in katalog if z[3].endswith(".zip")), encoding="utf-8")
    seiten_bauen(mods)

    zeilen = ["| Category | Mod | What it does | Status | Download |", "| --- | --- | --- | --- | --- |"]
    zeilen += [f"| {KATEGORIEN[m['kategorie']]} | [{m['name']}](mods/{m['id']}) | {m['kurz']} | {m['status']} | [{m['zip']}](docs/downloads/{m['zip']}) |" for m in mods]
    readme = HAUPT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"(<!-- MODS -->\n).*?(<!-- /MODS -->)", lambda t: t[1] + "\n".join(zeilen) + "\n" + t[2], text, flags=re.S)
    readme.write_text(text, encoding="utf-8")
    print("Done:", ", ".join(f"{m['name']} {m['version']}" for m in mods))


if __name__ == "__main__":
    main()
