package hytalebuddy.towerdefense;

import com.hypixel.hytale.component.CommandBuffer;
import com.hypixel.hytale.component.ComponentAccessor;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.EventTitleStyle;
import com.hypixel.hytale.protocol.packets.interface_.NotificationStyle;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.OverlapBehavior;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.Interactable;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageCause;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageSystems;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.entity.teleport.Teleport;
import com.hypixel.hytale.server.core.modules.interaction.Interactions;
import com.hypixel.hytale.server.core.modules.projectile.ProjectileModule;
import com.hypixel.hytale.server.core.modules.projectile.config.ProjectileConfig;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.ParticleUtil;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.core.util.EventTitleUtil;
import com.hypixel.hytale.server.core.util.NotificationUtil;
import com.hypixel.hytale.server.npc.NPCPlugin;
import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.role.support.MarkedEntitySupport;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.WeakHashMap;
import org.joml.Vector3d;

/** Ein Spiel um die Burg: bauen, Wellen, Geld, Schüsse. Läuft immer im Faden der Welt. */
final class Spiel {
    private enum Phase { BAUEN, WELLE, ENDE }

    /** Eine aufgestellte Figur. */
    static final class Turm {
        final int zelle;
        final Figur figur;
        int stufe = 1;
        /** Zauberkraft oder null, dazu vielleicht eine zweite. Beide zusammen sind eine Kombi. */
        Element element;
        Element zweites;
        private int fuerElemente;
        private Ref<EntityStore> ref;
        private float warten;

        Kombi kombi() {
            return zweites == null ? null : Kombi.aus(element, zweites);
        }

        boolean hat(Element e) {
            return e != null && (element == e || zweites == e);
        }

        /** Name der Kraft in gen.py oder null: danach heißen Sockel, Teilchen und Effekt. */
        private String kraft() {
            return element == null ? null : zweites == null ? element.kennung : kombi().kennung;
        }

        private Turm(int zelle, Figur figur) {
            this.zelle = zelle;
            this.figur = figur;
        }
    }

    private static final class Laeufer {
        private final Ref<EntityStore> ref;
        private final Wellen.Gegner art;
        private final Vector3d zuletzt = new Vector3d();
        private float still;
        /** Fliegende halten ihre eigene Bahn, links oder rechts von der Mitte. */
        private double bahn;
        /** Bis zu diesem Feld läuft er gerade, -1 heißt bis ins Burgtor. */
        private int etappe = -1;
        private float unterwegs;
        private float vereist;
        private float eistempo;
        private float brennt;
        private float brandschaden;
        private float bisZumBrand;
        private float bisZumGift;
        private final ArrayDeque<Gift> gift = new ArrayDeque<>();
        /** So lange springt sein Gift über, wenn er fällt. */
        private float ansteckend;
        /** So lange explodiert er, wenn er fällt, und so stark. */
        private float zuendet;
        private float sprengkraft;

        private Laeufer(Ref<EntityStore> ref, Wellen.Gegner art) {
            this.ref = ref;
            this.art = art;
        }
    }

    private static final class Gift {
        private float rest = Element.GIFT_DAUER;
        private final float schaden;

        private Gift(float schaden) {
            this.schaden = schaden;
        }

        private Gift(Gift von) {
            schaden = von.schaden;
            rest = von.rest;
        }
    }

    /** Ein Treffer, der erst zählt, wenn das Geschoss ankommt. */
    private static final class Treffer {
        private final Turm turm;
        private final Laeufer ziel;
        private final Vector3d ort;
        private float zeit;
        private Ref<EntityStore> geschoss;

        private Treffer(Turm turm, Laeufer ziel, Vector3d ort, float zeit) {
            this.turm = turm;
            this.ziel = ziel;
            this.ort = ort;
            this.zeit = zeit;
        }
    }

    // Maße passend zu welt.py
    private static final double STAND = Feld.BODEN + 1;
    private static final double BURGTOR = 18.5;
    private static final double ZIEL = 21;
    /** Fliegende kommen über der Höhle hervor, ziehen über alle Figuren hinweg und sind vor der Mauer am Ziel. */
    private static final double FLUGHOEHE = STAND + 4.2;
    private static final double START_IN_DER_LUFT = STAND + 13;
    private static final double UEBERM_FELS = 7;
    private static final double GLEITFLUG = 11;
    private static final double MAUER = 15;
    /** Höhe, aus der eine Figur schießt: Sockel und Schulter. */
    private static final double SCHULTER = STAND + 2.4;

    private static final String GEGNER = "HB_TD_";
    private static final float HAENGT_NACH = 5;
    private static final int ETAPPE = 14;
    private static final int ETAPPE_REST = 6;

    private static final Map<World, Spiel> SPIELE = Collections.synchronizedMap(new WeakHashMap<>());

    private final java.lang.ref.WeakReference<World> welt;
    private final Karte karte;
    private final Feld feld;
    private final Wellen wellen;
    private final Map<Integer, Turm> tuerme = new TreeMap<>();
    private final List<Laeufer> gegner = new ArrayList<>();
    private final ArrayDeque<Wellen.Gegner> warten = new ArrayDeque<>();
    private final List<Treffer> treffer = new ArrayList<>();
    private Phase phase = Phase.BAUEN;
    private boolean aufgebaut;
    private int geld;
    private int leben = Wellen.LEBEN;
    private int welle;
    /** Stand beim Start der Welle, falls alle mittendrin nach Hause gehen. */
    private int verdient;
    private int lebenVorher;
    private float bisZumNaechsten;
    private float bisZurKontrolle;
    private boolean zielSeite;
    /** Sekunden bis zur nächsten Welle, 0 heißt: Sie wartet auf den Knopf. */
    private float bisZurWelle;
    private boolean vonSelbst = true;
    private final Bewohner bewohner;

