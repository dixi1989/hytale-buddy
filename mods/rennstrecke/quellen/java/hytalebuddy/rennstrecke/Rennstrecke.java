package hytalebuddy.rennstrecke;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.server.OpenCustomUIInteraction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet das Menü des Fahrzeug-Automaten an und stellt den Automaten in der Rennwelt auf. */
public class Rennstrecke extends JavaPlugin {
    /** So heißt die Welt, zu der die Fahrkarte führt (InstanceKey in gen.py). */
    static final String WELT = "HytaleBuddy_Rennstrecke";
    static final String AUTOMAT = "HB_VehicleStation";

    public Rennstrecke(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        OpenCustomUIInteraction.registerCustomPageSupplier(this, AutomatSeite.class, AUTOMAT,
                (ref, accessor, spieler, context) -> new AutomatSeite(spieler));
        getEntityStoreRegistry().registerSystem(new Aufsteller());
    }
}
