package hytalebuddy.mecharena;

import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.ComponentAccessor;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.GameMode;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.EventTitleStyle;
import com.hypixel.hytale.protocol.packets.interface_.NotificationStyle;
import com.hypixel.hytale.protocol.packets.inventory.SetActiveSlot;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.entity.item.ItemComponent;
import com.hypixel.hytale.server.core.modules.entity.teleport.Teleport;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.modules.entitystats.asset.DefaultEntityStatTypes;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.SoundUtil;
import com.hypixel.hytale.server.core.universe.world.World;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import com.hypixel.hytale.server.core.util.EventTitleUtil;
import com.hypixel.hytale.server.core.util.NotificationUtil;
import com.hypixel.hytale.server.npc.NPCPlugin;
import com.hypixel.hytale.server.npc.components.NPCComponent;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.concurrent.ConcurrentHashMap;
import org.joml.Vector3d;

/** Der Ablauf in der Arena: warten, Pause, Kampf. Läuft immer im Faden der Arena-Welt. */
final class Runde {
    private enum Phase { RUHE, PAUSE, KAMPF }

    /** Ein Roboter, der noch kommt. Leben ist der Anteil, mit dem er startet. */
    private record Wartend(String rolle, float leben) {}

    private static final class Gegner {
        final Ref<EntityStore> ref;
        final String rolle;
        final Vector3d ort = new Vector3d();
        double still;

        Gegner(Ref<EntityStore> ref, String rolle) {
            this.ref = ref;
            this.rolle = rolle;
        }
    }

    // Maße passend zu welt.py
    private static final double BODEN = 81;
    private static final double TOR = 43;
    /** Der Titan ist zu breit für das Tor und steht gleich auf der Kampffläche. */
    private static final double TOR_TITAN = 28;
    private static final double RAND = 62;
    private static final Vector3d HALLE = new Vector3d(0.5, BODEN + 0.1, 48.5);

    private static final int GLEICHZEITIG = 14;
    private static final float PAUSE_START = 5;
    private static final float PAUSE_WELLE = 10;
    private static final double HAENGT_NACH = 20;
    /** Jeder zerstörte Roboter repariert den Mech ein wenig. */
    private static final float REPARATUR = 5;

    private static final String TEXT = "server.hb.arena.";
    private static final String MECH = "Vehicle_Mech";
    private static final String IM_MECH = "Mech_Drin";
    private static final String WAFFE = "Mech_Waffe_";
    /** Alle Effekte des fliegenden Mechs beginnen so. */
    private static final String FLUGMECH = "Flugmech";

    private static final Map<World, Runde> RUNDEN = Collections.synchronizedMap(new WeakHashMap<>());

    private final java.lang.ref.WeakReference<World> welt;
    private final List<Gegner> gegner = new ArrayList<>();
    private final ArrayDeque<Wartend> warten = new ArrayDeque<>();
    /** Wird auch vom Schadenssystem gelesen. */
    private final Set<UUID> raus = ConcurrentHashMap.newKeySet();
    /** Kamen mit dem Flug-Mech und bekommen gleich den normalen. */
    private final Set<UUID> umsteigen = new HashSet<>();
    private Phase phase = Phase.RUHE;
    private int welle;
    private float zeit;
    private int zuletztGemeldet;
    private int tor;

    private Runde(World welt) {
        this.welt = new java.lang.ref.WeakReference<>(welt);
    }

    static boolean istArena(World welt) {
        return MechArena.WELT.equalsIgnoreCase(welt.getName());
    }

    static Runde von(World welt) {
        return RUNDEN.computeIfAbsent(welt, Runde::new);
    }

    static boolean istRoboter(Ref<EntityStore> ref, ComponentAccessor<EntityStore> zugriff) {
        NPCComponent npc = zugriff.getComponent(ref, NPCComponent.getComponentType());
        return npc != null && npc.getRoleName() != null && npc.getRoleName().startsWith("HB_Arena_");
    }