    private Spiel(World welt) {
        this.welt = new java.lang.ref.WeakReference<>(welt);
        karte = Karte.von(welt);
        feld = new Feld(karte);
        wellen = Wellen.fuer(karte);
        bewohner = new Bewohner(karte);
        geld = wellen.startgeld;
    }

    static boolean istBurg(World welt) {
        return Karte.von(welt) != null;
    }

    static Spiel von(World welt) {
        return SPIELE.computeIfAbsent(welt, Spiel::new);
    }

    static boolean istFigur(Ref<EntityStore> ref, ComponentAccessor<EntityStore> zugriff) {
        String rolle = rolle(ref, zugriff);
        for (Figur f : Figur.values()) if (rolle.startsWith(GEGNER + f.rolle)) return true;
        return false;
    }

    static boolean istGegner(Ref<EntityStore> ref, ComponentAccessor<EntityStore> zugriff) {
        String rolle = rolle(ref, zugriff);
        for (var g : Wellen.Gegner.values()) if (rolle.equals(g.rolle)) return true;
        return false;
    }

    private static String rolle(Ref<EntityStore> ref, ComponentAccessor<EntityStore> zugriff) {
        NPCComponent npc = zugriff.getComponent(ref, NPCComponent.getComponentType());
        return npc == null || npc.getRoleName() == null ? "" : npc.getRoleName();
    }

    Feld feld() {
        return feld;
    }

    int geld() {
        return geld;
    }

    boolean vonSelbst() {
        return vonSelbst;
    }

    /** Schaltet um, ob die nächste Welle nach einer Pause von selbst kommt. */
    void vonSelbstUmschalten() {
        vonSelbst = !vonSelbst;
        if (!vonSelbst) bisZurWelle = 0;
        else if (phase == Phase.BAUEN && welle > 0) bisZurWelle = Wellen.BAUZEIT;
    }

    Turm turm(int zelle) {
        return tuerme.get(zelle);
    }

    // ------------------------------------------------------------ Takt

    void takt(float dt) {
        var store = store();
        var spieler = spieler(store);
        if (spieler.isEmpty()) {
            if (phase == Phase.WELLE) welleAbbrechen(store);
            return;
        }
        if (!aufgebaut && !(aufgebaut = feldLeeren(store))) return;
        for (PlayerRef p : spieler) Gepaeck.verstecken(p, store);
        bisZurKontrolle -= dt;
        if (bisZurKontrolle <= 0) {
            bisZurKontrolle = 1;
            figurenPruefen(store);
        }
        if (phase == Phase.BAUEN && bisZurWelle > 0 && spieler.stream().noneMatch(p -> bautGerade(p, store))) {
            bisZurWelle -= dt;
            if (bisZurWelle <= 0) losgehen(store);
        }
        if (phase == Phase.WELLE) {
            nachschub(store, dt);
            laufen(store, dt);
            // Fällt die Burg gerade eben, ist die Welle hier schon zu Ende.
            if (phase == Phase.WELLE) {
                schiessen(store, dt);
                einschlagen(store, dt);
                if (gegner.isEmpty() && warten.isEmpty()) geschafft(store);
            }
        }
        anzeigen(spieler, store);
    }

    /** Solange ein Baumenü offen ist, bleibt die Uhr stehen. */
    private static boolean bautGerade(PlayerRef p, Store<EntityStore> store) {
        Player figur = store.getComponent(p.getReference(), Player.getComponentType());
        return figur != null && figur.getPageManager().getCustomPage() instanceof BauSeite;
    }

    private void anzeigen(List<PlayerRef> spieler, Store<EntityStore> store) {
        int rest = gegner.size() + warten.size();
        Message hinweis = switch (phase) {
            case BAUEN -> bisZurWelle > 0
                    ? text("countdown").param("sekunden", (int) Math.ceil(bisZurWelle)).param("anzahl", Wellen.fruehstart(bisZurWelle))
                    : text(wellen.mitFliegern(welle) ? "bauzeit.flieger" : "bauzeit");
            case WELLE -> text("gegner").param("anzahl", rest);
            case ENDE -> text("ende");
        };
        String stand = geld + "/" + leben + "/" + welle + "/" + phase + "/" + rest + "/" + (int) Math.ceil(bisZurWelle);
        for (PlayerRef p : spieler) {
            Anzeige.zeigen(p, store, stand, text("muenzen").param("anzahl", geld), text("leben").param("anzahl", leben),
                    text("welle").param("nr", Math.min(welle + 1, wellen.anzahl())).param("alle", wellen.anzahl()), hinweis);
        }
    }

    // ------------------------------------------------------------ Bauen. Jede Methode gibt null zurück oder sagt, warum es nicht geht.

    void menueOeffnen(PlayerRef spieler, int zelle) {
        var store = store();
        var ref = spieler.getReference();
        if (!aufgebaut || ref == null || !ref.isValid() || ref.getStore() != store || feld.istHecke(zelle)) return;
        if (phase == Phase.ENDE) {
            melde(spieler, "vorbei", NotificationStyle.Default);
            return;
        }
        Player figur = store.getComponent(ref, Player.getComponentType());
        if (figur != null) figur.getPageManager().openCustomPage(ref, store, new BauSeite(spieler, this, zelle));
    }

