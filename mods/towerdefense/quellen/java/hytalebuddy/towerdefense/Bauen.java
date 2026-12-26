package hytalebuddy.towerdefense;

import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.universe.PlayerRef;

/** Benutzen-Taste auf dem Spielfeld, auf einem Sockel oder auf einer Figur: öffnet das Menü für dieses Feld. */
public class Bauen extends SimpleInstantInteraction {
    public static final BuilderCodec<Bauen> CODEC =
            BuilderCodec.builder(Bauen.class, Bauen::new, SimpleInstantInteraction.CODEC).build();

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        if (puffer == null) return;
        PlayerRef spieler = puffer.getComponent(context.getEntity(), PlayerRef.getComponentType());
        var welt = puffer.getExternalData().getWorld();
        if (spieler == null || !Spiel.istBurg(welt)) return;
        var feld = Spiel.von(welt).feld();
        int zelle = -1;
        var figur = context.getTargetEntity();
        var block = context.getTargetBlock();
        if (figur != null && figur.isValid()) {
            var ort = puffer.getComponent(figur, TransformComponent.getComponentType());
            if (ort != null) zelle = feld.zelle(ort.getPosition().x, ort.getPosition().z);
        } else if (block != null) {
            zelle = feld.zelle(block.x, block.z);
        }
        if (zelle < 0) return;
        int nummer = zelle;
        welt.execute(() -> Spiel.von(welt).menueOeffnen(spieler, nummer));
    }

    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}
}
