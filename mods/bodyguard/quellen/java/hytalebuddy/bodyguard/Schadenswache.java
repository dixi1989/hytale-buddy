package hytalebuddy.bodyguard;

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
import com.hypixel.hytale.server.npc.components.NPCComponent;
import java.util.Set;

/** Merkt sich, wer einen Spieler oder einen Bodyguard verletzt, und sorgt dafür, dass ein Bodyguard nie stirbt. */
class Schadenswache extends DamageEventSystem {
    @Override
    public Query<EntityStore> getQuery() {
        return EntityStatMap.getComponentType();
    }

    /** Nach Rüstung und allen Abzügen, aber bevor der Schaden wirkt. */
    @Override
    public Set<Dependency<EntityStore>> getDependencies() {
        return Set.of(new SystemGroupDependency<>(Order.AFTER, DamageModule.get().getFilterDamageGroup()),
                new SystemDependency<>(Order.BEFORE, DamageSystems.ApplyDamage.class));
    }

    @Override
    public void handle(int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> puffer, Damage schaden) {
        if (schaden.isCancelled() || !Wache.gibtEs()) return;
        var npc = chunk.getComponent(index, NPCComponent.getComponentType());
        boolean waechter = npc != null && Wache.ROLLE.equals(npc.getRoleName());
        if (!waechter && chunk.getComponent(index, PlayerRef.getComponentType()) == null) return;

        var taeter = schaden.getSource() instanceof Damage.EntitySource quelle && quelle.getRef() != null && quelle.getRef().isValid() ? quelle.getRef() : null;
        var taeterNpc = taeter == null ? null : puffer.getComponent(taeter, NPCComponent.getComponentType());
        boolean feind = taeterNpc != null && !Wache.ROLLE.equals(taeterNpc.getRoleName());
        if (feind) Wache.merkeFeind(taeter);
        if (!waechter) return;

        var wache = Wache.von(chunk.getReferenceTo(index));
        // Spieler, Stürze, Feuer und Wasser schaden ihm nicht, nur Monster.
        if (!feind || wache == null || wache.ruht()) {
            schaden.setCancelled(true);
            return;
        }
        var leben = chunk.getComponent(index, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth());
        wache.getroffen();
        if (leben.get() - Math.round(schaden.getAmount()) <= leben.getMin()) {
            schaden.setCancelled(true);
            wache.erschoepft();
        }
    }
}
