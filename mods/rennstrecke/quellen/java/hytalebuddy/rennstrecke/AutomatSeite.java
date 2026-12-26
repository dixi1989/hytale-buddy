package hytalebuddy.rennstrecke;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.CustomPageLifetime;
import com.hypixel.hytale.protocol.packets.interface_.CustomUIEventBindingType;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.entities.player.pages.InteractiveCustomUIPage;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.item.ItemComponent;
import com.hypixel.hytale.server.core.ui.builder.EventData;
import com.hypixel.hytale.server.core.ui.builder.UICommandBuilder;
import com.hypixel.hytale.server.core.ui.builder.UIEventBuilder;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Comparator;
import java.util.List;
import org.joml.Vector3d;

/** Das Menü des Automaten: alle Fahrzeuge der eingeschalteten Mods. Ein Klick gibt dem Spieler das Fahrzeug als Gegenstand. */
public class AutomatSeite extends InteractiveCustomUIPage<AutomatSeite.Eingabe> {
    private static final String TEXT = "server.hb.vehiclestation.";

    private final List<Item> fahrzeuge = fahrzeuge();

    public AutomatSeite(PlayerRef spieler) {
        super(spieler, CustomPageLifetime.CanDismiss, Eingabe.CODEC);
    }

    /** Alle Fahrzeuge dieses Projekts heißen "Vehicle_...". Neue erscheinen dadurch von selbst, Kampfmaschinen stehen hinten. */
    private static List<Item> fahrzeuge() {
        return Item.getAssetMap().getAssetMap().values().stream()
                .filter(item -> item.getId().startsWith("Vehicle_") && !item.isState()
                        && item.getCategories() != null && item.getCategories().length > 0)
                .sorted(Comparator.comparing((Item item) -> List.of(item.getCategories()).contains("Items.Weapons"))
                        .thenComparing(Item::getId))
                .toList();
    }

    @Override
    public void build(Ref<EntityStore> ref, UICommandBuilder ui, UIEventBuilder ereignisse, Store<EntityStore> store) {
        ui.append("HytaleBuddy/VehicleStation.ui");
        ui.set("#Titel.TextSpans", Message.translation(TEXT + "titel"));
        ui.set("#Meldung.TextSpans", Message.translation(TEXT + (fahrzeuge.isEmpty() ? "leer" : "hinweis")));
        for (int i = 0; i < fahrzeuge.size(); i++) {
            String kachel = "#Fahrzeuge[" + i + "] ";
            ui.append("#Fahrzeuge", "HytaleBuddy/VehicleStationFahrzeug.ui");
            ui.set(kachel + "#Symbol.ItemId", fahrzeuge.get(i).getId());
            ui.set(kachel + "#Name.TextSpans", fahrzeuge.get(i).getTranslationMessage());
            ereignisse.addEventBinding(CustomUIEventBindingType.Activating, kachel + "#Knopf",
                    new EventData().append("Nummer", String.valueOf(i)), false);
        }
    }

    @Override
    public void handleDataEvent(Ref<EntityStore> ref, Store<EntityStore> store, Eingabe eingabe) {
        int nr;
        try {
            nr = Integer.parseInt(eingabe.nummer);
        } catch (NumberFormatException e) {
            return;
        }
        if (nr < 0 || nr >= fahrzeuge.size()) return;
        ausgeben(ref, store, fahrzeuge.get(nr));
        var ui = new UICommandBuilder();
        ui.set("#Meldung.TextSpans", Message.translation(TEXT + "ausgegeben").param("name", fahrzeuge.get(nr).getTranslationMessage()));
        sendUpdate(ui, new UIEventBuilder(), false);
    }

    /** Der Gegenstand entsteht direkt beim Spieler, damit er ihn sofort aufsammelt. Ist die Tasche voll, bleibt er dort liegen. */
    private static void ausgeben(Ref<EntityStore> ref, Store<EntityStore> store, Item item) {
        var ort = new Vector3d(store.getComponent(ref, TransformComponent.getComponentType()).getPosition()).add(0, 0.5, 0);
        var holder = ItemComponent.generateItemDrop(store, new ItemStack(item.getId(), 1), ort, Rotation3f.IDENTITY, 0, 0, 0);
        if (holder == null) return;
        store.addEntity(holder, AddReason.SPAWN);
        SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_HB_VehicleStation"), SoundCategory.SFX, ort, store);
    }

    /** Was das Spiel nach einem Klick schickt. */
    public static class Eingabe {
        public static final BuilderCodec<Eingabe> CODEC = BuilderCodec.builder(Eingabe.class, Eingabe::new)
                .append(new KeyedCodec<>("Nummer", Codec.STRING), (e, s) -> e.nummer = s, e -> e.nummer).add()
                .build();
        private String nummer = "";
    }
}
