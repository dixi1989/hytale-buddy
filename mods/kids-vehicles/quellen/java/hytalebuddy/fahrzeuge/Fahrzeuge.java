package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Gibt dem Spieler auf Motorrad und E-Scooter die passende Haltung. Alles andere (Aussehen, Fahren, Klang) steht in den Spieldaten. */
public class Fahrzeuge extends JavaPlugin {
    public Fahrzeuge(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getEntityStoreRegistry().registerSystem(new HaltungSystem());
    }
}
