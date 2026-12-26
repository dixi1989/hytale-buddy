package hytalebuddy.football;

import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.AnimationSlot;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.EventTitleStyle;
import com.hypixel.hytale.protocol.packets.interface_.NotificationStyle;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.model.config.Model;
import com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.AnimationUtils;
import com.hypixel.hytale.server.core.entity.UUIDComponent;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.component.BoundingBox;
import com.hypixel.hytale.server.core.modules.entity.component.HeadRotation;
import com.hypixel.hytale.server.core.modules.entity.component.Invulnerable;
import com.hypixel.hytale.server.core.modules.entity.component.ModelComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.item.ItemComponent;
import com.hypixel.hytale.server.core.modules.entity.teleport.Teleport;
import com.hypixel.hytale.server.core.modules.entity.tracker.NetworkId;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.ParticleUtil;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.core.util.EventTitleUtil;
import com.hypixel.hytale.server.core.util.NotificationUtil;
import com.hypixel.hytale.server.npc.NPCPlugin;
import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.role.support.MarkedEntitySupport;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.WeakHashMap;
import org.joml.Vector3d;

/**
 * Der Ablauf im Stadion: üben, Anstoß, Spiel, Torjubel. Läuft immer im Faden der Stadion-Welt, in jedem Takt.
 * Die Spieler sind Blau und greifen nach Norden an, der Computer ist Rot. Beide Teams haben einen Torwart des Computers.
 */
final class Spiel {
    private enum Phase { TRAINING, ANSTOSS, LAEUFT, JUBEL }

    private static final float SPIELZEIT = 180;
    private static final int TORE_ZUM_SIEG = 5;
    private static final double ANSTOSS_ZEIT = 3;
    private static final double JUBEL_ZEIT = 4;
    private static final int HOECHSTENS_ROT = 6;

    /** So nah muss der Ball an den Füßen sein, damit man ihn bekommt. */
    private static final double FUSS = 1.1;
    /** Beim Schießen darf er etwas weiter weg sein. */
    private static final double SCHUSSWEITE = 2.2;
    private static final double VERLOREN = 2.6;
    /** Schnellere Bälle prallen von Feldspielern ab. */
    private static final double ZU_SCHNELL = 15;
    private static final double KOERPER = 1.8;
    private static final double PASS = 13;
    private static final double SCHUSS = 23;

    private static final double TRICK_DAUER = 1.3;
    private static final double TRICK_PAUSE = 3.5;
    private static final double TRICK_WEIT = 4.5;
    private static final double BENOMMEN = 1.6;
    private static final double GRAETSCHE = 3;
    private static final double SPIELER_NIMMT_AB = 0.3;

    private static final double HAELT_BALL = 1.3;
    private static final double[] SEITE = {0, -9, 9, -4, 5, 12};

    private static final String TEXT = "server.hb.football.";
    private static final String ROLLE = "HB_Football_";
    private static final String TRICK = "HB_Football_Trick";
    private static final String AM_BALL = "HB_Football_Am_Ball";

    private static final Map<World, Spiel> SPIELE = Collections.synchronizedMap(new WeakHashMap<>());

    private final java.lang.ref.WeakReference<World> welt;
    private final Random zufall = new Random();
    private final Map<UUID, Figur> menschen = new java.util.LinkedHashMap<>();
    private final List<Figur> computer = new ArrayList<>();
    private final Ball ball = new Ball();
    private Ref<EntityStore> ballRef;
    private float dreh;
    private float ballBlick;

    private Phase phase = Phase.TRAINING;
    /** Restzeit von Anstoß und Jubel. */
    private double warten;
    private float uhr;
    private int nummer = 1;
    private Stufe stufe = Stufe.von(1);
    private int blau;
    private int rot;
    private boolean anstossBlau = true;

    private Figur besitzer;
    private double seitBall;
    private Figur letzter;
    private int schussNummer;
    private double prallPause;
    private double seitDruck = 99;
    private double langsam;
    private double anzeigen;

    private Spiel(World welt) {
        this.welt = new java.lang.ref.WeakReference<>(welt);
        ball.lege(Platz.MITTE, Platz.MITTE);
    }

    static boolean istStadion(World welt) {
        return Football.WELT.equalsIgnoreCase(welt.getName());
    }

    static Spiel von(World welt) {
        return SPIELE.computeIfAbsent(welt, Spiel::new);
    }

    // ------------------------------------------------------------ Knöpfe

    void starten(PlayerRef spieler, int stufenNummer) {
        var store = store();
        lesen(store);
        if (menschen.isEmpty()) return;
        if (phase != Phase.TRAINING) {
            if (seitDruck < 4) {
                aufhoeren(store);
                for (Figur m : menschen.values()) hinweis(m.mensch, text("abbruch"), NotificationStyle.Default);
            } else {
                seitDruck = 0;
                hinweis(spieler, text("laeuft"), NotificationStyle.Warning);
            }
            return;
        }
        nummer = Math.max(1, Math.min(3, stufenNummer));
        stufe = Stufe.von(nummer);
        blau = 0;
        rot = 0;
        uhr = SPIELZEIT;
        anstossBlau = true;
        aufstellen(store);
        anstoss(store);
        titel(text("anstoss"), text("anstoss.unter").param("tore", TORE_ZUM_SIEG), 2.5f);
    }

