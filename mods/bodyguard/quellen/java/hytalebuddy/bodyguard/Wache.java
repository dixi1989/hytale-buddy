package hytalebuddy.bodyguard;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.BlockMaterial;
import com.hypixel.hytale.protocol.ChangeVelocityType;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.attitude.Attitude;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.knockback.KnockbackComponent;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.modules.entity.component.BoundingBox;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageCause;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageSystems;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.modules.entitystats.asset.DefaultEntityStatTypes;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.ParticleUtil;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.core.util.TargetUtil;
import com.hypixel.hytale.server.npc.NPCPlugin;
import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.config.AttitudeGroup;
import com.hypixel.hytale.server.npc.role.support.MarkedEntitySupport;
import com.hypixel.hytale.server.npc.role.support.WorldSupport;
import java.util.ArrayDeque;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import org.joml.Vector3d;

/**
 * Der Bodyguard eines Spielers. Die Figur läuft immer nur zu dem Punkt, der hier gesetzt wird.
 * Kommt sie nicht hinterher, wechselt der Spieler die Welt oder wird die Gegend entladen, erscheint sie bei ihm neu.
 */
final class Wache {
    static final String ROLLE = "HB_Bodyguard";
    private static final String BEWEGUNGEN = "HB_Bodyguard";

    /** So weit um den Spieler oder den bewachten Platz herum werden Feinde angegriffen und verfolgt. */
    private static final double SICHT = 16;
    private static final double VERFOLGEN = 24;
    private static final double SCHLAGWEITE = 1.6;
    private static final double LASERWEITE = 20;
    private static final float SCHLAG = 28;
    private static final float LASER = 16;
    private static final double WUCHT = 9;
    /** Vom Anfang der Bewegung bis zum Treffer, passend zu "Schlag" und "Laser" in figur.py. */
    private static final float BIS_SCHLAG = 0.22f;
    private static final float BIS_LASER = 0.35f;
    private static final float ERHOLUNG = 12;
    /** So viel Leben kommt je Sekunde zurück, wenn ihn eine Weile niemand trifft. */
    private static final float HEILUNG = 15;
    private static final float SCHONZEIT = 5;
    /** Näher als NAH bleibt er stehen, ab FERN läuft er wieder los. */
    private static final double NAH = 3;
    private static final double FERN = 4.5;
    private static final double ZU_WEIT = 26;
    /** So lange bleibt jemand Feind, der einen Spieler oder Bodyguard verletzt hat. */
    private static final long FEINDSCHAFT = TimeUnit.SECONDS.toNanos(20);
    /** Tiere, die vor Spielern nur weglaufen. Das Spiel führt manche davon als feindlich. */
    private static final Set<String> BEUTE = Set.of("Prey", "PreyBig", "Critters", "Vermin", "Livestock");

    private static final Map<UUID, Wache> WACHEN = new ConcurrentHashMap<>();
    private static final Map<Ref<EntityStore>, Long> FEINDE = new ConcurrentHashMap<>();

    private final UUID spieler;
    private volatile World welt;
    private volatile Ref<EntityStore> ref;
    /** Der bewachte Platz, oder null, wenn er dem Spieler folgt. */
    private Vector3d platz;
    private Ref<EntityStore> feind;
    /** Ein Feind, an den er gerade nicht herankommt, zum Beispiel hinter einer Wand. Den lässt er eine Weile in Ruhe. */
    private Ref<EntityStore> unerreichbar;
    private float vergisst;
    private boolean steht = true;
    private float schlagPause;
    private float laserPause;
    private float treffer;
    private boolean mitLaser;
    /** Sekunden, bis er wieder kämpft. Setzt auch die Schadenswache. */
    private volatile float pause;
    private volatile boolean pauseBeginnt;
    private volatile float ungestoert = SCHONZEIT;
    /** Leben, das er beim Neuerscheinen behält. */
    private float leben = -1;
    private final Vector3d letzterOrt = new Vector3d();
    private float haengt;
    /** Wo der Spieler zuletzt am Boden war, der älteste Ort zuerst. */
    private final ArrayDeque<Vector3d> spur = new ArrayDeque<>();
    private float wartet;
    private boolean begruesst;

