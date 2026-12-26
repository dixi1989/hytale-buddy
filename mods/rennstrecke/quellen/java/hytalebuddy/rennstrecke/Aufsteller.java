package hytalebuddy.rennstrecke;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.system.DelayedSystem;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations;
import com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/**
 * Stellt den Fahrzeug-Automaten neben den Ankunftspunkt. Er steckt nicht in den Weltdateien, weil das Spiel
 * eine Rennwelt, die es im Spielstand schon gibt, bei einem Update nicht noch einmal kopiert.
 */
class Aufsteller extends DelayedSystem<EntityStore> {
    /**
     * Mögliche Plätze, der erste freie zählt. Man kommt bei (-29.5, 81, -13.5) an und schaut nach Norden (z wird kleiner):
     * Der erste Platz liegt rechts vorne, daneben bleibt die Boxengasse frei. Alle liegen im selben Weltabschnitt.
     */
    private static final int[][] PLAETZE = {{-27, 81, -16}, {-27, 81, -14}, {-32, 81, -11}, {-27, 81, -11}};

    Aufsteller() {
        super(1);
    }

    @Override
    public void delayedTick(float dt, int system, Store<EntityStore> store) {
        var welt = store.getExternalData().getWorld();
        // Erst nach dem laufenden Durchgang, denn während eines Systems darf die Welt nicht verändert werden.
        if (Rennstrecke.WELT.equals(welt.getName()) && !welt.getPlayerRefs().isEmpty()) welt.execute(() -> aufstellen(welt));
    }

    private static void aufstellen(World welt) {
        var arten = BlockType.getAssetMap();
        int automat = arten.getIndex(Rennstrecke.AUTOMAT);
        var speicher = welt.getChunkStore();
        var teil = speicher.getChunkSectionReferenceAtBlock(PLAETZE[0][0], PLAETZE[0][1], PLAETZE[0][2]);
        if (teil == null) return;
        var bloecke = speicher.getStore().getComponent(teil, BlockSection.getComponentType());
        if (bloecke == null) return;
        int[] frei = null;
        for (int[] p : PLAETZE) {
            int block = bloecke.get(p[0] & 31, p[1] & 31, p[2] & 31);
            if (block == automat) return;
            if (block == BlockType.EMPTY_ID && frei == null) frei = p;
        }
        // Hat der Spieler alle Plätze zugebaut, bleibt seine Welt, wie sie ist.
        if (frei != null) BlockOperations.setBlock(speicher, teil, frei[0], frei[1], frei[2], automat, arten.getAsset(automat), 0, 0, 0);
    }
}
