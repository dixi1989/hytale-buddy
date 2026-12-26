package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.SystemGroup;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageEventSystem;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageModule;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Die Raketen des Raketenautos tun dem eigenen Fahrer und seinem Auto nichts, auch wenn sie direkt davor explodieren. */
final class EigeneRaketen extends DamageEventSystem {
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
        if (geschoss == null || !RaketenSystem.RAKETE.equals(geschoss.getModel().getModelAssetId())) return;
        var ziel = chunk.getReferenceTo(index);
        if (!ziel.equals(quelle.getRef())) {
            var schuetze = store.getComponent(quelle.getRef(), Player.getComponentType());
            var sitz = schuetze == null ? null : Sitz.von(schuetze, store);
            if (sitz == null || !ziel.equals(sitz.fahrzeug())) return;
        }
        schaden.setCancelled(true);
    }
}
