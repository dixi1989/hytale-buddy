package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.SystemGroup;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageEventSystem;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageModule;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Die Raketen des Raketenautos tun dem eigenen Fahrer nichts, auch wenn sie direkt davor explodieren. */
final class EigeneRaketen extends DamageEventSystem {
    /** Server/Models/Projectiles/HytaleBuddy/RocketCar_Rakete.json */
    private static final String RAKETE = "RocketCar_Rakete";

    @Override
    public Query<EntityStore> getQuery() {
        return EntityStatMap.getComponentType();
    }

    @Override
    public SystemGroup<EntityStore> getGroup() {
        return DamageModule.get().getFilterDamageGroup();
    }

    @Override
    public void handle(int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer, Damage schaden) {
        if (!(schaden.getSource() instanceof Damage.ProjectileSource quelle) || !quelle.getRef().isValid() || !quelle.getProjectile().isValid()) return;
        var geschoss = store.getComponent(quelle.getProjectile(), ModelComponent.getComponentType());
        if (geschoss == null || !RAKETE.equals(geschoss.getModel().getModelAssetId())) return;
        if (chunk.getReferenceTo(index).equals(quelle.getRef())) schaden.setCancelled(true);
    }
}
