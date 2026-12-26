package hytalebuddy.drone;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.ComponentType;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Räumt Figuren weg, deren Spieler nicht mehr fliegt, zum Beispiel weil er das Spiel verlassen oder die Welt gewechselt hat. */
final class PilotSystem extends EntityTickingSystem<EntityStore> {
    private final ComponentType<EntityStore, Pilot> pilot;
    private final DrohnenSystem drohnen;

    PilotSystem(ComponentType<EntityStore, Pilot> pilot, DrohnenSystem drohnen) {
        this.pilot = pilot;
        this.drohnen = drohnen;
    }

    @Override
    public Query<EntityStore> getQuery() {
        return pilot;
    }

    @Override
    public boolean isParallel(int archetypeChunkSize, int taskCount) {
        return false;
    }

    @Override
    public void tick(float dt, int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var ref = chunk.getReferenceTo(index);
        if (!drohnen.gehoert(ref, chunk.getComponent(index, pilot).spieler)) {
            buffer.tryRemoveEntity(ref, RemoveReason.REMOVE);
        }
    }
}
