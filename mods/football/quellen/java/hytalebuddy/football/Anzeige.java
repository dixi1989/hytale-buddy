package hytalebuddy.football;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.hud.CustomUIHud;
import com.hypixel.hytale.server.core.ui.builder.UICommandBuilder;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Spielstand, Uhr und ein Hinweis, dauerhaft oben auf dem Bildschirm. */
final class Anzeige extends CustomUIHud {
    private static final String NAME = "HytaleBuddy.Football";

    private String zuletzt = "";

    private Anzeige(PlayerRef spieler) {
        super(spieler, NAME, 0);
    }

    @Override
    protected void build(UICommandBuilder ui) {
        ui.append("HytaleBuddy/FootballAnzeige.ui");
    }

    /** Schickt nur etwas, wenn sich seit dem letzten Mal etwas geändert hat. stand fasst alle Texte zusammen. */
    static void zeigen(PlayerRef spieler, Store<EntityStore> store, String stand, Message blau, Message uhr, Message rot, Message hinweis) {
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
        ui.set("#Blau.TextSpans", blau);
        ui.set("#Uhr.TextSpans", uhr);
        ui.set("#Rot.TextSpans", rot);
        ui.set("#Hinweis.TextSpans", hinweis);
        anzeige.update(false, ui);
    }

    /** Für Spieler, die wieder in einer anderen Welt sind. */
    static void entfernen(PlayerRef spieler, Store<EntityStore> store) {
        Player figur = store.getComponent(spieler.getReference(), Player.getComponentType());
        if (figur != null && figur.getHudManager().getCustomHud(NAME) != null) figur.getHudManager().removeCustomHud(spieler, NAME);
    }
}
