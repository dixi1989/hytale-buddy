package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.dependency.Dependency;
import com.hypixel.hytale.component.dependency.Order;
import com.hypixel.hytale.component.dependency.SystemDependency;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.protocol.BlockMaterial;
import com.hypixel.hytale.protocol.ChangeVelocityType;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.knockback.KnockbackComponent;
import com.hypixel.hytale.server.core.entity.knockback.KnockbackSystems;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.physics.util.PhysicsMath;
import com.hypixel.hytale.server.core.modules.projectile.ProjectileModule;
import com.hypixel.hytale.server.core.modules.projectile.config.ProjectileConfig;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.core.util.TargetUtil;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import org.joml.Vector3d;

/**
 * Feuert die Raketen des Raketenautos. Beim Fahren sperrt das Spiel alle Gegenstände, darum hat das Auto eine eigene Taste.
 * Die Raketen fliegen dorthin, wohin das Auto zeigt. Schaut der Fahrer nach oben, steigen sie mit.
 */
final class RaketenSystem extends EntityTickingSystem<EntityStore> {
    static final String AUTO = "RocketCar";
    /** Server/ProjectileConfigs und Server/Models, beide heißen gleich. */
    static final String RAKETE = "RocketCar_Rakete";
    /** Sekunden zwischen zwei Raketen, solange die Taste gedrückt bleibt. */
    private static final float PAUSE = .4f;
    /** Lage der Werfer in Blöcken, wie im Modell (raketenauto.py). */
    private static final double SEITE = 56 / 64.0;
    private static final double HOEHE = 72 / 64.0;
    /** So weit vor der Mitte starten die Raketen, damit sie nicht das eigene Auto treffen. */
    private static final double VORNE = 1.7;
    /** Steiler nach oben geht es nicht. Nach unten auch nicht, sonst träfen sie die Straße, denn die Kamera schaut meist etwas herab. */
    private static final float STEIL = (float) Math.toRadians(40);
    private static final long FLUGZEIT_MS = 4000;

    /** Der Zustand der Taste und der Werfer eines Spielers im Raketenauto. */
    private static final class Abzug {
        boolean gehalten;
        /** Merkt sich auch einen Druck, der kürzer ist als ein Takt. */
        boolean gedrueckt;
        float pause;
        boolean links;
    }

    private final Map<UUID, Abzug> fahrer = new ConcurrentHashMap<>();

    /** Die Taste wurde gedrückt oder losgelassen. Wer nicht im Raketenauto sitzt, merkt davon nichts. */
    void taste(PlayerRef spieler, boolean an) {
        var abzug = fahrer.get(spieler.getUuid());
        if (abzug == null) return;
        abzug.gehalten = an;
        if (an) abzug.gedrueckt = true;
    }

    void vergiss(PlayerRef spieler) {
        fahrer.remove(spieler.getUuid());
    }

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), HeadRotation.getComponentType());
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
        var verbindung = chunk.getComponent(index, PlayerRef.getComponentType());
        var sitz = Sitz.von(chunk.getComponent(index, Player.getComponentType()), store);
        if (sitz == null || !AUTO.equals(sitz.name())) {
            fahrer.remove(verbindung.getUuid());
            return;
        }
        bleibeStehen(chunk.getReferenceTo(index), store);
        bleibeStehen(sitz.fahrzeug(), store);
        var abzug = fahrer.get(verbindung.getUuid());
        if (abzug == null) {
            abzug = new Abzug();
            fahrer.put(verbindung.getUuid(), abzug);
            verbindung.sendMessage(Message.translation("server.rocketcar.start"));
        }
        abzug.pause -= dt;
        if (abzug.pause > 0 || !abzug.gehalten && !abzug.gedrueckt) return;
        abzug.gedrueckt = false;
        abzug.pause = PAUSE;
        abzug.links = !abzug.links;
        float blick = chunk.getComponent(index, HeadRotation.getComponentType()).getRotation().pitch();
        feuere(chunk.getReferenceTo(index), sitz.fahrzeug(), abzug.links, Math.clamp(blick, 0, STEIL), store, buffer);
    }

    /** Das Auto ist schwer: Explosionen und Treffer schieben es und seinen Fahrer nicht weg. */
    private static void bleibeStehen(Ref<EntityStore> wer, Store<EntityStore> store) {
        var stoss = store.getComponent(wer, KnockbackComponent.getComponentType());
        if (stoss == null) return;
        stoss.setVelocityType(ChangeVelocityType.Add);
        stoss.addModifier(0);
    }

    private static void feuere(Ref<EntityStore> spieler, Ref<EntityStore> auto, boolean links, float steigung, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var lage = store.getComponent(auto, TransformComponent.getComponentType());
        var rakete = ProjectileConfig.getAssetMap().getAsset(RAKETE);
        if (lage == null || rakete == null) return;
        float kurs = lage.getRotation().yaw();
        var vorne = PhysicsMath.vectorFromAngles(kurs, 0, new Vector3d());
        // Rechts von "vorne" ist (-z, x), von oben gesehen.
        double seite = links ? -SEITE : SEITE;
        var werfer = new Vector3d(lage.getPosition()).add(-vorne.z * seite, HOEHE, vorne.x * seite);
        // Steht das Auto dicht vor einer Wand, startet die Rakete davor statt darin.
        double platz = VORNE;
        var wand = TargetUtil.getTargetBlock(store.getExternalData().getWorld().getChunkStore(), (block, fluessigkeit) -> istFest(block),
                werfer.x, werfer.y, werfer.z, vorne.x, 0, vorne.z, VORNE + .5);
        if (wand != null) platz = Math.clamp(new Vector3d(wand.x + .5, werfer.y, wand.z + .5).distance(werfer) - 1.2, 0, VORNE);
        var start = werfer.add(vorne.x * platz, 0, vorne.z * platz);
        var richtung = PhysicsMath.vectorFromAngles(kurs, steigung, new Vector3d());
        SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_RocketCar_Rakete"), SoundCategory.SFX, new Vector3d(start), buffer);
        ProjectileModule.get().spawnProjectile(null, null, spieler, buffer, rakete, start, richtung, FLUGZEIT_MS);
    }

    private static boolean istFest(int block) {
        var art = BlockType.getAssetMap().getAsset(block);
        return art != null && art.getMaterial() == BlockMaterial.Solid;
    }
}
