package hytalebuddy.modspawner;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.BlockPosition;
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
import java.util.List;
import org.joml.Vector3d;

/** Das Menü: links die Mods, rechts ihre Gegenstände. Ein Klick lässt den Gegenstand aus dem Gerät springen. */
public class SpawnerSeite extends InteractiveCustomUIPage<SpawnerSeite.Eingabe> {
    static final int JE_SEITE = 40;
    /** 0 steht für einen ganzen Stapel. */
    private static final int[] MENGEN = {1, 10, 0};
    private static final String TEXT = "server.hb.modspawner.";

    private final BlockPosition block;
    private final List<Katalog.Mod> mods;
    private int mod;
    private int seite;
    private int menge;

    public SpawnerSeite(PlayerRef spieler, BlockPosition block) {
        super(spieler, CustomPageLifetime.CanDismiss, Eingabe.CODEC);
        this.block = new BlockPosition(block);
        this.mods = Katalog.lesen(spieler.getLanguage());
    }

    @Override
    public void build(Ref<EntityStore> ref, UICommandBuilder ui, UIEventBuilder ereignisse, Store<EntityStore> store) {
        ui.append("HytaleBuddy/ModSpawner.ui");
        ui.set("#Titel.TextSpans", Message.translation(TEXT + "titel"));
        ui.set("#MengeText.TextSpans", Message.translation(TEXT + "menge"));
        ui.set("#Stapel.TextSpans", Message.translation(TEXT + "stapel"));
        ui.set("#Meldung.TextSpans", Message.translation(TEXT + "hinweis"));
        for (int i = 0; i < mods.size(); i++) {
            String zeile = "#Mods[" + i + "] ";
            ui.append("#Mods", "HytaleBuddy/ModSpawnerMod.ui");
            ui.set(zeile + "#Symbol.ItemId", mods.get(i).gegenstaende().getFirst().getId());
            ui.set(zeile + "#Name.Text", mods.get(i).name());
            klick(ereignisse, zeile + "#Knopf", "mod", i);
        }
        for (int i = 0; i < MENGEN.length; i++) klick(ereignisse, "#Menge" + i, "menge", i);
        klick(ereignisse, "#Zurueck", "blaettern", -1);
        klick(ereignisse, "#Weiter", "blaettern", 1);
        zeigeAuswahl(ui);
        zeigeGegenstaende(ui, ereignisse);
    }

    @Override
    public void handleDataEvent(Ref<EntityStore> ref, Store<EntityStore> store, Eingabe eingabe) {
        var ui = new UICommandBuilder();
        var ereignisse = new UIEventBuilder();
        int nr;
        try {
            nr = Integer.parseInt(eingabe.nummer);
        } catch (NumberFormatException e) {
            return;
        }
        switch (eingabe.aktion) {
            case "mod" -> {
                if (nr < 0 || nr >= mods.size()) return;
                mod = nr;
                seite = 0;
                zeigeAuswahl(ui);
                zeigeGegenstaende(ui, ereignisse);
            }
            case "blaettern" -> {
                seite = Math.clamp(seite + Integer.signum(nr), 0, seiten() - 1);
                zeigeGegenstaende(ui, ereignisse);
            }
            case "menge" -> {
                if (nr < 0 || nr >= MENGEN.length) return;
                menge = nr;
                zeigeAuswahl(ui);
            }
            case "gegenstand" -> {
                var liste = mods.get(mod).gegenstaende();
                if (nr < 0 || nr >= liste.size()) return;
                ausgeben(ref, store, liste.get(nr), ui);
            }
            default -> {
                return;
            }
        }
        sendUpdate(ui, ereignisse, false);
    }

    private void zeigeAuswahl(UICommandBuilder ui) {
        for (int i = 0; i < mods.size(); i++) ui.set("#Mods[" + i + "] #Gewaehlt.Visible", i == mod);
        for (int i = 0; i < MENGEN.length; i++) ui.set("#MengeGewaehlt" + i + ".Visible", i == menge);
    }

    private void zeigeGegenstaende(UICommandBuilder ui, UIEventBuilder ereignisse) {
        ui.clear("#Gegenstaende");
        if (mods.isEmpty()) return;
        var liste = mods.get(mod).gegenstaende();
        int start = seite * JE_SEITE;
        for (int i = start; i < Math.min(start + JE_SEITE, liste.size()); i++) {
            String kachel = "#Gegenstaende[" + (i - start) + "] ";
            ui.append("#Gegenstaende", "HytaleBuddy/ModSpawnerGegenstand.ui");
            ui.set(kachel + "#Symbol.ItemId", liste.get(i).getId());
            ui.set(kachel + "#Name.TextSpans", liste.get(i).getTranslationMessage());
            klick(ereignisse, kachel + "#Knopf", "gegenstand", i);
        }
        ui.set("#Blaettern.Visible", seiten() > 1);
        ui.set("#Seite.Text", (seite + 1) + " / " + seiten());
    }

    private int seiten() {
        return mods.isEmpty() ? 1 : (mods.get(mod).gegenstaende().size() + JE_SEITE - 1) / JE_SEITE;
    }

    /** Der Gegenstand springt an der Seite des Geräts heraus, an der der Spieler steht. */
    private void ausgeben(Ref<EntityStore> ref, Store<EntityStore> store, Item item, UICommandBuilder ui) {
        int stapel = Math.max(1, item.getMaxStack());
        int anzahl = MENGEN[menge] == 0 ? stapel : Math.min(MENGEN[menge], stapel);
        var mitte = new Vector3d(block.x + 0.5, block.y + 0.6, block.z + 0.5);
        var spieler = store.getComponent(ref, TransformComponent.getComponentType()).getPosition();
        var richtung = new Vector3d(spieler.x - mitte.x, 0, spieler.z - mitte.z);
        // Steht der Spieler genau über oder unter dem Gerät, gibt es keine Richtung: dann nach oben ausgeben.
        if (richtung.length() < 0.1) mitte.y += 0.6;
        else richtung.normalize();
        var ort = new Vector3d(richtung).mul(0.8).add(mitte);
        var holder = ItemComponent.generateItemDrop(store, new ItemStack(item.getId(), anzahl), ort, Rotation3f.IDENTITY,
                (float) richtung.x * 2, 3, (float) richtung.z * 2);
        if (holder == null) return;
        store.addEntity(holder, AddReason.SPAWN);
        int klang = SoundEvent.getAssetMap().getIndex("SFX_HB_ModSpawner");
        SoundUtil.playSoundEvent3d(klang, SoundCategory.SFX, ort, store);
        ui.set("#Meldung.TextSpans", Message.translation(TEXT + "ausgegeben")
                .param("anzahl", String.valueOf(anzahl)).param("name", item.getTranslationMessage()));
    }

    private static void klick(UIEventBuilder ereignisse, String element, String aktion, int nummer) {
        ereignisse.addEventBinding(CustomUIEventBindingType.Activating, element,
                new EventData().append("Aktion", aktion).append("Nummer", String.valueOf(nummer)), false);
    }

    /** Was das Spiel nach einem Klick schickt. */
    public static class Eingabe {
        public static final BuilderCodec<Eingabe> CODEC = BuilderCodec.builder(Eingabe.class, Eingabe::new)
                .append(new KeyedCodec<>("Aktion", Codec.STRING), (e, s) -> e.aktion = s, e -> e.aktion).add()
                .append(new KeyedCodec<>("Nummer", Codec.STRING), (e, s) -> e.nummer = s, e -> e.nummer).add()
                .build();
        private String aktion = "";
        private String nummer = "";
    }
}