    Message kaufen(int zelle, Figur figur) {
        if (phase == Phase.ENDE) return text("vorbei");
        if (tuerme.containsKey(zelle) || feld.istHecke(zelle)) return text("belegt");
        Message zuTeuer = zuTeuer(figur.preis(1));
        if (zuTeuer != null) return zuTeuer;
        var store = store();
        var orte = new ArrayList<Vector3d>();
        for (Laeufer g : gegner) if (g.ref.isValid() && !g.art.fliegt) orte.add(ort(g.ref, store));
        for (Vector3d o : orte) if (nahAn(o, zelle, 0.6)) return text("besetzt");
        if (!feld.bleibtFrei(tuerme.keySet(), zelle, orte)) return text("versperrt");
        var turm = new Turm(zelle, figur);
        // Wer genau hier steht, kommt oben auf den Sockel, damit niemand im Stein steckt.
        for (PlayerRef p : spieler(store)) {
            var o = ort(p.getReference(), store);
            if (!nahAn(o, zelle, 0.4) || o.y >= STAND + 1) continue;
            var blick = store.getComponent(p.getReference(), HeadRotation.getComponentType());
            store.putComponent(p.getReference(), Teleport.getComponentType(),
                    Teleport.createForPlayer(new Vector3d(o.x, STAND + 1.1, o.z), blick == null ? new Rotation3f() : new Rotation3f(blick.getRotation())));
        }
        sockel(turm);
        aufstellen(turm, store);
        tuerme.put(zelle, turm);
        geld -= figur.preis(1);
        wegGeaendert(store);
        klang("Bauen", feld.mitte(zelle, STAND), store);
        return null;
    }

    Message ausbauen(int zelle) {
        Turm turm = tuerme.get(zelle);
        if (phase == Phase.ENDE) return text("vorbei");
        if (turm == null || turm.stufe == Figur.STUFEN) return text("fertig");
        int preis = turm.figur.preis(turm.stufe + 1);
        Message zuTeuer = zuTeuer(preis);
        if (zuTeuer != null) return zuTeuer;
        var store = store();
        geld -= preis;
        turm.stufe++;
        if (turm.ref != null && turm.ref.isValid()) store.removeEntity(turm.ref, RemoveReason.REMOVE);
        aufstellen(turm, store);
        klang("Ausbau", feld.mitte(zelle, STAND), store);
        return null;
    }

    /** Was diese Kraft kostet: die erste wenig, die zweite mehr. */
    static int kraftpreis(Turm turm) {
        return turm.element == null ? Element.PREIS : Kombi.PREIS;
    }

    /** Gibt der Figur eine Zauberkraft. Hat sie schon eine, kommt die neue dazu, eine alte zweite wird dabei ersetzt. */
    Message verzaubern(int zelle, Element element) {
        Turm turm = tuerme.get(zelle);
        if (phase == Phase.ENDE) return text("vorbei");
        if (turm == null || turm.hat(element)) return text("element.schon");
        int preis = kraftpreis(turm);
        Message zuTeuer = zuTeuer(preis);
        if (zuTeuer != null) return zuTeuer;
        var store = store();
        geld -= preis;
        if (turm.element == null) turm.element = element;
        else turm.zweites = element;
        turm.fuerElemente += preis;
        sockel(turm);
        ParticleUtil.spawnParticleEffect("HB_TD_" + turm.kraft(), feld.mitte(zelle, STAND + 2), store);
        klang(turm.zweites == null ? "Ausbau" : "Kombi", feld.mitte(zelle, STAND), store);
        return null;
    }

    int verkaufspreis(Turm turm) {
        return turm.figur.verkaufspreis(turm.stufe, turm.fuerElemente);
    }

    Message verkaufen(int zelle) {
        if (phase == Phase.ENDE) return text("vorbei");
        Turm turm = tuerme.remove(zelle);
        if (turm == null) return null;
        var store = store();
        geld += verkaufspreis(turm);
        if (turm.ref != null && turm.ref.isValid()) store.removeEntity(turm.ref, RemoveReason.REMOVE);
        sockel(zelle, "Empty");
        wegGeaendert(store);
        klang("Muenze", feld.mitte(zelle, STAND), store);
        return null;
    }

    private Message zuTeuer(int preis) {
        return geld >= preis ? null : text("zuteuer").param("anzahl", preis - geld);
    }

    private boolean nahAn(Vector3d ort, int zelle, double rand) {
        return Math.abs(ort.x - feld.blockX(zelle) - 1) < 1 + rand && Math.abs(ort.z - feld.blockZ(zelle) - 1) < 1 + rand;
    }

    private void aufstellen(Turm turm, Store<EntityStore> store) {
        // Blick nach Norden, den Gegnern entgegen
        var npc = NPCPlugin.get().spawnNPC(store, turm.figur.npc(turm.stufe), null, feld.mitte(turm.zelle, STAND + 1.01), new Rotation3f());
        turm.ref = npc == null ? null : npc.first();
        if (turm.ref == null) return;
        var benutzen = new Interactions(Map.of(InteractionType.Use, "Root_HB_TD_Bauen"));
        benutzen.setInteractionHint("server.interactionHints.hb_td_figur");
        store.putComponent(turm.ref, Interactions.getComponentType(), benutzen);
        store.putComponent(turm.ref, Interactable.getComponentType(), Interactable.INSTANCE);
    }

    /** Der Sockel leuchtet in der Farbe der Zauberkraft. */
    private void sockel(Turm turm) {
        sockel(turm.zelle, turm.element == null ? "HB_TD_Sockel" : "HB_TD_Sockel_" + turm.kraft());
    }

