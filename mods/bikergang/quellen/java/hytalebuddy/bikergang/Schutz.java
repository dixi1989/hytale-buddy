package hytalebuddy.bikergang;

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

/** In dieser Welt stirbt niemand und niemand verliert seine Sachen: Nach dem letzten Treffer steht man geheilt im Außenposten. */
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
        PlayerRef spieler = chunk.getComponent(index, PlayerRef.getComponentType());
        if (schaden.isCancelled() || spieler == null || !Spiel.istCanyon(welt)) return;
        // Spieler sind ein Team und tun sich mit ihren Schwertern nichts.
        if (schaden.getSource() instanceof Damage.EntitySource quelle && quelle.getRef().isValid()
                && puffer.getComponent(quelle.getRef(), PlayerRef.getComponentType()) != null) {
            schaden.setCancelled(true);
            return;
        }
        var leben = chunk.getComponent(index, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth());
        if (leben != null && leben.get() - Math.round(schaden.getAmount()) <= leben.getMin()) {
            schaden.setCancelled(true);
            welt.execute(() -> Spiel.von(welt).besiegt(spieler));
        }
    }
}
