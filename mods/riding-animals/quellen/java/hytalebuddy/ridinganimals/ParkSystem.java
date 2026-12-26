package hytalebuddy.ridinganimals;

import com.hypixel.hytale.builtin.mounts.NPCMountComponent;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.modules.entity.component.Interactable;
import com.hypixel.hytale.server.core.modules.interaction.Interactions;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.npc.components.NPCComponent;

/** Macht jedes wartende Tier benutzbar, für jeden Spieler und in jedem Spielmodus. Nach jedem Absteigen setzt das Spiel die Werte zurück, darum in jedem Takt. */
final class ParkSystem extends EntityTickingSystem<EntityStore> {
    /** Datei Server/Item/RootInteractions/HytaleBuddy/Root_HB_Tier_Aufsteigen.json */
    private static final String AUFSTEIGEN = "Root_HB_Tier_Aufsteigen";

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(NPCComponent.getComponentType(), Interactions.getComponentType(), Query.not(NPCMountComponent.getComponentType()));
    }

    @Override
    public boolean isParallel(int archetypeChunkSize, int taskCount) {
        return false;
    }

    @Override
    public void tick(float dt, int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        String name = chunk.getComponent(index, NPCComponent.getComponentType()).getRoleName();
        if (!RidingAnimals.TIERE.contains(name)) return;
        var aktionen = chunk.getComponent(index, Interactions.getComponentType());
        if (!AUFSTEIGEN.equals(aktionen.getInteractionId(InteractionType.Use))) {
            aktionen.setInteractionId(InteractionType.Use, AUFSTEIGEN);
            aktionen.setInteractionHint("server.interactionHints." + name);
        }
        if (chunk.getComponent(index, Interactable.getComponentType()) == null) buffer.ensureComponent(chunk.getReferenceTo(index), Interactable.getComponentType());
    }
}