    private boolean sockel(int zelle, String block) {
        boolean alle = true;
        for (int i = 0; i < 4; i++) alle &= setzen(feld.blockX(zelle) + i % 2, Feld.BODEN + 1, feld.blockZ(zelle) + i / 2, block);
        return alle;
    }

    /** Gibt false zurück, wenn dieser Teil der Welt noch nicht geladen ist. */
    private boolean setzen(int x, int y, int z, String block) {
        var speicher = welt.get().getChunkStore();
        var teil = speicher.getChunkSectionReferenceAtBlock(x, y, z);
        if (teil == null || !teil.isValid()) return false;
        var arten = BlockType.getAssetMap();
        BlockOperations.setBlock(speicher, teil, x, y, z, arten.getIndex(block), arten.getAsset(block), 0, 0, 0);
        return true;
    }

    /** Die Gegner merken sich ihren Weg. Ein leicht verschobenes Ziel lässt sie sofort neu suchen. */
    private void wegGeaendert(Store<EntityStore> store) {
        feld.neuBerechnen(tuerme.keySet());
        zielSeite = !zielSeite;
        for (Laeufer g : gegner) if (g.ref.isValid()) zielGeben(g, store);
    }

    private int zelle(Laeufer g, Store<EntityStore> store) {
        var o = ort(g.ref, store);
        return feld.zelle(o.x, o.z);
    }

    /** Im großen Irrgarten sucht ein Gegner seinen Weg in Etappen, denn die ganze Strecke auf einmal ist der Wegsuche zu viel. */
    private void zielGeben(Laeufer g, Store<EntityStore> store) {
        if (g.art.fliegt) return;
        var ziel = MarkedEntitySupport.get(g.ref, store).getStoredPosition(0);
        int hier = zelle(g, store);
        g.etappe = hier < 0 ? -1 : feld.voraus(hier, ETAPPE);
        if (karte == Karte.SCHATTEN && hier < 0 && ort(g.ref, store).z < 0) g.etappe = feld.voraus(karte.eingangSpalte + 1, ETAPPE);
        if (karte == Karte.BURG || g.etappe < 0) ziel.set(zielSeite ? 0.5 : -0.5, STAND, ZIEL);
        else ziel.set(feld.blockX(g.etappe) + (zielSeite ? 1.3 : 0.7), STAND, feld.blockZ(g.etappe) + 1);
    }

    /** Ohne Speicherstand beginnt jede neu geladene Welt mit einem leeren Feld. */
    private boolean feldLeeren(Store<EntityStore> store) {
        for (int zelle = 0; zelle < feld.groesse(); zelle++) {
            if (!feld.istHecke(zelle) && !tuerme.containsKey(zelle) && !sockel(zelle, "Empty")) return false;
        }
        feld.neuBerechnen(tuerme.keySet());
        fremdeEntfernen(store);
        return true;
    }

    /** Schlief dieser Teil der Welt, sind die Figuren weg oder doppelt da. Danach steht jede genau einmal. */
    private void figurenPruefen(Store<EntityStore> store) {
        for (Turm t : tuerme.values()) if (t.ref == null || !t.ref.isValid()) aufstellen(t, store);
        bewohner.pruefen(store);
        fremdeEntfernen(store);
    }

    private void fremdeEntfernen(Store<EntityStore> store) {
        var bekannt = new HashSet<Ref<EntityStore>>();
        for (Turm t : tuerme.values()) if (t.ref != null) bekannt.add(t.ref);
        for (Laeufer g : gegner) bekannt.add(g.ref);
        bekannt.addAll(bewohner.alle());
        var weg = new ArrayList<Ref<EntityStore>>();
        store.forEachChunk(NPCComponent.getComponentType(), (chunk, puffer) -> {
            for (int i = 0; i < chunk.size(); i++) {
                var ref = chunk.getReferenceTo(i);
                if (!bekannt.contains(ref) && rolle(ref, puffer).startsWith(GEGNER)
                        && puffer.getComponent(ref, DeathComponent.getComponentType()) == null) weg.add(ref);
            }
        });
        for (var ref : weg) if (ref.isValid()) store.removeEntity(ref, RemoveReason.REMOVE);
    }

    // ------------------------------------------------------------ Wellen

    void starten(PlayerRef spieler) {
        var store = store();
        if (!aufgebaut) return;
        switch (phase) {
            case WELLE -> melde(spieler, "laeuft", NotificationStyle.Default);
            case ENDE -> {
                neuesSpiel(store);
                for (PlayerRef p : spieler(store)) melde(p, "neu", NotificationStyle.Success);
            }
            case BAUEN -> {
                if (tuerme.isEmpty()) {
                    melde(spieler, "keinefigur", NotificationStyle.Warning);
                    return;
                }
                geld += Wellen.fruehstart(bisZurWelle);
                losgehen(store);
            }
        }
    }

    private void losgehen(Store<EntityStore> store) {
        phase = Phase.WELLE;
        warten.addAll(wellen.gegner(welle));
        bisZurWelle = 0;
        bisZumNaechsten = 0;
        verdient = 0;
        lebenVorher = leben;
        String warnung = wellen.warnung(welle);
        titel(text("welle").param("nr", welle + 1).param("alle", wellen.anzahl()),
                warnung != null ? text(warnung) : text("welle.unter").param("anzahl", warten.size()), 3);
        klang("Welle", null, store);
    }

    private void neuesSpiel(Store<EntityStore> store) {
        for (Turm t : List.copyOf(tuerme.values())) {
            if (t.ref != null && t.ref.isValid()) store.removeEntity(t.ref, RemoveReason.REMOVE);
            sockel(t.zelle, "Empty");
        }
        tuerme.clear();
        feld.neuBerechnen(tuerme.keySet());
        phase = Phase.BAUEN;
        geld = wellen.startgeld;
        leben = Wellen.LEBEN;
        welle = 0;
        bisZurWelle = 0;
    }

