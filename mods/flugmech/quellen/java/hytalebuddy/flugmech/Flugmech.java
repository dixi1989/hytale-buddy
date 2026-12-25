package hytalebuddy.flugmech;

import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Lässt Spieler fliegen, solange sie im Flug-Mech sitzen. Alles andere (Aussehen, Waffen, Ein- und Ausstieg) steht in den Spieldaten. */
public class Flugmech extends JavaPlugin {
    public Flugmech(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getEntityStoreRegistry().registerSystem(new FlugSystem());
    }
}
