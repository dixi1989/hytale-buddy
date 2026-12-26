package hytalebuddy.worldportal;

import com.hypixel.hytale.assetstore.AssetPack;
import com.hypixel.hytale.builtin.instances.InstancesPlugin;
import com.hypixel.hytale.builtin.instances.config.InstanceWorldConfig;
import com.hypixel.hytale.logger.HytaleLogger;
import com.hypixel.hytale.server.core.asset.AssetModule;
import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.modules.i18n.I18nModule;
import com.hypixel.hytale.server.core.universe.world.WorldConfig;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.logging.Level;

/**
 * Sucht die Welten aller geladenen Mods. Neue Welten erscheinen dadurch von selbst.
 * Dabei sind alle Welten mit festem Schlüssel ("InstanceKey" in instance.bson), denn sie bleiben bestehen und alle Spieler treffen sich dort.
 * Welten ohne Schlüssel sind meistens Teile einer anderen Mod, zum Beispiel ein Verlies, das für jeden Besuch neu entsteht.
 */
final class Welten {
    /** id ist der Ordner unter Server/Instances, schluessel der Name der laufenden Welt, symbol ein Gegenstand für das Bild im Menü. */
    record Welt(String id, String schluessel, String name, String text, String symbol) {}

    private static final HytaleLogger LOG = HytaleLogger.forEnclosingClass();
    private static final String EIGENER_TEXT = "server.hb.worldportal.world.";

    private Welten() {}

    static List<Welt> lesen(String sprache) {
        var spiel = AssetModule.get().getBaseAssetPack();
        var welten = new LinkedHashMap<String, Welt>();
        for (AssetPack paket : AssetModule.get().getAssetPacks()) {
            if (paket.equals(spiel) || paket.isCoreMod()) continue;
            Path ordner = paket.getRoot().resolve("Server").resolve("Instances");
            if (!Files.isDirectory(ordner)) continue;
            for (String id : namen(ordner)) {
                Welt welt = lesen(paket, id, sprache);
                if (welt != null) welten.put(id, welt);
            }
        }
        var liste = new ArrayList<>(welten.values());
        liste.sort(Comparator.comparing(Welt::name, String.CASE_INSENSITIVE_ORDER));
        return liste;
    }

    private static List<String> namen(Path ordner) {
        try (var dateien = Files.walk(ordner, 4)) {
            return dateien.filter(d -> d.endsWith(InstancesPlugin.CONFIG_FILENAME))
                    .map(d -> ordner.relativize(d.getParent()).toString()).filter(n -> !n.isEmpty()).toList();
        } catch (IOException e) {
            LOG.at(Level.WARNING).withCause(e).log("Cannot read the worlds in %s", ordner);
            return List.of();
        }
    }

    private static Welt lesen(AssetPack paket, String id, String sprache) {
        try {
            // Wie beim Reisen gilt die Datei, die das Spiel für diesen Namen findet
            var datei = InstancesPlugin.getInstanceAssetPath(id).resolve(InstancesPlugin.CONFIG_FILENAME);
            WorldConfig config = WorldConfig.load(datei).join();
            var instanz = InstanceWorldConfig.get(config);
            if (instanz == null || instanz.getInstanceKey() == null) return null;
            var titel = instanz.getDiscovery();
            String name = titel == null ? null : text(sprache, titel.getTitleKey());
            if (name == null) name = config.getDisplayName();
            if (name == null) name = WorldConfig.formatDisplayName(id);
            String text = text(sprache, EIGENER_TEXT + id);
            if (text == null && titel != null) text = text(sprache, titel.getSubtitleKey());
            return new Welt(id, instanz.getInstanceKey(), name, text == null ? "" : text, symbol(paket));
        } catch (RuntimeException e) {
            LOG.at(Level.WARNING).withCause(e).log("Cannot read the world %s", id);
            return null;
        }
    }

    private static String text(String sprache, String schluessel) {
        return schluessel == null ? null : I18nModule.get().getMessage(sprache, schluessel);
    }

    /** Das Bild ist die Fahrkarte der Mod, sonst ihr erster Gegenstand, sonst das Portal selbst. */
    private static String symbol(AssetPack paket) {
        Set<String> ids = Item.getAssetMap().getKeysForPack(paket.getName());
        if (ids == null) return PortalSeite.BLOCK;
        String erster = null;
        for (String id : new TreeSet<>(ids)) {
            if (id.startsWith("Fahrkarte_")) return id;
            Item item = Item.getAssetMap().getAsset(id);
            if (erster == null && item != null && item.getCategories() != null && item.getCategories().length > 0 && !item.isState()) erster = id;
        }
        return erster == null ? PortalSeite.BLOCK : erster;
    }
}