    private void nachschub(Store<EntityStore> store, float dt) {
        bisZumNaechsten -= dt;
        if (bisZumNaechsten > 0 || warten.isEmpty()) return;
        var art = warten.peek();
        // Fliegende verteilen sich über die ganze Breite, der Drache kommt in der Mitte.
        double bahn = art == Wellen.Gegner.DRACHE ? 0 : (warten.size() * 5 % (2 * karte.bahnen + 1)) - karte.bahnen;
        var ort = art.fliegt ? new Vector3d(karte.eingangX, START_IN_DER_LUFT, karte.eingangZ) : new Vector3d(karte.eingangX + (warten.size() % 2 == 0 ? -0.5 : 0.5), STAND + 0.05, karte.eingangZ);
        var npc = NPCPlugin.get().spawnNPC(store, art.rolle, null, ort, new Rotation3f(0, (float) Math.PI, 0));
        if (npc == null) return;
        warten.remove();
        bisZumNaechsten = art.abstand * wellen.dichte(welle);
        var neu = new Laeufer(npc.first(), art);
        neu.zuletzt.set(ort);
        neu.bahn = bahn;
        gegner.add(neu);
        zielGeben(neu, store);
    }

    private void laufen(Store<EntityStore> store, float dt) {
        for (Laeufer g : List.copyOf(gegner)) {
            if (!g.ref.isValid()) {
                // Verschwunden, ohne besiegt zu sein: Er kommt noch einmal.
                gegner.remove(g);
                warten.add(g.art);
                continue;
            }
            if (store.getComponent(g.ref, DeathComponent.getComponentType()) != null) {
                gegner.remove(g);
                gefallen(g, store);
                geld += g.art.lohn;
                verdient += g.art.lohn;
                klang("Muenze", ort(g.ref, store), store);
                continue;
            }
            var ort = ort(g.ref, store);
            if (ort.z > (g.art.fliegt ? MAUER : BURGTOR)) {
                gegner.remove(g);
                store.removeEntity(g.ref, RemoveReason.REMOVE);
                leben = Math.max(0, leben - g.art.schaden);
                klang("Leben", null, store);
                if (leben == 0) {
                    verloren(store);
                    return;
                }
                continue;
            }
            nachwirken(g, store, dt);
            if (g.etappe >= 0 && karte == Karte.SCHATTEN && feld.schritte(ort.x, ort.z) - feld.schritte(feld.blockX(g.etappe) + 1, feld.blockZ(g.etappe) + 1) < ETAPPE_REST) zielGeben(g, store);
            if (ort.distance(g.zuletzt) > 0.7) {
                g.zuletzt.set(ort);
                g.still = 0;
            } else if (!g.art.fliegt && (g.still += dt) > HAENGT_NACH) {
                weiterschieben(g, ort, store);
            }
        }
    }

    /**
     * Bewegt alles, was fliegt, in jedem Takt der Welt ein Stück. Die Flugsteuerung des Spiels lässt Figuren in der Luft stehen,
     * darum rechnet das Programm die Bahn selbst aus: erst über den Fels, dann im Gleitflug herunter und gerade auf die Burg zu.
     */
    void fliegen(Store<EntityStore> store, float dt) {
        bewohner.fliegen(store, dt);
        if (phase != Phase.WELLE) return;
        for (Laeufer g : gegner) {
            if (!g.art.fliegt || !lebt(g, store)) continue;
            g.vereist -= dt;
            g.unterwegs += dt;
            var ort = ort(g.ref, store);
            double z = ort.z + g.art.flugtempo * dt * (g.vereist > 0 ? g.eistempo : 1);
            double t = Math.clamp((z - karte.eingangZ - UEBERM_FELS) / GLEITFLUG, 0, 1);
            double y = FLUGHOEHE + (START_IN_DER_LUFT - FLUGHOEHE) * (1 - t * t * (3 - 2 * t)) + 0.25 * Math.sin(g.unterwegs * 2);
            store.getComponent(g.ref, TransformComponent.getComponentType()).setPosition(new Vector3d(karte.eingangX + (g.bahn - karte.eingangX) * t * t * (3 - 2 * t), y, z));
        }
    }

    /** Hängt ein Gegner fest, etwa an einem Spieler, geht es für ihn ein Feld weiter. */
    private void weiterschieben(Laeufer g, Vector3d ort, Store<EntityStore> store) {
        int zelle = feld.zelle(ort.x, ort.z);
        int weiter = zelle < 0 ? -1 : feld.naechste(zelle);
        Vector3d neu = weiter >= 0 ? feld.mitte(weiter, STAND + 0.05) : new Vector3d(ort.z < 0 ? karte.eingangX + 0.5 : 0.5, STAND + 0.05, ort.z + 2);
        store.getComponent(g.ref, TransformComponent.getComponentType()).setPosition(neu);
        g.zuletzt.set(neu);
        g.still = 0;
    }

    private void geschafft(Store<EntityStore> store) {
        alleGeschosseWeg(store);
        welle++;
        if (welle == wellen.anzahl()) {
            phase = Phase.ENDE;
            titel(text("sieg"), text("sieg.unter").param("anzahl", leben), 6);
            klang("Sieg", null, store);
        } else {
            phase = Phase.BAUEN;
            int belohnung = wellen.belohnung(welle);
            geld += belohnung;
            if (vonSelbst) bisZurWelle = Wellen.BAUZEIT;
            titel(text("geschafft").param("nr", welle), text("geschafft.unter").param("anzahl", belohnung), 4);
            klang("Geschafft", null, store);
        }
    }