    private Wache(UUID spieler, World welt) {
        this.spieler = spieler;
        this.welt = welt;
    }

    // ------------------------------------------------------------ Funkgerät

    static void rufen(PlayerRef p, World welt) {
        var store = welt.getEntityStore().getStore();
        var ort = ort(p, store);
        if (ort == null) return;
        var w = WACHEN.get(p.getUuid());
        if (w == null) {
            w = new Wache(p.getUuid(), welt);
            WACHEN.put(p.getUuid(), w);
            klang("Rufen", ort, store);
            if (!amBoden(p, store)) p.sendMessage(Message.translation("server.bodyguard.boden"));
            return;
        }
        if (w.platz == null) {
            // Nur wer steht, kann einen Platz zum Bewachen zeigen.
            if (!amBoden(p, store)) {
                p.sendMessage(Message.translation("server.bodyguard.boden"));
                return;
            }
            w.platz = new Vector3d(ort);
            p.sendMessage(Message.translation("server.bodyguard.bleib"));
        } else {
            w.platz = null;
            p.sendMessage(Message.translation("server.bodyguard.folge"));
        }
        w.steht = false;
        klang("Bleib", ort, store);
    }

    static void heim(PlayerRef p, World welt) {
        var w = WACHEN.remove(p.getUuid());
        p.sendMessage(Message.translation(w == null ? "server.bodyguard.keiner" : "server.bodyguard.heim"));
        if (w == null) return;
        w.weg(true);
        var store = welt.getEntityStore().getStore();
        var ort = ort(p, store);
        if (ort != null) klang("Heim", ort, store);
    }

    // ------------------------------------------------------------ Meldungen der Schadenswache

    static boolean gibtEs() {
        return !WACHEN.isEmpty();
    }

    static Wache von(Ref<EntityStore> figur) {
        for (Wache w : WACHEN.values()) if (figur.equals(w.ref)) return w;
        return null;
    }

    static void merkeFeind(Ref<EntityStore> wer) {
        FEINDE.put(wer, System.nanoTime());
    }

    boolean ruht() {
        return pause > 0;
    }

    void getroffen() {
        ungestoert = 0;
    }

    void erschoepft() {
        pause = ERHOLUNG;
        pauseBeginnt = true;
    }

    // ------------------------------------------------------------ Ablauf

    static void takt(World welt, float dt) {
        long jetzt = System.nanoTime();
        FEINDE.entrySet().removeIf(e -> !e.getKey().isValid() || jetzt - e.getValue() > FEINDSCHAFT);
        var store = welt.getEntityStore().getStore();
        for (Wache w : WACHEN.values()) {
            var p = Universe.get().getPlayer(w.spieler);
            if (p == null) { // Spiel verlassen
                if (w.welt == welt && WACHEN.remove(w.spieler, w)) w.weg(false);
                continue;
            }
            var ref = p.getReference();
            if (ref == null || !ref.isValid() || ref.getStore() != store) continue;
            if (w.welt != welt) { // Der Spieler ist jetzt hier, also kommt auch der Bodyguard hierher.
                w.weg(false);
                w.welt = welt;
                w.platz = null;
                w.spur.clear();
            }
            w.takt(p, store, dt);
        }
    }

