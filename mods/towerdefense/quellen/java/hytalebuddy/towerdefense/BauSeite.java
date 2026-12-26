package hytalebuddy.towerdefense;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.protocol.packets.interface_.CustomPageLifetime;
import com.hypixel.hytale.protocol.packets.interface_.CustomUIEventBindingType;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.entity.entities.player.pages.InteractiveCustomUIPage;
import com.hypixel.hytale.server.core.ui.builder.EventData;
import com.hypixel.hytale.server.core.ui.builder.UICommandBuilder;
import com.hypixel.hytale.server.core.ui.builder.UIEventBuilder;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import java.util.Locale;

/** Das Menü für ein Feld: Figur kaufen oder, wenn dort schon eine steht, ausbauen, verzaubern und verkaufen. */
class BauSeite extends InteractiveCustomUIPage<BauSeite.Eingabe> {
    private final Spiel spiel;
    private final int zelle;

    BauSeite(PlayerRef spieler, Spiel spiel, int zelle) {
        super(spieler, CustomPageLifetime.CanDismiss, Eingabe.CODEC);
        this.spiel = spiel;
        this.zelle = zelle;
    }

    @Override
    public void build(Ref<EntityStore> ref, UICommandBuilder ui, UIEventBuilder ereignisse, Store<EntityStore> store) {
        ui.append("HytaleBuddy/TdBauen.ui");
        for (Figur f : Figur.values()) {
            int i = f.ordinal();
            ui.set("#Bild" + i + ".ItemId", f.bild(1));
            ui.set("#Name" + i + ".TextSpans", name(f));
            ui.set("#Text" + i + ".TextSpans", Spiel.text(f.rolle.toLowerCase(Locale.ROOT)));
            ui.set("#Werte" + i + ".TextSpans", werte(f, 1));
            ui.set("#Luft" + i + ".Visible", f.trifftLuft);
            ui.set("#Luft" + i + ".TextSpans", Spiel.text("luft"));
            ui.set("#Kaufen" + i + ".TextSpans", Spiel.text("kaufen").param("preis", f.preis(1)));
            klick(ereignisse, "#Kaufen" + i, "kaufen", i);
        }
        for (Element e : Element.values()) klick(ereignisse, "#Element" + e.ordinal(), "element", e.ordinal());
        klick(ereignisse, "#VonSelbst", "vonselbst", 0);
        ui.set("#Starten.TextSpans", Spiel.text("starten"));
        klick(ereignisse, "#Starten", "starten", 0);
        klick(ereignisse, "#Ausbauen", "ausbauen", 0);
        klick(ereignisse, "#Verkaufen", "verkaufen", 0);
        fuellen(ui, Message.raw(""));
    }

    @Override
    public void handleDataEvent(Ref<EntityStore> ref, Store<EntityStore> store, Eingabe eingabe) {
        Message fehler;
        boolean schliessen = true;
        switch (eingabe.aktion) {
            case "kaufen" -> {
                int nr = nummer(eingabe, Figur.values().length);
                if (nr < 0) return;
                fehler = spiel.kaufen(zelle, Figur.values()[nr]);
            }
            case "element" -> {
                int nr = nummer(eingabe, Element.values().length);
                if (nr < 0) return;
                fehler = spiel.verzaubern(zelle, Element.values()[nr]);
                schliessen = false;
            }
            case "vonselbst" -> {
                spiel.vonSelbstUmschalten();
                fehler = null;
                schliessen = false;
            }
            case "ausbauen" -> {
                fehler = spiel.ausbauen(zelle);
                schliessen = false;
            }
            case "verkaufen" -> fehler = spiel.verkaufen(zelle);
            case "starten" -> {
                spiel.starten(playerRef);
                fehler = null;
            }
            default -> {
                return;
            }
        }
        if (fehler == null && schliessen) {
            close();
            return;
        }
        var ui = new UICommandBuilder();
        fuellen(ui, fehler == null ? Message.raw("") : fehler);
        sendUpdate(ui, new UIEventBuilder(), false);
    }

    /** Die Nummer des Knopfs oder -1, falls Unsinn ankommt. */
    private static int nummer(Eingabe eingabe, int anzahl) {
        int nr = eingabe.nummer.length() == 1 ? eingabe.nummer.charAt(0) - '0' : -1;
        return nr < anzahl ? nr : -1;
    }

