package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.dependency.Dependency;
import com.hypixel.hytale.component.dependency.Order;
import com.hypixel.hytale.component.dependency.SystemDependency;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageEventSystem;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageSystems;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Set;

/** Schaden machen hier nur die Figuren an den Gegnern. Spieler verletzen sich nicht und besiegen die Gegner auch nicht selbst. */
class Schutz extends DamageEventSystem {
    @Override
    public Query<EntityStore> getQuery() {
        return EntityStatMap.getComponentType();
    }

    @Override
    public Set<Dependency<EntityStore>> getDependencies() {
        return Set.of(new SystemDependency<>(Order.BEFORE, DamageSystems.ApplyDamage.class));
    }

    @Override
    public void handle(int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> puffer, Damage schaden) {
        if (schaden.isCancelled() || !Spiel.istBurg(store.getExternalData().getWorld())) return;
        boolean vonFigur = schaden.getSource() instanceof Damage.EntitySource quelle && quelle.getRef().isValid() && Spiel.istFigur(quelle.getRef(), puffer);
        if (!vonFigur || !Spiel.istGegner(chunk.getReferenceTo(index), puffer)) schaden.setCancelled(true);
    }
}