    private void takt(PlayerRef p, Store<EntityStore> store, float dt) {
        var beimSpieler = ort(p, store);
        if (beimSpieler == null) return;
        boolean unten = amBoden(p, store);
        if (unten && (spur.isEmpty() || spur.getLast().distance(beimSpieler) > 1)) {
            spur.add(new Vector3d(beimSpieler));
            if (spur.size() > 4) spur.remove();
        }
        if (ref == null || !ref.isValid()) {
            wartet += dt;
            // Seinen Platz bewacht er erst wieder, wenn jemand in der Nähe ist, denn vorher ist die Gegend nicht geladen.
            if (wartet < 0.6f || !unten || platz != null && platz.distance(beimSpieler) > ZU_WEIT) return;
            erscheine(p, platz != null ? platz : neben(p, beimSpieler, store), store);
            return;
        }
        var ort = store.getComponent(ref, TransformComponent.getComponentType()).getPosition();
        leben = leben(ref, store);
        if (pause > 0) {
            ausruhen(p, ort, store, dt);
            return;
        }
        ungestoert += dt;
        schlagPause -= dt;
        laserPause -= dt;
        vergisst -= dt;
        if (vergisst <= 0) unerreichbar = null;
        if (ungestoert > SCHONZEIT) heile(HEILUNG * dt, store);

        var mitte = platz != null ? platz : beimSpieler;
        if (!istZiel(feind, mitte, VERFOLGEN, store)) {
            treffer = 0;
            feind = suche(p, mitte, store);
        }
        if (feind != null) kaempfe(ort, store, dt);
        else laufeZu(mitte, ort, platz != null ? 1 : NAH, platz != null ? 2 : FERN, store);

        // Zu weit weg oder festgehangen: neu beim Spieler erscheinen.
        if (steht || ort.distance(letzterOrt) > 0.6) {
            letzterOrt.set(ort);
            haengt = 0;
        } else {
            haengt += dt;
        }
        if (feind != null && haengt > 3) {
            unerreichbar = feind;
            vergisst = 8;
            feind = null;
            haengt = 0;
        }
        if (feind == null && unten && (haengt > 3 || ort.distance(mitte) > ZU_WEIT && platz == null || ort.y < mitte.y - 12)) {
            staub(ort, store);
            store.removeEntity(ref, RemoveReason.REMOVE);
            erscheine(p, platz != null ? platz : neben(p, beimSpieler, store), store);
        }
    }

    private void ausruhen(PlayerRef p, Vector3d ort, Store<EntityStore> store, float dt) {
        if (pauseBeginnt) {
            pauseBeginnt = false;
            feind = null;
            treffer = 0;
            AnimationUtils.playAnimation(ref, AnimationSlot.Action, BEWEGUNGEN, "Pause", store);
            klang("Pause", ort, store);
            p.sendMessage(Message.translation("server.bodyguard.pause"));
        }
        steheStill(ort, store);
        pause -= dt;
        if (pause > 0) return;
        heile(Float.MAX_VALUE, store);
        AnimationUtils.stopAnimation(ref, AnimationSlot.Action, store);
        AnimationUtils.playAnimation(ref, AnimationSlot.Action, BEWEGUNGEN, "Salut", store);
        p.sendMessage(Message.translation("server.bodyguard.fit"));
    }

    // ------------------------------------------------------------ Kampf

    private void kaempfe(Vector3d ort, Store<EntityStore> store, float dt) {
        var ziel = store.getComponent(feind, TransformComponent.getComponentType()).getPosition();
        var huelle = store.getComponent(feind, BoundingBox.getComponentType());
        double breit = huelle == null ? 0.4 : huelle.getBoundingBox().max.x;
        double hoch = huelle == null ? 1.6 : huelle.getBoundingBox().max.y;
        double weit = Math.hypot(ziel.x - ort.x, ziel.z - ort.z);
        boolean nah = weit < SCHLAGWEITE + breit && ziel.y - ort.y < 2 && ort.y - ziel.y < hoch + 0.6;
        var auf = new Vector3d(ziel).add(0, hoch * 0.6, 0);
        var augen = new Vector3d(ort).add(0, 1.75, 0);

        if (treffer > 0) {
            schaue(ort, auf, store);
            steheStill(ort, store);
            treffer -= dt;
            if (treffer > 0) return;
            if (mitLaser) laser(augen, auf, store);
            else if (weit < SCHLAGWEITE + breit + 1) schlage(ort, ziel, auf, store);
            return;
        }
        if (nah) {
            schaue(ort, auf, store);
            steheStill(ort, store);
            if (schlagPause <= 0) hole("Schlag", false, BIS_SCHLAG, store);
            return;
        }
        if (laserPause <= 0 && augen.distance(auf) < LASERWEITE && freieSicht(augen, auf)) {
            hole("Laser", true, BIS_LASER, store);
            return;
        }
        steht = false;
        MarkedEntitySupport.get(ref, store).getStoredPosition(0).set(ziel);
    }