    private void verloren(Store<EntityStore> store) {
        gegnerWeg(store);
        phase = Phase.ENDE;
        titel(text("verloren"), text("verloren.unter"), 6);
        klang("Verloren", null, store);
    }

    /** Alle sind mitten in der Welle nach Hause gegangen: Beim nächsten Besuch beginnt sie von vorn, Figuren und Ausgaben bleiben. */
    private void welleAbbrechen(Store<EntityStore> store) {
        gegnerWeg(store);
        phase = Phase.BAUEN;
        geld = Math.max(0, geld - verdient);
        leben = lebenVorher;
    }

    private void gegnerWeg(Store<EntityStore> store) {
        for (Laeufer g : gegner) if (g.ref.isValid()) store.removeEntity(g.ref, RemoveReason.REMOVE);
        gegner.clear();
        warten.clear();
        alleGeschosseWeg(store);
    }

    // ------------------------------------------------------------ Angriffe der Figuren

    private record Schuss(Treffer treffer, Vector3d von, Vector3d richtung) {}

    private void schiessen(Store<EntityStore> store, float dt) {
        var schuesse = new ArrayList<Schuss>();
        for (Turm t : tuerme.values()) {
            t.warten -= dt;
            if (t.warten > 0 || t.ref == null || !t.ref.isValid()) continue;
            Laeufer ziel = zielFuer(t, store);
            if (ziel == null) continue;
            t.warten = t.figur.pause;
            var von = feld.mitte(t.zelle, SCHULTER);
            var auf = new Vector3d(ort(ziel.ref, store)).add(0, 0.7, 0);
            var richtung = new Vector3d(auf).sub(von);
            float blick = (float) Math.atan2(-richtung.x, -richtung.z);
            store.getComponent(t.ref, TransformComponent.getComponentType()).setRotation(new Rotation3f(0, blick, 0));
            store.getComponent(t.ref, HeadRotation.getComponentType()).setRotation(new Rotation3f(0, blick, 0));
            AnimationUtils.playAnimation(t.ref, AnimationSlot.Action, "HB_TD_Figuren", t.figur.rolle + "_Angriff", store);
            if (t.figur.geschoss == null) {
                treffer.add(new Treffer(t, ziel, auf, 0.25f));
                klang("Schwert", von, store);
            } else {
                var neu = new Treffer(t, ziel, auf, (float) (richtung.length() / t.figur.tempo));
                treffer.add(neu);
                schuesse.add(new Schuss(neu, von, richtung.normalize()));
            }
        }
        if (schuesse.isEmpty()) return;
        // Geschosse brauchen einen CommandBuffer, den gibt es nur innerhalb eines Durchgangs.
        store.forEachChunk(PlayerRef.getComponentType(), (chunk, puffer) -> {
            for (Schuss s : schuesse) geschoss(s, puffer);
            schuesse.clear();
        });
    }

    private static void geschoss(Schuss s, CommandBuffer<EntityStore> puffer) {
        var turm = s.treffer.turm;
        var art = ProjectileConfig.getAssetMap().getAsset("HB_TD_" + turm.figur.geschoss);
        if (art != null) s.treffer.geschoss = ProjectileModule.get().spawnProjectile(turm.ref, puffer, art, s.von, s.richtung);
    }

    /** Der Gegner in Reichweite, der dem Burgtor am nächsten ist. */
    private Laeufer zielFuer(Turm t, Store<EntityStore> store) {
        var mitte = feld.mitte(t.zelle, STAND);
        Laeufer bester = null;
        int schritte = 0;
        double nah = 0;
        for (Laeufer g : gegner) {
            if (!lebt(g, store) || g.art.fliegt && !t.figur.trifftLuft) continue;
            var o = ort(g.ref, store);
            double weit = Math.hypot(o.x - mitte.x, o.z - mitte.z);
            if (weit > t.figur.weite(t.stufe)) continue;
            int s = g.art.fliegt ? (int) (BURGTOR - o.z) / 2 : feld.schritte(o.x, o.z);
            if (bester == null || s < schritte || s == schritte && weit < nah) {
                bester = g;
                schritte = s;
                nah = weit;
            }
        }
        return bester;
    }

    private void einschlagen(Store<EntityStore> store, float dt) {
        for (Treffer t : List.copyOf(treffer)) {
            t.zeit -= dt;
            if (t.zeit > 0) continue;
            treffer.remove(t);
            geschossWeg(t, store);
            if (t.turm.ref == null || !t.turm.ref.isValid()) continue;
            boolean dampf = t.turm.kombi() == Kombi.DAMPF;
            double umkreis = t.turm.figur.umkreis + (dampf ? Kombi.DAMPF_UMKREIS : 0);
            if (t.turm.figur.umkreis == 0) {
                if (!lebt(t.ziel, store)) continue;
                treffen(t.turm, t.ziel, 1, true, store);
                if (!dampf) continue;
                umkreis = Kombi.DAMPF_EINZELN;
            }
            boolean einzeln = t.turm.figur.umkreis == 0;
            // Die Kugel platzt dort, wo der Gegner jetzt ist, und trifft alle ringsum.
            var ort = lebt(t.ziel, store) ? new Vector3d(ort(t.ziel.ref, store)).add(0, 0.7, 0) : t.ort;
            if (t.turm.figur == Figur.DRACHE || einzeln) {
                ParticleUtil.spawnParticleEffect(einzeln ? "HB_TD_Dampf" : Element.FEUER.teilchen(), ort, store);
            } else {
                ParticleUtil.spawnParticleEffect("Explosion_Medium", ort, store);
                klang("Knall", ort, store);
            }
            for (Laeufer g : List.copyOf(gegner)) {
                if (!lebt(g, store) || g.art.fliegt && !t.turm.figur.trifftLuft || einzeln && g == t.ziel) continue;
                var o = ort(g.ref, store);
                if (Math.hypot(o.x - ort.x, o.z - ort.z) <= umkreis) treffen(t.turm, g, einzeln ? Kombi.DAMPF_TEIL : 1, !einzeln, store);
            }
        }
    }

