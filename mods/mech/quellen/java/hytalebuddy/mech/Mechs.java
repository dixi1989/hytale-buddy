package hytalebuddy.mech;

import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Lässt Spieler im Flug-Mech fliegen, sinken und landen. Alles andere (Aussehen, Waffen, Ein- und Ausstieg) steht in den Spieldaten. */
public class Mechs extends JavaPlugin {
    /** Die Taste zum Sinken, Datei Server/InputActions/HytaleBuddy_Mech_Down.json. Spieler können sie in den Einstellungen ändern. */
    private static final String SINKEN = "HytaleBuddy_Mech_Down";

    public Mechs(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        var system = new MechSystem();
        getEntityStoreRegistry().registerSystem(system);
        var ereignisse = getEventRegistry();
        ereignisse.register(PlayerInputActionEvent.Started.class, SINKEN, e -> system.sinke(e.getPlayerRefComponent(), true));
        ereignisse.register(PlayerInputActionEvent.Completed.class, SINKEN, e -> system.sinke(e.getPlayerRefComponent(), false));
        ereignisse.register(PlayerInputActionEvent.Canceled.class, SINKEN, e -> system.sinke(e.getPlayerRefComponent(), false));
    }
}
