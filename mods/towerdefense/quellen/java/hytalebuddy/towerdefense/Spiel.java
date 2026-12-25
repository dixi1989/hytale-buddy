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
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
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
        private Ref<EntityStore> ref;
        private float warten;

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

        private Laeufer(Ref<EntityStore> ref, Wellen.Gegner art) {
            this.ref = ref;
            this.art = art;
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
    private static final double EINGANG = -23;
    private static final double BURGTOR = 18.5;
    private static final double ZIEL = 21;
    /** Höhe, aus der eine Figur schießt: Sockel und Schulter. */
    private static final double SCHULTER = STAND + 2.4;

    private static final String GEGNER = "HB_TD_";
    private static final float HAENGT_NACH = 5;

    private static final Map<World, Spiel> SPIELE = Collections.synchronizedMap(new WeakHashMap<>());

    private final java.lang.ref.WeakReference<World> welt;
    private final Feld feld = new Feld();
    private final Map<Integer, Turm> tuerme = new TreeMap<>();
    private final List<Laeufer> gegner = new ArrayList<>();
    private final ArrayDeque<Wellen.Gegner> warten = new ArrayDeque<>();
    private final List<Treffer> treffer = new ArrayList<>();
    private Phase phase = Phase.BAUEN;
    private boolean aufgebaut;
    private int geld = Wellen.STARTGELD;
    private int leben = Wellen.LEBEN;
    private int welle;
    /** Stand beim Start der Welle, falls alle mittendrin nach Hause gehen. */
    private int verdient;
    private int lebenVorher;
    private float bisZumNaechsten;
    private float bisZurKontrolle;
    private boolean zielSeite;

    private Spiel(World welt) {
        this.welt = new java.lang.ref.WeakReference<>(welt);
    }

    static boolean istBurg(World welt) {
        return TowerDefense.WELT.equalsIgnoreCase(welt.getName());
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

    int geld() {
        return geld;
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
        bisZurKontrolle -= dt;
        if (bisZurKontrolle <= 0) {
            bisZurKontrolle = 1;
            figurenPruefen(store);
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

    private void anzeigen(List<PlayerRef> spieler, Store<EntityStore> store) {
        int rest = gegner.size() + warten.size();
        Message hinweis = switch (phase) {
            case BAUEN -> text("bauzeit");
            case WELLE -> text("gegner").param("anzahl", rest);
            case ENDE -> text("ende");
        };
        String stand = geld + "/" + leben + "/" + welle + "/" + phase + "/" + rest;
        for (PlayerRef p : spieler) {
            Anzeige.zeigen(p, store, stand, text("muenzen").param("anzahl", geld), text("leben").param("anzahl", leben),
                    text("welle").param("nr", Math.min(welle + 1, Wellen.ANZAHL)).param("alle", Wellen.ANZAHL), hinweis);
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
        for (Laeufer g : gegner) if (g.ref.isValid()) orte.add(ort(g.ref, store));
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
        sockel(zelle, "HB_TD_Sockel");
        aufstellen(turm, store);
        tuerme.put(zelle, turm);
        geld -= figur.preis(1);
        wegGeaendert(store);
        klang("Bauen", Feld.mitte(zelle, STAND), store);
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
        klang("Ausbau", Feld.mitte(zelle, STAND), store);
        return null;
    }

    Message verkaufen(int zelle) {
        if (phase == Phase.ENDE) return text("vorbei");
        Turm turm = tuerme.remove(zelle);
        if (turm == null) return null;
        var store = store();
        geld += turm.figur.verkaufspreis(turm.stufe);
        if (turm.ref != null && turm.ref.isValid()) store.removeEntity(turm.ref, RemoveReason.REMOVE);
        sockel(zelle, "Empty");
        wegGeaendert(store);
        klang("Muenze", Feld.mitte(zelle, STAND), store);
        return null;
    }

    private Message zuTeuer(int preis) {
        return geld >= preis ? null : text("zuteuer").param("anzahl", preis - geld);
    }

    private static boolean nahAn(Vector3d ort, int zelle, double rand) {
        return Math.abs(ort.x - Feld.blockX(zelle) - 1) < 1 + rand && Math.abs(ort.z - Feld.blockZ(zelle) - 1) < 1 + rand;
    }

    private void aufstellen(Turm turm, Store<EntityStore> store) {
        // Blick nach Norden, den Gegnern entgegen
        var npc = NPCPlugin.get().spawnNPC(store, turm.figur.npc(turm.stufe), null, Feld.mitte(turm.zelle, STAND + 1.01), new Rotation3f());
        turm.ref = npc == null ? null : npc.first();
        if (turm.ref == null) return;
        var benutzen = new Interactions(Map.of(InteractionType.Use, "Root_HB_TD_Bauen"));
        benutzen.setInteractionHint("server.interactionHints.hb_td_figur");
        store.putComponent(turm.ref, Interactions.getComponentType(), benutzen);
        store.putComponent(turm.ref, Interactable.getComponentType(), Interactable.INSTANCE);
    }

    private boolean sockel(int zelle, String block) {
        boolean alle = true;
        for (int i = 0; i < 4; i++) alle &= setzen(Feld.blockX(zelle) + i % 2, Feld.BODEN + 1, Feld.blockZ(zelle) + i / 2, block);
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
        for (Laeufer g : gegner) if (g.ref.isValid()) zielGeben(g.ref, store);
    }

    private void zielGeben(Ref<EntityStore> ref, Store<EntityStore> store) {
        MarkedEntitySupport.get(ref, store).getStoredPosition(0).set(zielSeite ? 0.5 : -0.5, STAND, ZIEL);
    }

    /** Ohne Speicherstand beginnt jede neu geladene Welt mit einem leeren Feld. */
    private boolean feldLeeren(Store<EntityStore> store) {
        for (int zelle = 0; zelle < Feld.BREIT * Feld.TIEF; zelle++) {
            if (!feld.istHecke(zelle) && !tuerme.containsKey(zelle) && !sockel(zelle, "Empty")) return false;
        }
        feld.neuBerechnen(tuerme.keySet());
        fremdeEntfernen(store);
        return true;
    }

    /** Schlief dieser Teil der Welt, sind die Figuren weg oder doppelt da. Danach steht jede genau einmal. */
    private void figurenPruefen(Store<EntityStore> store) {
        for (Turm t : tuerme.values()) if (t.ref == null || !t.ref.isValid()) aufstellen(t, store);
        fremdeEntfernen(store);
    }

    private void fremdeEntfernen(Store<EntityStore> store) {
        var bekannt = new HashSet<Ref<EntityStore>>();
        for (Turm t : tuerme.values()) if (t.ref != null) bekannt.add(t.ref);
        for (Laeufer g : gegner) bekannt.add(g.ref);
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
                phase = Phase.WELLE;
                warten.addAll(Wellen.gegner(welle));
                bisZumNaechsten = 0;
                verdient = 0;
                lebenVorher = leben;
                titel(text("welle").param("nr", welle + 1).param("alle", Wellen.ANZAHL),
                        Wellen.mitTroll(welle) ? text("boss") : text("welle.unter").param("anzahl", warten.size()), 3);
                klang("Welle", null, store);
            }
        }
    }

    private void neuesSpiel(Store<EntityStore> store) {
        for (Turm t : List.copyOf(tuerme.values())) {
            if (t.ref != null && t.ref.isValid()) store.removeEntity(t.ref, RemoveReason.REMOVE);
            sockel(t.zelle, "Empty");
        }
        tuerme.clear();
        feld.neuBerechnen(tuerme.keySet());
        phase = Phase.BAUEN;
        geld = Wellen.STARTGELD;
        leben = Wellen.LEBEN;
        welle = 0;
    }

    private void nachschub(Store<EntityStore> store, float dt) {
        bisZumNaechsten -= dt;
        if (bisZumNaechsten > 0 || warten.isEmpty()) return;
        var art = warten.peek();
        var ort = new Vector3d(warten.size() % 2 == 0 ? -0.5 : 0.5, STAND + 0.05, EINGANG);
        var npc = NPCPlugin.get().spawnNPC(store, art.rolle, null, ort, new Rotation3f(0, (float) Math.PI, 0));
        if (npc == null) return;
        warten.remove();
        bisZumNaechsten = art == Wellen.Gegner.KOBOLD ? 1.1f : 1.8f;
        var neu = new Laeufer(npc.first(), art);
        neu.zuletzt.set(ort);
        gegner.add(neu);
        zielGeben(neu.ref, store);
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
                geld += g.art.lohn;
                verdient += g.art.lohn;
                klang("Muenze", ort(g.ref, store), store);
                continue;
            }
            var ort = ort(g.ref, store);
            if (ort.z > BURGTOR) {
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
            if (ort.distance(g.zuletzt) > 0.7) {
                g.zuletzt.set(ort);
                g.still = 0;
            } else if ((g.still += dt) > HAENGT_NACH) {
                weiterschieben(g, ort, store);
            }
        }
    }

    /** Hängt ein Gegner fest, etwa an einem Spieler, geht es für ihn ein Feld weiter. */
    private void weiterschieben(Laeufer g, Vector3d ort, Store<EntityStore> store) {
        int zelle = Feld.zelle(ort.x, ort.z);
        int weiter = zelle < 0 ? -1 : feld.naechste(zelle);
        Vector3d neu = weiter >= 0 ? Feld.mitte(weiter, STAND + 0.05) : new Vector3d(0.5, STAND + 0.05, ort.z + 2);
        store.getComponent(g.ref, TransformComponent.getComponentType()).setPosition(neu);
        g.zuletzt.set(neu);
        g.still = 0;
    }

    private void geschafft(Store<EntityStore> store) {
        alleGeschosseWeg(store);
        welle++;
        if (welle == Wellen.ANZAHL) {
            phase = Phase.ENDE;
            titel(text("sieg"), text("sieg.unter").param("anzahl", leben), 6);
            klang("Sieg", null, store);
        } else {
            phase = Phase.BAUEN;
            geld += Wellen.BELOHNUNG;
            titel(text("geschafft").param("nr", welle), text("geschafft.unter").param("anzahl", Wellen.BELOHNUNG), 4);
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
            var von = Feld.mitte(t.zelle, SCHULTER);
            var auf = new Vector3d(ort(ziel.ref, store)).add(0, 0.7, 0);
            var richtung = new Vector3d(auf).sub(von);
            float blick = (float) Math.atan2(-richtung.x, -richtung.z);
            store.getComponent(t.ref, TransformComponent.getComponentType()).setRotation(new Rotation3f(0, blick, 0));
            store.getComponent(t.ref, HeadRotation.getComponentType()).setRotation(new Rotation3f(0, blick, 0));
            AnimationUtils.playAnimation(t.ref, AnimationSlot.Action, "HB_TD_Figuren", t.figur.rolle + "_Angriff", store);
            if (t.figur.tempo == 0) {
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
        var art = ProjectileConfig.getAssetMap().getAsset(turm.figur == Figur.MAGIER ? "HB_TD_Kugel" : "HB_TD_Pfeil");
        if (art != null) s.treffer.geschoss = ProjectileModule.get().spawnProjectile(turm.ref, puffer, art, s.von, s.richtung);
    }

    /** Der Gegner in Reichweite, der dem Burgtor am nächsten ist. */
    private Laeufer zielFuer(Turm t, Store<EntityStore> store) {
        var mitte = Feld.mitte(t.zelle, STAND);
        Laeufer bester = null;
        int schritte = 0;
        double nah = 0;
        for (Laeufer g : gegner) {
            if (!lebt(g, store)) continue;
            var o = ort(g.ref, store);
            double weit = Math.hypot(o.x - mitte.x, o.z - mitte.z);
            if (weit > t.figur.weite(t.stufe)) continue;
            int s = feld.schritte(o.x, o.z);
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
            if (t.turm.figur.umkreis == 0) {
                if (lebt(t.ziel, store)) schaden(t, t.ziel, store);
                continue;
            }
            // Die Kugel platzt dort, wo der Gegner jetzt ist, und trifft alle ringsum.
            var ort = lebt(t.ziel, store) ? new Vector3d(ort(t.ziel.ref, store)).add(0, 0.7, 0) : t.ort;
            ParticleUtil.spawnParticleEffect("Explosion_Medium", ort, store);
            klang("Knall", ort, store);
            for (Laeufer g : gegner) {
                if (!lebt(g, store)) continue;
                var o = ort(g.ref, store);
                if (Math.hypot(o.x - ort.x, o.z - ort.z) <= t.turm.figur.umkreis) schaden(t, g, store);
            }
        }
    }

    /** Das Geschoss ist nur fürs Auge und verschwindet, sobald der Treffer zählt. */
    private static void geschossWeg(Treffer t, Store<EntityStore> store) {
        if (t.geschoss != null && t.geschoss.isValid()) store.removeEntity(t.geschoss, RemoveReason.REMOVE);
    }

    private void alleGeschosseWeg(Store<EntityStore> store) {
        for (Treffer t : treffer) geschossWeg(t, store);
        treffer.clear();
    }

    private static void schaden(Treffer t, Laeufer ziel, Store<EntityStore> store) {
        int art = DamageCause.getAssetMap().getIndex(t.turm.figur.tempo == 0 ? "Physical" : "Projectile");
        DamageSystems.executeDamage(ziel.ref, store, new Damage(new Damage.EntitySource(t.turm.ref), art, t.turm.figur.schaden(t.turm.stufe)));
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
