package hytalebuddy.bikergang;

import com.hypixel.hytale.builtin.mounts.NPCMountComponent;
import com.hypixel.hytale.component.ComponentAccessor;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Das Motorrad eines besiegten Bikers, das ein Spieler gerade fährt. Der Name ist die NPC-Rolle, zum Beispiel "HB_GangBike_Scout". */
record Rad(Ref<EntityStore> fahrzeug, String name) {
    /** So beginnen die Namen aller Motorräder der Gang. Aussehen, Tempo und Klang stehen in quellen/gangrad.py. */
    static final String ROLLE = "HB_GangBike_";

    /** Das Motorrad, auf dem der Spieler sitzt, oder null, wenn er zu Fuß ist oder auf etwas anderem sitzt. */
    static Rad von(Player spieler, ComponentAccessor<EntityStore> welt) {
        int nr = spieler.getMountEntityId();
        if (nr == 0) return null;
        var fahrzeug = welt.getExternalData().getRefFromNetworkId(nr);
        if (fahrzeug == null || !fahrzeug.isValid()) return null;
        // Solange jemand fährt, hat das Fahrzeug eine leere Rolle. Welches es ist, steht in dieser Komponente.
        var sitz = welt.getComponent(fahrzeug, NPCMountComponent.getComponentType());
        return sitz == null || !istRad(sitz.getOriginalRoleName()) ? null : new Rad(fahrzeug, sitz.getOriginalRoleName());
    }

    static boolean istRad(String rolle) {
        return rolle != null && rolle.startsWith(ROLLE);
    }
}
