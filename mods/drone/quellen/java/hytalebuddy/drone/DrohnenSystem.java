package hytalebuddy.drone;

import com.hypixel.hytale.builtin.mounts.MountPlugin;
import com.hypixel.hytale.builtin.mounts.MountedComponent;
import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.ComponentType;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.math.shape.Box;
import com.hypixel.hytale.math.util.ChunkUtil;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.FlyMode;
import com.hypixel.hytale.protocol.ItemArmorSlot;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.model.config.Model;
import com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset;
import com.hypixel.hytale.server.core.entity.UUIDComponent;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.inventory.container.SimpleItemContainer;
import com.hypixel.hytale.server.core.modules.collision.CollisionModule;
import com.hypixel.hytale.server.core.modules.collision.CollisionResult;
import com.hypixel.hytale.server.core.modules.entity.component.BoundingBox;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.Invulnerable;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.entity.player.PlayerSkinComponent;
import com.hypixel.hytale.server.core.modules.entity.teleport.Teleport;
import com.hypixel.hytale.server.core.modules.entity.tracker.NetworkId;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import org.joml.Vector3d;

/**
 * Steuert jeden Flug mit der Drohne, vom Start bis zur Rückkehr.
 * Der Rechtsklick mit der Fernbedienung gibt dem Spieler kurz den Effekt KNOPF. Am Boden startet dann die Drohne: Der Spieler sieht aus wie eine
 * Drohne und fliegt, seine Figur bleibt stehen. Zurück führen mehrere Wege, damit einer davon immer klappt, auch mit dem Controller: die Benutzen-Taste
 * oder rechts gedrückt halten (beides gibt den Effekt HEIM), landen und kurz warten oder einen anderen Gegenstand in die Hand nehmen.
 */
final class DrohnenSystem extends EntityTickingSystem<EntityStore> {
    private static final String GEGENSTAND = "HB_Drone";
    private static final String MODELL = "HB_Drone";
    private static final String KNOPF = "HB_Drone_Knopf";
    private static final String HEIM = "HB_Drone_Heim";
    private static final String TURBO = "HB_Drone_Turbo";
    private static final String FALLSCHUTZ = "HB_Drone_Fallschutz";
    /** So enden die Effekte, die einen Spieler in etwas anderes verwandeln, zum Beispiel in einen Mech. Das Jetpack ruht dann. */
    private static final String VERWANDELT = "_Drin";
    private static final String DRIN = "HB_Drone" + VERWANDELT;
    private static final float TEMPO = 12f;
    private static final float TEMPO_TURBO = 24f;
    private static final float TEMPO_HOCH = 8f;
    /** Beim Sinken mit der Taste fällt die Drohne. Mehr Luftwiderstand bremst sie dabei, die Endgeschwindigkeit sinkt mit der Wurzel dieses Werts. */
    private static final float BREMSE = 16f;
    /** So viele Sekunden muss man am Boden weiter "runter" drücken, um zurückzukehren. */
    private static final float RUECKKEHR = 1f;
    /** So viele Sekunden muss die gelandete Drohne ohne Taste stillstehen, bis es zurückgeht. */
    private static final float RUHE = 1.5f;
    /** So viele Sekunden muss ein anderer Gegenstand in der Hand sein. Wer nur aus Versehen wechselt, fliegt weiter. */
    private static final float WEGGELEGT = 1f;
    /** So weit darf sie dabei verrutschen. */
    private static final double RUHE_WEG = .3;
    /** So nah über dem Boden gilt die Drohne als gelandet. Das Spiel meldet die Höhe nicht genau. */
    private static final double BODENNAH = .25;
    /** So lange nach der Rückkehr startet der Knopf nicht neu, sonst fliegt gleich wieder los, wer ihn zu lange hält oder doppelt drückt. */
    private static final long PAUSE = TimeUnit.MILLISECONDS.toNanos(1500);
    /** Plätze für den Start, gemessen von den Füßen des Spielers: nach vorne und nach oben. Der erste freie wird genommen. */
    private static final double[][] STARTPLAETZE = {{1.5, 1.6}, {1.5, .6}, {0, 2.2}, {0, 1}};