    void schuss(PlayerRef spieler, boolean hart) {
        var store = store();
        lesen(store);
        Figur f = menschen.get(spieler.getUuid());
        if (f == null || phase == Phase.ANSTOSS || phase == Phase.JUBEL) return;
        AnimationUtils.playAnimation(f.ref, AnimationSlot.Action, "HB_Football", "Spieler_Schuss", true, store);
        boolean frei = besitzer == null && ball.abstand(f.ort) < SCHUSSWEITE && ball.ort.y - f.ort.y < 2.4;
        if (besitzer != f && !frei) return;
        double richtung = zielhilfe(f, f.blick, hart);
        double hoch = Platz.begrenze(f.neigung, 0, 0.55) + (hart ? 0.13 : 0.03);
        schiesse(f, richtung, hoch, hart ? SCHUSS : PASS, store);
    }

    void trick(PlayerRef spieler) {
        var store = store();
        lesen(store);
        Figur f = menschen.get(spieler.getUuid());
        if (f == null || f.pause > 0 || phase == Phase.ANSTOSS || phase == Phase.JUBEL) return;
        if (besitzer == f) {
            f.pause = TRICK_PAUSE;
            f.schutz = TRICK_DAUER;
            for (Figur c : computer) {
                if (c.blau || c.abstand(f) > TRICK_WEIT) continue;
                c.benommen = BENOMMEN;
                c.druck = 0;
                AnimationUtils.playAnimation(c.ref, AnimationSlot.Action, "HB_Football", "Taumeln", store);
            }
            effekt(f, AM_BALL, false, store);
            effekt(f, TRICK, true, store);
        } else {
            // Ohne Ball: dazwischengehen
            boolean erreichbar = ball.abstand(f.ort) < GRAETSCHE && ball.ort.y - f.ort.y < 1.5;
            f.pause = 1;
            if (erreichbar && (besitzer == null || besitzer.mensch == null && !besitzer.torwart && besitzer.schutz <= 0)) {
                if (besitzer != null) besitzer.sperre = 1.2;
                bekommt(f, store);
            }
        }
        AnimationUtils.playAnimation(f.ref, AnimationSlot.Action, "HB_Football", "Spieler_Trick", true, store);
        klang("Trick", f.ort, store);
    }

    // ------------------------------------------------------------ Takt

    void takt(float dt) {
        var store = store();
        lesen(store);
        if (menschen.isEmpty()) {
            if (phase != Phase.TRAINING) aufhoeren(store);
            return;
        }
        seitDruck += dt;
        langsam -= dt;
        if (langsam <= 0) {
            langsam = 1;
            aufraeumen(store);
            Tafel.zeigen(welt.get(), blau, rot);
            for (Figur m : menschen.values()) {
                if (!Schuhe.dabei(m.ref, store) && !Schuhe.geben(m.mensch, store)) hinweis(m.mensch, text("voll"), NotificationStyle.Warning);
                if (besitzer == m && m.schutz <= 0) effekt(m, AM_BALL, true, store);
            }
        }
        for (Figur f : menschen.values()) f.warte(dt);
        for (Figur f : computer) f.warte(dt);
        switch (phase) {
            case TRAINING -> {
                balltakt(dt, store);
                if (ball.imTor() != 0) {
                    if (warten == 0) klang("Jubel", null, store);
                    warten += dt;
                    if (warten > 2) zurMitte(Platz.MITTE);
                }
            }
            case ANSTOSS -> {
                warten -= dt;
                denken(dt, store);
                if (warten <= 0) {
                    phase = Phase.LAEUFT;
                    klang("Pfiff", null, store);
                }
            }
            case LAEUFT -> {
                uhr -= dt;
                denken(dt, store);
                balltakt(dt, store);
                int tor = ball.imTor();
                if (tor != 0) tor(tor < 0, store);
                else if (uhr <= 0) abpfiff(store);
            }
            case JUBEL -> {
                warten -= dt;
                if (besitzer != null) besitzer = null;
                ball.rolle(dt);
                for (Figur c : computer) laufe(c, c.ort.x, c.ort.z, store);
                if (warten <= 0) {
                    if (blau >= TORE_ZUM_SIEG || rot >= TORE_ZUM_SIEG) abpfiff(store);
                    else anstoss(store);
                }
            }
        }
        ballZeigen(dt, store);
        anzeigen -= dt;
        if (anzeigen <= 0) {
            anzeigen = 0.2;
            for (Figur m : menschen.values()) anzeige(m, store);
        }
    }

