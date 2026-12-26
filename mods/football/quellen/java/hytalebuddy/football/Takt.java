package hytalebuddy.football;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.system.tick.TickingSystem;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Ruft in jedem Takt der Welt das Spiel auf. In anderen Welten räumt er nur Anzeige und Schuhe weg. */
class Takt extends TickingSystem<EntityStore> {
    /** So oft wird in anderen Welten nachgesehen, in Takten. */
    private static final int SELTEN = 30;

    @Override
    public void tick(float dt, int system, Store<EntityStore> store) {
        var welt = store.getExternalData().getWorld();
        // Erst nach dem laufenden Durchgang, denn während eines Systems darf die Welt nicht verändert werden.
        if (Spiel.istStadion(welt)) {
            welt.execute(() -> Spiel.von(welt).takt(Math.min(dt, 0.1f)));
        } else if (welt.getTick() % SELTEN == 0 && welt.getPlayerCount() > 0) {
            welt.execute(() -> {
                for (var p : welt.getPlayerRefs()) {
                    var ref = p.getReference();
                    if (ref == null || !ref.isValid() || ref.getStore() != store) continue;
                    Anzeige.entfernen(p, store);
                    Schuhe.wegnehmen(ref, store);
                }
            });
        }
    }
}
