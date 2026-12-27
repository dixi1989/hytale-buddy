package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.ChangeVelocityType;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.NotificationStyle;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.physics.component.Velocity;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.core.util.NotificationUtil;
import java.util.UUID;
import org.joml.Vector3d;

/** Die Tricks eines BMX-Fahrers: Jeder Druck auf die linke Maustaste zeigt den nächsten. Erst wenn einer fertig ist, kommt der nächste. */
final class TrickFolge {
    /** So schnell geht es bei einem Trick nach oben, in Blöcken je Sekunde. Ein normaler Sprung hat 11,8. */
    private static final double SPRUNG = 15;
    private static final String KLANG = "SFX_BMX_Trick";

    private int naechster;
    /** Sekunden, die der laufende Trick noch dauert. */
    private float rest;

    void tick(float dt, boolean gedrueckt, UUID id, Ref<EntityStore> rad, PlayerRef verbindung, FahrerSystem fahrer, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        rest -= dt;
        if (!gedrueckt || rest > 0) return;
        var trick = Trick.values()[naechster];
        naechster = (naechster + 1) % Trick.values().length;
        rest = trick.sekunden;

        AnimationUtils.playAnimation(rad, AnimationSlot.Action, FahrerSystem.HALTUNGEN, "BMX_Rad_" + trick.name, true, buffer);
        fahrer.macheMit(id, "BMX_" + trick.name, trick.sekunden, store, buffer);
        if (trick.sprung) springe(rad, store);
        NotificationUtil.sendNotification(verbindung.getPacketHandler(), Selbstfahrer.BMX.text("trick." + trick.name), NotificationStyle.Success);
        var ort = new Vector3d(store.getComponent(rad, TransformComponent.getComponentType()).getPosition());
        SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex(KLANG), SoundCategory.SFX, ort, buffer);
    }

    /** Vom Boden aus springt das Rad hoch und behält seinen Schwung. Wer schon in der Luft ist, macht den Trick dort, sonst könnte man immer höher steigen. */
    private static void springe(Ref<EntityStore> rad, Store<EntityStore> store) {
        var bewegung = store.getComponent(rad, MovementStatesComponent.getComponentType());
        var schwung = store.getComponent(rad, Velocity.getComponentType());
        if (bewegung == null || schwung == null || !bewegung.getMovementStates().onGround) return;
        schwung.addInstruction(new Vector3d(0, SPRUNG, 0), null, ChangeVelocityType.Add);
    }
}
