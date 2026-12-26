package hytalebuddy.mech;

import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.modules.interaction.interaction.util.InteractionValidation;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.npc.components.NPCComponent;

/**
 * Benutzen-Taste an einem geparkten Mech: einsteigen. Der Spieler bekommt die Effekte des Mechs, der geparkte Mech verschwindet.
 * NPC-Aktionen gehen dafür nicht, weil NPCs im Kreativmodus keinen Spieler bemerken.
 */
public class Einsteigen extends SimpleInstantInteraction {
    public static final BuilderCodec<Einsteigen> CODEC =
            BuilderCodec.builder(Einsteigen.class, Einsteigen::new, SimpleInstantInteraction.CODEC).build();

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        var spieler = context.getEntity();
        var ziel = context.getTargetEntity();
        if (puffer == null || ziel == null || !ziel.isValid()) return;
        if (!InteractionValidation.canPlayerInteractWithEntity(spieler, puffer, context.getHeldItem(), ziel)) return;
        var welt = puffer.getExternalData().getWorld();
        welt.execute(() -> steigeEin(spieler, ziel, welt.getEntityStore().getStore()));
    }

    /** Die Vorhersage soll nichts auslösen, sonst zählt ein Druck doppelt. */
    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}

    private static void steigeEin(Ref<EntityStore> spieler, Ref<EntityStore> geparkt, Store<EntityStore> store) {
        if (!spieler.isValid() || !geparkt.isValid()) return;
        var figur = store.getComponent(spieler, Player.getComponentType());
        var verbindung = store.getComponent(spieler, PlayerRef.getComponentType());
        var effekte = store.getComponent(spieler, EffectControllerComponent.getComponentType());
        var npc = store.getComponent(geparkt, NPCComponent.getComponentType());
        if (figur == null || verbindung == null || effekte == null || npc == null) return;
        String mech = npc.getRoleName();
        if (!MechSystem.MECHS.contains(mech) || MechSystem.MECHS.stream().anyMatch(m -> MechSystem.hat(effekte, m + MechSystem.DRIN))) return;
        if (sitzt(spieler, figur, store)) return;
        if (store.getComponent(spieler, DeathComponent.getComponentType()) != null || store.getComponent(geparkt, DeathComponent.getComponentType()) != null) return;
        if (!hatSteuerung(spieler, MechSystem.GEGENSTAND + mech, store)) {
            verbindung.sendMessage(Message.translation("server.mech.voll"));
            return;
        }
        var karte = EntityEffect.getAssetMap();
        effekte.addEffect(spieler, karte.getAsset(mech + MechSystem.DRIN), store);
        effekte.addEffect(spieler, karte.getAsset(mech + "_Waffe_Laser"), store);
        store.removeEntity(geparkt, RemoveReason.REMOVE);
    }

    /** Ob der Spieler gerade auf etwas sitzt. Wurde es unter ihm kaputt gemacht, steht seine Nummer im Spiel noch da, das zählt nicht. */
    private static boolean sitzt(Ref<EntityStore> spieler, Player figur, Store<EntityStore> store) {
        if (store.getComponent(spieler, MountedComponent.getComponentType()) != null) return true;
        int nummer = figur.getMountEntityId();
        var sitz = nummer == 0 ? null : store.getExternalData().getRefFromNetworkId(nummer);
        return sitz != null && sitz.isValid();
    }

    /** Legt die Steuerung in die Tasche, wenn sie dort noch fehlt. Ohne sie käme man schlecht wieder heraus. Gibt false zurück, wenn kein Platz ist. */
    private static boolean hatSteuerung(Ref<EntityStore> spieler, String gegenstand, Store<EntityStore> store) {
        var tasche = InventoryComponent.getCombined(store, spieler, InventoryComponent.HOTBAR_FIRST);
        return tasche.countItemStacks(s -> gegenstand.equals(s.getItemId())) > 0 || tasche.addItemStack(new ItemStack(gegenstand, 1)).succeeded();
    }
}
