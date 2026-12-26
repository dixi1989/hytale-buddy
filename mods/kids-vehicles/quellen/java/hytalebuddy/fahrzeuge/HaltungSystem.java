package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.builtin.mounts.NPCMountComponent;
import com.hypixel.hytale.component.ArchetypeChunk;
import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.component.query.Query;
import com.hypixel.hytale.component.system.tick.EntityTickingSystem;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.modules.entity.tracker.NetworkId;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Schaut in jedem Takt, worauf ein Spieler sitzt, und spielt die passende Haltung ab, zum Beispiel "Motorcycle_Fahren".
 * Gesendet wird nur, wenn sich die Haltung ändert. Auf Sportwagen und Traktor passt die normale Reithaltung des Spiels.
 */
final class HaltungSystem extends EntityTickingSystem<EntityStore> {
    /** Datei Server/Item/Animations/HytaleBuddy_Fahrer.json */
    private static final String HALTUNGEN = "HytaleBuddy_Fahrer";
    /** So heißen die NPC-Rollen der Fahrzeuge mit eigener Haltung. */
    private static final Set<String> MIT_HALTUNG = Set.of("Motorcycle", "EScooter");
    /** Kurz nach dem Aufsteigen kommt die Haltung noch einmal, falls das Spiel sie beim Aufsteigen verworfen hat. */
    private static final float NOCHMAL = .5f;

    private static final class Fahrt {
        String haltung = "";
        float seit;
        boolean wiederholt;
    }

    private final Map<UUID, Fahrt> fahrten = new ConcurrentHashMap<>();

    @Override
    public Query<EntityStore> getQuery() {
        return Query.and(Player.getComponentType(), PlayerRef.getComponentType(), NetworkId.getComponentType());
    }

    @Override
    public boolean isParallel(int archetypeChunkSize, int taskCount) {
        return false;
    }

    @Override
    public void tick(float dt, int index, ArchetypeChunk<EntityStore> chunk, Store<EntityStore> store, CommandBuffer<EntityStore> buffer) {
        var ref = chunk.getReferenceTo(index);
        var id = chunk.getComponent(index, PlayerRef.getComponentType()).getUuid();
        String haltung = haltung(chunk.getComponent(index, Player.getComponentType()).getMountEntityId(), store);
        if (haltung == null) {
            if (fahrten.remove(id) != null) AnimationUtils.stopAnimation(ref, AnimationSlot.Action, true, buffer);
            return;
        }
        var fahrt = fahrten.computeIfAbsent(id, k -> new Fahrt());
        fahrt.seit += dt;
        boolean nochmal = !fahrt.wiederholt && fahrt.seit >= NOCHMAL;
        if (nochmal) fahrt.wiederholt = true;
        if (!nochmal && haltung.equals(fahrt.haltung)) return;
        fahrt.haltung = haltung;
        AnimationUtils.playAnimation(ref, AnimationSlot.Action, HALTUNGEN, haltung, true, buffer);
    }

    /** Name der Haltung, oder null, wenn der Spieler auf keinem Fahrzeug mit eigener Haltung sitzt. */
    private static String haltung(int fahrzeugNr, Store<EntityStore> store) {
        if (fahrzeugNr == 0) return null;
        var fahrzeug = store.getExternalData().getRefFromNetworkId(fahrzeugNr);
        if (fahrzeug == null || !fahrzeug.isValid()) return null;
        // Solange jemand fährt, hat das Fahrzeug eine leere Rolle. Welches es ist, steht in dieser Komponente.
        var sitz = store.getComponent(fahrzeug, NPCMountComponent.getComponentType());
        if (sitz == null || sitz.getOriginalRoleName() == null || !MIT_HALTUNG.contains(sitz.getOriginalRoleName())) return null;
        var bewegung = store.getComponent(fahrzeug, MovementStatesComponent.getComponentType());
        var zustand = bewegung == null ? null : bewegung.getMovementStates();
        String art = zustand == null ? "Stand" : zustand.sprinting ? "Vollgas" : zustand.running || zustand.walking ? "Fahren" : "Stand";
        return sitz.getOriginalRoleName() + "_" + art;
    }
}