    boolean istRaus(PlayerRef spieler) {
        return raus.contains(spieler.getUuid());
    }

    // ------------------------------------------------------------ Knopf und Takt

    void starten(PlayerRef spieler) {
        if (phase != Phase.RUHE) {
            melde(spieler, "laeuft", NotificationStyle.Default);
            return;
        }
        if (!mechDa()) {
            melde(spieler, "ohnemech", NotificationStyle.Warning);
            return;
        }
        var store = store();
        for (PlayerRef p : spieler(store)) {
            inDenMech(p, store);
            Player figur = store.getComponent(p.getReference(), Player.getComponentType());
            if (figur != null && figur.getGameMode() == GameMode.Creative) melde(p, "kreativ", NotificationStyle.Warning);
        }
        phase = Phase.PAUSE;
        zeit = PAUSE_START;
        titel(text("bereit"), text("welle").param("nr", welle + 1).param("alle", Wellen.ANZAHL), 3);
    }

    void takt(float dt) {
        var store = store();
        var spieler = spieler(store);
        if (spieler.isEmpty()) {
            if (phase != Phase.RUHE) beenden(store);
            return;
        }
        for (PlayerRef p : spieler) keinFlugmech(p, store);
        uebriggebliebeneEntfernen(store);
        switch (phase) {
            case RUHE -> { }
            case PAUSE -> {
                zeit -= dt;
                if (zeit <= 0) welleStarten(spieler, store);
            }
            case KAMPF -> kampf(spieler, store, dt);
        }
    }

    // ------------------------------------------------------------ Wellen

    private void welleStarten(List<PlayerRef> spieler, Store<EntityStore> store) {
        raus.clear();
        for (PlayerRef p : spieler) {
            inDenMech(p, store);
            heilen(p, store, Float.MAX_VALUE);
        }
        for (String rolle : Wellen.roboter(welle, spieler.size())) warten.add(new Wartend(rolle, 1));
        zuletztGemeldet = Integer.MAX_VALUE;
        phase = Phase.KAMPF;
        titel(text("welle").param("nr", welle + 1).param("alle", Wellen.ANZAHL),
                Wellen.mitTitan(welle) ? text("boss") : text("welle.unter").param("anzahl", warten.size()), 3);
        klang("Welle", store);
    }

    private void kampf(List<PlayerRef> spieler, Store<EntityStore> store, float dt) {
        for (Gegner g : List.copyOf(gegner)) {
            if (!g.ref.isValid()) {
                // Verschwunden, ohne besiegt zu sein, zum Beispiel weil niemand in der Nähe war: Er kommt noch einmal.
                gegner.remove(g);
                warten.add(new Wartend(g.rolle, 1));
            } else if (store.getComponent(g.ref, DeathComponent.getComponentType()) != null) {
                gegner.remove(g);
                for (PlayerRef p : spieler) if (!istRaus(p)) heilen(p, store, REPARATUR);
            } else if (haengtFest(g, spieler, store, dt)) {
                gegner.remove(g);
                warten.add(new Wartend(g.rolle, lebensanteil(g.ref, store)));
                store.removeEntity(g.ref, RemoveReason.REMOVE);
            }
        }
        for (int i = 0; i < 2 && !warten.isEmpty() && gegner.size() < GLEICHZEITIG; i++) {
            if (!roboterHolen(warten.peek(), store)) break;
            warten.remove();
        }
        int rest = gegner.size() + warten.size();
        if (rest == 0) {
            geschafft(spieler, store);
        } else if (rest <= 3 && rest < zuletztGemeldet) {
            zuletztGemeldet = rest;
            for (PlayerRef p : spieler) hinweis(p, text("rest").param("anzahl", rest), NotificationStyle.Default);
        }
    }

