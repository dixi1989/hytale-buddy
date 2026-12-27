package hytalebuddy.bodyguard;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.universe.PlayerRef;

/** Das Funkgerät: rufen, bleiben, folgen ("Rufen") oder nach Hause schicken ("Heim"). Welches davon, steht in "Action". */
public class Knopf extends SimpleInstantInteraction {
    public static final BuilderCodec<Knopf> CODEC =
            BuilderCodec.builder(Knopf.class, Knopf::new, SimpleInstantInteraction.CODEC)
                    .append(new KeyedCodec<>("Action", Codec.STRING), (k, s) -> k.aktion = s, k -> k.aktion).add()
                    .build();

    private String aktion = "";

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        if (puffer == null) return;
        PlayerRef spieler = puffer.getComponent(context.getEntity(), PlayerRef.getComponentType());
        if (spieler == null) return;
        var welt = puffer.getExternalData().getWorld();
        welt.execute(() -> {
            if (aktion.equals("Heim")) Wache.heim(spieler, welt);
            else Wache.rufen(spieler, welt);
        });
    }

    /** Die Vorhersage soll nichts auslösen, sonst zählt ein Druck doppelt. */
    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}
}
