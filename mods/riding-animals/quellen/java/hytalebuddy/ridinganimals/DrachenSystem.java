package hytalebuddy.ridinganimals;

import com.hypixel.hytale.builtin.mounts.MountPlugin;
import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.math.shape.Box;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.FlyMode;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.modules.collision.CollisionModule;
import com.hypixel.hytale.server.core.modules.collision.CollisionResult;
import com.hypixel.hytale.server.core.modules.entity.component.BoundingBox;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.npc.NPCPlugin;
import com.hypixel.hytale.server.spawning.SpawnTestResult;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import org.joml.Vector3d;

/**
 * Schaut in jedem Takt, ob ein Spieler den Effekt "HB_Dragon_Drin" hat, und schaltet das Fliegen passend ein oder aus.
 * Absteigen geht mit derselben Taste wie Aufsteigen (Effekt RAUS, den gibt der Gegenstand in der Hand), in der Luft landet der Drache dann erst.
 * Es geht auch ohne besondere Taste: einen anderen Gegenstand in die Hand nehmen, dann landet der Drache von selbst (Ablage.java).
 * So stimmt es auch nach dem Tod, nach "/player effect clear", nach einem Weltwechsel und nach dem Neuladen.
 */
final class DrachenSystem extends EntityTickingSystem<EntityStore> {
    /** So heißen Drache, Aussehen und Gegenstand. Die Effekte beginnen auch so. */
    static final String DRACHE = "HB_Dragon";
    /** So enden die Effekte, die einen Spieler in etwas verwandeln, auch in anderen Mods, zum Beispiel in einen Mech. */
    static final String DRIN = "_Drin";
    private static final String FALLSCHUTZ = DRACHE + "_Fallschutz";
    /** Diesen Effekt gibt die Benutzen-Taste kurz, wenn man auf dem Drachen nichts anderes damit benutzt. */
    private static final String RAUS = DRACHE + "_Raus";
    /** Die Waffe am Anfang. Der andere Effekt heißt "_Waffe_Feuerball", gewechselt wird in den Spieldaten. */
    static final String WAFFE = DRACHE + "_Waffe_Feuer";
    private static final String TURBO = DRACHE + "_Turbo";
    private static final float TEMPO = 15f;
    private static final float TEMPO_TURBO = 30f;
    private static final float TEMPO_HOCH = 10f;
    /** Beim Sinken fällt der Drache. Mehr Luftwiderstand bremst ihn dabei, die Endgeschwindigkeit sinkt mit der Wurzel dieses Werts. */
    private static final float BREMSE = 16f;
    /** So viele Sekunden muss man am Boden weiter "runter" drücken, um abzusteigen. */
    private static final float ABSTIEG = 1f;
    /** So nah über dem Boden gilt der Drache als gelandet. Das Spiel meldet die Höhe nicht genau. */
    private static final double BODENNAH = .25;
    /** So weit neben dem Spieler steht der Drache nach dem Absteigen. */
    private static final double ABSTAND = 2.5;

    /** Spieler, denen diese Mod gerade das Fliegen erlaubt. */
    private final Set<UUID> fliegende = ConcurrentHashMap.newKeySet();
    /** Spieler, die gerade die Taste zum Sinken halten. */
    private final Set<UUID> sinkende = ConcurrentHashMap.newKeySet();
    /** Seit wie vielen Sekunden jemand am Boden weiter "runter" drückt. */
    private final Map<UUID, Float> gelandet = new ConcurrentHashMap<>();
    /** Wer auf dem Drachen sitzt, mit der Zeit, die sein Gegenstand schon weggelegt ist. */
    private final Map<UUID, Ablage> ablagen = new ConcurrentHashMap<>();

    private final ReiterSystem reiter;

    DrachenSystem(ReiterSystem reiter) {
        this.reiter = reiter;
    }

