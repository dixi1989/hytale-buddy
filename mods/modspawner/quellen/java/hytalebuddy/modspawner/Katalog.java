package hytalebuddy.modspawner;

import com.hypixel.hytale.assetstore.AssetPack;
import com.hypixel.hytale.builtin.instances.InstancesPlugin;
import com.hypixel.hytale.builtin.instances.config.InstanceWorldConfig;
import com.hypixel.hytale.common.plugin.PluginManifest;
import com.hypixel.hytale.server.core.asset.AssetModule;
import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.modules.i18n.I18nModule;
import com.hypixel.hytale.server.core.universe.world.WorldConfig;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Set;

/** Sucht alle geladenen Mods mit ihren Gegenständen. Neue Mods erscheinen dadurch von selbst. */
final class Katalog {
    /** Eine Mod mit mindestens einem Gegenstand. */
    record Mod(String name, List<Item> gegenstaende) {}

    static final String EIGENE_MOD = "HytaleBuddy:ModSpawner";

    private Katalog() {}

    static List<Mod> lesen(String sprache) {
        var karte = Item.getAssetMap();
        var spiel = AssetModule.get().getBaseAssetPack();
        var mods = new ArrayList<Mod>();
        Mod eigene = null;
        for (AssetPack paket : AssetModule.get().getAssetPacks()) {
            if (paket.equals(spiel) || paket.isCoreMod()) continue;
            Set<String> ids = karte.getKeysForPack(paket.getName());
            if (ids == null) continue;
            boolean welt = istWelt(paket);
            var liste = new ArrayList<Item>();
            for (String id : List.copyOf(ids)) {
                Item item = karte.getAsset(id);
                if (item != null && waehlbar(item) && (!welt || ausruestung(item))) liste.add(item);
            }
            if (liste.isEmpty()) continue;
            // Werkzeuge, Waffen und Fahrzeuge zuerst, Baublöcke danach
            liste.sort(Comparator.comparing(Item::hasBlockType)
                    .thenComparing(item -> name(item, sprache), String.CASE_INSENSITIVE_ORDER));
            var mod = new Mod(modName(paket.getManifest(), sprache), liste);
            if (paket.getName().equals(EIGENE_MOD)) eigene = mod;
            else mods.add(mod);
        }
        mods.sort(Comparator.comparing(Mod::name, String.CASE_INSENSITIVE_ORDER));
        if (eigene != null) mods.add(eigene);
        return mods;
    }

    /**
     * Mods mit einer eigenen Welt: Ihre Fahrkarte und ihre Baublöcke gehören nicht in dieses Menü, dorthin führt das Welten-Portal.
     * Als Welt zählt dasselbe wie dort: ein Ordner unter Server/Instances mit festem Schlüssel ("InstanceKey").
     */
    private static boolean istWelt(AssetPack paket) {
        Path ordner = paket.getRoot().resolve("Server").resolve("Instances");
        if (!Files.isDirectory(ordner)) return false;
        try (var dateien = Files.walk(ordner, 4)) {
            return dateien.filter(d -> d.endsWith(InstancesPlugin.CONFIG_FILENAME)).anyMatch(Katalog::hatSchluessel);
        } catch (IOException e) {
            return false;
        }
    }

    private static boolean hatSchluessel(Path datei) {
        try {
            var instanz = InstanceWorldConfig.get(WorldConfig.load(datei).join());
            return instanz != null && instanz.getInstanceKey() != null;
        } catch (RuntimeException e) {
            return false;
        }
    }

    /** Waffen, Rüstungen und Werkzeuge bleiben auch dann wählbar, wenn die Mod zusätzlich eine Welt hat. */
    private static boolean ausruestung(Item item) {
        return item.getWeapon() != null || item.getArmor() != null || item.getTool() != null;
    }

    /** Für die Mods aus diesem Projekt gibt es schönere Namen, zum Beispiel "Mechs" statt "Mech". */
    private static String modName(PluginManifest mod, String sprache) {
        String text = "HytaleBuddy".equals(mod.getGroup()) ? I18nModule.get().getMessage(sprache, "server.hb.modspawner.mod." + mod.getName()) : null;
        return text == null ? mod.getName() : text;
    }

    /**
     * Wie im Kreativmodus: Ohne Kategorie ist ein Gegenstand nur für die Mod selbst gedacht,
     * zum Beispiel das Tor nach Hause in der Rennstrecke.
     */
    private static boolean waehlbar(Item item) {
        return item.getCategories() != null && item.getCategories().length > 0 && !item.isState();
    }

    private static String name(Item item, String sprache) {
        String text = I18nModule.get().getMessage(sprache, item.getTranslationKey());
        return text == null ? item.getId() : text;
    }
}