    /** Wer ist da, wo steht er und wohin schaut er? */
    private void lesen(Store<EntityStore> store) {
        var da = new HashSet<UUID>();
        for (PlayerRef p : welt.get().getPlayerRefs()) {
            var ref = p.getReference();
            if (ref == null || !ref.isValid() || ref.getStore() != store || store.getComponent(ref, TransformComponent.getComponentType()) == null) continue;
            da.add(p.getUuid());
            Figur alt = menschen.get(p.getUuid());
            if (alt == null || !alt.ref.equals(ref)) {
                if (alt != null && besitzer == alt) besitzer = null;
                menschen.put(p.getUuid(), new Figur(ref, p, true, false, menschen.size()));
            }
        }
        menschen.keySet().retainAll(da);
        computer.removeIf(c -> !c.ref.isValid());
        for (Figur m : menschen.values()) lies(m, store);
        for (Figur c : computer) lies(c, store);
        if (besitzer != null && !menschen.containsValue(besitzer) && !computer.contains(besitzer)) besitzer = null;
    }

    private static void lies(Figur f, Store<EntityStore> store) {
        var lage = store.getComponent(f.ref, TransformComponent.getComponentType());
        f.ort.set(lage.getPosition());
        var kopf = store.getComponent(f.ref, HeadRotation.getComponentType());
        var blick = kopf == null ? lage.getRotation() : kopf.getRotation();
        f.blick = blick.yaw();
        f.neigung = blick.pitch();
    }

    // ------------------------------------------------------------ Ball

    private void balltakt(float dt, Store<EntityStore> store) {
        prallPause -= dt;
        abnehmen(dt, store);
        if (besitzer == null) {
            var treffer = ball.rolle(dt);
            if (treffer != Ball.Treffer.NICHTS && prallPause <= 0 && ball.waagerecht() > 3) {
                prallPause = 0.3;
                klang(treffer == Ball.Treffer.PFOSTEN ? "Pfosten" : "Prall", ball.ort, store);
            }
            if (ball.imTor() == 0) annehmen(store);
            return;
        }
        seitBall += dt;
        double sin = -Math.sin(besitzer.blick);
        double cos = -Math.cos(besitzer.blick);
        if (besitzer.torwart) {       // in den Händen
            ball.ort.set(besitzer.ort.x + sin * 0.55, besitzer.ort.y + 1.05, besitzer.ort.z + cos * 0.55);
            ball.tempo.set(0, 0, 0);
            return;
        }
        if (besitzer.mensch == null) {     // Figuren des Computers führen den Ball in Laufrichtung
            double x = besitzer.ziel.x - besitzer.ort.x;
            double z = besitzer.ziel.z - besitzer.ort.z;
            double weit = Math.hypot(x, z);
            if (weit > 0.6) {
                sin = x / weit;
                cos = z / weit;
            }
        }
        double vor = 0.95 + 0.18 * Math.sin(seitBall * 9);
        double seitlich = 0;
        if (besitzer.mensch != null && besitzer.schutz > 0 && besitzer.pause > TRICK_PAUSE - 0.6) {     // der Übersteiger: einmal links, einmal rechts
            seitlich = 0.75 * Math.sin((TRICK_PAUSE - besitzer.pause) / 0.6 * 2 * Math.PI);
        }
        ball.folge(besitzer.ort.x + sin * vor - cos * seitlich, besitzer.ort.z + cos * vor + sin * seitlich, dt);
        if (ball.abstand(besitzer.ort) > VERLOREN || Math.abs(besitzer.ort.y - Platz.BODEN) > 2.5) {
            verliert(store);
            double t = ball.tempo.length();
            if (t > 4) ball.tempo.mul(4 / t);     // rollt nur ein Stück weiter
        }
    }

    /** Freier Ball: Der Nächste bekommt ihn, ein Torwart versucht zu halten, harte Schüsse prallen ab. */
    private void annehmen(Store<EntityStore> store) {
        for (Figur c : List.copyOf(computer)) {
            if (c.torwart && c.sperre <= 0 && c.benommen <= 0 && ball.abstand(c.ort) < 1.35 && ball.ort.y - c.ort.y < 2.5 && haelt(c, store)) return;
        }
        Figur nah = null;
        double best = FUSS;
        for (Figur f : alle()) {
            if (f.torwart || f.sperre > 0 || f.benommen > 0) continue;
            double weit = ball.abstand(f.ort);
            double hoch = ball.ort.y - f.ort.y;
            if (weit >= best || hoch < -0.5 || hoch > KOERPER) continue;
            nah = f;
            best = weit;
        }
        if (nah == null) return;
        if (ball.tempo.length() > ZU_SCHNELL) {
            ball.tempo.mul(-0.25);
            nah.sperre = 0.3;
            klang("Prall", ball.ort, store);
        } else if (ball.ort.y - nah.ort.y < 1.3) {
            bekommt(nah, store);
        } else {
            ball.tempo.mul(0.4, 1, 0.4);
        }
    }

