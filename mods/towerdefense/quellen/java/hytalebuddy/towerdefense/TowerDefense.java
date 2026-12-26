package hytalebuddy.towerdefense;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet Bauen, Startknopf, Spielablauf und den Schutz der Welt an. Alles gilt nur in den Welten aus Karte. */
public class TowerDefense extends JavaPlugin {
    public TowerDefense(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_TdBauen", Bauen.class, Bauen.CODEC);
        getCodecRegistry(Interaction.CODEC).register("HB_TdWelle", StartKnopf.class, StartKnopf.CODEC);
        var systeme = getEntityStoreRegistry();
        systeme.registerSystem(new Takt());
        systeme.registerSystem(new Schutz());
        systeme.registerSystem(new KeinBau.Setzen());
        systeme.registerSystem(new KeinBau.Abbauen());
        systeme.registerSystem(new Flug());
    }
}
