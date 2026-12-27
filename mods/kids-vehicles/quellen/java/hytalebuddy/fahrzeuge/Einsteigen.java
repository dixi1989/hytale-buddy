package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.builtin.mounts.NPCMountComponent;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementConfig;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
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
 * Benutzen-Taste an einem geparkten Fahrzeug: einsteigen.
 * Raketenauto und BMX-Rad verwandeln den Spieler, siehe SelbstfahrSystem. Auf alle anderen setzt er sich. Das macht dasselbe wie die NPC-Aktion "Mount" des Spiels. Die geht aber nicht im Kreativmodus, weil NPCs dort keinen Spieler bemerken.
 */
public class Einsteigen extends SimpleInstantInteraction {
    public static final BuilderCodec<Einsteigen> CODEC =
            BuilderCodec.builder(Einsteigen.class, Einsteigen::new, SimpleInstantInteraction.CODEC).build();
    /** Diese leere Rolle bekommt ein NPC im Spiel, solange jemand auf ihm sitzt. */
    private static final String LEERE_ROLLE = "Empty_Role";

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        var spieler = context.getEntity();
        var fahrzeug = context.getTargetEntity();
        if (puffer == null || fahrzeug == null || !fahrzeug.isValid()) return;
        if (!InteractionValidation.canPlayerInteractWithEntity(spieler, puffer, context.getHeldItem(), fahrzeug)) return;
        var welt = puffer.getExternalData().getWorld();
        welt.execute(() -> setze(spieler, fahrzeug, welt.getEntityStore().getStore()));
    }

    /** Die Vorhersage soll nichts auslösen, sonst zählt ein Druck doppelt. */
    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}

    private static void setze(Ref<EntityStore> spieler, Ref<EntityStore> fahrzeug, Store<EntityStore> store) {
        if (!spieler.isValid() || !fahrzeug.isValid()) return;
        var figur = store.getComponent(spieler, Player.getComponentType());
        var verbindung = store.getComponent(spieler, PlayerRef.getComponentType());
        var npc = store.getComponent(fahrzeug, NPCComponent.getComponentType());
        if (figur == null || verbindung == null || npc == null || Sitz.von(figur, store) != null) return;
        String name = npc.getRoleName();
        // Wer schon in diesem Fahrzeug sitzt, hat dort diese Komponente hinterlassen.
        if (!Fahrzeuge.NAMEN.contains(name) || store.getComponent(fahrzeug, NPCMountComponent.getComponentType()) != null) return;
        var effekte = store.getComponent(spieler, EffectControllerComponent.getComponentType());
        if (effekte == null || SelbstfahrSystem.art(effekte) != null) return; // Wer gerade selbst ein Fahrzeug ist, steigt erst dort aus.
        if (store.getArchetype(spieler).contains(DeathComponent.getComponentType()) || store.getArchetype(fahrzeug).contains(DeathComponent.getComponentType())) return;
        var art = Selbstfahrer.von(name);
        if (art != null) {
            SelbstfahrSystem.steigeEin(art, spieler, verbindung, effekte, fahrzeug, store);
            return;
        }

        var sitz = store.ensureAndGetComponent(fahrzeug, NPCMountComponent.getComponentType());
        sitz.setOriginalRoleName(name);
        sitz.setOwnerPlayerRef(verbindung);
        sitz.setAnchorNodeName("Mount-Attachment");
        RoleChangeSystem.requestRoleChange(fahrzeug, npc.getRole(), NPCPlugin.get().getIndex(LEERE_ROLLE), false, store);

        var fahren = MovementConfig.getAssetMap().getAsset(name + "_Fahren");
        var bewegung = store.getComponent(spieler, MovementManager.getComponentType());
        if (fahren != null && bewegung != null) {
            bewegung.setDefaultSettings(fahren, store.getComponent(spieler, PhysicsValues.getComponentType()), figur.getGameMode());
            bewegung.applyDefaultSettings();
            bewegung.update(verbindung.getPacketHandler());
        }
        var ort = store.getComponent(fahrzeug, TransformComponent.getComponentType());
        if (ort != null) SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_" + name + "_Start"), SoundCategory.SFX, new Vector3d(ort.getPosition()), store);
    }
}
