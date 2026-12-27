package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;
import java.util.Set;

/** Lässt Spieler einsteigen, gibt dem Spieler auf Motorrad und E-Scooter die passende Haltung und verwandelt ihn ins Raketenauto oder ins BMX-Rad. Alles andere (Aussehen, Fahren, Klang) steht in den Spieldaten. */
public class Fahrzeuge extends JavaPlugin {
    /** So heißen die NPC-Rollen aller Fahrzeuge. */
    static final Set<String> NAMEN = Set.of("Sportwagen", "Traktor", "Motorcycle", "EScooter", "RocketCar", "BMX");

    public Fahrzeuge(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_VehicleMount", Einsteigen.class, Einsteigen.CODEC);
        getEntityStoreRegistry().registerSystem(new ParkSystem());
        getEntityStoreRegistry().registerSystem(new HaltungSystem());
        var fahrer = new FahrerSystem(getEntityStoreRegistry().registerComponent(Fahrer.class, Fahrer::new));
        getEntityStoreRegistry().registerSystem(fahrer);
        getEntityStoreRegistry().registerSystem(new SelbstfahrSystem(fahrer));
        getEntityStoreRegistry().registerSystem(new EigeneRaketen());
    }
}