    private boolean haelt(Figur torwart, Store<EntityStore> store) {
        boolean eigener = letzter != null && letzter.blau == torwart.blau;
        if (!eigener && ball.waagerecht() > 5) {
            if (torwart.geprueft == schussNummer) return false;
            torwart.geprueft = schussNummer;
            double chance = (torwart.blau ? stufe.eigenerHaelt() : stufe.halten()) - Math.max(0, ball.waagerecht() - 16) * 0.02;
            if (zufall.nextDouble() > chance) return false;
            if (letzter != null) klang("Oh", null, store);
            if (!torwart.blau && letzter != null && letzter.mensch != null) hinweis(letzter.mensch, text("gehalten"), NotificationStyle.Default);
        }
        AnimationUtils.playAnimation(torwart.ref, AnimationSlot.Action, "HB_Football", "Fangen", store);
        bekommt(torwart, store);
        return true;
    }

    /** Wer lange genug beim Ball des anderen Teams steht, nimmt ihn ihm ab. */
    private void abnehmen(float dt, Store<EntityStore> store) {
        if (besitzer == null || besitzer.torwart) return;
        Figur neu = null;
        for (Figur f : alle()) {
            boolean dran = f.blau != besitzer.blau && f.benommen <= 0 && f.sperre <= 0 && Math.min(ball.abstand(f.ort), f.abstand(besitzer)) < 1.35 && Math.abs(f.ort.y - besitzer.ort.y) < 1.5;
            f.druck = dran && besitzer.schutz <= 0 ? f.druck + dt : 0;
            double noetig = f.mensch != null ? SPIELER_NIMMT_AB : f.torwart ? 0.45 : stufe.abnehmen();
            if (f.druck > noetig) neu = f;
        }
        if (neu == null) return;
        besitzer.sperre = besitzer.mensch != null ? 0.8 : 1.4;
        bekommt(neu, store);
    }

    private void bekommt(Figur f, Store<EntityStore> store) {
        if (besitzer != null && besitzer != f) verliert(store);
        besitzer = f;
        letzter = f;
        seitBall = 0;
        f.druck = 0;
        f.schutz = Math.max(f.schutz, f.mensch != null ? 0.6 : 0.4);
        klang("Prall", ball.ort, store);
        if (f.mensch != null) effekt(f, AM_BALL, true, store);
    }

    private void verliert(Store<EntityStore> store) {
        Figur alt = besitzer;
        besitzer = null;
        if (alt != null && alt.mensch != null && alt.ref.isValid()) effekt(alt, AM_BALL, false, store);
    }

    /** richtung wie der Blick: 0 zeigt nach Norden, positiv dreht nach links. */
    private void schiesse(Figur f, double richtung, double hoch, double schnell, Store<EntityStore> store) {
        verliert(store);
        f.sperre = f.torwart ? 1.5 : 0.5;
        letzter = f;
        schussNummer++;
        if (f.torwart) ball.ort.y = Platz.BODEN + Ball.RADIUS;
        double vor = Math.cos(hoch) * schnell;
        ball.tempo.set(-Math.sin(richtung) * vor, Math.sin(hoch) * schnell, -Math.cos(richtung) * vor);
        klang(schnell > 15 ? "Schuss" : "Kick", ball.ort, store);
    }

    /** Geht ein harter Schuss nur knapp am Tor vorbei, lenkt ihn das Spiel gerade noch hinein. Das hilft vor allem mit dem Controller. */
    private double zielhilfe(Figur f, double richtung, boolean hart) {
        double weit = ball.ort.z - Platz.NORD;
        double vor = Math.cos(richtung);
        if (!hart || vor < 0.3 || weit < 1 || weit > 28) return richtung;
        double quer = ball.ort.x - Math.tan(richtung) * weit - Platz.MITTE;
        double innen = Platz.TOR - 0.7;
        if (Math.abs(quer) < innen || Math.abs(quer) > Platz.TOR + 1.8) return richtung;
        return Math.atan2(ball.ort.x - (Platz.MITTE + Math.signum(quer) * innen), weit);
    }

    private void ballZeigen(float dt, Store<EntityStore> store) {
        if (ballRef == null || !ballRef.isValid()) ballRef = ballHolen(store);
        double schnell = ball.waagerecht();
        if (schnell > 0.3) {
            ballBlick = (float) Math.atan2(-ball.tempo.x, -ball.tempo.z);
            // Sehr schnelle Drehungen sähen aus, als liefe der Ball rückwärts.
            dreh -= (float) (Math.min(12, schnell / Ball.RADIUS) * dt);
            if (dreh < -Math.PI) dreh += (float) (2 * Math.PI);
        }
        var lage = store.getComponent(ballRef, TransformComponent.getComponentType());
        lage.setPosition(ball.ort);
        lage.setRotation(new Rotation3f(dreh, ballBlick, 0));
    }

