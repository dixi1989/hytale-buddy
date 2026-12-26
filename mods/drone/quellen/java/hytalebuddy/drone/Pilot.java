package hytalebuddy.drone;

import com.hypixel.hytale.component.Component;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.UUID;

/** Kennzeichnet die Figur, die am Startplatz steht, solange der Spieler die Drohne fliegt. Sie wird nie gespeichert. */
final class Pilot implements Component<EntityStore> {
    /** Der Spieler, zu dem die Figur gehört. */
    final UUID spieler;

    Pilot() {
        this(null);
    }

    Pilot(UUID spieler) {
        this.spieler = spieler;
    }

    @Override
    public Pilot clone() {
        return new Pilot(spieler);
    }
}