    /** Stellt einen Roboter in eines der drei Tore im Norden, Osten und Westen. */
    private boolean roboterHolen(Wartend neu, Store<EntityStore> store) {
        boolean titan = neu.rolle.equals(Wellen.TITAN);
        int seite = titan ? 0 : tor++ % 3;
        double quer = titan ? 0 : (tor / 3 % 3 - 1) * 2.5;
        var ort = switch (seite) {
            case 0 -> new Vector3d(0.5 + quer, BODEN + 0.1, 0.5 - (titan ? TOR_TITAN : TOR));
            case 1 -> new Vector3d(0.5 + TOR, BODEN + 0.1, 0.5 + quer);
            default -> new Vector3d(0.5 - TOR, BODEN + 0.1, 0.5 + quer);
        };
        // Blick zur Mitte: 0 zeigt nach Norden (-z), positiv dreht nach links
        float blick = (float) (seite == 0 ? Math.PI : seite == 1 ? Math.PI / 2 : -Math.PI / 2);
        var npc = NPCPlugin.get().spawnNPC(store, neu.rolle, null, ort, new Rotation3f(0, blick, 0));
        if (npc == null) return false;
        var g = new Gegner(npc.first(), neu.rolle);
        g.ort.set(ort);
        gegner.add(g);
        if (neu.leben < 1) {
            var werte = store.getComponent(g.ref, EntityStatMap.getComponentType());
            int leben = DefaultEntityStatTypes.getHealth();
            werte.setStatValue(leben, Math.max(1, werte.get(leben).getMax() * neu.leben));
        }
        return true;
    }

    /** Außerhalb der Arena oder lange am selben Fleck, ohne einen Spieler zu erreichen: Sonst ginge die Welle nie zu Ende. */
    private boolean haengtFest(Gegner g, List<PlayerRef> spieler, Store<EntityStore> store, float dt) {
        var ort = store.getComponent(g.ref, TransformComponent.getComponentType()).getPosition();
        if (Math.hypot(ort.x, ort.z) > RAND || ort.y < BODEN - 4 || ort.y > BODEN + 30) return true;
        double nah = Double.MAX_VALUE;
        for (PlayerRef p : spieler) {
            nah = Math.min(nah, ort.distance(store.getComponent(p.getReference(), TransformComponent.getComponentType()).getPosition()));
        }
        if (ort.distance(g.ort) > 4 || nah < (g.rolle.equals(Wellen.SCHUETZE) ? 22 : 8)) {
            g.ort.set(ort);
            g.still = 0;
        } else {
            g.still += dt;
        }
        return g.still > HAENGT_NACH;
    }

    private void geschafft(List<PlayerRef> spieler, Store<EntityStore> store) {
        String abzeichen = String.format("HB_Abzeichen_%02d", welle + 1);
        for (PlayerRef p : spieler) abzeichenGeben(p, abzeichen, store);
        raus.clear();
        welle++;
        if (welle == Wellen.ANZAHL) {
            welle = 0;
            phase = Phase.RUHE;
            titel(text("sieg"), text("sieg.unter"), 6);
            klang("Sieg", store);
        } else {
            phase = Phase.PAUSE;
            zeit = PAUSE_WELLE;
            titel(text("geschafft").param("nr", welle), text("geschafft.unter"), 4);
            klang("Geschafft", store);
        }
    }

    private void abzeichenGeben(PlayerRef p, String id, Store<EntityStore> store) {
        var ref = p.getReference();
        var stapel = new ItemStack(id, 1);
        var rest = InventoryComponent.getCombined(store, ref, InventoryComponent.STORAGE_FIRST).addItemStack(stapel).getRemainder();
        if (!ItemStack.isEmpty(rest)) {
            // Tasche voll: vor die Füße legen
            var ort = new Vector3d(store.getComponent(ref, TransformComponent.getComponentType()).getPosition()).add(0, 1, 0);
            var liegt = ItemComponent.generateItemDrop(store, rest, ort, Rotation3f.IDENTITY, 0, 2, 0);
            if (liegt != null) store.addEntity(liegt, AddReason.SPAWN);
        }
        NotificationUtil.sendNotification(p.getPacketHandler(), text("abzeichen"),
                Message.translation("server.items." + id + ".name"), stapel.toPacket(), NotificationStyle.Success);
    }

