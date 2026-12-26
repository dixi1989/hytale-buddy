package hytalebuddy.bikergang;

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
import java.util.Locale;

/** Macht jedes abgestellte Motorrad der Gang benutzbar, für jeden Spieler und in jedem Spielmodus. Nach jedem Aussteigen setzt das Spiel die Werte zurück, darum in jedem Takt. */
final class RadPark extends EntityTickingSystem<EntityStore> {
    /** Datei Server/Item/RootInteractions/HytaleBuddy/Biker/Root_HB_GangBike_Einsteigen.json */
    private static final String EINSTEIGEN = "Root_HB_GangBike_Einsteigen";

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
        if (!Rad.istRad(name)) return;
        var aktionen = chunk.getComponent(index, Interactions.getComponentType());
        if (!EINSTEIGEN.equals(aktionen.getInteractionId(InteractionType.Use))) {
            aktionen.setInteractionId(InteractionType.Use, EINSTEIGEN);
            aktionen.setInteractionHint("server.interactionHints." + name.toLowerCase(Locale.ROOT));
        }
        if (chunk.getComponent(index, Interactable.getComponentType()) == null) buffer.ensureComponent(chunk.getReferenceTo(index), Interactable.getComponentType());
    }
}
