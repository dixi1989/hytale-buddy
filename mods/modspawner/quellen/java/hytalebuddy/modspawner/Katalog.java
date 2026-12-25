package hytalebuddy.modspawner;

import com.hypixel.hytale.assetstore.AssetPack;
import com.hypixel.hytale.common.plugin.PluginManifest;
import com.hypixel.hytale.server.core.asset.AssetModule;
import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.modules.i18n.I18nModule;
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
            var liste = new ArrayList<Item>();
            for (String id : List.copyOf(ids)) {
                Item item = karte.getAsset(id);
                if (item != null && waehlbar(item)) liste.add(item);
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
