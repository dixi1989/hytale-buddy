package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.system.DelayedSystem;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Ruft zehnmal je Sekunde den Spielablauf auf. In anderen Welten räumt er nur die Anzeige weg und zeigt die Gegenstände wieder. */
class Takt extends DelayedSystem<EntityStore> {
    Takt() {
        super(0.1f);
    }

    @Override
    public void delayedTick(float dt, int system, Store<EntityStore> store) {
        var welt = store.getExternalData().getWorld();
        if (Spiel.istBurg(welt)) {
            // Erst nach dem laufenden Durchgang, denn während eines Systems darf die Welt nicht verändert werden.
            welt.execute(() -> Spiel.von(welt).takt(dt));
        } else {
            Anzeige.entfernen(welt, store);
            for (var p : welt.getPlayerRefs()) {
                if (!Gepaeck.istVersteckt(p.getUuid())) continue;
                welt.execute(() -> {
                    var ref = p.getReference();
                    if (ref != null && ref.isValid() && ref.getStore() == store) Gepaeck.zeigen(p, store);
                });
            }
        }
    }
}
