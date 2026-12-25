package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.packets.interface_.HudComponent;
import com.hypixel.hytale.protocol.packets.inventory.SetActiveSlot;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.InventoryUtils;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.inventory.container.ItemContainer;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Lenkt in der Burg nichts ab: Die Leiste unten verschwindet und die Hand ist leer.
 * Alle Gegenstände bleiben dabei im Inventar des Spielers, es wird nichts weggenommen und nichts zwischengelagert.
 */
final class Gepaeck {
    private static final HudComponent[] ABLENKUNG = {
        HudComponent.Hotbar, HudComponent.UtilitySlotSelector, HudComponent.AmmoIndicator, HudComponent.Abilities,
        HudComponent.Health, HudComponent.Stamina, HudComponent.Mana, HudComponent.Oxygen, HudComponent.StatusIcons, HudComponent.ObjectivePanel};
    private static final int LEISTE = InventoryComponent.HOTBAR_SECTION_ID;
    private static final int TASCHE = InventoryComponent.STORAGE_SECTION_ID;

    /** Was beim Ankommen in der Hand war. platz ist -1, wenn nichts umgeräumt werden musste. */
    private record Vorher(byte fach, short platz, ItemStack ding) {}

    private static final Map<UUID, Vorher> VORHER = new ConcurrentHashMap<>();

    private Gepaeck() {}

    /** Läuft in der Burg zehnmal je Sekunde. Holt ein Spieler mit Mausrad oder Zahlentaste etwas in die Hand, ist sie gleich wieder leer. */
    static void verstecken(PlayerRef spieler, Store<EntityStore> store) {
        var ref = spieler.getReference();
        Player figur = store.getComponent(ref, Player.getComponentType());
        if (figur == null) return;
        var hud = figur.getHudManager();
        if (hud.getVisibleHudComponents().contains(HudComponent.Hotbar)) hud.hideHudComponents(spieler, ABLENKUNG);
        ItemContainer leiste = InventoryUtils.getSectionById(ref, LEISTE, store);
        if (leiste == null) return;
        byte jetzt = InventoryUtils.getActiveSlot(ref, LEISTE, store);
        if (jetzt >= 0 && leer(leiste, jetzt)) {
            VORHER.putIfAbsent(spieler.getUuid(), new Vorher(jetzt, (short) -1, null));
            return;
        }
        for (byte i = 0; i < leiste.getCapacity(); i++) {
            if (!leer(leiste, i)) continue;
            VORHER.putIfAbsent(spieler.getUuid(), new Vorher(jetzt, (short) -1, null));
            waehlen(spieler, ref, i, store);
            return;
        }
        if (VORHER.get(spieler.getUuid()) instanceof Vorher v && v.platz >= 0) return;
        // Leiste voll: Das Ding in der Hand rutscht so lange in ein freies Fach der eigenen Tasche. Ist auch die voll, bleibt es in der Hand.
        ItemContainer tasche = InventoryUtils.getSectionById(ref, TASCHE, store);
        for (short i = 0; tasche != null && jetzt >= 0 && i < tasche.getCapacity(); i++) {
            if (!leer(tasche, i)) continue;
            ItemStack ding = leiste.getItemStack(jetzt);
            InventoryUtils.moveItem(ref, LEISTE, jetzt, ding.getQuantity(), TASCHE, i, store);
            VORHER.put(spieler.getUuid(), new Vorher(jetzt, i, ding));
            return;
        }
        VORHER.putIfAbsent(spieler.getUuid(), new Vorher(jetzt, (short) -1, null));
    }

    /** Wieder in einer anderen Welt: alles wie vorher. */
    static void zeigen(PlayerRef spieler, Store<EntityStore> store) {
        Vorher v = VORHER.remove(spieler.getUuid());
        if (v == null) return;
        var ref = spieler.getReference();
        Player figur = store.getComponent(ref, Player.getComponentType());
        if (figur != null) figur.getHudManager().showHudComponents(spieler, ABLENKUNG);
        ItemContainer leiste = InventoryUtils.getSectionById(ref, LEISTE, store);
        ItemContainer tasche = InventoryUtils.getSectionById(ref, TASCHE, store);
        if (v.platz >= 0 && leiste != null && tasche != null && leer(leiste, v.fach) && v.ding.equals(tasche.getItemStack(v.platz))) {
            InventoryUtils.moveItem(ref, TASCHE, v.platz, v.ding.getQuantity(), LEISTE, v.fach, store);
        }
        if (v.fach >= 0 && InventoryUtils.getActiveSlot(ref, LEISTE, store) != v.fach) waehlen(spieler, ref, v.fach, store);
    }

    static boolean istVersteckt(UUID spieler) {
        return VORHER.containsKey(spieler);
    }

    private static boolean leer(ItemContainer fach, int nummer) {
        return ItemStack.isEmpty(fach.getItemStack((short) nummer));
    }

    private static void waehlen(PlayerRef spieler, Ref<EntityStore> ref, byte fach, Store<EntityStore> store) {
        store.getComponent(ref, InventoryComponent.Hotbar.getComponentType()).setActiveSlot(fach, ref, store);
        spieler.getPacketHandler().writeNoCache(new SetActiveSlot(LEISTE, fach));
    }
}