    private void hole(String bewegung, boolean laser, float bis, Store<EntityStore> store) {
        treffer = bis;
        mitLaser = laser;
        schlagPause = 0.8f;
        laserPause = 1.7f;
        AnimationUtils.playAnimation(ref, AnimationSlot.Action, BEWEGUNGEN, bewegung, store);
    }

    private void schlage(Vector3d ort, Vector3d ziel, Vector3d auf, Store<EntityStore> store) {
        ParticleUtil.spawnParticleEffect("HB_Bodyguard_Wumms", auf, store);
        klang("Schlag", auf, store);
        var schaden = new Damage(new Damage.EntitySource(ref), DamageCause.getAssetMap().getAsset("Physical"), SCHLAG);
        var weg = new Vector3d(ziel.x - ort.x, 0, ziel.z - ort.z);
        if (weg.lengthSquared() > 0.001) {
            var stoss = new KnockbackComponent();
            stoss.setVelocity(weg.normalize(WUCHT).add(0, 4, 0));
            stoss.setVelocityType(ChangeVelocityType.Set);
            schaden.putMetaObject(Damage.KNOCKBACK_COMPONENT, stoss);
        }
        DamageSystems.executeDamage(feind, store, schaden);
    }

    private void laser(Vector3d augen, Vector3d auf, Store<EntityStore> store) {
        double weit = augen.distance(auf);
        for (double d = 0.4; d < weit; d += 0.6) ParticleUtil.spawnParticleEffect("HB_Bodyguard_Strahl", new Vector3d(augen).lerp(auf, d / weit), store);
        ParticleUtil.spawnParticleEffect("HB_Bodyguard_Funken", auf, store);
        klang("Laser", augen, store);
        DamageSystems.executeDamage(feind, store, new Damage(new Damage.EntitySource(ref), DamageCause.getAssetMap().getAsset("Projectile"), LASER));
    }

    private boolean freieSicht(Vector3d von, Vector3d nach) {
        var richtung = new Vector3d(nach).sub(von);
        double weit = richtung.length();
        if (weit < 0.1) return true;
        richtung.div(weit);
        return TargetUtil.getTargetLocation(welt, Wache::istFest, von.x, von.y, von.z, richtung.x, richtung.y, richtung.z, weit) == null;
    }

    private static boolean istFest(int block) {
        var art = BlockType.getAssetMap().getAsset(block);
        return art != null && art.getMaterial() == BlockMaterial.Solid;
    }

    /** Der nächste Feind um den Spieler oder den bewachten Platz herum. */
    private Ref<EntityStore> suche(PlayerRef p, Vector3d mitte, Store<EntityStore> store) {
        Ref<EntityStore> bester = null;
        double nah = Double.MAX_VALUE;
        for (var r : TargetUtil.getAllEntitiesInSphere(mitte, SICHT, store)) {
            if (r.equals(unerreichbar) || !istZiel(r, mitte, SICHT, store) || !istFeind(r, p.getReference(), store)) continue;
            double weit = store.getComponent(r, TransformComponent.getComponentType()).getPosition().distance(mitte);
            if (weit < nah) {
                nah = weit;
                bester = r;
            }
        }
        return bester;
    }

    private static boolean istZiel(Ref<EntityStore> r, Vector3d mitte, double weite, Store<EntityStore> store) {
        if (r == null || !r.isValid() || r.getStore() != store) return false;
        if (store.getComponent(r, NPCComponent.getComponentType()) == null || store.getComponent(r, DeathComponent.getComponentType()) != null) return false;
        var lage = store.getComponent(r, TransformComponent.getComponentType());
        return lage != null && lage.getPosition().distance(mitte) <= weite && leben(r, store) > 0;
    }

