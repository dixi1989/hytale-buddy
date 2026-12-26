package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.builtin.mounts.MountPlugin;
import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.dependency.Dependency;
import com.hypixel.hytale.component.dependency.Order;
import com.hypixel.hytale.component.dependency.SystemDependency;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.ChangeVelocityType;
import com.hypixel.hytale.protocol.FlyMode;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.entity.knockback.KnockbackComponent;
import com.hypixel.hytale.server.core.entity.knockback.KnockbackSystems;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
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
 * Das Raketenauto funktioniert wie der Mech: Wer einsteigt, bekommt den Effekt "RocketCar_Drin" und sieht selbst aus wie das Auto.
 * Nur so lassen sich beim Fahren Gegenstände benutzen, denn auf einem Reittier sperrt das Spiel sie. Das Feuern steht in den Spieldaten (raketenauto.py).
 * Hier wird in jedem Takt nachgesehen, ob der Effekt noch da ist. So stimmt es auch nach dem Tod, nach "/player effect clear", nach einem Weltwechsel und nach dem Neuladen.
 */
final class RaketenautoSystem extends EntityTickingSystem<EntityStore> {
    /** So heißt die NPC-Rolle des geparkten Autos. Die Effekte beginnen auch so. */
    static final String AUTO = "RocketCar";
    /** So enden die Effekte, die einen Spieler in etwas verwandeln, auch in anderen Mods, zum Beispiel in einen Mech. */
    private static final String VERWANDELT = "_Drin";
    private static final String DRIN = AUTO + VERWANDELT;
    private static final String TURBO = AUTO + "_Turbo";
    /** Diesen kurzen Effekt gibt sich der Fahrer mit der Benutzen-Taste. */
    private static final String RAUS = AUTO + "_Raus";
    private static final String FALLSCHUTZ = AUTO + "_Fallschutz";
    /** Aussehen des Spielers beim Fahren. */
    private static final String AUSSEHEN = AUTO + "_Fahrt";
    private static final String GEGENSTAND = "Vehicle_" + AUTO;
    /** Blöcke in der Sekunde. Zu Fuß sind es 5,5. */
    private static final float TEMPO = 14.5f;
    private static final float TEMPO_TURBO = 29f;
    /** Das Tempo mal diesen Wert, wenn der Fahrer sprintet, rückwärts oder zur Seite fährt. */
    private static final float VOLLGAS = 1.7f;
    private static final float RUECKWAERTS = .5f;
    private static final float SEITWAERTS = .4f;
    /** So viele Sekunden nach dem Einsteigen zählt die Benutzen-Taste noch nicht, sonst wäre man mit einem Druck gleich wieder draußen. */
    private static final float FEST = 1f;
    /** So weit neben dem Spieler steht das Auto nach dem Aussteigen. */
    private static final double ABSTAND = 2.5;

    private final FahrerSystem fahrer;
    /** Wer im Raketenauto sitzt, mit der Zeit, die sein Gegenstand schon weggelegt ist. */
    private final Map<UUID, Ablage> ablagen = new ConcurrentHashMap<>();

