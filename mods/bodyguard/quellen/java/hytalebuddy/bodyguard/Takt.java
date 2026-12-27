package hytalebuddy.bodyguard;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.system.DelayedSystem;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Ruft zehnmal je Sekunde alle Bodyguards dieser Welt auf. */
class Takt extends DelayedSystem<EntityStore> {
    Takt() {
        super(0.1f);
    }

    @Override
    public void delayedTick(float dt, int system, Store<EntityStore> store) {
        var welt = store.getExternalData().getWorld();
        // Erst nach dem laufenden Durchgang, denn während eines Systems darf die Welt nicht verändert werden.
        if (Wache.gibtEs()) welt.execute(() -> Wache.takt(welt, dt));
    }
}
