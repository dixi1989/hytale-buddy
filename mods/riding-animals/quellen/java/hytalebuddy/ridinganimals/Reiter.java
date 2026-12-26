package hytalebuddy.ridinganimals;

import com.hypixel.hytale.component.Component;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.List;

/** Kennzeichnet die Figur, die auf dem Drachen sitzt und aussieht wie der Spieler. Sie wird nie gespeichert. */
final class Reiter implements Component<EntityStore> {
    /** Der Spieler, der gerade der Drache ist. */
    final Ref<EntityStore> drache;
    /** Die Rüstung, die der Spieler trug, als die Figur entstand. */
    final List<String> ruestung;
    /** Sekunden, bis die Haltung wieder gesendet wird. */
    float haltung;

    Reiter() {
        this(null, List.of());
    }

    Reiter(Ref<EntityStore> drache, List<String> ruestung) {
        this.drache = drache;
        this.ruestung = ruestung;
    }

    @Override
    public Reiter clone() {
        return new Reiter(drache, ruestung);
    }
}
