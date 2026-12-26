package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.ComponentAccessor;
import com.hypixel.hytale.component.ComponentType;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.MovementControllerType;
import com.hypixel.hytale.server.core.asset.type.model.config.Model;
import com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.entity.UUIDComponent;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.component.BoundingBox;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.Intangible;
import com.hypixel.hytale.server.core.modules.entity.component.Invulnerable;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.player.PlayerSkinComponent;
import com.hypixel.hytale.server.core.modules.entity.tracker.NetworkId;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import org.joml.Vector3d;
import org.joml.Vector3f;

/**
 * Setzt eine Figur ins Raketenauto, die aussieht wie der Spieler, mit Haut, Kleidung und Rüstung.
 * Der Spieler selbst ist beim Fahren ja das Auto. Die Figur ist als Mitfahrer am Sitz befestigt, so wie ein zweiter Spieler in einem Boot.
 * Das Spiel bewegt sie darum mit dem Auto mit. Sie lässt sich nicht treffen und hält nichts auf.
 */
final class FahrerSystem extends EntityTickingSystem<EntityStore> {
    /** Knoten auf dem Sitz im Modell des Autos, siehe raketenauto.py. */
    private static final String SITZ = "Mount-Attachment";
    /** Lage des Sitzes in Blöcken von der Mitte des Autos aus: nach oben und nach vorne. */
    private static final double SITZ_HOCH = 50 / 64.0;
    private static final double SITZ_VOR = -8 / 64.0;
    /** So sieht die Figur eines Spielers im Spiel aus. Haut und Kleidung kommen dazu. */
    private static final String SPIELER = "Player";
    /** Die Haltung am Lenkrad: Datei Server/Item/Animations/HytaleBuddy_Fahrer.json und die Bewegung darin. */
    private static final String HALTUNGEN = "HytaleBuddy_Fahrer";
    private static final String HALTUNG = RaketenautoSystem.AUTO + "_Fahren";
    private static final String HALTUNG_DATEI = "Characters/Animations/HytaleBuddy/Fahrzeuge/" + HALTUNG + ".blockyanim";
    /** Die Haltung wird anfangs bald und danach ab und zu wiederholt, denn wer später dazukommt, hat sie noch nicht bekommen. */
    private static final float HALTUNG_ANFANG = .3f;
    private static final float HALTUNG_PAUSE = 4f;

    private final ComponentType<EntityStore, Fahrer> fahrer;
    /** Die Figur zu jedem Spieler, der das Raketenauto fährt. */
    private final Map<UUID, Ref<EntityStore>> figuren = new ConcurrentHashMap<>();

    FahrerSystem(ComponentType<EntityStore, Fahrer> fahrer) {
        this.fahrer = fahrer;
    }

    /** Sorgt dafür, dass in diesem Auto jemand sitzt. Wird in jedem Takt aufgerufen. */
    void sitze(UUID id, Ref<EntityStore> auto, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var da = figuren.get(id);
        if (da == null || !da.isValid() || da.getStore() != store) {
            var figur = stelleFigur(auto, store, buffer);
            if (figur != null) figuren.put(id, figur);
        }
    }

    /** Der Spieler ist nicht mehr das Auto. Die Figur räumt tick() weg. */
    void steigeAus(UUID id) {
        figuren.remove(id);
    }

    @Override
    public Query<EntityStore> getQuery() {
        return fahrer;
    }

    @Override
    public boolean isParallel(int archetypeChunkSize, int taskCount) {
        return false;
    }

    @Override
    public void tick(float dt, int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var ref = chunk.getReferenceTo(index);
        var daten = chunk.getComponent(index, fahrer);
        if (!gehoert(chunk.getComponent(index, MountedComponent.getComponentType()), daten, store)) {
            buffer.tryRemoveEntity(ref, RemoveReason.REMOVE);
            return;
        }
        var auto = store.getComponent(daten.auto, TransformComponent.getComponentType());
        var ort = chunk.getComponent(index, TransformComponent.getComponentType());
        ort.setPosition(sitzplatz(auto));
        ort.setRotation(new Rotation3f(0, auto.getRotation().yaw(), 0));
        var blick = store.getComponent(daten.auto, HeadRotation.getComponentType());
        if (blick != null) chunk.getComponent(index, HeadRotation.getComponentType()).setRotation(new Rotation3f(blick.getRotation()));

        daten.haltung -= dt;
        if (daten.haltung <= 0) {
            daten.haltung = HALTUNG_PAUSE;
            AnimationUtils.playAnimation(ref, AnimationSlot.Action, HALTUNGEN, HALTUNG, true, buffer);
        }
    }