    private static final class Flug {
        final Ref<EntityStore> spieler;
        final Startplatz start;
        /** So sah der Spieler vor dem Start aus. */
        final Model aussehen;
        volatile Ref<EntityStore> figur;
        /** Setzt die Taste. Alles andere ändert nur der Takt der Welt. */
        volatile boolean taste;
        float gelandet;
        /** Ob die Drohne seit dem Start schon einmal in der Luft war. */
        boolean abgehoben;
        float ruht;
        float weggelegt;
        Vector3d ruheplatz = new Vector3d();

        Flug(Ref<EntityStore> spieler, Startplatz start, Model aussehen) {
            this.spieler = spieler;
            this.start = start;
            this.aussehen = aussehen;
        }
    }

    private final Map<UUID, Flug> fluege = new ConcurrentHashMap<>();
    /** Wann ein Spieler zurückgekehrt ist oder danach zu früh wieder gedrückt hat. */
    private final Map<UUID, Long> zurueck = new ConcurrentHashMap<>();
    private final ComponentType<EntityStore, Startplatz> startplatz;
    private final ComponentType<EntityStore, Pilot> pilot;

    DrohnenSystem(ComponentType<EntityStore, Startplatz> startplatz, ComponentType<EntityStore, Pilot> pilot) {
        this.startplatz = startplatz;
        this.pilot = pilot;
    }

    /** Die Taste zum Sinken wurde gedrückt oder losgelassen. Wer keine Drohne fliegt, merkt davon nichts. */
    void taste(PlayerRef spieler, boolean an) {
        var flug = fluege.get(spieler.getUuid());
        if (flug != null) flug.taste = an;
    }