    /**
     * Feind ist, wer gerade jemanden verletzt hat, und jedes feindliche Monster, das einen Spieler oder Bodyguard schon ins Auge gefasst hat.
     * Monster, die sich ihr Ziel nicht merken, zählen immer. Tiere und schlafende Lager lässt er in Ruhe.
     */
    private static boolean istFeind(Ref<EntityStore> r, Ref<EntityStore> spieler, Store<EntityStore> store) {
        String rolle = store.getComponent(r, NPCComponent.getComponentType()).getRoleName();
        if (ROLLE.equals(rolle)) return false;
        if (FEINDE.containsKey(r)) return true;
        var haltung = WorldSupport.get(r, store);
        if (haltung == null || rolle == null || rolle.startsWith("Tamed_")) return false;
        var gruppe = haltung.getAttitudeGroup() < 0 ? null : AttitudeGroup.getAssetMap().getAsset(haltung.getAttitudeGroup());
        if (gruppe != null && BEUTE.contains(gruppe.getId())) return false;
        haltung.requireAttitudeCache();
        if (haltung.getAttitude(r, spieler, store) != Attitude.HOSTILE) return false;
        var gemerkt = MarkedEntitySupport.get(r, store);
        int plaetze = gemerkt == null ? 0 : gemerkt.getMarkedEntitySlotCount();
        for (int i = 0; i < plaetze; i++) {
            var opfer = gemerkt.getMarkedEntityRef(i);
            if (opfer != null && opfer.isValid() && (store.getComponent(opfer, PlayerRef.getComponentType()) != null || von(opfer) != null)) return true;
        }
        return plaetze == 0;
    }

    // ------------------------------------------------------------ Laufen und Erscheinen

    private void laufeZu(Vector3d ziel, Vector3d ort, double nah, double fern, Store<EntityStore> store) {
        double weit = ort.distance(ziel);
        steht = weit < (steht ? fern : nah);
        if (steht) steheStill(ort, store);
        else MarkedEntitySupport.get(ref, store).getStoredPosition(0).set(ziel);
    }

    private void steheStill(Vector3d ort, Store<EntityStore> store) {
        steht = true;
        MarkedEntitySupport.get(ref, store).getStoredPosition(0).set(ort);
    }

    private void schaue(Vector3d ort, Vector3d auf, Store<EntityStore> store) {
        var weg = new Vector3d(auf).sub(ort.x, ort.y + 1.75, ort.z);
        float seite = (float) Math.atan2(-weg.x, -weg.z);
        float hoch = (float) Math.atan2(weg.y, Math.hypot(weg.x, weg.z));
        store.getComponent(ref, TransformComponent.getComponentType()).setRotation(new Rotation3f(0, seite, 0));
        store.getComponent(ref, HeadRotation.getComponentType()).setRotation(new Rotation3f(hoch, seite, 0));
    }

    /** Ein Ort, an dem der Spieler gerade war und der darum frei ist. */
    private Vector3d neben(PlayerRef p, Vector3d beimSpieler, Store<EntityStore> store) {
        if (!begruesst) { // Beim Rufen steht er vor dem Spieler, wenn dort Platz ist.
            float blick = store.getComponent(p.getReference(), HeadRotation.getComponentType()).getRotation().yaw();
            var vorne = new Vector3d(beimSpieler).add(-Math.sin(blick) * 2.2, 0, -Math.cos(blick) * 2.2);
            var brust = new Vector3d(beimSpieler).add(0, 1, 0);
            if (freieSicht(brust, new Vector3d(vorne).add(0, 1, 0)) && freieSicht(new Vector3d(beimSpieler).add(0, 0.2, 0), new Vector3d(vorne).add(0, 0.2, 0))
                    && !freieSicht(new Vector3d(vorne).add(0, 0.5, 0), new Vector3d(vorne).add(0, -1.2, 0))) return vorne;
        }
        for (Vector3d v : spur) if (v.distance(beimSpieler) < 8 && Math.abs(v.y - beimSpieler.y) < 4) return v;
        return beimSpieler;
    }

