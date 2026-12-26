package hytalebuddy.football;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet Schuhe, Startknöpfe, Spielablauf und den Schutz der Welt an. Alles gilt nur in der Welt des Stadions. */
public class Football extends JavaPlugin {
    /** So heißt die Welt, zu der die Fahrkarte führt (InstanceKey in gen.py). */
    static final String WELT = "HytaleBuddy_Football";

    public Football(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        var aktionen = getCodecRegistry(Interaction.CODEC);
        aktionen.register("HB_FootballSchuss", Knopf.Schuss.class, Knopf.Schuss.CODEC);
        aktionen.register("HB_FootballTrick", Knopf.Trick.class, Knopf.Trick.CODEC);
        aktionen.register("HB_FootballStart", Knopf.Start.class, Knopf.Start.CODEC);
        var systeme = getEntityStoreRegistry();
        systeme.registerSystem(new Takt());
        systeme.registerSystem(new Schutz());
        systeme.registerSystem(new KeinBau.Setzen());
        systeme.registerSystem(new KeinBau.Abbauen());
    }
}
