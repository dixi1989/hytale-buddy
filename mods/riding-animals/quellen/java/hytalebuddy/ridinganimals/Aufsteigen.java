package hytalebuddy.ridinganimals;

import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.builtin.mounts.NPCMountComponent;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementConfig;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.modules.interaction.interaction.util.InteractionValidation;
import com.hypixel.hytale.server.core.modules.physics.component.PhysicsValues;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.npc.NPCPlugin;
import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.systems.RoleChangeSystem;
import org.joml.Vector3d;

/**
 * Benutzen-Taste an einem Tier: aufsteigen. Auf dem Tiger sitzt der Spieler, in den Drachen verwandelt er sich.
 * NPC-Aktionen gehen dafür nicht, weil NPCs im Kreativmodus keinen Spieler bemerken.
 */
public class Aufsteigen extends SimpleInstantInteraction {
    public static final BuilderCodec<Aufsteigen> CODEC =
            BuilderCodec.builder(Aufsteigen.class, Aufsteigen::new, SimpleInstantInteraction.CODEC).build();
    /** Diese leere Rolle bekommt ein NPC im Spiel, solange jemand auf ihm sitzt. */
    private static final String LEERE_ROLLE = "Empty_Role";

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        var spieler = context.getEntity();
        var ziel = context.getTargetEntity();
        if (puffer == null || ziel == null || !ziel.isValid()) return;
        if (!InteractionValidation.canPlayerInteractWithEntity(spieler, puffer, context.getHeldItem(), ziel)) return;
        var welt = puffer.getExternalData().getWorld();
        welt.execute(() -> steigeAuf(spieler, ziel, welt.getEntityStore().getStore()));
    }

    /** Die Vorhersage soll nichts auslösen, sonst zählt ein Druck doppelt. */
    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}

    private static void steigeAuf(Ref<EntityStore> spieler, Ref<EntityStore> tier, Store<EntityStore> store) {
        if (!spieler.isValid() || !tier.isValid()) return;
        var figur = store.getComponent(spieler, Player.getComponentType());
        var verbindung = store.getComponent(spieler, PlayerRef.getComponentType());
        var effekte = store.getComponent(spieler, EffectControllerComponent.getComponentType());
        var npc = store.getComponent(tier, NPCComponent.getComponentType());
        if (figur == null || verbindung == null || effekte == null || npc == null) return;
        if (sitzt(spieler, figur, store)) return;
        if (store.getComponent(spieler, DeathComponent.getComponentType()) != null || store.getComponent(tier, DeathComponent.getComponentType()) != null) return;
        if (DrachenSystem.verwandelt(effekte)) return; // Ein Drache, ein Mech oder eine Drohne reitet nicht.
        String name = npc.getRoleName();
        if (name.equals(DrachenSystem.DRACHE)) {
            werdeDrache(spieler, verbindung, effekte, tier, store);
        } else if (name.equals(RidingAnimals.TIGER) && store.getComponent(tier, NPCMountComponent.getComponentType()) == null) {
            setzeAuf(spieler, figur, verbindung, tier, npc, store);
        }
    }

    private static void werdeDrache(Ref<EntityStore> spieler, PlayerRef verbindung, EffectControllerComponent effekte, Ref<EntityStore> tier, Store<EntityStore> store) {
        if (!hatSteuerung(spieler, DrachenSystem.DRACHE, store)) {
            verbindung.sendMessage(Message.translation("server." + DrachenSystem.DRACHE + ".voll"));
            return;
        }
        effekte.addEffect(spieler, EntityEffect.getAssetMap().getAsset(DrachenSystem.DRACHE + DrachenSystem.DRIN), store);
        effekte.addEffect(spieler, EntityEffect.getAssetMap().getAsset(DrachenSystem.WAFFE), store);
        store.removeEntity(tier, RemoveReason.REMOVE);
    }

    /** Macht dasselbe wie die NPC-Aktion "Mount" des Spiels. */
    private static void setzeAuf(Ref<EntityStore> spieler, Player figur, PlayerRef verbindung, Ref<EntityStore> tier, NPCComponent npc, Store<EntityStore> store) {
        String name = npc.getRoleName();
        var sitz = store.ensureAndGetComponent(tier, NPCMountComponent.getComponentType());
        sitz.setOriginalRoleName(name);
        sitz.setOwnerPlayerRef(verbindung);
        sitz.setAnchorNodeName("Mount-Attachment");
        RoleChangeSystem.requestRoleChange(tier, npc.getRole(), NPCPlugin.get().getIndex(LEERE_ROLLE), false, store);

        var reiten = MovementConfig.getAssetMap().getAsset(name + "_Reiten");
        var bewegung = store.getComponent(spieler, MovementManager.getComponentType());
        if (reiten != null && bewegung != null) {
            bewegung.setDefaultSettings(reiten, store.getComponent(spieler, PhysicsValues.getComponentType()), figur.getGameMode());
            bewegung.applyDefaultSettings();
            bewegung.update(verbindung.getPacketHandler());
        }
        var ort = store.getComponent(tier, TransformComponent.getComponentType());
        if (ort != null) SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_Tiger_Sabertooth_Alerted"), SoundCategory.SFX, new Vector3d(ort.getPosition()), store);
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
