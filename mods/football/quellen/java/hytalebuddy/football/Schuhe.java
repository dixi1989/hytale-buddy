package hytalebuddy.football;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.packets.inventory.SetActiveSlot;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.InventoryUtils;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.inventory.container.ItemContainer;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;

/** Die Fußballschuhe: Wer sie in der Hand hat, kann schießen und dribbeln. Es gibt sie nur im Stadion. */
final class Schuhe {
    private static final String ID = "HB_Football_Boots";
    private static final int LEISTE = InventoryComponent.HOTBAR_SECTION_ID;
    private static final int TASCHE = InventoryComponent.STORAGE_SECTION_ID;

    private Schuhe() {}

    static boolean inDerHand(Ref<EntityStore> ref, Store<EntityStore> store) {
        return istSchuh(InventoryComponent.getItemInHand(store, ref));
    }

    static boolean dabei(Ref<EntityStore> ref, Store<EntityStore> store) {
        return InventoryComponent.getCombined(store, ref, InventoryComponent.HOTBAR_FIRST).countItemStacks(Schuhe::istSchuh) > 0;
    }

    /** Legt die Schuhe in die Leiste und nimmt sie in die Hand. false: Leiste und Tasche sind voll. */
    static boolean geben(PlayerRef spieler, Store<EntityStore> store) {
        var ref = spieler.getReference();
        ItemContainer leiste = InventoryUtils.getSectionById(ref, LEISTE, store);
        if (leiste == null) return false;
        for (byte i = 0; i < leiste.getCapacity(); i++) {
            if (istSchuh(leiste.getItemStack(i))) {
                waehlen(spieler, i, store);
                return true;
            }
        }
        InventoryComponent.getCombined(store, ref, InventoryComponent.HOTBAR_FIRST).removeItemStack(new ItemStack(ID, 1));
        for (byte i = 0; i < leiste.getCapacity(); i++) {
            if (ItemStack.isEmpty(leiste.getItemStack(i))) return hinlegen(spieler, leiste, i, store);
        }
        // Leiste voll: Das Ding in der Hand rutscht in ein freies Fach der eigenen Tasche.
        ItemContainer tasche = InventoryUtils.getSectionById(ref, TASCHE, store);
        byte jetzt = InventoryUtils.getActiveSlot(ref, LEISTE, store);
        for (short i = 0; tasche != null && jetzt >= 0 && i < tasche.getCapacity(); i++) {
            if (!ItemStack.isEmpty(tasche.getItemStack(i))) continue;
            InventoryUtils.moveItem(ref, LEISTE, jetzt, leiste.getItemStack(jetzt).getQuantity(), TASCHE, i, store);
            return hinlegen(spieler, leiste, jetzt, store);
        }
        return false;
    }

    static void wegnehmen(Ref<EntityStore> ref, Store<EntityStore> store) {
        var alles = InventoryComponent.getCombined(store, ref, InventoryComponent.HOTBAR_FIRST);
        if (alles.countItemStacks(Schuhe::istSchuh) > 0) alles.removeItemStack(new ItemStack(ID, alles.countItemStacks(Schuhe::istSchuh)));
    }

    private static boolean hinlegen(PlayerRef spieler, ItemContainer leiste, byte fach, Store<EntityStore> store) {
        leiste.setItemStackForSlot(fach, new ItemStack(ID, 1));
        waehlen(spieler, fach, store);
        return true;
    }

    private static boolean istSchuh(ItemStack stapel) {
        return !ItemStack.isEmpty(stapel) && stapel.getItemId().equals(ID);
    }

    private static void waehlen(PlayerRef spieler, byte fach, Store<EntityStore> store) {
        var ref = spieler.getReference();
        if (InventoryUtils.getActiveSlot(ref, LEISTE, store) == fach) return;
        store.getComponent(ref, InventoryComponent.Hotbar.getComponentType()).setActiveSlot(fach, ref, store);
        spieler.getPacketHandler().writeNoCache(new SetActiveSlot(LEISTE, fach));
    }
}
