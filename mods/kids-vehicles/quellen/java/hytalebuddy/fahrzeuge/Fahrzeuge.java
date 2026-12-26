package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.server.core.event.events.player.PlayerDisconnectEvent;
import com.hypixel.hytale.server.core.event.events.player.PlayerInputActionEvent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;
import java.util.Set;

/** Lässt Spieler einsteigen, gibt dem Spieler auf Motorrad und E-Scooter die passende Haltung und lässt das Raketenauto feuern. Alles andere (Aussehen, Fahren, Klang) steht in den Spieldaten. */
public class Fahrzeuge extends JavaPlugin {
    /** So heißen die NPC-Rollen aller Fahrzeuge. */
    static final Set<String> NAMEN = Set.of("Sportwagen", "Traktor", "Motorcycle", "EScooter", "RocketCar");
    /** Die Taste zum Feuern, Datei Server/InputActions/HytaleBuddy_RocketCar_Fire.json. Spieler können sie in den Einstellungen ändern. */
    private static final String FEUERN = "HytaleBuddy_RocketCar_Fire";

    public Fahrzeuge(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_VehicleMount", Einsteigen.class, Einsteigen.CODEC);
        getEntityStoreRegistry().registerSystem(new ParkSystem());
        getEntityStoreRegistry().registerSystem(new HaltungSystem());
        var raketen = new RaketenSystem();
        getEntityStoreRegistry().registerSystem(raketen);
        getEntityStoreRegistry().registerSystem(new EigeneRaketen());
        var ereignisse = getEventRegistry();
        ereignisse.register(PlayerInputActionEvent.Started.class, FEUERN, e -> raketen.taste(e.getPlayerRefComponent(), true));
        ereignisse.register(PlayerInputActionEvent.Completed.class, FEUERN, e -> raketen.taste(e.getPlayerRefComponent(), false));
        ereignisse.register(PlayerInputActionEvent.Canceled.class, FEUERN, e -> raketen.taste(e.getPlayerRefComponent(), false));
        ereignisse.register(PlayerDisconnectEvent.class, e -> raketen.vergiss(e.getPlayerRef()));
    }
}
