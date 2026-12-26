package hytalebuddy.mech;

import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Lässt Spieler in die Mechs einsteigen, im Flug-Mech fliegen und landen und aus beiden heraus. Alles andere (Aussehen, Waffen, Aussteigen mit Rechtsklick) steht in den Spieldaten. */
public class Mechs extends JavaPlugin {
    /** Die Taste zum Sinken, Datei Server/InputActions/HytaleBuddy_Mech_Down.json. Spieler können sie in den Einstellungen ändern. */
    private static final String SINKEN = "HytaleBuddy_Mech_Down";
    /** Das Jetpack, der Drache und die Drohne nutzen am Controller denselben Knopf. Falls das Spiel nur eine der Aktionen meldet, zählt jede davon. */
    private static final String[] TASTEN = {SINKEN, "HytaleBuddy_Jetpack_Down", "HytaleBuddy_Dragon_Down", "HytaleBuddy_Drone_Down"};

    public Mechs(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_MechMount", Einsteigen.class, Einsteigen.CODEC);
        getEntityStoreRegistry().registerSystem(new ParkSystem());
        var system = new MechSystem();
        getEntityStoreRegistry().registerSystem(system);
        var ereignisse = getEventRegistry();
        for (var taste : TASTEN) {
            ereignisse.register(PlayerInputActionEvent.Started.class, taste, e -> system.sinke(e.getPlayerRefComponent(), true));
            ereignisse.register(PlayerInputActionEvent.Completed.class, taste, e -> system.sinke(e.getPlayerRefComponent(), false));
            ereignisse.register(PlayerInputActionEvent.Canceled.class, taste, e -> system.sinke(e.getPlayerRefComponent(), false));
        }
    }
}
