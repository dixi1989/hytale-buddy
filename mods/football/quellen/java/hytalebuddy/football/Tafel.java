package hytalebuddy.football;

import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.universe.world.SetBlockSettings;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations;
import com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection;

/** Der Spielstand auf der großen Anzeigetafel im Norden, aus leuchtenden Blöcken. */
final class Tafel {
    private static final String[][] ZIFFERN = {
        {"###", "# #", "# #", "# #", "###"}, {" # ", "## ", " # ", " # ", "###"}, {"###", "  #", "###", "#  ", "###"}, {"###", "  #", " ##", "  #", "###"},
        {"# #", "# #", "###", "  #", "  #"}, {"###", "#  ", "###", "  #", "###"}, {"###", "#  ", "###", "# #", "###"}, {"###", "  #", "  #", " # ", " # "},
        {"###", "# #", "###", "# #", "###"}, {"###", "# #", "###", "  #", "###"}};
    private static final int Z = -50;
    private static final int OBEN = 101;
    private static final int BLAU_X = -7;
    private static final int ROT_X = 5;

    /** Sonst schickt jeder getauschte Block Bruchteilchen und Klänge, bei einem Tor also Dutzende auf einmal. */
    private static final int STILL = SetBlockSettings.NO_SEND_PARTICLES | SetBlockSettings.NO_SEND_AUDIO;

    private Tafel() {}

    static void zeigen(World welt, int blau, int rot) {
        ziffer(welt, BLAU_X, blau, "Ziffer_Blau");
        ziffer(welt, ROT_X, rot, "Ziffer_Rot");
        setze(welt, 0, OBEN - 1, "Ziffer_Weiss");
        setze(welt, 0, OBEN - 3, "Ziffer_Weiss");
    }

    private static void ziffer(World welt, int links, int zahl, String farbe) {
        String[] bild = ZIFFERN[Math.min(9, zahl)];
        for (int y = 0; y < 5; y++) for (int x = 0; x < 3; x++) setze(welt, links + x, OBEN - y, bild[y].charAt(x) == '#' ? farbe : "Tafel");
    }

    private static void setze(World welt, int x, int y, String art) {
        var speicher = welt.getChunkStore();
        var teil = speicher.getChunkSectionReferenceAtBlock(x, y, Z);
        if (teil == null || !teil.isValid()) return;
        var bloecke = speicher.getStore().getComponent(teil, BlockSection.getComponentType());
        var arten = BlockType.getAssetMap();
        int neu = arten.getIndex("HB_Football_" + art);
        if (bloecke == null || bloecke.get(x & 31, y & 31, Z & 31) == neu) return;
        BlockOperations.setBlock(speicher, teil, x, y, Z, neu, arten.getAsset(neu), 0, 0, STILL);
    }
}