    /** Ob die Figur noch zu einem laufenden Flug gehört. */
    boolean gehoert(Ref<EntityStore> figur, UUID spieler) {
        var flug = fluege.get(spieler);
        if (flug == null) return false;
        if (!flug.spieler.isValid()) { // Spiel verlassen oder Welt gewechselt
            fluege.remove(spieler, flug);
            return false;
        }
        return figur.equals(flug.figur);
    }

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), MovementManager.getComponentType(), MovementStatesComponent.getComponentType(),
                EffectControllerComponent.getComponentType(), ModelComponent.getComponentType(), TransformComponent.getComponentType(),
                HeadRotation.getComponentType(), BoundingBox.getComponentType());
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
        if (bewegung.getSettings() == null || spieler.isWaitingForClientReady()) return;

        var welt = store.getExternalData().getWorld();
        boolean knopf = nimm(ref, effekte, KNOPF, buffer);
        boolean heim = nimm(ref, effekte, HEIM, buffer);
        boolean faehrt = spieler.getMountEntityId() != 0 || chunk.getComponent(index, MountedComponent.getComponentType()) != null;
        boolean tot = chunk.getComponent(index, DeathComponent.getComponentType()) != null;
        var flug = fluege.get(verbindung.getUuid());
        if (flug != null && !flug.spieler.equals(ref)) { // Das war vor einem Weltwechsel oder vor dem Verlassen des Spiels.
            fluege.remove(verbindung.getUuid(), flug);
            flug = null;
        }

        if (flug == null) {
            var gespeichert = chunk.getComponent(index, startplatz);
            if (gespeichert != null) { // Das Spiel wurde mitten im Flug beendet, oder der Spieler ist jetzt in einer anderen Welt.
                beende(ref, spieler, verbindung, bewegung, effekte, !tot && gespeichert.welt().equals(welt.getName()) ? gespeichert : null, buffer);
            } else if (nimm(ref, effekte, DRIN, buffer)) {
                bewegung.resetDefaultsAndUpdate(ref, buffer);
            } else if (knopf && !tot && darfStarten(verbindung.getUuid())) {
                starte(index, chunk, store, buffer, faehrt);
            }
            return;
        }

        if (tot || verwandelt(effekte)) { // Wer als Drohne in einen Mech steigt, bleibt dort.
            beende(ref, spieler, verbindung, bewegung, effekte, null, buffer);
            return;
        }
        if (faehrt) { // Eine Drohne kann nicht fahren. Erst absteigen, im nächsten Takt geht es zurück.
            effekte.removeEffect(ref, EntityEffect.getAssetMap().getIndex(DRIN), buffer);
            buffer.tryRemoveComponent(ref, MountedComponent.getComponentType());
            buffer.run(s -> MountPlugin.checkDismountNpc(s, ref, spieler));
            return;
        }
        var ort = chunk.getComponent(index, TransformComponent.getComponentType()).getPosition();
        boolean runter = flug.taste || chunk.getComponent(index, MovementStatesComponent.getComponentType()).getMovementStates().crouching;
        boolean amBoden = bodennah(store, chunk.getComponent(index, BoundingBox.getComponentType()).getBoundingBox(), ort);
        flug.abgehoben |= !amBoden;
        flug.gelandet = runter && amBoden ? flug.gelandet + dt : 0;
        if (flug.abgehoben && amBoden && ort.distance(flug.ruheplatz) <= RUHE_WEG) {
            flug.ruht += dt;
        } else {
            flug.ruht = 0;
            flug.ruheplatz = new Vector3d(ort);
        }
        var hand = InventoryComponent.getItemInHand(store, ref);
        flug.weggelegt = hand == null || !GEGENSTAND.equals(hand.getItemId()) ? flug.weggelegt + dt : 0;
        if (heim || flug.weggelegt >= WEGGELEGT || flug.gelandet >= RUECKKEHR || flug.ruht >= RUHE || !effekte.hasEffect(EntityEffect.getAssetMap().getIndex(DRIN))) {
            beende(ref, spieler, verbindung, bewegung, effekte, flug.start, buffer);
            zurueck.put(verbindung.getUuid(), System.nanoTime());
            verbindung.sendMessage(Message.translation("server.drone.back"));
            return;
        }
        fliege(ref, spieler, verbindung, bewegung, effekte.hasEffect(EntityEffect.getAssetMap().getIndex(TURBO)) ? TEMPO_TURBO : TEMPO, flug.taste, buffer);
        if (!flug.figur.isValid() && geladen(welt, flug.start.ort())) { // War weit weg vom Startplatz, dort wurde inzwischen aufgeräumt.
            flug.figur = stelleFigur(ref, verbindung.getUuid(), flug, store, buffer);
        }
    }

    private boolean darfStarten(UUID spieler) {
        var zuletzt = zurueck.get(spieler);
        long jetzt = System.nanoTime();
        if (zuletzt != null && jetzt - zuletzt < PAUSE) {
            zurueck.put(spieler, jetzt);
            return false;
        }
        zurueck.remove(spieler);
        return true;
    }

    private void starte(int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer, boolean faehrt) {
        var ref = chunk.getReferenceTo(index);
        var verbindung = chunk.getComponent(index, PlayerRef.getComponentType());
        var effekte = chunk.getComponent(index, EffectControllerComponent.getComponentType());
        var ort = chunk.getComponent(index, TransformComponent.getComponentType()).getPosition();
        if (faehrt || verwandelt(effekte)) {
            verbindung.sendMessage(Message.translation("server.drone.busy"));
            return;
        }
        if (lage(store, chunk.getComponent(index, BoundingBox.getComponentType()).getBoundingBox(), ort) != Lage.BODEN) {
            verbindung.sendMessage(Message.translation("server.drone.ground"));
            return;
        }
        var blick = chunk.getComponent(index, HeadRotation.getComponentType()).getRotation();
        var start = new Startplatz(store.getExternalData().getWorld().getName(), ort, blick);
        var flug = new Flug(ref, start, chunk.getComponent(index, ModelComponent.getComponentType()).getModel());
        flug.figur = stelleFigur(ref, verbindung.getUuid(), flug, store, buffer);
        fluege.put(verbindung.getUuid(), flug);
        buffer.putComponent(ref, startplatz, start);
        gib(ref, effekte, DRIN, buffer);
        versetze(ref, platz(store, start), start.blick(), buffer);
        verbindung.sendMessage(Message.translation("server.drone.start"));
    }

    /** Macht aus der Drohne wieder den Spieler. Mit heim steht er danach dort, ohne heim bleibt er, wo er ist. */
    private void beende(Ref<EntityStore> ref, Player spieler, PlayerRef verbindung, MovementManager bewegung, EffectControllerComponent effekte, Startplatz heim, CommandBuffer<EntityStore> buffer) {
        var flug = fluege.remove(verbindung.getUuid());
        if (flug != null) buffer.tryRemoveEntity(flug.figur, RemoveReason.REMOVE);
        buffer.tryRemoveComponent(ref, startplatz);
        nimm(ref, effekte, DRIN, buffer);
        nimm(ref, effekte, TURBO, buffer);
        gib(ref, effekte, FALLSCHUTZ, buffer);
        bewegung.resetDefaultsAndUpdate(ref, buffer);
        if (bewegung.getDefaultSettings().fly == FlyMode.Disabled) spieler.setFlying(ref, false, buffer);
        if (heim != null) versetze(ref, heim.ort(), heim.blick(), buffer);
    }

    /** Das Spiel setzt die Werte manchmal zurück, zum Beispiel wenn sich das Aussehen ändert. Gesendet wird nur, wenn etwas nicht stimmt. */
    private static void fliege(Ref<EntityStore> ref, Player spieler, PlayerRef verbindung, MovementManager bewegung, float tempo, boolean sinkt, CommandBuffer<EntityStore> buffer) {
        var werte = bewegung.getSettings();
        var art = sinkt ? FlyMode.Disabled : FlyMode.Forced;
        if (werte.fly == art && werte.horizontalFlySpeed == tempo) return;
        boolean wechselt = werte.fly != art;
        werte.fly = art;
        werte.horizontalFlySpeed = tempo;
        werte.verticalFlySpeed = TEMPO_HOCH;
        werte.dragCoefficient = bewegung.getDefaultSettings().dragCoefficient * (sinkt ? BREMSE : 1);
        bewegung.update(verbindung.getPacketHandler());
        if (wechselt) spieler.setFlying(ref, !sinkt, buffer);
    }

    /** Stellt eine Figur an den Startplatz, die aussieht wie der Spieler, mit seiner Rüstung und der Fernbedienung in der Hand. */
    private Ref<EntityStore> stelleFigur(Ref<EntityStore> spieler, UUID id, Flug flug, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var figur = EntityStore.REGISTRY.newHolder();
        var blick = flug.start.blick();
        figur.addComponent(pilot, new Pilot(id));
        figur.addComponent(TransformComponent.getComponentType(), new TransformComponent(flug.start.ort(), new Rotation3f(0, blick.yaw(), 0)));
        figur.addComponent(HeadRotation.getComponentType(), new HeadRotation(new Rotation3f(0, blick.yaw(), 0)));
        figur.addComponent(UUIDComponent.getComponentType(), new UUIDComponent(UUID.randomUUID()));
        figur.addComponent(NetworkId.getComponentType(), new NetworkId(store.getExternalData().takeNextNetworkId()));
        figur.addComponent(ModelComponent.getComponentType(), new ModelComponent(flug.aussehen));
        figur.addComponent(BoundingBox.getComponentType(), new BoundingBox(flug.aussehen.getBoundingBox()));
        var haut = buffer.getComponent(spieler, PlayerSkinComponent.getComponentType());
        if (haut != null) figur.addComponent(PlayerSkinComponent.getComponentType(), new PlayerSkinComponent(haut.getPlayerSkin()));
        var hand = new SimpleItemContainer((short) 1);
        hand.setItemStackForSlot((short) 0, new ItemStack(GEGENSTAND, 1));
        figur.addComponent(InventoryComponent.Hotbar.getComponentType(), new InventoryComponent.Hotbar(hand, (byte) 0));
        var ruestung = buffer.getComponent(spieler, InventoryComponent.Armor.getComponentType());
        if (ruestung != null) figur.addComponent(InventoryComponent.Armor.getComponentType(), (InventoryComponent.Armor) ruestung.clone());
        figur.ensureComponent(Invulnerable.getComponentType());
        figur.ensureComponent(EntityStore.REGISTRY.getNonSerializedComponentType());
        return buffer.addEntity(figur, AddReason.SPAWN);
    }

    private static Vector3d platz(Store<EntityStore> store, Startplatz start) {
        var box = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset(MODELL)).getBoundingBox();
        double richtung = start.blick().yaw();
        for (double[] p : STARTPLAETZE) {
            var ort = start.ort().add(-Math.sin(richtung) * p[0], p[1], -Math.cos(richtung) * p[0]);
            if (lage(store, box, ort) != Lage.BLOCKIERT) return ort;
        }
        return start.ort();
    }

    private static void versetze(Ref<EntityStore> ref, Vector3d ort, Rotation3f blick, CommandBuffer<EntityStore> buffer) {
        buffer.putComponent(ref, Teleport.getComponentType(), Teleport.createForPlayer(ort, blick));
    }

    private static boolean geladen(World welt, Vector3d ort) {
        var stueck = welt.getChunkStore().getChunkSectionReference(ChunkUtil.chunkCoordinate(ort.x), ChunkUtil.chunkCoordinate(ort.y), ChunkUtil.chunkCoordinate(ort.z));
        return stueck != null && stueck.isValid();
    }

    /** Prüft eine dünne Platte unter dem Körper. Sie ist etwas schmaler als er, damit eine Wand daneben nicht als Boden zählt. */
    private static boolean bodennah(Store<EntityStore> store, Box koerper, Vector3d ort) {
        var platte = new Box(koerper.min.x + .05, koerper.min.y - BODENNAH, koerper.min.z + .05, koerper.max.x - .05, koerper.min.y, koerper.max.z - .05);
        return lage(store, platte, ort) == Lage.BLOCKIERT;
    }

    private enum Lage { FREI, BODEN, BLOCKIERT }

    private static Lage lage(Store<EntityStore> store, Box koerper, Vector3d ort) {
        int lage = CollisionModule.get().validatePosition(store.getExternalData().getWorld(), koerper, ort, new CollisionResult());
        if (lage == CollisionModule.VALIDATE_INVALID) return Lage.BLOCKIERT;
        return (lage & CollisionModule.VALIDATE_ON_GROUND) != 0 ? Lage.BODEN : Lage.FREI;
    }

    /** Ob der Spieler gerade etwas anderes ist als eine Drohne, zum Beispiel ein Mech. */
    private static boolean verwandelt(EffectControllerComponent effekte) {
        for (int effekt : effekte.getActiveEffects().keySet().toIntArray()) {
            var daten = EntityEffect.getAssetMap().getAsset(effekt);
            if (daten != null && daten.getId().endsWith(VERWANDELT) && !daten.getId().equals(DRIN)) return true;
        }
        return false;
    }

    private static boolean nimm(Ref<EntityStore> ref, EffectControllerComponent effekte, String name, CommandBuffer<EntityStore> buffer) {
        int nummer = EntityEffect.getAssetMap().getIndex(name);
        if (!effekte.hasEffect(nummer)) return false;
        effekte.removeEffect(ref, nummer, buffer);
        return true;
    }

    private static void gib(Ref<EntityStore> ref, EffectControllerComponent effekte, String name, CommandBuffer<EntityStore> buffer) {
        effekte.addEffect(ref, EntityEffect.getAssetMap().getAsset(name), buffer);
    }
}
