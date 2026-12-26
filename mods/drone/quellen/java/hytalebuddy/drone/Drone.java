package hytalebuddy.drone;

import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Lässt Spieler eine kleine Drohne steuern und bringt sie danach an den Startplatz zurück. Aussehen, Klang und Rezept stehen in den Spieldaten. */
public class Drone extends JavaPlugin {
    /** Die Taste zum Sinken, Datei Server/InputActions/HytaleBuddy_Drone_Down.json. Spieler können sie in den Einstellungen ändern. */
    private static final String SINKEN = "HytaleBuddy_Drone_Down";
    /** Die Mechs, das Jetpack und der Drache nutzen am Controller denselben Knopf. Falls das Spiel nur eine der Aktionen meldet, zählt jede davon. */
    private static final String[] TASTEN = {SINKEN, "HytaleBuddy_Jetpack_Down", "HytaleBuddy_Mech_Down", "HytaleBuddy_Dragon_Down"};

    public Drone(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        var register = getEntityStoreRegistry();
        var startplatz = register.registerComponent(Startplatz.class, "HytaleBuddy_DroneStart", Startplatz.CODEC);
        var pilot = register.registerComponent(Pilot.class, Pilot::new);
        var system = new DrohnenSystem(startplatz, pilot);
        register.registerSystem(system);
        register.registerSystem(new PilotSystem(pilot, system));
        var ereignisse = getEventRegistry();
        for (var taste : TASTEN) {
            ereignisse.register(PlayerInputActionEvent.Started.class, taste, e -> system.taste(e.getPlayerRefComponent(), true));
            ereignisse.register(PlayerInputActionEvent.Completed.class, taste, e -> system.taste(e.getPlayerRefComponent(), false));
            ereignisse.register(PlayerInputActionEvent.Canceled.class, taste, e -> system.taste(e.getPlayerRefComponent(), false));
        }
    }
}
