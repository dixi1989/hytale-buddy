package hytalebuddy.jetpack;

import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Lässt Spieler fliegen, die das Jetpack auf dem Rücken tragen. Aussehen, Klang und Rezept stehen in den Spieldaten. */
public class Jetpack extends JavaPlugin {
    /** Die Taste zum Sinken, Datei Server/InputActions/HytaleBuddy_Jetpack_Down.json. Spieler können sie in den Einstellungen ändern. */
    private static final String SINKEN = "HytaleBuddy_Jetpack_Down";

    public Jetpack(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        var system = new JetpackSystem();
        getEntityStoreRegistry().registerSystem(system);
        var ereignisse = getEventRegistry();
        ereignisse.register(PlayerInputActionEvent.Started.class, SINKEN, e -> system.taste(e.getPlayerRefComponent(), true));
        ereignisse.register(PlayerInputActionEvent.Completed.class, SINKEN, e -> system.taste(e.getPlayerRefComponent(), false));
        ereignisse.register(PlayerInputActionEvent.Canceled.class, SINKEN, e -> system.taste(e.getPlayerRefComponent(), false));
    }
}