    // ------------------------------------------------------------ Schaden und Zauberkräfte

    /** Direkte Treffer springen beim Blitz weiter, übergesprungene nicht noch einmal. */
    private void treffen(Turm turm, Laeufer ziel, float teil, boolean direkt, Store<EntityStore> store) {
        float menge = turm.figur.schaden(turm.stufe) * teil;
        var ort = new Vector3d(ort(ziel.ref, store)).add(0, 0.8, 0);
        String kraft = turm.kraft();
        if (kraft != null) {
            Kombi kombi = turm.kombi();
            ParticleUtil.spawnParticleEffect("HB_TD_" + kraft, ort, store);
            float dauer = 0;
            if (turm.hat(Element.EIS)) {
                ziel.eistempo = kombi == Kombi.FROSTGIFT ? Kombi.FROST_TEMPO : Element.EIS_TEMPO;
                ziel.vereist = Element.EIS_DAUER;
                // Mit Eis nur so lange einfärben, wie es auch bremst, denn das macht derselbe Effekt.
                dauer = Element.EIS_DAUER;
            }
            if (turm.hat(Element.FEUER)) {
                ziel.brandschaden = Math.max(ziel.brennt > 0 ? ziel.brandschaden : 0, menge * Element.FEUER_TEIL);
                ziel.brennt = Element.FEUER_DAUER;
                if (dauer == 0) dauer = Element.FEUER_DAUER;
            }
            if (turm.hat(Element.GIFT)) {
                if (ziel.gift.size() == Element.GIFT_HOECHSTENS) ziel.gift.remove();
                ziel.gift.add(new Gift(menge * Element.GIFT_TEIL * (kombi == Kombi.FROSTGIFT ? Kombi.FROST_GIFT : 1)));
                if (dauer == 0) dauer = Element.GIFT_DAUER;
            }
            if (kombi == Kombi.GIFTSTURM) ziel.ansteckend = Element.GIFT_DAUER;
            if (kombi == Kombi.DRACHENFEUER) {
                ziel.sprengkraft = Math.max(ziel.zuendet > 0 ? ziel.sprengkraft : 0, menge * Kombi.EXPLOSION_TEIL);
                ziel.zuendet = Kombi.FEUER_DAUER;
            }
            if (dauer > 0) effekt(ziel, "HB_TD_" + kraft, dauer, store);
            if (direkt && turm.hat(Element.BLITZ)) ueberspringen(turm, ziel, ort, store);
        }
        schaden(turm.ref, ziel, menge, turm.figur.geschoss == null ? "Physical" : "Projectile", store);
    }

    /** Der Blitz springt auf die nächsten Gegner über. Auch er erreicht Fliegende nur vom Bogen aus. */
    private void ueberspringen(Turm turm, Laeufer von, Vector3d ort, Store<EntityStore> store) {
        Kombi kombi = turm.kombi();
        int spruenge = kombi == Kombi.EISSTURM ? Kombi.EISSTURM_SPRUENGE : kombi == Kombi.PLASMA ? Kombi.PLASMA_SPRUENGE : Element.BLITZ_SPRUENGE;
        for (Laeufer g : naechste(von, ort, Element.BLITZ_WEITE, spruenge, turm.figur.trifftLuft, store)) {
            funken(ort, g, store);
            treffen(turm, g, kombi == Kombi.PLASMA ? Kombi.PLASMA_TEIL : Element.BLITZ_TEIL, false, store);
        }
        klang("Blitz", ort, store);
    }

    /** Die nächsten lebenden Gegner um diesen Ort. */
    private List<Laeufer> naechste(Laeufer ausser, Vector3d ort, double weite, int hoechstens, boolean auchFliegende, Store<EntityStore> store) {
        return gegner.stream()
                .filter(g -> g != ausser && lebt(g, store) && (auchFliegende || !g.art.fliegt) && ort(g.ref, store).distance(ort) <= weite)
                .sorted(Comparator.comparingDouble(g -> ort(g.ref, store).distance(ort)))
                .limit(hoechstens).toList();
    }

    private static void funken(Vector3d von, Laeufer g, Store<EntityStore> store) {
        var nach = new Vector3d(ort(g.ref, store)).add(0, 0.8, 0);
        for (int i = 1; i < 5; i++) ParticleUtil.spawnParticleEffect("HB_TD_Funke", new Vector3d(von).lerp(nach, i / 5.0), store);
    }

