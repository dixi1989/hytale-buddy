package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.CancellableEcsEvent;
import com.hypixel.hytale.component.system.EntityEventSystem;
import com.hypixel.hytale.server.core.event.events.ecs.BreakBlockEvent;
import com.hypixel.hytale.server.core.event.events.ecs.PlaceBlockEvent;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** In der Welt der Burg setzt und zerstört niemand Blöcke, sonst ließe sich der Weg der Gegner einfach zumauern. */
abstract class KeinBau<E extends CancellableEcsEvent> extends EntityEventSystem<EntityStore, E> {
    private KeinBau(Class<E> art) {
        super(art);
    }

    @Override
    public Query<EntityStore> getQuery() {
        return PlayerRef.getComponentType();
    }

    @Override
    public void handle(int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> puffer, E ereignis) {
        if (Spiel.istBurg(store.getExternalData().getWorld())) ereignis.setCancelled(true);
    }

    static final class Setzen extends KeinBau<PlaceBlockEvent> {
        Setzen() {
            super(PlaceBlockEvent.class);
        }
    }

    static final class Abbauen extends KeinBau<BreakBlockEvent> {
        Abbauen() {
            super(BreakBlockEvent.class);
        }
    }
}
