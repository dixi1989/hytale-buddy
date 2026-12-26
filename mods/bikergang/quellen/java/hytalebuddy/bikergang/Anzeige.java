package hytalebuddy.bikergang;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.hud.CustomUIHud;
import com.hypixel.hytale.server.core.ui.builder.UICommandBuilder;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Die Aufgabe und wie viele Biker noch fehlen, dauerhaft oben auf dem Bildschirm. */
final class Anzeige extends CustomUIHud {
    private static final String NAME = "HytaleBuddy.BikerGang";

    private String zuletzt = "";

    private Anzeige(PlayerRef spieler) {
        super(spieler, NAME, 0);
    }

    @Override
    protected void build(UICommandBuilder ui) {
        ui.append("HytaleBuddy/BikerAnzeige.ui");
    }

    /** Schickt nur etwas, wenn sich seit dem letzten Mal etwas geändert hat. */
    static void zeigen(PlayerRef spieler, Store<EntityStore> store, String stand, Message ziel, Message rest) {
        Player figur = store.getComponent(spieler.getReference(), Player.getComponentType());
        if (figur == null) return;
        Anzeige anzeige;
        if (figur.getHudManager().getCustomHud(NAME) instanceof Anzeige da) {
            anzeige = da;
        } else {
            anzeige = new Anzeige(spieler);
            figur.getHudManager().addCustomHud(spieler, anzeige);
        }
        if (stand.equals(anzeige.zuletzt)) return;
        anzeige.zuletzt = stand;
        var ui = new UICommandBuilder();
        ui.set("#Ziel.TextSpans", ziel);
        ui.set("#Rest.TextSpans", rest);
        anzeige.update(false, ui);
    }

    /** Für Spieler, die wieder in einer anderen Welt sind. */
    static void entfernen(World welt, Store<EntityStore> store) {
        for (PlayerRef p : welt.getPlayerRefs()) {
            var ref = p.getReference();
            if (ref == null || !ref.isValid() || ref.getStore() != store) continue;
            Player figur = store.getComponent(ref, Player.getComponentType());
            if (figur != null && figur.getHudManager().getCustomHud(NAME) != null) figur.getHudManager().removeCustomHud(p, NAME);
        }
    }
}
