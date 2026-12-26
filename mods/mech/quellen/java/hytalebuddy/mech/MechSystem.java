package hytalebuddy.mech;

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
 * Schaut in jedem Takt, ob ein Spieler den Effekt "Flugmech_Drin" hat, und schaltet das Fliegen passend ein oder aus.
 * Heraus kommt man mit derselben Taste wie hinein (Effekt RAUS, den gibt der Gegenstand in der Hand), in der Luft landet der Mech dann erst.
 * Aus beiden Mechs geht es auch ohne besondere Taste: einen anderen Gegenstand in die Hand nehmen und kurz warten (Ablage.java).
 * So stimmt es auch nach dem Tod, nach "/player effect clear", nach einem Weltwechsel und nach dem Neuladen.
 */
final class MechSystem extends EntityTickingSystem<EntityStore> {
    /** Die Effekte heißen wie die Modelle der Spieler im Mech, mit diesem Anhang. */
    static final String DRIN = "_Drin";
    private static final String FLUGMECH = "Flugmech";
    private static final String LAUFMECH = "Mech";
    /** So heißen auch die NPC-Rollen der geparkten Mechs. */
    static final Set<String> MECHS = Set.of(LAUFMECH, FLUGMECH);
    private static final String FALLSCHUTZ = "Flugmech_Fallschutz";
    /** So heißt der Gegenstand zum Mech, mit dem Namen des Mechs dahinter. */
    static final String GEGENSTAND = "Vehicle_";
    /** Diesen Effekt gibt die Benutzen-Taste kurz, wenn man in einem Mech nichts anderes damit benutzt. */
    private static final String RAUS = "Mech_Raus";
    private static final String TURBO = "Flugmech_Turbo";
    private static final float TEMPO = 15f;
    private static final float TEMPO_TURBO = 30f;
    private static final float TEMPO_HOCH = 10f;
    /** Beim Sinken fällt der Mech. Mehr Luftwiderstand bremst ihn dabei, die Endgeschwindigkeit sinkt mit der Wurzel dieses Werts. */
    private static final float BREMSE = 16f;
    /** So viele Sekunden muss man am Boden weiter "runter" drücken, um auszusteigen. */
    private static final float AUSSTIEG = 1f;
    /** So nah über dem Boden gilt der Mech als gelandet. Das Spiel meldet die Höhe nicht genau. */
    private static final double BODENNAH = .25;
    /** So weit neben dem Spieler steht der Mech nach dem Aussteigen. */
    private static final double ABSTAND = 2.5;

    /** Spieler, denen diese Mod gerade das Fliegen erlaubt. */
    private final Set<UUID> fliegende = ConcurrentHashMap.newKeySet();
    /** Spieler, die gerade die Taste zum Sinken halten. */
    private final Set<UUID> sinkende = ConcurrentHashMap.newKeySet();
    /** Seit wie vielen Sekunden jemand am Boden weiter "runter" drückt. */
    private final Map<UUID, Float> gelandet = new ConcurrentHashMap<>();
    /** Wer in einem Mech sitzt, mit der Zeit, die sein Gegenstand schon weggelegt ist. */
    private final Map<UUID, Ablage> ablagen = new ConcurrentHashMap<>();

    /** Die Taste zum Sinken wurde gedrückt oder losgelassen. Wer nicht im Flug-Mech sitzt, merkt davon nichts. */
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
        var aussehen = chunk.getComponent(index, ModelComponent.getComponentType());
        var id = verbindung.getUuid();

