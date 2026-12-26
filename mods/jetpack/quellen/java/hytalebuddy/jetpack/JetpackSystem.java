package hytalebuddy.jetpack;

import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.math.shape.Box;
import com.hypixel.hytale.protocol.FlyMode;
import com.hypixel.hytale.protocol.ItemArmorSlot;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.modules.collision.CollisionModule;
import com.hypixel.hytale.server.core.modules.collision.CollisionResult;
import com.hypixel.hytale.server.core.modules.entity.component.BoundingBox;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.tracker.NetworkId;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import org.joml.Vector3d;

/**
 * Schaut in jedem Takt, wer das Jetpack trägt, und erlaubt nur diesen Spielern das Fliegen.
 * Abheben: in der Luft noch einmal springen. Hoch: springen halten. Runter: ducken oder die eigene Taste (B am Controller).
 * Landen: am Boden weiter "runter" drücken oder dort kurz stillstehen, das braucht keine besondere Taste. Doppelt springen schaltet das Jetpack in der Luft aus, das macht das Spiel selbst.
 */
final class JetpackSystem extends EntityTickingSystem<EntityStore> {
    private static final String GEGENSTAND = "HB_Jetpack";
    private static final String FLAMMEN = "HB_Jetpack_Flammen";
    private static final String FALLSCHUTZ = "HB_Jetpack_Fallschutz";
    private static final String KLANG = "SFX_HB_Jetpack_Flug";
    /** So enden die Effekte, die einen Spieler in etwas anderes verwandeln, zum Beispiel in einen Mech. Dann ruht das Jetpack. */
    private static final String VERWANDELT = "_Drin";
    private static final float TEMPO = 13f;
    private static final float TEMPO_HOCH = 8f;
    /** Beim Sinken mit der Taste fällt man. Mehr Luftwiderstand bremst dabei, die Endgeschwindigkeit sinkt mit der Wurzel dieses Werts. */
    private static final float BREMSE = 16f;
    /** So lang ist der Klang, danach kommt er noch einmal. */
    private static final float KLANGDAUER = 1.5f;

    /** So nah über dem Boden gilt man als gelandet. Das Spiel meldet die Höhe nicht genau. */
    private static final double BODENNAH = .25;
    /** So viele Sekunden muss man am Boden ohne Taste stillstehen, bis das Jetpack ausgeht. */
    private static final float RUHE = 1.5f;
    /** So weit darf man dabei verrutschen. */
    private static final double RUHE_WEG = .3;

    private static final class Zustand {
        /** Setzt die Taste. Alles andere ändert nur der Takt der Welt. */
        volatile boolean taste;
        boolean sinkt;
        byte spruenge;
        float klang;
        float ruht;
        Vector3d ruheplatz = new Vector3d();
    }

    /** Spieler, deren Jetpack gerade arbeitet. Im Mech und beim Fahren oder Reiten ruht es. */
    private final Map<UUID, Zustand> traeger = new ConcurrentHashMap<>();
    /** Wer den Hinweis schon bekommen hat. Er kommt nur beim Anziehen, nicht nach jedem Absteigen. */
    private final Set<UUID> begruesst = ConcurrentHashMap.newKeySet();