    private Ref<EntityStore> ballHolen(Store<EntityStore> store) {
        var modell = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("HB_Football_Ball"));
        var neu = EntityStore.REGISTRY.newHolder();
        neu.addComponent(TransformComponent.getComponentType(), new TransformComponent(new Vector3d(ball.ort), new Rotation3f(0, 0, 0)));
        neu.addComponent(UUIDComponent.getComponentType(), new UUIDComponent(UUID.randomUUID()));
        neu.addComponent(NetworkId.getComponentType(), new NetworkId(store.getExternalData().takeNextNetworkId()));
        neu.addComponent(ModelComponent.getComponentType(), new ModelComponent(modell));
        neu.addComponent(BoundingBox.getComponentType(), new BoundingBox(modell.getBoundingBox()));
        neu.ensureComponent(Invulnerable.getComponentType());
        neu.ensureComponent(EntityStore.REGISTRY.getNonSerializedComponentType());
        return store.addEntity(neu, AddReason.SPAWN);
    }

    // ------------------------------------------------------------ Figuren des Computers

    private void denken(float dt, Store<EntityStore> store) {
        boolean ruhe = phase == Phase.ANSTOSS;
        Figur jaeger = null;
        if (!ruhe && (besitzer == null || besitzer.blau && !besitzer.torwart)) {
            jaeger = computer.stream().filter(c -> !c.blau && !c.torwart && c.benommen <= 0).min(Comparator.comparingDouble(c -> ball.abstand(c.ort))).orElse(null);
        }
        for (Figur c : List.copyOf(computer)) {
            if (c.benommen > 0) laufe(c, c.ort.x, c.ort.z, store);
            else if (c.torwart) torwart(c, ruhe, store);
            else if (ruhe) laufe(c, startX(c.nummer), startZ(c.nummer), store);
            else if (c == besitzer) stuermen(c, dt, store);
            else if (c == jaeger) laufe(c, ball.ort.x + ball.tempo.x * 0.25, ball.ort.z + ball.tempo.z * 0.25, store);
            else if (besitzer != null && !besitzer.blau) laufe(c, Platz.MITTE + SEITE[c.nummer % SEITE.length], ball.ort.z + 5, store);
            else {     // zwischen Ball und eigenem Tor warten
                double anteil = 0.3 + 0.13 * (c.nummer % 3);
                laufe(c, ball.ort.x * 0.5 + SEITE[c.nummer % SEITE.length] * 0.7, ball.ort.z + (Platz.NORD - ball.ort.z) * anteil, store);
            }
        }
    }

    /** Mit dem Ball nach Süden, an den Spielern vorbei, und in Tornähe schießen. */
    private void stuermen(Figur c, float dt, Store<EntityStore> store) {
        double zumTor = Platz.SUED - c.ort.z;
        Figur gegner = menschen.values().stream().min(Comparator.comparingDouble(c::abstand)).orElse(null);
        boolean bedraengt = gegner != null && gegner.abstand(c) < 3.5;
        if (seitBall > 0.6 && zumTor < 13 && Math.abs(c.ort.x - Platz.MITTE) < 13 || seitBall > 9) {
            double x = Platz.MITTE + (zufall.nextDouble() * 2 - 1) * (Platz.TOR - 0.8) + (zufall.nextDouble() * 2 - 1) * stufe.streuung();
            AnimationUtils.playAnimation(c.ref, AnimationSlot.Action, "HB_Football", "Schuss", store);
            schiesse(c, richtung(ball.ort.x, ball.ort.z, x, Platz.SUED + 1), 0.08 + zufall.nextDouble() * 0.16, stufe.schuss(), store);
            return;
        }
        if (bedraengt && seitBall > 1 && zufall.nextDouble() < dt * 0.8) {
            Figur frei = computer.stream().filter(k -> k != c && !k.blau && !k.torwart && k.benommen <= 0 && k.ort.z > c.ort.z - 6 && k.abstand(c) > 5)
                    .min(Comparator.comparingDouble(c::abstand)).orElse(null);
            if (frei != null) {
                AnimationUtils.playAnimation(c.ref, AnimationSlot.Action, "HB_Football", "Schuss", store);
                schiesse(c, richtung(ball.ort.x, ball.ort.z, frei.ort.x, frei.ort.z + 1), 0.04, Platz.begrenze(frei.abstand(c) * 1.3, 8, 14), store);
                return;
            }
        }
        double x = c.ort.x + (Platz.MITTE - c.ort.x) * 0.25;
        if (bedraengt && gegner.ort.z > c.ort.z - 0.5) x = c.ort.x + (c.ort.x >= gegner.ort.x ? 5 : -5);
        laufe(c, x, c.ort.z + 5, store);
    }

    private void torwart(Figur c, boolean ruhe, Store<EntityStore> store) {
        int seite = c.blau ? 1 : -1;
        double linie = c.blau ? Platz.SUED - 1.2 : Platz.NORD + 1.2;
        if (c == besitzer) {
            laufe(c, c.ort.x, c.ort.z, store);
            if (seitBall < HAELT_BALL) return;
            double x = Platz.MITTE + zufall.nextDouble() * 20 - 10;
            double z = linie - seite * 22;
            var team = c.blau ? List.copyOf(menschen.values()) : computer.stream().filter(k -> !k.blau && !k.torwart).toList();
            Figur frei = team.stream().filter(k -> imFeld(k) && k.abstand(c) > 5).min(Comparator.comparingDouble(c::abstand)).orElse(null);
            if (frei != null) {
                x = frei.ort.x;
                z = frei.ort.z;
            }
            double weit = Math.hypot(x - c.ort.x, z - c.ort.z);
            double hoch = 0.45;
            AnimationUtils.playAnimation(c.ref, AnimationSlot.Action, "HB_Football", "Schuss", store);
            schiesse(c, richtung(c.ort.x, c.ort.z, x, z), hoch, Platz.begrenze(Math.sqrt(weit * 22 / Math.sin(2 * hoch)) * 0.85, 7, 19), store);
            return;
        }
        double x = Platz.MITTE + (ball.ort.x - Platz.MITTE) * 0.35;
        double z = linie;
        double weit = Math.abs(ball.ort.z - linie);
        boolean gefahr = !ruhe && ball.abstand(new Vector3d(Platz.MITTE, 0, linie)) < 8;
        if (ruhe) {
            x = Platz.MITTE;
        } else if (besitzer == null && ball.tempo.z * seite > 4) {      // dahin, wo der Schuss ankommt
            x = ball.ort.x + ball.tempo.x * weit / Math.abs(ball.tempo.z);
        } else if (gefahr && (besitzer == null || besitzer.blau != c.blau)) {      // herauskommen
            x = ball.ort.x;
            z = besitzer == null ? ball.ort.z : linie - seite * Math.min(3, weit * 0.6);
        }
        double breit = z == linie ? Platz.TOR - 0.6 : Platz.TOR + 3;
        laufe(c, Platz.begrenze(x, Platz.MITTE - breit, Platz.MITTE + breit), z, store);
    }

    private static boolean imFeld(Figur f) {
        return f.ort.x > Platz.WEST && f.ort.x < Platz.OST && f.ort.z > Platz.NORD && f.ort.z < Platz.SUED;
    }

    private void laufe(Figur c, double x, double z, Store<EntityStore> store) {
        x = Platz.begrenze(x, Platz.WEST + 0.8, Platz.OST - 0.8);
        z = Platz.begrenze(z, Platz.NORD + 0.8, Platz.SUED - 0.8);
        if (Math.hypot(c.ziel.x - x, c.ziel.z - z) > 0.25) c.ziel.set(x, Platz.BODEN, z);
        MarkedEntitySupport.get(c.ref, store).getStoredPosition(0).set(c.ziel);
        if (Math.hypot(c.ziel.x - c.ort.x, c.ziel.z - c.ort.z) > 0.6 || c.benommen > 0) return;
        // Wer steht, schaut zum Ball.
        var blick = new Rotation3f(0, (float) richtung(c.ort.x, c.ort.z, ball.ort.x, ball.ort.z), 0);
        if (c == besitzer) blick = new Rotation3f(0, c.blau ? 0 : (float) Math.PI, 0);
        store.getComponent(c.ref, TransformComponent.getComponentType()).setRotation(blick);
        var kopf = store.getComponent(c.ref, HeadRotation.getComponentType());
        if (kopf != null) kopf.setRotation(new Rotation3f(blick));
    }

    private static double richtung(double vonX, double vonZ, double nachX, double nachZ) {
        return Math.atan2(vonX - nachX, vonZ - nachZ);
    }

    private static double startX(int nummer) {
        return Platz.MITTE + SEITE[nummer % SEITE.length];
    }

    private static double startZ(int nummer) {
        return nummer == 0 ? -5 : -10 - 4 * (nummer % 3);
    }

    /** Holt beide Torwarte und die roten Feldspieler. */
    private void aufstellen(Store<EntityStore> store) {
        hole("KeeperBlue", true, true, 0, Platz.MITTE, Platz.SUED - 1.2, 0, store);
        hole("KeeperRed_" + nummer, false, true, 0, Platz.MITTE, Platz.NORD + 1.2, (float) Math.PI, store);
        int zahl = Math.min(HOECHSTENS_ROT, stufe.spieler() + menschen.size() - 1);
        for (int i = 0; i < zahl; i++) hole("Red_" + "ABC".charAt(i % 3) + nummer, false, false, i, startX(i), startZ(i), (float) Math.PI, store);
    }

    private void hole(String rolle, boolean istBlau, boolean torwart, int nr, double x, double z, float blick, Store<EntityStore> store) {
        var npc = NPCPlugin.get().spawnNPC(store, ROLLE + rolle, null, new Vector3d(x, Platz.BODEN + 0.05, z), new Rotation3f(0, blick, 0));
        if (npc == null) return;
        var f = new Figur(npc.first(), null, istBlau, torwart, nr);
        f.ort.set(x, Platz.BODEN, z);
        f.ziel.set(f.ort);
        computer.add(f);
    }

    /** Figuren, die zu keinem laufenden Spiel gehören, etwa nach einem Neustart. Fehlt eine im Spiel, kommt sie wieder. */
    private void aufraeumen(Store<EntityStore> store) {
        var bekannt = new HashSet<Ref<EntityStore>>();
        for (Figur c : computer) bekannt.add(c.ref);
        var weg = new ArrayList<Ref<EntityStore>>();
        store.forEachChunk(NPCComponent.getComponentType(), (chunk, puffer) -> {
            for (int i = 0; i < chunk.size(); i++) {
                String rolle = chunk.getComponent(i, NPCComponent.getComponentType()).getRoleName();
                if (rolle != null && rolle.startsWith(ROLLE) && !bekannt.contains(chunk.getReferenceTo(i))) weg.add(chunk.getReferenceTo(i));
            }
        });
        for (var ref : weg) if (ref.isValid()) store.removeEntity(ref, RemoveReason.REMOVE);
        if (phase != Phase.TRAINING && computer.size() < 2 + stufe.spieler()) {
            for (Figur c : computer) store.removeEntity(c.ref, RemoveReason.REMOVE);
            computer.clear();
            if (besitzer != null && besitzer.mensch == null) besitzer = null;
            aufstellen(store);
        }
    }

    // ------------------------------------------------------------ Anstoß, Tore, Ende

    private void zurMitte(double z) {
        verliert(store());
        ball.lege(Platz.MITTE, z);
        letzter = null;
        warten = 0;
    }

    private void anstoss(Store<EntityStore> store) {
        zurMitte(Platz.MITTE + (anstossBlau ? 3 : -3));
        phase = Phase.ANSTOSS;
        warten = ANSTOSS_ZEIT;
        int i = 0;
        for (Figur m : menschen.values()) {
            var ort = new Vector3d(Platz.MITTE + (i % 2 == 0 ? i : -i - 1) * 1.5, Platz.BODEN + 0.1, anstossBlau ? 7.5 : 10.5);
            store.putComponent(m.ref, Teleport.getComponentType(), Teleport.createForPlayer(ort, new Rotation3f(0, 0, 0)));
            m.pause = 0;
            m.sperre = 0;
            i++;
        }
        for (Figur c : computer) {
            c.benommen = 0;
            c.sperre = 0;
            double x = c.torwart ? Platz.MITTE : startX(c.nummer);
            double z = !c.torwart ? startZ(c.nummer) : c.blau ? Platz.SUED - 1.2 : Platz.NORD + 1.2;
            var blick = new Rotation3f(0, c.blau ? 0 : (float) Math.PI, 0);
            store.putComponent(c.ref, Teleport.getComponentType(), new Teleport(new Vector3d(x, Platz.BODEN + 0.05, z), blick));
        }
    }

    private void tor(boolean fuerBlau, Store<EntityStore> store) {
        if (fuerBlau) blau++;
        else rot++;
        anstossBlau = !fuerBlau;
        phase = Phase.JUBEL;
        warten = JUBEL_ZEIT;
        Tafel.zeigen(welt.get(), blau, rot);
        Message unten;
        if (letzter != null && letzter.blau != fuerBlau) unten = text("eigentor.unter");
        else if (!fuerBlau) unten = text("gegentor.unter");
        else unten = text("tor.unter").param("name", letzter != null && letzter.mensch != null ? Message.raw(letzter.mensch.getUsername()) : text("blaueteam"));
        titel(text(fuerBlau ? "tor" : "gegentor"), stand(unten), 3);
        klang(fuerBlau ? "Jubel" : "Oh", null, store);
        klang("Pfiff", null, store);
        verliert(store);
        ball.tempo.mul(0.4);
        if (fuerBlau) konfetti(store);
        for (Figur c : computer) if (c.blau == fuerBlau) AnimationUtils.playAnimation(c.ref, AnimationSlot.Action, "HB_Football", "Jubel", store);
    }

    private void konfetti(Store<EntityStore> store) {
        for (double x : new double[] {-5, 0, 5}) ParticleUtil.spawnParticleEffect("HB_Football_Konfetti", new Vector3d(Platz.MITTE + x, Platz.BODEN + 4, Platz.NORD + 1), store);
    }

    private void abpfiff(Store<EntityStore> store) {
        boolean sieg = blau > rot;
        klang("Abpfiff", null, store);
        String ende = sieg ? "sieg" : blau == rot ? "remis" : "verloren";
        titel(text(ende), stand(text(ende + ".unter")), 6);
        klang(sieg ? "Sieg" : blau == rot ? "Jubel" : "Verloren", null, store);
        if (sieg) {
            klang("Jubel", null, store);
            for (Figur m : menschen.values()) {
                ParticleUtil.spawnParticleEffect("HB_Football_Konfetti", new Vector3d(m.ort).add(0, 2.5, 0), store);
                pokal(m, store);
            }
        }
        aufhoeren(store);
    }

    private void pokal(Figur m, Store<EntityStore> store) {
        String id = "HB_Football_Cup_" + nummer;
        var stapel = new ItemStack(id, 1);
        var rest = InventoryComponent.getCombined(store, m.ref, InventoryComponent.STORAGE_FIRST).addItemStack(stapel).getRemainder();
        if (!ItemStack.isEmpty(rest)) {
            // Tasche voll: vor die Füße legen
            var liegt = ItemComponent.generateItemDrop(store, rest, new Vector3d(m.ort).add(0, 1, 0), Rotation3f.IDENTITY, 0, 2, 0);
            if (liegt != null) store.addEntity(liegt, AddReason.SPAWN);
        }
        NotificationUtil.sendNotification(m.mensch.getPacketHandler(), text("pokal"), Message.translation("server.items." + id + ".name"), stapel.toPacket(), NotificationStyle.Success);
    }

    /** Zurück zum Üben. Der letzte Spielstand bleibt auf der Tafel stehen. */
    private void aufhoeren(Store<EntityStore> store) {
        phase = Phase.TRAINING;
        for (Figur c : computer) if (c.ref.isValid()) store.removeEntity(c.ref, RemoveReason.REMOVE);
        if (besitzer != null && besitzer.mensch == null) besitzer = null;
        computer.clear();
        zurMitte(Platz.MITTE);
    }

    // ------------------------------------------------------------ Kleine Helfer

    private Store<EntityStore> store() {
        return welt.get().getEntityStore().getStore();
    }

    private List<Figur> alle() {
        var liste = new ArrayList<>(menschen.values());
        liste.addAll(computer);
        return liste;
    }

    private void anzeige(Figur m, Store<EntityStore> store) {
        int rest = Math.max(0, (int) Math.ceil(uhr));
        boolean training = phase == Phase.TRAINING;
        String zeit = "%d:%02d".formatted(rest / 60, rest % 60);
        int sekunden = (int) Math.ceil(phase == Phase.ANSTOSS ? warten : m.pause);
        String art;
        if (!Schuhe.inDerHand(m.ref, store)) art = "schuhe";
        else if (training) art = "training";
        else if (phase == Phase.ANSTOSS) art = "anstoss";
        else if (besitzer != m) art = "jagen";
        else art = m.pause > 0 ? "laden" : "bereit";
        var hinweis = text("hinweis." + art);
        if (art.equals("anstoss") || art.equals("laden")) hinweis = hinweis.param("sekunden", sekunden);
        else sekunden = 0;
        String stand = blau + ":" + rot + " " + (training ? "" : zeit) + " " + art + sekunden;
        Anzeige.zeigen(m.mensch, store, stand, text("blau").param("tore", blau), training ? text("training") : text("uhr").param("zeit", zeit), text("rot").param("tore", rot), hinweis);
    }

    private Message stand(Message text) {
        return text.param("blau", blau).param("rot", rot);
    }

    private static void effekt(Figur f, String id, boolean an, Store<EntityStore> store) {
        var effekte = store.getComponent(f.ref, EffectControllerComponent.getComponentType());
        var effekt = EntityEffect.getAssetMap().getAsset(id);
        if (effekte == null || effekt == null) return;
        if (an) effekte.addEffect(f.ref, effekt, store);
        else if (effekte.hasEffect(effekt)) effekte.removeEffect(f.ref, EntityEffect.getAssetMap().getIndex(id), store);
    }

    private static Message text(String schluessel) {
        return Message.translation(TEXT + schluessel);
    }

    private static void hinweis(PlayerRef p, Message nachricht, NotificationStyle art) {
        NotificationUtil.sendNotification(p.getPacketHandler(), nachricht, art);
    }

    private void titel(Message oben, Message unten, float sekunden) {
        for (Figur m : menschen.values()) EventTitleUtil.showEventTitleToPlayer(m.mensch, oben, unten, EventTitleStyle.Major, null, sekunden, 0.3f, 0.5f);
    }

    /** Ohne Ort hören es alle gleich laut. */
    private static void klang(String name, Vector3d ort, Store<EntityStore> store) {
        int nr = SoundEvent.getAssetMap().getIndex("SFX_HB_Football_" + name);
        if (ort == null) SoundUtil.playSoundEvent2d(nr, SoundCategory.SFX, store);
        else SoundUtil.playSoundEvent3d(nr, SoundCategory.SFX, new Vector3d(ort), store);
    }
}
