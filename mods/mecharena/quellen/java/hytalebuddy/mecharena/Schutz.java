package hytalebuddy.mecharena;

import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.dependency.Dependency;
import com.hypixel.hytale.component.dependency.Order;
import com.hypixel.hytale.component.dependency.SystemDependency;
import com.hypixel.hytale.component.dependency.SystemGroupDependency;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageEventSystem;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageModule;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageSystems;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.modules.entitystats.asset.DefaultEntityStatTypes;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Set;

/**
 * In der Arena stirbt niemand und niemand verliert seine Sachen: Der letzte Treffer beendet stattdessen die Welle.
 * Außerdem tun sich die Roboter gegenseitig nichts.
 */
class Schutz extends DamageEventSystem {
    @Override
    public Query<EntityStore> getQuery() {
        return EntityStatMap.getComponentType();
    }

    /** Ganz zuletzt, wenn Rüstung und Mech den Schaden schon verringert haben, aber bevor er abgezogen wird. */
    @Override
    public Set<Dependency<EntityStore>> getDependencies() {
        return Set.of(new SystemGroupDependency<>(Order.AFTER, DamageModule.get().getFilterDamageGroup()),
                new SystemDependency<>(Order.BEFORE, DamageSystems.ApplyDamage.class));
    }

    @Override
    public void handle(int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> puffer, Damage schaden) {
        var welt = store.getExternalData().getWorld();
        if (schaden.isCancelled() || !Runde.istArena(welt)) return;
        var ziel = chunk.getReferenceTo(index);
        PlayerRef spieler = chunk.getComponent(index, PlayerRef.getComponentType());
        if (spieler == null) {
            if (Runde.istRoboter(ziel, puffer) && schaden.getSource() instanceof Damage.EntitySource quelle
                    && quelle.getRef().isValid() && Runde.istRoboter(quelle.getRef(), puffer)) schaden.setCancelled(true);
            return;
        }
        var runde = Runde.von(welt);
        var leben = chunk.getComponent(index, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth());
        if (runde.istRaus(spieler)) {
            schaden.setCancelled(true);
        } else if (leben != null && leben.get() - Math.round(schaden.getAmount()) <= leben.getMin()) {
            schaden.setCancelled(true);
            welt.execute(() -> runde.besiegt(spieler));
        }
    }
}