    /** Die Taste zum Sinken wurde gedrückt oder losgelassen. Wer kein Jetpack trägt, merkt davon nichts. */
    void taste(PlayerRef spieler, boolean an) {
        var zustand = traeger.get(spieler.getUuid());
        if (zustand != null) zustand.taste = an;
    }

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), MovementManager.getComponentType(), MovementStatesComponent.getComponentType(),
                EffectControllerComponent.getComponentType(), InventoryComponent.Armor.getComponentType(), TransformComponent.getComponentType(),
                BoundingBox.getComponentType(), NetworkId.getComponentType());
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
        var lage = chunk.getComponent(index, MovementStatesComponent.getComponentType()).getMovementStates();
        var id = verbindung.getUuid();
        if (bewegung.getSettings() == null) return;

        boolean traegt = traegt(chunk.getComponent(index, InventoryComponent.Armor.getComponentType()));
        if (!traegt) begruesst.remove(id);
        if (spieler.getMountEntityId() != 0 || chunk.getComponent(index, MountedComponent.getComponentType()) != null) {
            // Auf einem Fahrzeug, Reittier oder Sitz gelten dessen Bewegungswerte. Beim Absteigen stellt das Spiel sie selbst zurück.
            // Zwischen den Werten des Fahrzeugs und dem Aufsitzen liegt ein Moment, in dem das Jetpack sie noch überschreibt. Darum hier noch einmal.
            if (traeger.remove(id) != null) {
                bewegung.applyDefaultSettings();
                bewegung.update(verbindung.getPacketHandler());
            }
            zeigeFlammen(ref, effekte, false, buffer);
            return;
        }
        boolean verwandelt = verwandelt(effekte);
        if (verwandelt || !traegt) {
            var zustand = traeger.remove(id);
            zeigeFlammen(ref, effekte, false, buffer); // Auch nach dem Neuladen einer Welt, wenn der Effekt noch gespeichert war.
            if (zustand == null) return;
            boolean flog = lage.flying || zustand.sinkt;
            bewegung.resetDefaultsAndUpdate(ref, buffer);
            if (flog && bewegung.getDefaultSettings().fly == FlyMode.Disabled) {
                if (!verwandelt) gib(ref, effekte, FALLSCHUTZ, buffer);
                spieler.setFlying(ref, false, buffer);
            }
            return;
        }

        var zustand = traeger.get(id);
        if (zustand == null) {
            zustand = new Zustand();
            zustand.spruenge = lage.extraJumpsUsed;
            traeger.put(id, zustand);
            if (begruesst.add(id)) verbindung.sendMessage(Message.translation("server.jetpack.start"));
        }
        var ort = chunk.getComponent(index, TransformComponent.getComponentType()).getPosition();
        var koerper = chunk.getComponent(index, BoundingBox.getComponentType());
        boolean amBoden = amBoden(store, koerper, ort);
        boolean nochmalGesprungen = lage.extraJumpsUsed > zustand.spruenge;
        zustand.spruenge = lage.extraJumpsUsed;
        boolean fliegt = lage.flying;
        boolean bodennah = fliegt && (amBoden || bodennah(store, koerper, ort));
        if (bodennah && ort.distance(zustand.ruheplatz) <= RUHE_WEG) {
            zustand.ruht += dt;
        } else {
            zustand.ruht = 0;
            zustand.ruheplatz = new Vector3d(ort);
        }

        if (zustand.sinkt) {
            if (amBoden) { // Gelandet
                zustand.sinkt = false;
                fliegt = false;
            } else if (!zustand.taste) { // Losgelassen: wieder schweben
                zustand.sinkt = false;
                fliegt = true;
            }
            if (!zustand.sinkt) {
                stelleEin(verbindung, bewegung, false);
                spieler.setFlying(ref, fliegt, buffer);
            }
        } else if (bodennah && (lage.crouching || zustand.taste || zustand.ruht >= RUHE)) { // Gelandet
            fliegt = false;
            spieler.setFlying(ref, false, buffer);
        } else if (fliegt && zustand.taste) {
            zustand.sinkt = true;
            stelleEin(verbindung, bewegung, true);
            spieler.setFlying(ref, false, buffer);
        } else if (!fliegt && nochmalGesprungen && !amBoden) {
            fliegt = true;
            stelleEin(verbindung, bewegung, false);
            spieler.setFlying(ref, true, buffer);
        }
        stelleEin(verbindung, bewegung, zustand.sinkt);

        boolean an = fliegt || zustand.sinkt;
        zeigeFlammen(ref, effekte, an, buffer);
        zustand.klang = an ? zustand.klang - dt : 0;
        if (an && zustand.klang <= 0) {
            zustand.klang = KLANGDAUER;
            SoundUtil.playSoundEventEntity(SoundEvent.getAssetMap().getIndex(KLANG), chunk.getComponent(index, NetworkId.getComponentType()).getId(), buffer);
        }
    }

    /** Das Spiel setzt die Werte manchmal zurück, zum Beispiel wenn sich das Aussehen ändert. Gesendet wird nur, wenn etwas nicht stimmt. */
    private static void stelleEin(PlayerRef verbindung, MovementManager bewegung, boolean sinkt) {
        var werte = bewegung.getSettings();
        var art = sinkt ? FlyMode.Disabled : FlyMode.Allowed;
        float bremse = bewegung.getDefaultSettings().dragCoefficient * (sinkt ? BREMSE : 1);
        if (werte.fly == art && werte.horizontalFlySpeed == TEMPO && werte.verticalFlySpeed == TEMPO_HOCH && werte.dragCoefficient == bremse) return;
        werte.fly = art;
        werte.horizontalFlySpeed = TEMPO;
        werte.verticalFlySpeed = TEMPO_HOCH;
        werte.dragCoefficient = bremse;
        bewegung.update(verbindung.getPacketHandler());
    }

    private static boolean traegt(InventoryComponent.Armor ruestung) {
        var faecher = ruestung.getInventory();
        short fach = (short) ItemArmorSlot.Chest.ordinal();
        var stapel = fach < faecher.getCapacity() ? faecher.getItemStack(fach) : null;
        return stapel != null && GEGENSTAND.equals(stapel.getItemId());
    }

    private static boolean verwandelt(EffectControllerComponent effekte) {
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = EntityEffect.getAssetMap().getAsset(effekt);
            if (daten != null && daten.getId().endsWith(VERWANDELT)) return true;
        }
        return false;
    }

    private static boolean amBoden(Store<EntityStore> store, BoundingBox koerper, Vector3d ort) {
        int lage = CollisionModule.get().validatePosition(store.getExternalData().getWorld(), koerper.getBoundingBox(), ort, new CollisionResult());
        return lage != CollisionModule.VALIDATE_INVALID && (lage & CollisionModule.VALIDATE_ON_GROUND) != 0;
    }

    /** Prüft eine dünne Platte unter dem Körper. Sie ist etwas schmaler als er, damit eine Wand daneben nicht als Boden zählt. */
    private static boolean bodennah(Store<EntityStore> store, BoundingBox koerper, Vector3d ort) {
        var box = koerper.getBoundingBox();
        var platte = new Box(box.min.x + .05, box.min.y - BODENNAH, box.min.z + .05, box.max.x - .05, box.min.y, box.max.z - .05);
        return CollisionModule.get().validatePosition(store.getExternalData().getWorld(), platte, ort, new CollisionResult()) == CollisionModule.VALIDATE_INVALID;
    }

    private static void zeigeFlammen(Ref<EntityStore> ref, EffectControllerComponent effekte, boolean an, CommandBuffer<EntityStore> buffer) {
        int nummer = EntityEffect.getAssetMap().getIndex(FLAMMEN);
        if (effekte.hasEffect(nummer) == an) return;
        if (an) gib(ref, effekte, FLAMMEN, buffer);
        else effekte.removeEffect(ref, nummer, buffer);
    }

    private static void gib(Ref<EntityStore> ref, EffectControllerComponent effekte, String name, CommandBuffer<EntityStore> buffer) {
        effekte.addEffect(ref, EntityEffect.getAssetMap().getAsset(name), buffer);
    }
}
