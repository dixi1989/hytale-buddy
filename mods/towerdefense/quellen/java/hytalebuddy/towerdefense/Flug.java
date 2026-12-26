package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.system.tick.TickingSystem;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Bewegt fliegende Gegner und Vögel in jedem Takt der Welt, damit es flüssig aussieht. */
class Flug extends TickingSystem<EntityStore> {
    @Override
    public void tick(float dt, int system, Store<EntityStore> store) {
        var welt = store.getExternalData().getWorld();
        if (Spiel.istBurg(welt)) Spiel.von(welt).fliegen(store, dt);
    }
}
