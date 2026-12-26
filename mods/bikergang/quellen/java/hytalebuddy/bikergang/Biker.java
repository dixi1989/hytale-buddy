package hytalebuddy.bikergang;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageCause;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageSystems;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.npc.role.support.MarkedEntitySupport;
import java.util.concurrent.ThreadLocalRandom;
import org.joml.Vector3d;

/**
 * Ein Biker: Er dreht seine Runden, greift im Vorbeifahren mit dem Schwert an und fährt dann einen Bogen.
 * Die Rolle im Spiel fährt immer nur zu dem Punkt, der hier gesetzt wird.
 */
final class Biker {
    private enum Modus { STREIFE, ANGRIFF, BOGEN }

    private static final double SICHT = 27;
    private static final double AUFGEBEN = 42;
    /** Zeit vom Ausholen bis zum Treffer, passend zur Bewegung "Schlag". */
    private static final float AUSHOLEN = 0.34f;

    final Ref<EntityStore> ref;
    final Art art;
    /** Bleibt in der ersten Etappe auf der Straße. */
    private final boolean nurStrasse;
    private final int drehsinn = ThreadLocalRandom.current().nextBoolean() ? 1 : -1;
    private Modus modus = Modus.STREIFE;
    private PlayerRef opfer;
    private final Vector3d ziel = new Vector3d();
    private final Vector3d ort = new Vector3d();
    private final Vector3d stehtSeit = new Vector3d();
    private float still;
    private float fahrzeit = 99;
    private float schlagPause = 1;
    private float treffer = -1;
    float leben = 1;
    /** Sekunden, bis ihn ein Motorrad wieder anfahren kann. */
    float schonzeit;

    Biker(Ref<EntityStore> ref, Art art, boolean nurStrasse, Vector3d ort) {
        this.ref = ref;
        this.art = art;
        this.nurStrasse = nurStrasse;
        this.ort.set(ort);
        this.ziel.set(ort);
    }

    PlayerRef opfer() {
        return opfer;
    }

    Vector3d ort() {
        return ort;
    }

    double sieht(Vector3d spieler) {
        double d = ort.distance(spieler);
        return d < SICHT && (!nurStrasse || spieler.z > Lager.TOR) ? d : Double.MAX_VALUE;
    }

    void jagen(PlayerRef spieler) {
        opfer = spieler;
        modus = Modus.ANGRIFF;
    }

    void vergessen() {
        opfer = null;
        treffer = -1;
        modus = Modus.STREIFE;
        fahrzeit = 99;
    }

    /** Gibt false zurück, wenn der Biker festhängt und neu hingestellt werden muss. */
    boolean takt(Store<EntityStore> store, Vector3d spieler, float dt) {
        ort.set(store.getComponent(ref, TransformComponent.getComponentType()).getPosition());
        fahrzeit += dt;
        schlagPause -= dt;
        schonzeit -= dt;
        if (opfer != null && (spieler == null || spieler.z > Lager.SICHER || ort.distance(spieler) > AUFGEBEN)) vergessen();
        if (opfer != null) angreifen(store, spieler, dt);
        else if (fahrzeit > 7 || nahAmZiel(3)) runde();
        MarkedEntitySupport.get(ref, store).getStoredPosition(0).set(ziel);

        if (ort.distance(stehtSeit) > 1.5) {
            stehtSeit.set(ort);
            still = 0;
        } else {
            float vorher = still;
            still += dt;
            // Kommt er nicht an den Spieler heran, zum Beispiel weil der auf einem Turm steht, dreht er eine Runde.
            if (vorher < 3 && still >= 3) bogen(ThreadLocalRandom.current().nextDouble(-1, 1), ThreadLocalRandom.current().nextDouble(-1, 1));
        }
        return still < 14 && ort.y > Lager.BODEN - 5 && Math.hypot(ort.x, ort.z) < 115;
    }

    private void angreifen(Store<EntityStore> store, Vector3d spieler, float dt) {
        double weit = Math.hypot(ort.x - spieler.x, ort.z - spieler.z);
        boolean erreichbar = weit < art.reichweite && Math.abs(ort.y - spieler.y) < 3.5;
        if (treffer > 0) {
            treffer -= dt;
            if (treffer <= 0) {
                if (erreichbar) DamageSystems.executeDamage(opfer.getReference(), store,
                        new Damage(new Damage.EntitySource(ref), DamageCause.getAssetMap().getAsset("Physical"), art.schaden));
                // Der letzte Treffer schickt den Spieler zurück, dann gibt es kein Ziel mehr.
                if (opfer != null) bogen(spieler.x - ort.x, spieler.z - ort.z);
                return;
            }
        }
        if (modus == Modus.BOGEN) {
            if (fahrzeit < 3.5f && !nahAmZiel(3)) return;
            modus = Modus.ANGRIFF;
        }
        ziel.set(spieler.x, Lager.BODEN, spieler.z);
        if (treffer <= 0 && schlagPause <= 0 && erreichbar) {
            treffer = AUSHOLEN;
            schlagPause = art == Art.BOSS ? 1.6f : 2.2f;
            AnimationUtils.playAnimation(ref, AnimationSlot.Action, "HB_Biker_Figuren", art.name + "_Schlag", store);
            SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_HB_Biker_Schwung"), SoundCategory.SFX, ort.x, ort.y + 1, ort.z, store);
        }
    }

    private void bogen(double dx, double dz) {
        fahren(Lager.voraus(ort, dx, dz, nurStrasse));
        modus = opfer == null ? Modus.STREIFE : Modus.BOGEN;
    }

    /** Im Lager immer um das Feuer herum, auf der Straße hin und her. */
    private void runde() {
        if (nurStrasse || ort.z > Lager.TOR) {
            fahren(nurStrasse ? Lager.irgendwo(true) : Lager.nah(0, Lager.MITTE + Lager.RUNDKURS, false));
            return;
        }
        double w = Math.atan2(ort.z - Lager.MITTE, ort.x) + drehsinn * 0.7;
        fahren(Lager.nah(Math.cos(w) * Lager.RUNDKURS, Lager.MITTE + Math.sin(w) * Lager.RUNDKURS, false));
    }

    private void fahren(Lager.Punkt p) {
        ziel.set(p.x(), Lager.BODEN, p.z());
        fahrzeit = 0;
    }

    private boolean nahAmZiel(double d) {
        return Math.hypot(ort.x - ziel.x, ort.z - ziel.z) < d;
    }
}
