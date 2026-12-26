package hytalebuddy.ridinganimals;

import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;
import java.util.Set;

/** Lässt Spieler auf Tiger und Drachen aufsteigen und auf dem Drachen fliegen, sinken und landen. Alles andere (Aussehen, Feuer, Absteigen mit Rechtsklick) steht in den Spieldaten. */
public class RidingAnimals extends JavaPlugin {
    static final String TIGER = "HB_Tiger";
    /** So heißen die NPC-Rollen aller Tiere. */
    static final Set<String> TIERE = Set.of(TIGER, DrachenSystem.DRACHE);
    /** Die Taste zum Sinken, Datei Server/InputActions/HytaleBuddy_Dragon_Down.json. Spieler können sie in den Einstellungen ändern. */
    private static final String SINKEN = "HytaleBuddy_Dragon_Down";
    /** Das Jetpack, die Mechs und die Drohne nutzen am Controller denselben Knopf. Falls das Spiel nur eine der Aktionen meldet, zählt jede davon. */
    private static final String[] TASTEN = {SINKEN, "HytaleBuddy_Jetpack_Down", "HytaleBuddy_Mech_Down", "HytaleBuddy_Drone_Down"};

    public RidingAnimals(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_AnimalMount", Aufsteigen.class, Aufsteigen.CODEC);
        getEntityStoreRegistry().registerSystem(new ParkSystem());
        var reiter = new ReiterSystem(getEntityStoreRegistry().registerComponent(Reiter.class, Reiter::new));
        getEntityStoreRegistry().registerSystem(reiter);
        var system = new DrachenSystem(reiter);
        getEntityStoreRegistry().registerSystem(system);
        var ereignisse = getEventRegistry();
        for (var taste : TASTEN) {
            ereignisse.register(PlayerInputActionEvent.Started.class, taste, e -> system.sinke(e.getPlayerRefComponent(), true));
            ereignisse.register(PlayerInputActionEvent.Completed.class, taste, e -> system.sinke(e.getPlayerRefComponent(), false));
            ereignisse.register(PlayerInputActionEvent.Canceled.class, taste, e -> system.sinke(e.getPlayerRefComponent(), false));
        }
    }
}
