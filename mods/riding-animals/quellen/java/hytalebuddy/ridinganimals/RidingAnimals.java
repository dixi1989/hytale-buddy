package hytalebuddy.ridinganimals;

import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Lässt Spieler auf dem Feuerdrachen fliegen, sinken und landen. Alles andere (Aussehen, Feuer, Auf- und Absteigen) steht in den Spieldaten. Der Tiger braucht kein Programm. */
public class RidingAnimals extends JavaPlugin {
    /** Die Taste zum Sinken, Datei Server/InputActions/HytaleBuddy_Dragon_Down.json. Spieler können sie in den Einstellungen ändern. */
    private static final String SINKEN = "HytaleBuddy_Dragon_Down";

    public RidingAnimals(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        var system = new DrachenSystem();
        getEntityStoreRegistry().registerSystem(system);
        var ereignisse = getEventRegistry();
        ereignisse.register(PlayerInputActionEvent.Started.class, SINKEN, e -> system.sinke(e.getPlayerRefComponent(), true));
        ereignisse.register(PlayerInputActionEvent.Completed.class, SINKEN, e -> system.sinke(e.getPlayerRefComponent(), false));
        ereignisse.register(PlayerInputActionEvent.Canceled.class, SINKEN, e -> system.sinke(e.getPlayerRefComponent(), false));
    }
}
