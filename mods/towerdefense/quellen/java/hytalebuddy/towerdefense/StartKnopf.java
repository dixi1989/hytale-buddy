package hytalebuddy.towerdefense;

import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.universe.PlayerRef;

/** Der grüne Knopf im Burghof. */
public class StartKnopf extends SimpleInstantInteraction {
    public static final BuilderCodec<StartKnopf> CODEC =
            BuilderCodec.builder(StartKnopf.class, StartKnopf::new, SimpleInstantInteraction.CODEC).build();

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        if (puffer == null) return;
        PlayerRef spieler = puffer.getComponent(context.getEntity(), PlayerRef.getComponentType());
        var welt = puffer.getExternalData().getWorld();
        if (spieler == null || !Spiel.istBurg(welt)) return;
        welt.execute(() -> Spiel.von(welt).starten(spieler));
    }

    /** Die Vorhersage soll nichts auslösen, sonst zählt ein Druck doppelt. */
    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}
}