    /** Giftsturm und Drachenfeuer wirken erst, wenn ein Gegner fällt. */
    private void gefallen(Laeufer g, Store<EntityStore> store) {
        var ort = new Vector3d(ort(g.ref, store)).add(0, 0.8, 0);
        if (g.ansteckend > 0 && !g.gift.isEmpty()) {
            for (Laeufer n : naechste(g, ort, Kombi.GIFTSTURM_WEITE, Kombi.GIFTSTURM_ERBEN, g.art.fliegt, store)) {
                funken(ort, n, store);
                for (Gift x : g.gift) {
                    if (n.gift.size() == Element.GIFT_HOECHSTENS) n.gift.remove();
                    n.gift.add(new Gift(x));
                }
                n.ansteckend = g.ansteckend;
                effekt(n, "HB_TD_" + Kombi.GIFTSTURM.kennung, g.ansteckend, store);
            }
        }
        if (g.zuendet > 0) {
            ParticleUtil.spawnParticleEffect("Explosion_Medium", ort, store);
            ParticleUtil.spawnParticleEffect("HB_TD_" + Kombi.DRACHENFEUER.kennung, ort, store);
            klang("Knall", ort, store);
            for (Laeufer n : naechste(g, ort, Kombi.EXPLOSION_WEITE, Integer.MAX_VALUE, g.art.fliegt, store)) schaden(irgendeineFigur(), n, g.sprengkraft, "Fire", store);
        }
    }

    /** Färbt den Gegner ein, Eis bremst ihn dabei auch. */
    private static void effekt(Laeufer g, String name, float dauer, Store<EntityStore> store) {
        var wirkung = store.getComponent(g.ref, EffectControllerComponent.getComponentType());
        var art = EntityEffect.getAssetMap().getAsset(name);
        if (wirkung != null && art != null) wirkung.addEffect(g.ref, art, dauer, OverlapBehavior.OVERWRITE, store);
    }

    /** Feuer und Gift schaden weiter, zweimal in der Sekunde. */
    private void nachwirken(Laeufer g, Store<EntityStore> store, float dt) {
        g.ansteckend -= dt;
        g.zuendet -= dt;
        if (g.brennt > 0) {
            g.brennt -= dt;
            g.bisZumBrand += dt;
            if (g.bisZumBrand >= 0.5f) {
                g.bisZumBrand -= 0.5f;
                schaden(irgendeineFigur(), g, g.brandschaden / 2, "Fire", store);
            }
        }
        if (g.gift.isEmpty() || !lebt(g, store)) return;
        g.gift.forEach(x -> x.rest -= dt);
        g.gift.removeIf(x -> x.rest <= 0);
        g.bisZumGift += dt;
        if (g.bisZumGift < 0.5f) return;
        g.bisZumGift -= 0.5f;
        float summe = 0;
        for (Gift x : g.gift) summe += x.schaden;
        if (summe > 0) schaden(irgendeineFigur(), g, summe / 2, "Physical", store);
    }

    /** Schaden zählt nur von einer Figur. Die, die es angezündet hat, kann schon verkauft sein. */
    private Ref<EntityStore> irgendeineFigur() {
        for (Turm t : tuerme.values()) if (t.ref != null && t.ref.isValid()) return t.ref;
        return null;
    }

    private void schaden(Ref<EntityStore> figur, Laeufer ziel, float menge, String ursache, Store<EntityStore> store) {
        if (figur == null || !lebt(ziel, store)) return;
        int art = DamageCause.getAssetMap().getIndex(ursache);
        DamageSystems.executeDamage(ziel.ref, store, new Damage(new Damage.EntitySource(figur), art, menge / wellen.haerte(welle)));
    }

    /** Das Geschoss ist nur fürs Auge und verschwindet, sobald der Treffer zählt. */
    private static void geschossWeg(Treffer t, Store<EntityStore> store) {
        if (t.geschoss != null && t.geschoss.isValid()) store.removeEntity(t.geschoss, RemoveReason.REMOVE);
    }

    private void alleGeschosseWeg(Store<EntityStore> store) {
        for (Treffer t : treffer) geschossWeg(t, store);
        treffer.clear();
    }

    private static boolean lebt(Laeufer g, Store<EntityStore> store) {
        return g.ref.isValid() && store.getComponent(g.ref, DeathComponent.getComponentType()) == null;
    }

    // ------------------------------------------------------------ Kleine Helfer

    private Store<EntityStore> store() {
        return welt.get().getEntityStore().getStore();
    }

    private static Vector3d ort(Ref<EntityStore> ref, Store<EntityStore> store) {
        return store.getComponent(ref, TransformComponent.getComponentType()).getPosition();
    }

    /** Alle Spieler, die gerade wirklich in dieser Welt stehen. */
    private List<PlayerRef> spieler(Store<EntityStore> store) {
        var liste = new ArrayList<PlayerRef>();
        for (PlayerRef p : welt.get().getPlayerRefs()) {
            var ref = p.getReference();
            if (ref != null && ref.isValid() && ref.getStore() == store
                    && store.getComponent(ref, TransformComponent.getComponentType()) != null) liste.add(p);
        }
        return liste;
    }

    static Message text(String schluessel) {
        return Message.translation("server.hb.td." + schluessel);
    }

    private static void melde(PlayerRef p, String schluessel, NotificationStyle art) {
        NotificationUtil.sendNotification(p.getPacketHandler(), text(schluessel), art);
    }

    private void titel(Message oben, Message unten, float sekunden) {
        for (PlayerRef p : spieler(store())) {
            EventTitleUtil.showEventTitleToPlayer(p, oben, unten, EventTitleStyle.Major, null, sekunden, 0.4f, 0.6f);
        }
    }

    /** Ohne Ort hören ihn alle gleich laut. */
    private static void klang(String name, Vector3d ort, Store<EntityStore> store) {
        int nr = SoundEvent.getAssetMap().getIndex("SFX_HB_TD_" + name);
        if (ort == null) SoundUtil.playSoundEvent2d(nr, SoundCategory.SFX, store);
        else SoundUtil.playSoundEvent3d(nr, SoundCategory.SFX, ort, store);
    }
}
