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
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.ChangeVelocityType;
import com.hypixel.hytale.protocol.FlyMode;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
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
 * Raketenauto und BMX-Rad funktionieren wie der Mech: Wer einsteigt, bekommt zum Beispiel den Effekt "RocketCar_Drin" und sieht selbst aus wie das Fahrzeug.
 * Nur so lassen sich beim Fahren Gegenstände benutzen, denn auf einem Reittier sperrt das Spiel sie. Feuern und Tricks beginnen in den Spieldaten (verwandlung.py).
 * Hier wird in jedem Takt nachgesehen, ob der Effekt noch da ist. So stimmt es auch nach dem Tod, nach "/player effect clear", nach einem Weltwechsel und nach dem Neuladen.
 */
final class SelbstfahrSystem extends EntityTickingSystem<EntityStore> {
    /** So enden die Effekte, die einen Spieler in etwas verwandeln, auch in anderen Mods, zum Beispiel in einen Mech. */
    private static final String VERWANDELT = "_Drin";
    private static final float RUECKWAERTS = .5f;
    private static final float SEITWAERTS = .4f;
    /** So viele Sekunden nach dem Einsteigen zählt die Benutzen-Taste noch nicht, sonst wäre man mit einem Druck gleich wieder draußen. */
    private static final float FEST = 1f;

    /** Was sich das System zu einem Fahrer merkt. */
    private static final class Fahrt {
        final Selbstfahrer art;
        /** Zählt, wie lange der Gegenstand schon weggelegt ist. */
        final Ablage ablage = new Ablage();
        final TrickFolge tricks = new TrickFolge();

        Fahrt(Selbstfahrer art) {
            this.art = art;
        }
    }

    private final FahrerSystem fahrer;
    private final Map<UUID, Fahrt> fahrten = new ConcurrentHashMap<>();

    SelbstfahrSystem(FahrerSystem fahrer) {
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

        var art = art(effekte);
        var vorher = fahrten.get(id);
        if (vorher != null && vorher.art != art) {
            fahrten.remove(id);
            fahrer.steigeAus(id);
            AnimationUtils.stopAnimation(ref, AnimationSlot.Action, true, buffer); // Falls gerade ein Trick läuft.
            bewegung.resetDefaultsAndUpdate(ref, buffer);
        }
        if (art == null) return;
        if (spieler.getMountEntityId() != 0 || chunk.getComponent(index, MountedComponent.getComponentType()) != null) {
            // Ein Fahrzeug reitet nicht: gleich wieder absteigen. Beim Aussteigen gingen sonst die Werte des Reittiers verloren.
            buffer.run(welt -> {
                MountPlugin.checkDismountNpc(welt, ref, spieler);
                welt.tryRemoveComponent(ref, MountedComponent.getComponentType());
            });
            return;
        }
        if (andersVerwandelt(effekte, art)) { // In einem Mech fährt das Fahrzeug nicht weiter. Es wartet dann daneben.
            steigeAus(ref, art, effekte, ort, buffer);
            return;
        }
        var fahrt = fahrten.get(id);
        if (fahrt == null) {
            fahrt = new Fahrt(art);
            fahrten.put(id, fahrt);
            spieler.setFlying(ref, false, buffer);
            verbindung.sendMessage(art.text("start"));
        }
        if (chunk.getComponent(index, DeathComponent.getComponentType()) == null) {
            var ablage = fahrt.ablage;
            if (ablage.zaehle(haelt(store, ref, art), dt)) verbindung.sendMessage(art.text("weggelegt"));
            if (ablage.abgelaufen() || ablage.drin() >= FEST && hat(effekte, art.effekt("Raus"))) {
                steigeAus(ref, art, effekte, ort, buffer);
                effekte.addEffect(ref, EntityEffect.getAssetMap().getAsset(art.effekt("Fallschutz")), buffer); // Falls das Fahrzeug gerade in der Luft war.
                return;
            }
        }
        stelleAussehenHer(ref, art, effekte, chunk.getComponent(index, ModelComponent.getComponentType()), buffer);
        fahrer.sitze(id, art, ref, store, buffer);
        fahre(verbindung, bewegung, art, hat(effekte, art.effekt("Turbo")));
        if (art == Selbstfahrer.BMX) fahrt.tricks.tick(dt, hat(effekte, art.effekt("Trick")), id, ref, verbindung, fahrer, store, buffer);
        bleibeStehen(ref, store);
    }

    /** Setzt die Fahrwerte. Das Spiel vergisst sie, wenn sich das Aussehen oder der Spielmodus ändert, darum in jedem Takt. */
    private static void fahre(PlayerRef verbindung, MovementManager bewegung, Selbstfahrer art, boolean turbo) {
        float tempo = turbo ? art.tempoTurbo : art.tempo;
        var werte = bewegung.getSettings();
        if (werte == null || werte.baseSpeed == tempo && werte.fly == FlyMode.Disabled) return;
        werte.baseSpeed = tempo;
        werte.forwardRunSpeedMultiplier = 1;
        werte.forwardSprintSpeedMultiplier = turbo ? 1 : art.vollgas; // Turbo und Sprint zusammen wären zu schnell.
        werte.backwardRunSpeedMultiplier = RUECKWAERTS;
        werte.strafeRunSpeedMultiplier = SEITWAERTS;
        werte.fly = FlyMode.Disabled;
        bewegung.update(verbindung.getPacketHandler());
    }

