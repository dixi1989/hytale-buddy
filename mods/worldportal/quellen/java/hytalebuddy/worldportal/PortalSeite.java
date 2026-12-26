package hytalebuddy.worldportal;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.CustomPageLifetime;
import com.hypixel.hytale.protocol.packets.interface_.CustomUIEventBindingType;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.entities.player.pages.InteractiveCustomUIPage;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.ui.builder.EventData;
import com.hypixel.hytale.server.core.ui.builder.UICommandBuilder;
import com.hypixel.hytale.server.core.ui.builder.UIEventBuilder;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.List;
import org.joml.Vector3d;

/** Das Menü: eine Zeile für jede Welt. Ein Klick schließt es und die Reise beginnt. */
public class PortalSeite extends InteractiveCustomUIPage<PortalSeite.Eingabe> {
    static final String BLOCK = "HB_WorldPortal";
    private static final String TEXT = "server.hb.worldportal.";

    private final List<Welten.Welt> welten;

    public PortalSeite(PlayerRef spieler) {
        super(spieler, CustomPageLifetime.CanDismiss, Eingabe.CODEC);
        this.welten = Welten.lesen(spieler.getLanguage());
    }

    @Override
    public void build(Ref<EntityStore> ref, UICommandBuilder ui, UIEventBuilder ereignisse, Store<EntityStore> store) {
        var hier = store.getExternalData().getWorld();
        ui.append("HytaleBuddy/WorldPortal.ui");
        ui.set("#Titel.TextSpans", Message.translation(TEXT + "title"));
        ui.set("#Meldung.TextSpans", Message.translation(TEXT + (welten.isEmpty() ? "empty" : "hint")));
        for (int i = 0; i < welten.size(); i++) {
            var welt = welten.get(i);
            String zeile = "#Welten[" + i + "] ";
            ui.append("#Welten", "HytaleBuddy/WorldPortalWelt.ui");
            ui.set(zeile + "#Symbol.ItemId", welt.symbol());
            ui.set(zeile + "#Name.Text", welt.name());
            ui.set(zeile + "#Text.Text", welt.text());
            if (hier == Universe.get().getWorld(welt.schluessel())) {
                ui.set(zeile + "#Hier.Visible", true);
                ui.set(zeile + "#HierText.TextSpans", Message.translation(TEXT + "here"));
            }
            ereignisse.addEventBinding(CustomUIEventBindingType.Activating, zeile + "#Knopf",
                    new EventData().append("Welt", String.valueOf(i)), false);
        }
    }

    @Override
    public void handleDataEvent(Ref<EntityStore> ref, Store<EntityStore> store, Eingabe eingabe) {
        int nr;
        try {
            nr = Integer.parseInt(eingabe.welt);
        } catch (NumberFormatException e) {
            return;
        }
        if (nr < 0 || nr >= welten.size()) return;
        var ziel = welten.get(nr);
        var hier = store.getExternalData().getWorld();
        if (hier == Universe.get().getWorld(ziel.schluessel())) {
            var ui = new UICommandBuilder();
            ui.set("#Meldung.TextSpans", Message.translation(TEXT + "already"));
            sendUpdate(ui, false);
            return;
        }
        close();
        var ort = store.getComponent(ref, TransformComponent.getComponentType());
        int klang = SoundEvent.getAssetMap().getIndex("SFX_HB_WorldPortal");
        if (ort != null) SoundUtil.playSoundEvent3d(klang, SoundCategory.SFX, new Vector3d(ort.getPosition()), store);
        hier.execute(() -> Reise.starten(ref, store, ziel));
    }

    /** Was das Spiel nach einem Klick schickt. */
    public static class Eingabe {
        public static final BuilderCodec<Eingabe> CODEC = BuilderCodec.builder(Eingabe.class, Eingabe::new)
                .append(new KeyedCodec<>("Welt", Codec.STRING), (e, s) -> e.welt = s, e -> e.welt).add()
                .build();
        private String welt = "";
    }
}
