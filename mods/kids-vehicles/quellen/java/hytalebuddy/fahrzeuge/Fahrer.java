package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.component.Component;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.List;

/** Kennzeichnet die Figur, die im Raketenauto sitzt und aussieht wie der Spieler. Sie wird nie gespeichert. */
final class Fahrer implements Component<EntityStore> {
    /** Der Spieler, der gerade das Auto ist. */
    final Ref<EntityStore> auto;
    /** Die Rüstung, die der Spieler trug, als die Figur entstand. */
    final List<String> ruestung;
    /** Sekunden, bis die Haltung wieder gesendet wird. */
    float haltung;

    Fahrer() {
        this(null, List.of());
    }

    Fahrer(Ref<EntityStore> auto, List<String> ruestung) {
        this.auto = auto;
        this.ruestung = ruestung;
    }

    @Override
    public Fahrer clone() {
        return new Fahrer(auto, ruestung);
    }
}