    /** Ob der Spieler noch da und noch das Auto ist und noch dieselbe Rüstung trägt. Sonst entsteht im nächsten Takt eine neue Figur. */
    private static boolean gehoert(MountedComponent sitz, Fahrer daten, Store<EntityStore> store) {
        if (sitz == null || !daten.auto.isValid() || daten.auto.getStore() != store) return false;
        var effekte = store.getComponent(daten.auto, EffectControllerComponent.getComponentType());
        return effekte != null && RaketenautoSystem.faehrt(effekte) && daten.ruestung.equals(ruestung(daten.auto, store));
    }

    private static Vector3d sitzplatz(TransformComponent auto) {
        double richtung = auto.getRotation().yaw();
        return new Vector3d(auto.getPosition()).add(-Math.sin(richtung) * SITZ_VOR, SITZ_HOCH, -Math.cos(richtung) * SITZ_VOR);
    }

    private Ref<EntityStore> stelleFigur(Ref<EntityStore> auto, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var vorlage = ModelAsset.getAssetMap().getAsset(SPIELER);
        if (vorlage == null) return null;
        var aussehen = sitzend(Model.createUnitScaleModel(vorlage));
        var ort = store.getComponent(auto, TransformComponent.getComponentType());
        var richtung = new Rotation3f(0, ort.getRotation().yaw(), 0);
        var daten = new Fahrer(auto, ruestung(auto, store));
        daten.haltung = HALTUNG_ANFANG;

        var figur = EntityStore.REGISTRY.newHolder();
        figur.addComponent(fahrer, daten);
        figur.addComponent(TransformComponent.getComponentType(), new TransformComponent(sitzplatz(ort), richtung));
        figur.addComponent(HeadRotation.getComponentType(), new HeadRotation(new Rotation3f(richtung)));
        figur.addComponent(UUIDComponent.getComponentType(), new UUIDComponent(UUID.randomUUID()));
        figur.addComponent(NetworkId.getComponentType(), new NetworkId(store.getExternalData().takeNextNetworkId()));
        figur.addComponent(ModelComponent.getComponentType(), new ModelComponent(aussehen));
        figur.addComponent(BoundingBox.getComponentType(), new BoundingBox(aussehen.getBoundingBox()));
        figur.addComponent(MountedComponent.getComponentType(), MountedComponent.forEntity(auto, 0, SITZ, new Vector3f(), MovementControllerType.Passenger));
        var haut = store.getComponent(auto, PlayerSkinComponent.getComponentType());
        if (haut != null) figur.addComponent(PlayerSkinComponent.getComponentType(), new PlayerSkinComponent(haut.getPlayerSkin()));
        var ruestung = store.getComponent(auto, InventoryComponent.Armor.getComponentType());
        if (ruestung != null) figur.addComponent(InventoryComponent.Armor.getComponentType(), (InventoryComponent.Armor) ruestung.clone());
        figur.ensureComponent(Invulnerable.getComponentType());
        figur.ensureComponent(Intangible.getComponentType());
        figur.ensureComponent(EntityStore.REGISTRY.getNonSerializedComponentType());
        return buffer.addEntity(figur, AddReason.SPAWN);
    }

    /** Dieselbe Figur, aber bei jeder Bewegung in der Haltung am Lenkrad. So sitzt sie auch, bevor die Haltung zum ersten Mal gesendet ist. */
    private static Model sitzend(Model m) {
        var sitzen = new ModelAsset.AnimationSet(new ModelAsset.Animation[] {new ModelAsset.Animation(HALTUNG, HALTUNG_DATEI, 1, .2f, true, 1, new int[0], null)}, null);
        var bewegungen = new HashMap<>(m.getAnimationSetMap());
        bewegungen.replaceAll((name, alt) -> sitzen);
        return new Model(m.getModelAssetId(), m.getScale(), m.getRandomAttachmentIds(), m.getConditionalAttachmentIds(), m.getAttachments(), m.getBoundingBox(), m.getModel(), m.getTexture(), m.getGradientSet(), m.getGradientId(),
                m.getEyeHeight(), m.getCrouchOffset(), m.getSittingOffset(), m.getSleepingOffset(), bewegungen, m.getCamera(), m.getLight(), m.getParticles(), m.getTrails(), m.getBlockCollisionEffects(), m.getPhysicsValues(),
                m.getDetailBoxes(), m.getPhobia(), m.getPhobiaModelAssetId());
    }

    private static List<String> ruestung(Ref<EntityStore> spieler, ComponentAccessor<EntityStore> store) {
        var teile = new ArrayList<String>();
        var ruestung = store.getComponent(spieler, InventoryComponent.Armor.getComponentType());
        if (ruestung == null) return teile;
        var tasche = ruestung.getInventory();
        for (short i = 0; i < tasche.getCapacity(); i++) {
            var teil = tasche.getItemStack(i);
            teile.add(ItemStack.isEmpty(teil) ? "" : teil.getItemId());
        }
        return teile;
    }
}
