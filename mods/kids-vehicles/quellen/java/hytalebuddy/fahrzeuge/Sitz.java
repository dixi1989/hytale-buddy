package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.builtin.mounts.NPCMountComponent;
import com.hypixel.hytale.component.ComponentAccessor;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Das Fahrzeug, das ein Spieler gerade fährt. Der Name ist die NPC-Rolle, zum Beispiel "Sportwagen". */
record Sitz(Ref<EntityStore> fahrzeug, String name) {
    /** Worauf der Spieler sitzt, oder null, wenn er zu Fuß ist. Das kann auch ein Pferd sein. */
    static Sitz von(Player spieler, ComponentAccessor<EntityStore> welt) {
        int nr = spieler.getMountEntityId();
        if (nr == 0) return null;
        var fahrzeug = welt.getExternalData().getRefFromNetworkId(nr);
        if (fahrzeug == null || !fahrzeug.isValid()) return null;
        // Solange jemand fährt, hat das Fahrzeug eine leere Rolle. Welches es ist, steht in dieser Komponente.
        var sitz = welt.getComponent(fahrzeug, NPCMountComponent.getComponentType());
        return sitz == null || sitz.getOriginalRoleName() == null ? null : new Sitz(fahrzeug, sitz.getOriginalRoleName());
    }
}
