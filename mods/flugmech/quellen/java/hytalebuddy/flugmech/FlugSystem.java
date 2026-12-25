package hytalebuddy.flugmech;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.protocol.FlyMode;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Schaut in jedem Takt, ob ein Spieler den Effekt "Flugmech_Drin" hat, und schaltet das Fliegen passend ein oder aus.
 * So stimmt es auch nach dem Tod, nach "/player effect clear", nach einem Weltwechsel und nach dem Neuladen.
 */
final class FlugSystem extends EntityTickingSystem<EntityStore> {
    private static final String DRIN = "Flugmech_Drin";
    private static final String TURBO = "Flugmech_Turbo";
    /** Der Lauf-Mech aus der Mod "Mech". Beide gleichzeitig geht nicht. */
    private static final String LAUFMECH = "Mech_Drin";
    private static final String MODELL = "Flugmech";
    private static final float TEMPO = 15f;
    private static final float TEMPO_TURBO = 30f;
    private static final float TEMPO_HOCH = 10f;

    /** Spieler, denen diese Mod gerade das Fliegen erlaubt. */
    private final Set<UUID> fliegende = ConcurrentHashMap.newKeySet();

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), MovementManager.getComponentType(),
                EffectControllerComponent.getComponentType(), ModelComponent.getComponentType());
    }

    @Override
    public boolean isParallel(int archetypeChunkSize, int taskCount) {
        return false;
    }

    @Override
    public void tick(float dt, int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var ref = chunk.getReferenceTo(index);
        var spieler = chunk.getComponent(index, Player.getComponentType());
        var verbindung = chunk.getComponent(index, PlayerRef.getComponentType());
        var bewegung = chunk.getComponent(index, MovementManager.getComponentType());
        var effekte = chunk.getComponent(index, EffectControllerComponent.getComponentType());

        if (hat(effekte, DRIN) && hat(effekte, LAUFMECH)) {
            steigAus(ref, effekte, buffer);
        }
        if (hat(effekte, DRIN)) {
            stelleAussehenHer(ref, effekte, chunk.getComponent(index, ModelComponent.getComponentType()), buffer);
            fliege(ref, spieler, verbindung, bewegung, hat(effekte, TURBO) ? TEMPO_TURBO : TEMPO, buffer);
        } else if (fliegende.remove(verbindung.getUuid())) {
            bewegung.resetDefaultsAndUpdate(ref, buffer);
            spieler.setFlying(ref, false, buffer);
        }
    }

    private void fliege(Ref<EntityStore> ref, Player spieler, PlayerRef verbindung, MovementManager bewegung, float tempo, CommandBuffer<EntityStore> buffer) {
        fliegende.add(verbindung.getUuid());
        var werte = bewegung.getSettings();
        if (werte == null || werte.fly == FlyMode.Forced && werte.horizontalFlySpeed == tempo) {
            return;
        }
        boolean startet = werte.fly != FlyMode.Forced;
        werte.fly = FlyMode.Forced;
        werte.horizontalFlySpeed = tempo;
        werte.verticalFlySpeed = TEMPO_HOCH;
        bewegung.update(verbindung.getPacketHandler());
        if (startet) {
            spieler.setFlying(ref, true, buffer);
        }
    }

    /** Nach dem Neuladen einer Welt ist der Effekt noch da, das Aussehen aber nicht. */
    private static void stelleAussehenHer(Ref<EntityStore> ref, EffectControllerComponent effekte, ModelComponent aussehen, CommandBuffer<EntityStore> buffer) {
        if (!MODELL.equals(aussehen.getModel().getModelAssetId())) {
            var karte = EntityEffect.getAssetMap();
            effekte.setModelChange(ref, karte.getAsset(DRIN), karte.getIndex(DRIN), buffer);
        }
    }

    private static void steigAus(Ref<EntityStore> ref, EffectControllerComponent effekte, CommandBuffer<EntityStore> buffer) {
        var karte = EntityEffect.getAssetMap();
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = karte.getAsset(effekt);
            if (daten != null && daten.getId().startsWith("Flugmech_")) {
                effekte.removeEffect(ref, effekt, buffer);
            }
        }
    }

    private static boolean hat(EffectControllerComponent effekte, String id) {
        int index = EntityEffect.getAssetMap().getIndex(id);
        return index != Integer.MIN_VALUE && effekte.hasEffect(index);
    }
}