    // ------------------------------------------------------------ Verlieren und Aufhören

    /** Der letzte Treffer: Niemand stirbt, der Spieler steht geheilt wieder in der Halle. */
    void besiegt(PlayerRef spieler) {
        var store = store();
        var ref = spieler.getReference();
        if (ref == null || !ref.isValid() || ref.getStore() != store || istRaus(spieler)) return;
        heilen(spieler, store, Float.MAX_VALUE);
        store.putComponent(ref, Teleport.getComponentType(), Teleport.createForPlayer(new Vector3d(HALLE), new Rotation3f(0, 0, 0)));
        if (phase != Phase.KAMPF) return;
        raus.add(spieler.getUuid());
        if (spieler(store).stream().allMatch(this::istRaus)) {
            beenden(store);
            titel(text("verloren"), text("verloren.unter").param("nr", welle + 1), 5);
            klang("Verloren", store);
        } else {
            melde(spieler, "raus", NotificationStyle.Warning);
        }
    }

    /** Räumt die Arena auf. Die Welle bleibt gemerkt und startet beim nächsten Mal von vorn. */
    private void beenden(Store<EntityStore> store) {
        phase = Phase.RUHE;
        warten.clear();
        raus.clear();
        gegner.clear();
        uebriggebliebeneEntfernen(store);
    }

    /** Roboter, die zu keiner laufenden Welle gehören, etwa nach einem Neustart mitten im Kampf. */
    private void uebriggebliebeneEntfernen(Store<EntityStore> store) {
        var bekannt = new HashSet<Ref<EntityStore>>();
        for (Gegner g : gegner) bekannt.add(g.ref);
        var weg = new ArrayList<Ref<EntityStore>>();
        store.forEachChunk(NPCComponent.getComponentType(), (chunk, puffer) -> {
            for (int i = 0; i < chunk.size(); i++) {
                var ref = chunk.getReferenceTo(i);
                if (!bekannt.contains(ref) && istRoboter(ref, puffer)
                        && puffer.getComponent(ref, DeathComponent.getComponentType()) == null) weg.add(ref);
            }
        });
        for (var ref : weg) if (ref.isValid()) store.removeEntity(ref, RemoveReason.REMOVE);
    }

    // ------------------------------------------------------------ Mech

    /** Fliegende Mechs sind verboten. Umsteigen erst einen Takt später, damit die Flug-Mod vorher aufräumen kann. */
    private void keinFlugmech(PlayerRef p, Store<EntityStore> store) {
        if (flugmechAus(p, store)) melde(p, "flugmech", NotificationStyle.Warning);
        else if (umsteigen.contains(p.getUuid()) && mechDa()) inDenMech(p, store);
    }

    private boolean flugmechAus(PlayerRef p, Store<EntityStore> store) {
        var ref = p.getReference();
        var effekte = store.getComponent(ref, EffectControllerComponent.getComponentType());
        if (effekte == null) return false;
        boolean geflogen = false;
        for (int nr : effekte.getActiveEffectIndexes().clone()) {
            EntityEffect e = EntityEffect.getAssetMap().getAsset(nr);
            if (e != null && e.getId().startsWith(FLUGMECH)) {
                effekte.removeEffect(ref, nr, store);
                geflogen = true;
            }
        }
        if (geflogen) umsteigen.add(p.getUuid());
        return geflogen;
    }

    private static boolean mechDa() {
        return effekt(IM_MECH) != null && Item.getAssetMap().getAsset(MECH) != null;
    }

