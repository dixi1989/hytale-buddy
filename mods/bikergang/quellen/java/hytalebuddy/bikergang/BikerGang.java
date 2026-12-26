package hytalebuddy.bikergang;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet Knöpfe, Spielablauf und Schutz vor dem Sterben an. Nur die Motorräder fahren auch in anderen Welten, alles andere gilt nur in der Welt der Motorradgang. */
public class BikerGang extends JavaPlugin {
    /** So heißt die Welt, zu der die Fahrkarte führt (InstanceKey in gen.py). */
    static final String WELT = "HytaleBuddy_BikerGang";

    public BikerGang(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        getCodecRegistry(Interaction.CODEC).register("HB_BikerKnopf", Knopf.class, Knopf.CODEC);
        getCodecRegistry(Interaction.CODEC).register("HB_GangBikeMount", Aufsteigen.class, Aufsteigen.CODEC);
        getEntityStoreRegistry().registerSystem(new RadPark());
        getEntityStoreRegistry().registerSystem(new RadHaltung());
        getEntityStoreRegistry().registerSystem(new Takt());
        getEntityStoreRegistry().registerSystem(new Schutz());
    }
}