    /** Alles, was sich ändern kann, während das Menü offen ist. */
    private void fuellen(UICommandBuilder ui, Message meldung) {
        var turm = spiel.turm(zelle);
        ui.set("#Neu.Visible", turm == null);
        ui.set("#Vorhanden.Visible", turm != null);
        ui.set("#Geld.TextSpans", Spiel.text("menue.geld").param("anzahl", spiel.geld()));
        ui.set("#Meldung.TextSpans", meldung);
        ui.set("#VonSelbst.TextSpans", Spiel.text(spiel.vonSelbst() ? "vonselbst.an" : "vonselbst.aus"));
        if (turm == null) {
            ui.set("#Titel.TextSpans", Spiel.text("menue.neu"));
            return;
        }
        Figur f = turm.figur;
        ui.set("#Titel.TextSpans", Spiel.text("menue.figur").param("name", name(f)).param("stufe", turm.stufe));
        ui.set("#Bild.ItemId", f.bild(turm.stufe));
        ui.set("#Text.TextSpans", Spiel.text(f.rolle.toLowerCase(Locale.ROOT)));
        ui.set("#Werte.TextSpans", werte(f, turm.stufe));
        boolean hoechste = turm.stufe == Figur.STUFEN;
        ui.set("#Nachher.TextSpans", hoechste ? Spiel.text("fertig") : Spiel.text("nachher")
                .param("schaden", f.schaden(turm.stufe + 1)).param("weite", zahl(f.weite(turm.stufe + 1))));
        ui.set("#Ausbauen.Visible", !hoechste);
        if (!hoechste) ui.set("#Ausbauen.TextSpans", Spiel.text("ausbauen").param("preis", f.preis(turm.stufe + 1)));
        ui.set("#Verkaufen.TextSpans", Spiel.text("verkaufen").param("preis", spiel.verkaufspreis(turm)));
        Kombi jetzt = turm.kombi();
        ui.set("#Kraft.TextSpans", jetzt != null ? Spiel.text("element.fertig").param("name", kraftname(jetzt.kennung))
                : Spiel.text(turm.element == null ? "element.titel" : "element.kombinieren"));
        int preis = Spiel.kraftpreis(turm);
        for (Element e : Element.values()) {
            // Hat die Figur schon eine Kraft, steht auf den anderen Knöpfen, was zusammen dabei herauskommt.
            Kombi dann = Kombi.aus(turm.element, e);
            String zeigen = turm.hat(e) || dann == null ? e.kennung : dann.kennung;
            ui.set("#Element" + e.ordinal() + ".TextSpans", turm.hat(e)
                    ? Spiel.text("element.aktiv").param("name", kraftname(zeigen)) : Spiel.text("element.kaufen").param("name", kraftname(zeigen)).param("preis", preis));
            ui.set("#Wirkung" + e.ordinal() + ".TextSpans", Spiel.text("element." + zeigen.toLowerCase(Locale.ROOT) + ".text"));
        }
    }

    private static Message kraftname(String kennung) {
        return Spiel.text("element." + kennung.toLowerCase(Locale.ROOT));
    }

    private static Message name(Figur f) {
        return Message.translation("server.npcRoles.HB_TD_" + f.rolle + ".name");
    }

    private static Message werte(Figur f, int stufe) {
        return Spiel.text("werte").param("schaden", f.schaden(stufe)).param("weite", zahl(f.weite(stufe))).param("pause", zahl(f.pause));
    }

    private static String zahl(double wert) {
        return wert == Math.rint(wert) ? String.valueOf((int) wert) : String.format(Locale.ROOT, "%.1f", wert);
    }

    private static void klick(UIEventBuilder ereignisse, String element, String aktion, int nummer) {
        ereignisse.addEventBinding(CustomUIEventBindingType.Activating, element,
                new EventData().append("Aktion", aktion).append("Nummer", String.valueOf(nummer)), false);
    }

    /** Was das Spiel nach einem Klick schickt. */
    static class Eingabe {
        static final BuilderCodec<Eingabe> CODEC = BuilderCodec.builder(Eingabe.class, Eingabe::new)
                .append(new KeyedCodec<>("Aktion", Codec.STRING), (e, s) -> e.aktion = s, e -> e.aktion).add()
                .append(new KeyedCodec<>("Nummer", Codec.STRING), (e, s) -> e.nummer = s, e -> e.nummer).add()
                .build();
        private String aktion = "";
        private String nummer = "";
    }
}