    /** Setzt den Spieler in den normalen Mech und gibt ihm die Steuerung in die Hand. */
    private void inDenMech(PlayerRef p, Store<EntityStore> store) {
        var ref = p.getReference();
        var effekte = store.getComponent(ref, EffectControllerComponent.getComponentType());
        if (effekte == null || flugmechAus(p, store)) return;
        umsteigen.remove(p.getUuid());
        EntityEffect drin = effekt(IM_MECH);
        if (!effekte.hasEffect(drin)) effekte.addEffect(ref, drin, store);
        boolean bewaffnet = false;
        for (int nr : effekte.getActiveEffectIndexes()) {
            EntityEffect e = EntityEffect.getAssetMap().getAsset(nr);
            bewaffnet |= e != null && e.getId().startsWith(WAFFE);
        }
        EntityEffect laser = effekt(WAFFE + "Laser");
        if (!bewaffnet && laser != null) effekte.addEffect(ref, laser, store);

        var hand = InventoryComponent.getItemInHand(store, ref);
        if (!ItemStack.isEmpty(hand) && hand.getItemId().equals(MECH)) return;
        var alles = InventoryComponent.getCombined(store, ref, InventoryComponent.HOTBAR_FIRST);
        if (alles.countItemStacks(s -> s.getItemId().equals(MECH)) == 0) alles.addItemStack(new ItemStack(MECH, 1));
        var leiste = store.getComponent(ref, InventoryComponent.Hotbar.getComponentType());
        for (short i = 0; leiste != null && i < leiste.getInventory().getCapacity(); i++) {
            var s = leiste.getInventory().getItemStack(i);
            if (ItemStack.isEmpty(s) || !s.getItemId().equals(MECH)) continue;
            leiste.setActiveSlot((byte) i, ref, store);
            p.getPacketHandler().writeNoCache(new SetActiveSlot(InventoryComponent.HOTBAR_SECTION_ID, i));
            return;
        }
        melde(p, "hand", NotificationStyle.Warning);
    }

    private static EntityEffect effekt(String id) {
        return EntityEffect.getAssetMap().getAsset(id);
    }

    // ------------------------------------------------------------ Kleine Helfer

    private Store<EntityStore> store() {
        return welt.get().getEntityStore().getStore();
    }

    /** Alle Spieler, die gerade wirklich in der Arena stehen. */
    private List<PlayerRef> spieler(Store<EntityStore> store) {
        var liste = new ArrayList<PlayerRef>();
        for (PlayerRef p : welt.get().getPlayerRefs()) {
            var ref = p.getReference();
            if (ref != null && ref.isValid() && ref.getStore() == store
                    && store.getComponent(ref, TransformComponent.getComponentType()) != null) liste.add(p);
        }
        return liste;
    }

    private static void heilen(PlayerRef p, Store<EntityStore> store, float menge) {
        var werte = store.getComponent(p.getReference(), EntityStatMap.getComponentType());
        int leben = DefaultEntityStatTypes.getHealth();
        if (werte == null || werte.get(leben) == null) return;
        werte.setStatValue(leben, Math.min(werte.get(leben).getMax(), werte.get(leben).get() + menge));
    }

    private static float lebensanteil(Ref<EntityStore> ref, Store<EntityStore> store) {
        var leben = store.getComponent(ref, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth());
        return leben.get() / leben.getMax();
    }

    private static Message text(String schluessel) {
        return Message.translation(TEXT + schluessel);
    }

    private static void melde(PlayerRef p, String schluessel, NotificationStyle art) {
        hinweis(p, text(schluessel), art);
    }

    private static void hinweis(PlayerRef p, Message nachricht, NotificationStyle art) {
        NotificationUtil.sendNotification(p.getPacketHandler(), nachricht, art);
    }

    private void titel(Message oben, Message unten, float sekunden) {
        for (PlayerRef p : spieler(store())) {
            EventTitleUtil.showEventTitleToPlayer(p, oben, unten, EventTitleStyle.Major, null, sekunden, 0.4f, 0.6f);
        }
    }

    private static void klang(String name, Store<EntityStore> store) {
        SoundUtil.playSoundEvent2d(SoundEvent.getAssetMap().getIndex("SFX_HB_Arena_" + name), SoundCategory.SFX, store);
    }
}
