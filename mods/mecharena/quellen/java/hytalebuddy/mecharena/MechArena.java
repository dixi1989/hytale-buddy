package hytalebuddy.mecharena;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet Startknopf, Spielablauf und Schutz vor dem Sterben an. Alles gilt nur in der Arena-Welt. */
public class MechArena extends JavaPlugin {
    /** So heißt die Welt, zu der die Fahrkarte führt (InstanceKey in gen.py). */
    static final String WELT = "HytaleBuddy_Mecharena";

    public MechArena(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_ArenaStart", StartKnopf.class, StartKnopf.CODEC);
        getEntityStoreRegistry().registerSystem(new Takt());
        getEntityStoreRegistry().registerSystem(new Schutz());
    }
}
