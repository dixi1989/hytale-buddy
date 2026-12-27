package hytalebuddy.bodyguard;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Ein Bodyguard, der seinem Spieler folgt und ihn verteidigt. Aussehen, Klang und Rezept stehen in den Spieldaten. */
public class Bodyguard extends JavaPlugin {
    public Bodyguard(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_BodyguardKnopf", Knopf.class, Knopf.CODEC);
        getEntityStoreRegistry().registerSystem(new Takt());
        getEntityStoreRegistry().registerSystem(new Schadenswache());
    }
}
