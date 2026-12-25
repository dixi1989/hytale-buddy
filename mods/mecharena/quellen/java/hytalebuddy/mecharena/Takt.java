package hytalebuddy.mecharena;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.system.DelayedSystem;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Ruft zweimal je Sekunde den Spielablauf auf. */
class Takt extends DelayedSystem<EntityStore> {
    Takt() {
        super(0.5f);
    }

    @Override
    public void delayedTick(float dt, int system, Store<EntityStore> store) {
        var welt = store.getExternalData().getWorld();
        // Erst nach dem laufenden Durchgang, denn während eines Systems darf die Welt nicht verändert werden.
        if (Runde.istArena(welt)) welt.execute(() -> Runde.von(welt).takt(dt));
    }
}
