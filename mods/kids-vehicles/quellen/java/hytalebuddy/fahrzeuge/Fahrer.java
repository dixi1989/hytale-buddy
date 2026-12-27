package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.component.Component;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.List;

/** Kennzeichnet die Figur, die im Raketenauto oder auf dem BMX-Rad sitzt und aussieht wie der Spieler. Sie wird nie gespeichert. */
final class Fahrer implements Component<EntityStore> {
    final Selbstfahrer art;
    /** Der Spieler, der gerade das Fahrzeug ist. */
    final Ref<EntityStore> auto;
    /** Die Rüstung, die der Spieler trug, als die Figur entstand. */
    final List<String> ruestung;
    /** Sekunden, bis die Haltung wieder gesendet wird. */
    float haltung;

    Fahrer() {
        this(null, null, List.of());
    }

    Fahrer(Selbstfahrer art, Ref<EntityStore> auto, List<String> ruestung) {
        this.art = art;
        this.auto = auto;
        this.ruestung = ruestung;
    }

    @Override
    public Fahrer clone() {
        return new Fahrer(art, auto, ruestung);
    }
}