        boolean raus = nimm(ref, effekte, RAUS, buffer);
        boolean imLaufmech = hat(effekte, LAUFMECH + DRIN);
        if (imLaufmech && hat(effekte, FLUGMECH + DRIN)) { // Beide gleichzeitig geht nicht.
            verlasse(ref, effekte, FLUGMECH, buffer);
        }
        boolean imFlugmech = hat(effekte, FLUGMECH + DRIN);
        var ort = chunk.getComponent(index, TransformComponent.getComponentType()).getPosition();
        var ablage = imLaufmech || imFlugmech ? ablagen.computeIfAbsent(id, i -> new Ablage()) : null;
        if (ablage == null) {
            ablagen.remove(id);
        } else if (chunk.getComponent(index, DeathComponent.getComponentType()) == null) {
            if (ablage.zaehle(haelt(store, ref, GEGENSTAND + (imFlugmech ? FLUGMECH : LAUFMECH)), ort.y, dt)) {
                verbindung.sendMessage(Message.translation(imFlugmech ? "server.flugmech.weggelegt" : "server.mech.weggelegt"));
            }
            raus &= ablage.darfRaus();
            boolean unten = imFlugmech && (raus || ablage.landet()) && amBoden(store, chunk.getComponent(index, BoundingBox.getComponentType()), ort);
            boolean landen = raus && imFlugmech && !unten;
            if (landen) {
                verbindung.sendMessage(Message.translation(ablage.wendeLandung() ? "server.flugmech.landet" : "server.flugmech.weiter"));
            }
            if (unten || raus && !landen || (imFlugmech ? ablage.unten() : ablage.abgelaufen())) {
                ablagen.remove(id);
                steigeAus(ref, effekte, imFlugmech ? FLUGMECH : LAUFMECH, ort, buffer);
                effekte.addEffect(ref, EntityEffect.getAssetMap().getAsset(FALLSCHUTZ), buffer); // Falls der Mech doch noch in der Luft war.
                imFlugmech = false;
                imLaufmech = false;
            }
        }
        if (imFlugmech) {
            stelleAussehenHer(ref, effekte, aussehen, FLUGMECH, buffer);
            if (fliegende.add(id)) {
                verbindung.sendMessage(Message.translation("server.flugmech.start"));
            }
            boolean taste = sinkende.contains(id);
            fliege(ref, spieler, verbindung, bewegung, hat(effekte, TURBO) ? TEMPO_TURBO : TEMPO, taste || ablage.sinkt(), buffer);
            boolean runter = taste || chunk.getComponent(index, MovementStatesComponent.getComponentType()).getMovementStates().crouching;
            if (!runter || !amBoden(store, chunk.getComponent(index, BoundingBox.getComponentType()), ort)) {
                gelandet.remove(id);
            } else if (gelandet.merge(id, dt, Float::sum) >= AUSSTIEG) {
                steigeAus(ref, effekte, FLUGMECH, ort, buffer);
            }
        } else {
            if (fliegende.remove(id)) {
                sinkende.remove(id);
                gelandet.remove(id);
                bewegung.resetDefaultsAndUpdate(ref, buffer);
                spieler.setFlying(ref, false, buffer);
            }
            if (imLaufmech) {
                stelleAussehenHer(ref, effekte, aussehen, LAUFMECH, buffer);
            }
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

    private static void steigeAus(Ref<EntityStore> ref, EffectControllerComponent effekte, String mech, Vector3d ort, CommandBuffer<EntityStore> buffer) {
        verlasse(ref, effekte, mech, buffer);
        var hier = new Vector3d(ort);
        buffer.run(welt -> parke(welt, mech, hier));
    }

    /** Stellt den Mech neben den Spieler, wo Platz ist. Ist es überall zu eng, hat der Spieler ihn weiter als Gegenstand. */
    private static void parke(Store<EntityStore> store, String mech, Vector3d ort) {
        for (int i = 0; i < 8; i++) {
            double winkel = i * Math.PI / 4;
            var platz = new Vector3d(ort).add(Math.sin(winkel) * ABSTAND, 0.1, Math.cos(winkel) * ABSTAND);
            if (NPCPlugin.get().spawnNPCWithSpaceValidation(store, mech, null, platz, new Rotation3f()) == SpawnTestResult.TEST_OK) {
                return;
            }
        }
    }

    /** Nach dem Neuladen einer Welt ist der Effekt noch da, das Aussehen aber nicht. */
    private static void stelleAussehenHer(Ref<EntityStore> ref, EffectControllerComponent effekte, ModelComponent aussehen, String mech, CommandBuffer<EntityStore> buffer) {
        if (!mech.equals(aussehen.getModel().getModelAssetId())) {
            var karte = EntityEffect.getAssetMap();
            effekte.setModelChange(ref, karte.getAsset(mech + DRIN), karte.getIndex(mech + DRIN), buffer);
        }
    }

    /** Nimmt dem Spieler alle Effekte dieses Mechs. */
    private static void verlasse(Ref<EntityStore> ref, EffectControllerComponent effekte, String mech, CommandBuffer<EntityStore> buffer) {
        var karte = EntityEffect.getAssetMap();
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = karte.getAsset(effekt);
            if (daten != null && daten.getId().startsWith(mech + "_")) {
                effekte.removeEffect(ref, effekt, buffer);
            }
        }
    }

    /** Ob dieser Effekt da war. Er ist danach weg. */
    private static boolean nimm(Ref<EntityStore> ref, EffectControllerComponent effekte, String id, CommandBuffer<EntityStore> buffer) {
        if (!hat(effekte, id)) return false;
        effekte.removeEffect(ref, EntityEffect.getAssetMap().getIndex(id), buffer);
        return true;
    }

    static boolean hat(EffectControllerComponent effekte, String id) {
        int index = EntityEffect.getAssetMap().getIndex(id);
        return index != Integer.MIN_VALUE && effekte.hasEffect(index);
    }
}