    RaketenautoSystem(FahrerSystem fahrer) {
        this.fahrer = fahrer;
    }

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), MovementManager.getComponentType(), EffectControllerComponent.getComponentType(),
                ModelComponent.getComponentType(), TransformComponent.getComponentType());
    }

    /** Vor dem Rückstoß, damit bleibeStehen() ihn noch aufheben kann. */
    @Override
    public Set<Dependency<EntityStore>> getDependencies() {
        return Set.of(new SystemDependency<>(Order.BEFORE, KnockbackSystems.ApplyKnockback.class),
                new SystemDependency<>(Order.BEFORE, KnockbackSystems.ApplyPlayerKnockback.class));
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
        var ort = chunk.getComponent(index, TransformComponent.getComponentType()).getPosition();
        var id = verbindung.getUuid();

        if (!faehrt(effekte)) {
            if (ablagen.remove(id) != null) {
                fahrer.steigeAus(id);
                bewegung.resetDefaultsAndUpdate(ref, buffer);
            }
            return;
        }
        if (spieler.getMountEntityId() != 0 || chunk.getComponent(index, MountedComponent.getComponentType()) != null) {
            // Ein Auto reitet nicht: gleich wieder absteigen. Beim Aussteigen gingen sonst die Werte des Reittiers verloren.
            buffer.run(welt -> {
                MountPlugin.checkDismountNpc(welt, ref, spieler);
                welt.tryRemoveComponent(ref, MountedComponent.getComponentType());
            });
            return;
        }
        if (andersVerwandelt(effekte)) { // In einem Mech fährt das Auto nicht weiter. Es wartet dann daneben.
            steigeAus(ref, effekte, ort, buffer);
            return;
        }
        var ablage = ablagen.get(id);
        if (ablage == null) {
            ablage = new Ablage();
            ablagen.put(id, ablage);
            spieler.setFlying(ref, false, buffer);
            verbindung.sendMessage(Message.translation("server.rocketcar.start"));
        }
        if (chunk.getComponent(index, DeathComponent.getComponentType()) == null) {
            if (ablage.zaehle(haelt(store, ref), dt)) verbindung.sendMessage(Message.translation("server.rocketcar.weggelegt"));
            if (ablage.abgelaufen() || ablage.drin() >= FEST && hat(effekte, RAUS)) {
                steigeAus(ref, effekte, ort, buffer);
                effekte.addEffect(ref, EntityEffect.getAssetMap().getAsset(FALLSCHUTZ), buffer); // Falls das Auto gerade in der Luft war.
                return;
            }
        }
        stelleAussehenHer(ref, effekte, chunk.getComponent(index, ModelComponent.getComponentType()), buffer);
        fahrer.sitze(id, ref, store, buffer);
        fahre(verbindung, bewegung, hat(effekte, TURBO) ? TEMPO_TURBO : TEMPO);
        bleibeStehen(ref, store);
    }

    /** Setzt die Fahrwerte. Das Spiel vergisst sie, wenn sich das Aussehen oder der Spielmodus ändert, darum in jedem Takt. */
    private static void fahre(PlayerRef verbindung, MovementManager bewegung, float tempo) {
        var werte = bewegung.getSettings();
        if (werte == null || werte.baseSpeed == tempo && werte.fly == FlyMode.Disabled) return;
        werte.baseSpeed = tempo;
        werte.forwardRunSpeedMultiplier = 1;
        werte.forwardSprintSpeedMultiplier = tempo == TEMPO ? VOLLGAS : 1; // Turbo und Sprint zusammen wären zu schnell.
        werte.backwardRunSpeedMultiplier = RUECKWAERTS;
        werte.strafeRunSpeedMultiplier = SEITWAERTS;
        werte.fly = FlyMode.Disabled;
        bewegung.update(verbindung.getPacketHandler());
    }

    /** Das Auto ist schwer: Explosionen und Treffer schieben es nicht weg. */
    private static void bleibeStehen(Ref<EntityStore> wer, Store<EntityStore> store) {
        var stoss = store.getComponent(wer, KnockbackComponent.getComponentType());
        if (stoss == null) return;
        stoss.setVelocityType(ChangeVelocityType.Add);
        stoss.addModifier(0);
    }

    private static boolean haelt(Store<EntityStore> store, Ref<EntityStore> ref) {
        var hand = InventoryComponent.getItemInHand(store, ref);
        return hand != null && GEGENSTAND.equals(hand.getItemId());
    }

    /** Macht den Spieler zum Auto. Das geparkte Auto verschwindet. */
    static void steigeEin(Ref<EntityStore> spieler, PlayerRef verbindung, EffectControllerComponent effekte, Ref<EntityStore> geparkt, Store<EntityStore> store) {
        if (andersVerwandelt(effekte)) return; // Ein Mech, ein Drache oder eine Drohne wird nicht zum Auto.
        if (!hatSteuerung(spieler, store)) {
            verbindung.sendMessage(Message.translation("server.rocketcar.voll"));
            return;
        }
        effekte.addEffect(spieler, EntityEffect.getAssetMap().getAsset(DRIN), store);
        store.removeEntity(geparkt, RemoveReason.REMOVE);
    }

    /** Legt die Steuerung in die Tasche, wenn sie dort noch fehlt. Ohne sie könnte man nicht feuern und käme schlecht wieder heraus. Gibt false zurück, wenn kein Platz ist. */
    private static boolean hatSteuerung(Ref<EntityStore> spieler, Store<EntityStore> store) {
        var tasche = InventoryComponent.getCombined(store, spieler, InventoryComponent.HOTBAR_FIRST);
        return tasche.countItemStacks(s -> GEGENSTAND.equals(s.getItemId())) > 0 || tasche.addItemStack(new ItemStack(GEGENSTAND, 1)).succeeded();
    }

    private static void steigeAus(Ref<EntityStore> ref, EffectControllerComponent effekte, Vector3d ort, CommandBuffer<EntityStore> buffer) {
        var karte = EntityEffect.getAssetMap();
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = karte.getAsset(effekt);
            if (daten != null && daten.getId().startsWith(AUTO + "_")) effekte.removeEffect(ref, effekt, buffer);
        }
        var hier = new Vector3d(ort);
        buffer.run(welt -> parke(welt, hier));
    }

    /** Stellt das Auto neben den Spieler, wo Platz ist. Ist es überall zu eng, hat der Spieler es weiter als Gegenstand. */
    private static void parke(Store<EntityStore> store, Vector3d ort) {
        for (int i = 0; i < 8; i++) {
            double winkel = i * Math.PI / 4;
            var platz = new Vector3d(ort).add(Math.sin(winkel) * ABSTAND, 0.1, Math.cos(winkel) * ABSTAND);
            if (NPCPlugin.get().spawnNPCWithSpaceValidation(store, AUTO, null, platz, new Rotation3f()) == SpawnTestResult.TEST_OK) return;
        }
    }

    /** Nach dem Neuladen einer Welt ist der Effekt noch da, das Aussehen aber nicht. */
    private static void stelleAussehenHer(Ref<EntityStore> ref, EffectControllerComponent effekte, ModelComponent aussehen, CommandBuffer<EntityStore> buffer) {
        if (AUSSEHEN.equals(aussehen.getModel().getModelAssetId())) return;
        var karte = EntityEffect.getAssetMap();
        effekte.setModelChange(ref, karte.getAsset(DRIN), karte.getIndex(DRIN), buffer);
    }

    static boolean faehrt(EffectControllerComponent effekte) {
        return hat(effekte, DRIN);
    }

    private static boolean hat(EffectControllerComponent effekte, String id) {
        int index = EntityEffect.getAssetMap().getIndex(id);
        return index != Integer.MIN_VALUE && effekte.hasEffect(index);
    }

    /** Ob der Spieler gerade etwas anderes ist, zum Beispiel ein Mech, ein Drache oder eine Drohne aus einer anderen Mod. */
    private static boolean andersVerwandelt(EffectControllerComponent effekte) {
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = EntityEffect.getAssetMap().getAsset(effekt);
            if (daten != null && daten.getId().endsWith(VERWANDELT) && !daten.getId().equals(DRIN)) return true;
        }
        return false;
    }
}
