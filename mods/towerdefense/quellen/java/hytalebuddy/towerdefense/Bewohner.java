package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.npc.NPCPlugin;
import java.util.Collection;
import java.util.HashMap;
import java.util.Map;
import org.joml.Vector3d;

/** Leute, Tiere und Vögel, die nur zur Zierde da sind. Wie sie laufen, steht in gen.py, die Vögel kreisen hier. */
final class Bewohner {
    private record Platz(String rolle, double x, double y, double z, float blick) {}

    private static final float NACH_SUEDEN = (float) Math.PI;
    private static final double HOF = Feld.BODEN + 1.05;
    private static final double MAUER = Feld.BODEN + 10.05;
    private static final double HIMMEL = Feld.BODEN + 22;

    private static final double KREIS = 14;
    private static final double VOGELTEMPO = 5;

    private static final Platz[] BURG = {
        new Platz("Dorf_1", -8.5, HOF, 30.5, 0),
        new Platz("Dorf_2", 9.5, HOF, 33.5, 0),
        new Platz("Dorf_3", -12.5, HOF, 36.5, 0),
        new Platz("Dorf_2", -15.5, HOF, 25.5, NACH_SUEDEN),
        new Platz("Wache", -4.5, HOF, 23.5, NACH_SUEDEN),
        new Platz("Wache", 3.5, HOF, 23.5, NACH_SUEDEN),
        new Platz("Wache", -14.5, MAUER, 18.5, 0),
        new Platz("Wache", 13.5, MAUER, 18.5, 0),
        new Platz("Schaf", 12.5, HOF, 29.5, 0),
        new Platz("Schaf", 10.5, HOF, 37.5, 0),
        new Platz("Schaf", 14.5, HOF, 38.5, 0),
        new Platz("Vogel", -10, HIMMEL, 5, 0),
        new Platz("Vogel", 12, HIMMEL + 3, -4, 0),
        new Platz("Vogel", 2, HIMMEL + 6, 24, 0)};

    /** Auf der Schattenburg gibt es nur Wachen, Raben und ein paar Leute, die nicht weggezogen sind. */
    private static final Platz[] SCHATTEN = {
        new Platz("Wache", -4.5, HOF, 23.5, NACH_SUEDEN),
        new Platz("Wache", 3.5, HOF, 23.5, NACH_SUEDEN),
        new Platz("Wache", -14.5, MAUER, 18.5, 0),
        new Platz("Wache", 13.5, MAUER, 18.5, 0),
        new Platz("Dorf_3", -8.5, HOF, 30.5, 0),
        new Platz("Dorf_1", 9.5, HOF, 34.5, 0),
        new Platz("Rabe", -8, HIMMEL, -28, 0),
        new Platz("Rabe", 10, HIMMEL + 2, -12, 0),
        new Platz("Rabe", -4, HIMMEL + 5, 6, 0),
        new Platz("Rabe", 3, HIMMEL + 4, 30, 0)};

    private final Platz[] plaetze;

    private final Map<Platz, Ref<EntityStore>> da = new HashMap<>();

    private float zeit;

    Bewohner(Karte karte) {
        plaetze = karte == Karte.SCHATTEN ? SCHATTEN : BURG;
    }

    /** Die Vögel ziehen in jedem Takt ein Stück weiter um ihren Mittelpunkt. */
    void fliegen(Store<EntityStore> store, float dt) {
        zeit += dt;
        for (var e : da.entrySet()) {
            Platz p = e.getKey();
            if (!p.rolle.equals("Vogel") && !p.rolle.equals("Rabe") || !e.getValue().isValid()) continue;
            double winkel = p.z + zeit * VOGELTEMPO / KREIS;
            var ort = store.getComponent(e.getValue(), TransformComponent.getComponentType());
            ort.setPosition(new Vector3d(p.x + KREIS * Math.sin(winkel), p.y + Math.sin(zeit * 0.7 + p.x), p.z + KREIS * Math.cos(winkel)));
            // Blick in Flugrichtung: Bei Winkel 0 geht es nach Osten.
            var blick = new Rotation3f(0, (float) (winkel - Math.PI / 2), 0);
            ort.setRotation(blick);
            var kopf = store.getComponent(e.getValue(), HeadRotation.getComponentType());
            if (kopf != null) kopf.setRotation(blick);
        }
    }

    void pruefen(Store<EntityStore> store) {
        for (Platz p : plaetze) {
            var ref = da.get(p);
            if (ref != null && ref.isValid()) continue;
            var neu = NPCPlugin.get().spawnNPC(store, "HB_TD_Deko_" + p.rolle, null, new Vector3d(p.x, p.y, p.z), new Rotation3f(0, p.blick, 0));
            if (neu != null) da.put(p, neu.first());
        }
    }

    Collection<Ref<EntityStore>> alle() {
        return da.values();
    }
}