    /** Die Taste zum Sinken wurde gedrückt oder losgelassen. Wer nicht auf dem Drachen sitzt, merkt davon nichts. */
    void sinke(PlayerRef spieler, boolean an) {
        if (!an) {
            sinkende.remove(spieler.getUuid());
        } else if (fliegende.contains(spieler.getUuid())) {
            sinkende.add(spieler.getUuid());
        }
    }

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), MovementManager.getComponentType(), MovementStatesComponent.getComponentType(),
                EffectControllerComponent.getComponentType(), ModelComponent.getComponentType(), TransformComponent.getComponentType(), BoundingBox.getComponentType());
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
        var id = verbindung.getUuid();

        boolean raus = nimm(ref, effekte, RAUS, buffer);
        boolean aufDrache = istDrache(effekte);
        if (aufDrache && (spieler.getMountEntityId() != 0 || chunk.getComponent(index, MountedComponent.getComponentType()) != null)) {
            // Ein Drache fährt nicht Auto: gleich wieder absteigen. Beim Zurückverwandeln gingen sonst die Werte des Fahrzeugs verloren.
            buffer.run(welt -> {
                MountPlugin.checkDismountNpc(welt, ref, spieler);
                welt.tryRemoveComponent(ref, MountedComponent.getComponentType());
            });
            return;
        }
        if (aufDrache && andersVerwandelt(effekte)) { // In einem Mech geht der Drache nicht weiter. Er wartet dann daneben.
            steigeAb(ref, effekte, chunk.getComponent(index, TransformComponent.getComponentType()).getPosition(), buffer);
            aufDrache = false;
        }
        var ort = chunk.getComponent(index, TransformComponent.getComponentType()).getPosition();
        var ablage = aufDrache ? ablagen.computeIfAbsent(id, i -> new Ablage()) : null;
        if (ablage == null) {
            ablagen.remove(id);
        } else if (chunk.getComponent(index, DeathComponent.getComponentType()) == null) {
            if (ablage.zaehle(haelt(store, ref, DRACHE), ort.y, dt)) {
                verbindung.sendMessage(Message.translation("server." + DRACHE + ".weggelegt"));
            }
            raus &= ablage.darfRaus();
            boolean unten = (raus || ablage.landet()) && amBoden(store, chunk.getComponent(index, BoundingBox.getComponentType()), ort);
            boolean landen = raus && !unten;
            if (landen) {
                verbindung.sendMessage(Message.translation("server." + DRACHE + (ablage.wendeLandung() ? ".landet" : ".weiter")));
            }
            if (unten || raus && !landen || ablage.unten()) {
                ablagen.remove(id);
                steigeAb(ref, effekte, ort, buffer);
                effekte.addEffect(ref, EntityEffect.getAssetMap().getAsset(FALLSCHUTZ), buffer); // Falls der Drache doch noch in der Luft war.
                aufDrache = false;
            }
        }
        if (aufDrache) {
            reiter.sitze(id, ref, store, buffer);
            stelleAussehenHer(ref, effekte, chunk.getComponent(index, ModelComponent.getComponentType()), buffer);
            if (fliegende.add(id)) {
                verbindung.sendMessage(Message.translation("server." + DRACHE + ".start"));
            }
            boolean taste = sinkende.contains(id);
            fliege(ref, spieler, verbindung, bewegung, hat(effekte, TURBO) ? TEMPO_TURBO : TEMPO, taste || ablage.sinkt(), buffer);
            boolean runter = taste || chunk.getComponent(index, MovementStatesComponent.getComponentType()).getMovementStates().crouching;
            if (!runter || !amBoden(store, chunk.getComponent(index, BoundingBox.getComponentType()), ort)) {
                gelandet.remove(id);
            } else if (gelandet.merge(id, dt, Float::sum) >= ABSTIEG) {
                steigeAb(ref, effekte, ort, buffer);
            }
        } else if (fliegende.remove(id)) {
            sinkende.remove(id);
            gelandet.remove(id);
            reiter.steigeAb(id);
            bewegung.resetDefaultsAndUpdate(ref, buffer);
            spieler.setFlying(ref, false, buffer);
        }
    }

    private static void fliege(Ref<EntityStore> ref, Player spieler, PlayerRef verbindung, MovementManager bewegung, float tempo, boolean sinkt, CommandBuffer<EntityStore> buffer) {
        var werte = bewegung.getSettings();
        var art = sinkt ? FlyMode.Disabled : FlyMode.Forced;
        if (werte == null || werte.fly == art && werte.horizontalFlySpeed == tempo) {
            return;
        }
        boolean wechselt = werte.fly != art;
        werte.fly = art;
        werte.horizontalFlySpeed = tempo;
        werte.verticalFlySpeed = TEMPO_HOCH;
        werte.dragCoefficient = bewegung.getDefaultSettings().dragCoefficient * (sinkt ? BREMSE : 1);
        bewegung.update(verbindung.getPacketHandler());
        if (wechselt) {
            spieler.setFlying(ref, !sinkt, buffer);
        }
    }

    /** Prüft eine dünne Platte unter dem Körper. Sie ist etwas schmaler als er, damit eine Wand daneben nicht als Boden zählt. */
    private static boolean amBoden(Store<EntityStore> store, BoundingBox koerper, Vector3d ort) {
        var box = koerper.getBoundingBox();
        var platte = new Box(box.min.x + .05, box.min.y - BODENNAH, box.min.z + .05, box.max.x - .05, box.min.y, box.max.z - .05);
        return CollisionModule.get().validatePosition(store.getExternalData().getWorld(), platte, ort, new CollisionResult()) == CollisionModule.VALIDATE_INVALID;
    }

    private static boolean haelt(Store<EntityStore> store, Ref<EntityStore> ref, String gegenstand) {
        var hand = InventoryComponent.getItemInHand(store, ref);
        return hand != null && gegenstand.equals(hand.getItemId());
    }

    private static void steigeAb(Ref<EntityStore> ref, EffectControllerComponent effekte, Vector3d ort, CommandBuffer<EntityStore> buffer) {
        verlasse(ref, effekte, buffer);
        var hier = new Vector3d(ort);
        buffer.run(welt -> stelleHin(welt, hier));
    }

    /** Stellt den Drachen neben den Spieler, wo Platz ist. Ist es überall zu eng, hat der Spieler ihn weiter als Gegenstand. */
    private static void stelleHin(Store<EntityStore> store, Vector3d ort) {
        for (int i = 0; i < 8; i++) {
            double winkel = i * Math.PI / 4;
            var platz = new Vector3d(ort).add(Math.sin(winkel) * ABSTAND, 0.1, Math.cos(winkel) * ABSTAND);
            if (NPCPlugin.get().spawnNPCWithSpaceValidation(store, DRACHE, null, platz, new Rotation3f()) == SpawnTestResult.TEST_OK) {
                return;
            }
        }
    }

    /** Nach dem Neuladen einer Welt ist der Effekt noch da, das Aussehen aber nicht. */
    private static void stelleAussehenHer(Ref<EntityStore> ref, EffectControllerComponent effekte, ModelComponent aussehen, CommandBuffer<EntityStore> buffer) {
        if (!DRACHE.equals(aussehen.getModel().getModelAssetId())) {
            var karte = EntityEffect.getAssetMap();
            effekte.setModelChange(ref, karte.getAsset(DRACHE + DRIN), karte.getIndex(DRACHE + DRIN), buffer);
        }
    }

    /** Nimmt dem Spieler alle Effekte des Drachen. */
    private static void verlasse(Ref<EntityStore> ref, EffectControllerComponent effekte, CommandBuffer<EntityStore> buffer) {
        var karte = EntityEffect.getAssetMap();
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = karte.getAsset(effekt);
            if (daten != null && daten.getId().startsWith(DRACHE + "_")) {
                effekte.removeEffect(ref, effekt, buffer);
            }
        }
    }

    static boolean istDrache(EffectControllerComponent effekte) {
        return hat(effekte, DRACHE + DRIN);
    }

    /** Ob der Spieler gerade etwas anderes ist, auch aus einer anderen Mod. */
    static boolean verwandelt(EffectControllerComponent effekte) {
        return istDrache(effekte) || andersVerwandelt(effekte);
    }

    private static boolean andersVerwandelt(EffectControllerComponent effekte) {
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = EntityEffect.getAssetMap().getAsset(effekt);
            if (daten != null && daten.getId().endsWith(DRIN) && !daten.getId().equals(DRACHE + DRIN)) return true;
        }
        return false;
    }

    /** Ob dieser Effekt da war. Er ist danach weg. */
    private static boolean nimm(Ref<EntityStore> ref, EffectControllerComponent effekte, String id, CommandBuffer<EntityStore> buffer) {
        if (!hat(effekte, id)) return false;
        effekte.removeEffect(ref, EntityEffect.getAssetMap().getIndex(id), buffer);
        return true;
    }

    private static boolean hat(EffectControllerComponent effekte, String id) {
        int index = EntityEffect.getAssetMap().getIndex(id);
        return index != Integer.MIN_VALUE && effekte.hasEffect(index);
    }
}
