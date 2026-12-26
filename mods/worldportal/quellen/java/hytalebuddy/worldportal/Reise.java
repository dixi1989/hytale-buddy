package hytalebuddy.worldportal;

import com.hypixel.hytale.builtin.instances.InstancesPlugin;
import com.hypixel.hytale.builtin.instances.config.InstanceEntityConfig;
import com.hypixel.hytale.builtin.instances.config.InstanceWorldConfig;
import com.hypixel.hytale.builtin.instances.config.WorldReturnPoint;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.math.vector.Transform;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.entity.teleport.PendingTeleport;
import com.hypixel.hytale.server.core.modules.entity.teleport.Teleport;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Bringt den Spieler in dieselbe Welt wie die Fahrkarte. Beim ersten Mal wird die Welt dafür angelegt. */
final class Reise {
    private Reise() {}

    static void starten(Ref<EntityStore> ref, Store<EntityStore> store, Welten.Welt ziel) {
        if (!ref.isValid()) return;
        Player spieler = store.getComponent(ref, Player.getComponentType());
        var ort = store.getComponent(ref, TransformComponent.getComponentType());
        var teile = store.getArchetype(ref);
        if (spieler == null || spieler.isWaitingForClientReady() || ort == null || teile.contains(DeathComponent.getComponentType())
                || teile.contains(Teleport.getComponentType()) || teile.contains(PendingTeleport.getComponentType())) return;
        World hier = store.getExternalData().getWorld();
        World dort = Universe.get().getWorld(ziel.schluessel());
        if (hier == dort) return;
        var merker = store.ensureAndGetComponent(ref, InstanceEntityConfig.getComponentType());
        var rueckweg = rueckweg(hier, ort, merker);
        if (dort != null) {
            InstancesPlugin.teleportPlayerToInstance(ref, store, dort, null);
        } else {
            World zuhause = Universe.get().getWorld(rueckweg.getWorld());
            var neu = InstancesPlugin.get().spawnInstance(ziel.id(), ziel.schluessel(), zuhause, rueckweg.getReturnPoint());
            InstancesPlugin.teleportPlayerToLoadingInstance(ref, store, neu, null);
        }
        merker.setReturnPointOverride(rueckweg);
    }

    /**
     * Das blaue Tor bringt den Spieler dorthin zurück, wo er jetzt steht. Steht das Portal selbst in einer anderen Welt,
     * zum Beispiel an der Rennstrecke, führt der Rückweg trotzdem gleich nach Hause.
     */
    private static WorldReturnPoint rueckweg(World hier, TransformComponent ort, InstanceEntityConfig merker) {
        var bisher = merker.getReturnPoint();
        if (InstanceWorldConfig.get(hier.getWorldConfig()) != null && bisher != null && Universe.get().getWorld(bisher.getWorld()) != null) return bisher.clone();
        var platz = new Transform(ort.getTransform());
        platz.setRotation(Rotation3f.NaN);
        return new WorldReturnPoint(hier.getWorldConfig().getUuid(), platz, false, null, null);
    }
}