    /** Explosionen und Treffer schieben das Fahrzeug nicht weg. */
    private static void bleibeStehen(Ref<EntityStore> wer, Store<EntityStore> store) {
        var stoss = store.getComponent(wer, KnockbackComponent.getComponentType());
        if (stoss == null) return;
        stoss.setVelocityType(ChangeVelocityType.Add);
        stoss.addModifier(0);
    }

    private static boolean haelt(Store<EntityStore> store, Ref<EntityStore> ref, Selbstfahrer art) {
        var hand = InventoryComponent.getItemInHand(store, ref);
        return hand != null && art.gegenstand().equals(hand.getItemId());
    }

    /** Macht den Spieler zum Fahrzeug. Das geparkte Fahrzeug verschwindet. */
    static void steigeEin(Selbstfahrer art, Ref<EntityStore> spieler, PlayerRef verbindung, EffectControllerComponent effekte, Ref<EntityStore> geparkt, Store<EntityStore> store) {
        if (andersVerwandelt(effekte, art)) return; // Ein Mech, ein Drache oder eine Drohne wird nicht zum Fahrzeug.
        if (!hatSteuerung(spieler, art, store)) {
            verbindung.sendMessage(art.text("voll"));
            return;
        }
        effekte.addEffect(spieler, EntityEffect.getAssetMap().getAsset(art.effekt("Drin")), store);
        store.removeEntity(geparkt, RemoveReason.REMOVE);
    }

    /** Legt die Steuerung in die Tasche, wenn sie dort noch fehlt. Ohne sie könnte man nicht feuern, keine Tricks machen und käme schlecht wieder heraus. Gibt false zurück, wenn kein Platz ist. */
    private static boolean hatSteuerung(Ref<EntityStore> spieler, Selbstfahrer art, Store<EntityStore> store) {
        var tasche = InventoryComponent.getCombined(store, spieler, InventoryComponent.HOTBAR_FIRST);
        return tasche.countItemStacks(s -> art.gegenstand().equals(s.getItemId())) > 0 || tasche.addItemStack(new ItemStack(art.gegenstand(), 1)).succeeded();
    }

    private static void steigeAus(Ref<EntityStore> ref, Selbstfahrer art, EffectControllerComponent effekte, Vector3d ort, CommandBuffer<EntityStore> buffer) {
        var karte = EntityEffect.getAssetMap();
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = karte.getAsset(effekt);
            if (daten != null && daten.getId().startsWith(art.effekt(""))) effekte.removeEffect(ref, effekt, buffer);
        }
        var hier = new Vector3d(ort);
        buffer.run(welt -> parke(welt, art, hier));
    }

    /** Stellt das Fahrzeug neben den Spieler, wo Platz ist. Ist es überall zu eng, hat der Spieler es weiter als Gegenstand. */
    private static void parke(Store<EntityStore> store, Selbstfahrer art, Vector3d ort) {
        for (int i = 0; i < 8; i++) {
            double winkel = i * Math.PI / 4;
            var platz = new Vector3d(ort).add(Math.sin(winkel) * art.abstand, 0.1, Math.cos(winkel) * art.abstand);
            if (NPCPlugin.get().spawnNPCWithSpaceValidation(store, art.id, null, platz, new Rotation3f()) == SpawnTestResult.TEST_OK) return;
        }
    }

    /** Nach dem Neuladen einer Welt ist der Effekt noch da, das Aussehen aber nicht. */
    private static void stelleAussehenHer(Ref<EntityStore> ref, Selbstfahrer art, EffectControllerComponent effekte, ModelComponent aussehen, CommandBuffer<EntityStore> buffer) {
        if (art.effekt("Fahrt").equals(aussehen.getModel().getModelAssetId())) return;
        var karte = EntityEffect.getAssetMap();
        effekte.setModelChange(ref, karte.getAsset(art.effekt("Drin")), karte.getIndex(art.effekt("Drin")), buffer);
    }

    /** Welches Fahrzeug der Spieler gerade ist, oder null. */
    static Selbstfahrer art(EffectControllerComponent effekte) {
        for (var art : Selbstfahrer.values()) if (hat(effekte, art.effekt("Drin"))) return art;
        return null;
    }

    private static boolean hat(EffectControllerComponent effekte, String id) {
        int index = EntityEffect.getAssetMap().getIndex(id);
        return index != Integer.MIN_VALUE && effekte.hasEffect(index);
    }

    /** Ob der Spieler gerade etwas anderes ist, zum Beispiel ein Mech, ein Drache oder eine Drohne aus einer anderen Mod. */
    private static boolean andersVerwandelt(EffectControllerComponent effekte, Selbstfahrer art) {
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = EntityEffect.getAssetMap().getAsset(effekt);
            if (daten != null && daten.getId().endsWith(VERWANDELT) && !daten.getId().equals(art.effekt("Drin"))) return true;
        }
        return false;
    }
}