    private void erscheine(PlayerRef p, Vector3d wo, Store<EntityStore> store) {
        var ziel = ort(p, store);
        float blick = ziel == null ? 0 : (float) Math.atan2(wo.x - ziel.x, wo.z - ziel.z);
        var npc = NPCPlugin.get().spawnNPC(store, ROLLE, null, new Vector3d(wo).add(0, 0.05, 0), new Rotation3f(0, blick, 0));
        wartet = 0;
        haengt = 0;
        feind = null;
        treffer = 0;
        if (npc == null) return;
        ref = npc.left();
        // Nicht speichern: Nach einem Neustart ruft man ihn einfach wieder.
        store.ensureComponent(ref, EntityStore.REGISTRY.getNonSerializedComponentType());
        steheStill(wo, store);
        letzterOrt.set(wo);
        if (leben > 0) setzeLeben(leben, store);
        if (pause > 0) pauseBeginnt = true;
        staub(wo, store);
        if (begruesst) return;
        begruesst = true;
        AnimationUtils.playAnimation(ref, AnimationSlot.Action, BEWEGUNGEN, "Salut", store);
        p.sendMessage(Message.translation("server.bodyguard.da"));
    }

    /** Nimmt die Figur aus ihrer Welt, auch wenn das eine andere als die laufende ist. */
    private void weg(boolean mitStaub) {
        var figur = ref;
        ref = null;
        feind = null;
        if (figur == null) return;
        welt.execute(() -> {
            if (!figur.isValid()) return;
            var store = figur.getStore();
            if (mitStaub) staub(store.getComponent(figur, TransformComponent.getComponentType()).getPosition(), store);
            store.removeEntity(figur, RemoveReason.REMOVE);
        });
    }

    // ------------------------------------------------------------ Hilfen

    private static Vector3d ort(PlayerRef p, Store<EntityStore> store) {
        var ref = p.getReference();
        if (ref == null || !ref.isValid() || ref.getStore() != store) return null;
        // Beim Fahren meldet das Spiel nur, wo das Fahrzeug ist.
        var fahrzeug = fahrzeug(ref, store);
        var lage = store.getComponent(fahrzeug != null ? fahrzeug : ref, TransformComponent.getComponentType());
        return lage == null ? null : lage.getPosition();
    }

    private static Ref<EntityStore> fahrzeug(Ref<EntityStore> spieler, Store<EntityStore> store) {
        var figur = store.getComponent(spieler, Player.getComponentType());
        var fahrzeug = figur == null || figur.getMountEntityId() == 0 ? null : store.getExternalData().getRefFromNetworkId(figur.getMountEntityId());
        return fahrzeug != null && fahrzeug.isValid() ? fahrzeug : null;
    }

    private static boolean amBoden(PlayerRef p, Store<EntityStore> store) {
        if (fahrzeug(p.getReference(), store) != null) return true;
        var bewegung = store.getComponent(p.getReference(), MovementStatesComponent.getComponentType());
        return bewegung != null && bewegung.getMovementStates().onGround && !bewegung.getMovementStates().flying;
    }

    private static float leben(Ref<EntityStore> r, Store<EntityStore> store) {
        var werte = store.getComponent(r, EntityStatMap.getComponentType());
        var wert = werte == null ? null : werte.get(DefaultEntityStatTypes.getHealth());
        return wert == null ? 0 : wert.get();
    }

    private void heile(float menge, Store<EntityStore> store) {
        setzeLeben(leben(ref, store) + menge, store);
    }

    private void setzeLeben(float neu, Store<EntityStore> store) {
        var werte = store.getComponent(ref, EntityStatMap.getComponentType());
        var wert = werte == null ? null : werte.get(DefaultEntityStatTypes.getHealth());
        if (wert != null && wert.get() != Math.min(neu, wert.getMax())) werte.setStatValue(DefaultEntityStatTypes.getHealth(), Math.min(neu, wert.getMax()));
    }

    private static void staub(Vector3d ort, Store<EntityStore> store) {
        ParticleUtil.spawnParticleEffect("HB_Bodyguard_Da", ort, store);
    }

    private static void klang(String name, Vector3d ort, Store<EntityStore> store) {
        SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_HB_Bodyguard_" + name), SoundCategory.SFX, ort, store);
    }
}
