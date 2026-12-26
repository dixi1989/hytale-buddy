package hytalebuddy.bikergang;

import com.hypixel.hytale.builtin.mounts.MountPlugin;
import com.hypixel.hytale.component.AddReason;
import com.hypixel.hytale.component.ComponentAccessor;
import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.component.RemoveReason;
import com.hypixel.hytale.component.Store;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.protocol.SoundCategory;
import com.hypixel.hytale.protocol.packets.interface_.EventTitleStyle;
import com.hypixel.hytale.protocol.packets.interface_.NotificationStyle;
import com.hypixel.hytale.protocol.packets.inventory.SetActiveSlot;
import com.hypixel.hytale.server.core.Message;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.soundevent.config.SoundEvent;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.inventory.InventoryComponent;
import com.hypixel.hytale.server.core.inventory.ItemStack;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.modules.entity.damage.Damage;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageCause;
import com.hypixel.hytale.server.core.modules.entity.damage.DamageSystems;
import com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent;
import com.hypixel.hytale.server.core.modules.entity.item.ItemComponent;
import com.hypixel.hytale.server.core.modules.entity.teleport.Teleport;
import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap;
import com.hypixel.hytale.server.core.modules.entitystats.asset.DefaultEntityStatTypes;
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
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.concurrent.ThreadLocalRandom;
import org.joml.Vector3d;

/**
 * Der Ablauf: Späher auf der Straße, Kampf im Lager, die Brocken, der Boss, dann der Schatz.
 * Läuft immer im Faden der Welt. Nach einem Neustart des Spiels beginnt alles von vorn.
 */
final class Spiel {
    /** Ein Biker, der noch kommt. Leben ist der Anteil, mit dem er startet. */
    private record Wartend(Art art, float leben) {}

    /** Das Motorrad eines besiegten Bikers. Es steht da, sobald er mit seiner weißen Fahne verschwunden ist. */
    private record Beute(Art art, Vector3d ort, float blick, float wann) {}

    private static final int SIEG = Art.ANZAHL + 1;
    private static final Vector3d AUSSENPOSTEN = new Vector3d(0.5, Lager.BODEN + 0.1, 92.5);
    private static final int[] TRUHE = {0, 83, -42};
    /** So viele Biker greifen einen Spieler gleichzeitig an, die anderen drehen ihre Runden. Der Boss zählt nicht mit. */
    private static final int ANGREIFER = 2;
    /** Jeder besiegte Biker gibt dem ganzen Team etwas Leben zurück. */
    private static final float HEILUNG = 20;

    /** So lange winkt ein besiegter Biker, siehe DeathAnimationTime in gen.py. */
    private static final float WINKEN = 2.3f;
    /** Mehr Motorräder bleiben nicht stehen, damit im Lager noch Platz ist. */
    private static final int RAEDER = 8;
    /** Wer schneller fährt als so viele Blöcke in der Sekunde, fährt Biker um. Zu Fuß rennt man etwa 9. */
    private static final double RAMMTEMPO = 9;
    private static final float RAMMSCHADEN = 40;

    private static final String TEXT = "server.hb.biker.";
    private static final String HELDENSCHWERT = "HB_HeroSword";
    private static final String FLAMMENSCHWERT = "HB_FlameSword";
    private static final String RUSTYS_RAD = "HB_RustyChopper";
    private static final String POKAL = "HB_Biker_Pokal";

    private static final Map<World, Spiel> SPIELE = Collections.synchronizedMap(new WeakHashMap<>());

    private final java.lang.ref.WeakReference<World> welt;
    private final List<Biker> gang = new ArrayList<>();
    private final ArrayDeque<Wartend> warten = new ArrayDeque<>();
    private final List<Beute> beute = new ArrayList<>();
    /** Wo jeder fahrende Spieler im letzten Takt war. */
    private final Map<UUID, Vector3d> gefahren = new HashMap<>();
    /** Wer schon weiß, dass man die Motorräder fahren und damit rammen kann. */
    private final Set<UUID> kenntBeute = new HashSet<>();
    private final Set<UUID> kenntRammen = new HashSet<>();
    private float uhr;
    /** Wie lange jeder Spieler schon hier ist, in Sekunden. */
    private final Map<UUID, Float> da = new HashMap<>();
    private final Set<UUID> schatzGeholt = new HashSet<>();
    /** 0 = noch nichts passiert, 1 bis 4 = Etappe, 5 = gewonnen. */
    private int etappe;
    /** Sekunden bis zur nächsten Etappe, 0 = es wird gekämpft. */
    private float pause = 5;
    private float naechster;
    private float aufbau;
    private float konfetti;
    private boolean hilfeGerufen;
    /** Was in der Welt steht: null = unbekannt, zum Beispiel nach einem Neustart. */
    private Boolean torOffen;
    private Boolean gewonnenGebaut;

    private Spiel(World welt) {
        this.welt = new java.lang.ref.WeakReference<>(welt);
    }

    static boolean istCanyon(World welt) {
        return BikerGang.WELT.equalsIgnoreCase(welt.getName());
    }

    static Spiel von(World welt) {
        return SPIELE.computeIfAbsent(welt, Spiel::new);
    }

    // ------------------------------------------------------------ Takt

    void takt(float dt) {
        var store = store();
        var spieler = spieler(store);
        da.keySet().retainAll(spieler.stream().map(PlayerRef::getUuid).toList());
        if (spieler.isEmpty()) return;
        for (PlayerRef p : spieler) {
            float vorher = da.getOrDefault(p.getUuid(), 0f);
            da.put(p.getUuid(), vorher + dt);
            if (vorher < 2 && vorher + dt >= 2 && anzahl(p, HELDENSCHWERT, store) + anzahl(p, FLAMMENSCHWERT, store) == 0) schwertHolen(p);
        }
        aufbau -= dt;
        if (aufbau <= 0) {
            aufbau = 1;
            weltAnpassen(spieler, store);
            fremdeEntfernen(store);
            raederAufraeumen(spieler, store);
        }
        uhr += dt;
        beuteAbstellen(spieler, store);
        rammen(spieler, store, dt);
        if (etappe == SIEG) feiern(spieler, store, dt);
        else if (pause > 0) {
            pause -= dt;
            if (pause <= 0) etappeStarten(etappe + 1, spieler, store);
        } else kampf(spieler, store, dt);
        anzeigen(spieler, store);
    }

    private void anzeigen(List<PlayerRef> spieler, Store<EntityStore> store) {
        int nr = Math.max(1, pause > 0 && etappe < SIEG ? etappe + 1 : etappe);
        int uebrig = gang.size() + warten.size();
        Message rest;
        String stand;
        var boss = gang.stream().filter(b -> b.art == Art.BOSS).findFirst();
        if (etappe == SIEG) {
            rest = text("fertig");
            stand = "sieg";
        } else if (boss.isPresent()) {
            int prozent = Math.max(1, Math.round(boss.get().leben * 100));
            rest = text("rest.boss").param("prozent", prozent);
            stand = "boss" + prozent;
        } else {
            rest = pause > 0 ? Message.raw("") : text("rest").param("anzahl", uebrig);
            stand = nr + ":" + (pause > 0 ? "" : uebrig);
        }
        for (PlayerRef p : spieler) Anzeige.zeigen(p, store, stand, text("ziel." + nr), rest);
    }

    // ------------------------------------------------------------ Etappen

    private void etappeStarten(int nr, List<PlayerRef> spieler, Store<EntityStore> store) {
        etappe = nr;
        pause = 0;
        naechster = 0;
        for (Art art : Art.values()) for (int i = art.anzahl(nr, spieler.size()); i > 0; i--) warten.add(new Wartend(art, 1));
        titel(text("etappe." + nr), text("etappe." + nr + ".unter"), 4);
        klang(nr == Art.ANZAHL ? "Boss" : "Hupe", store);
        if (nr == 2) klang("Tor", store);
        aufbau = 0;
    }

    private void kampf(List<PlayerRef> spieler, Store<EntityStore> store, float dt) {
        for (Biker b : List.copyOf(gang)) {
            if (!b.ref.isValid()) {
                // Verschwunden, ohne besiegt zu sein, zum Beispiel weil niemand in der Nähe war: Er kommt noch einmal.
                gang.remove(b);
                warten.add(new Wartend(b.art, b.leben));
            } else if (store.getComponent(b.ref, DeathComponent.getComponentType()) != null) {
                gang.remove(b);
                var lage = store.getComponent(b.ref, TransformComponent.getComponentType());
                beute.add(new Beute(b.art, new Vector3d(lage.getPosition()), lage.getRotation().yaw(), uhr + WINKEN));
                for (PlayerRef p : spieler) heilen(p, store, HEILUNG);
            } else {
                b.leben = lebensanteil(b.ref, store);
                if (!b.takt(store, b.opfer() == null ? null : ort(b.opfer(), store), dt)) {
                    gang.remove(b);
                    warten.add(new Wartend(b.art, b.leben));
                    store.removeEntity(b.ref, RemoveReason.REMOVE);
                }
            }
        }
        angreiferWaehlen(spieler, store);
        for (Biker b : gang) {
            if (b.art == Art.BOSS && b.leben < 0.5f && !hilfeGerufen) {
                hilfeGerufen = true;
                for (int i = 0; i < 1 + spieler.size(); i++) warten.add(new Wartend(Art.SCOUT, 1));
                for (PlayerRef p : spieler) melde(p, "hilfe", NotificationStyle.Warning);
                klang("Hupe", store);
            }
        }
        naechster -= dt;
        if (naechster <= 0 && !warten.isEmpty()) {
            naechster = 0.7f;
            if (holen(warten.peek(), store)) warten.remove();
        }
        if (gang.isEmpty() && warten.isEmpty()) etappeGeschafft(spieler, store);
    }

    // ------------------------------------------------------------ Motorräder der besiegten Biker

    private void beuteAbstellen(List<PlayerRef> spieler, Store<EntityStore> store) {
        for (Beute b : List.copyOf(beute)) {
            if (uhr < b.wann) continue;
            beute.remove(b);
            var rad = NPCPlugin.get().spawnNPC(store, Rad.ROLLE + b.art.name, null, b.ort, new Rotation3f(0, b.blick, 0));
            if (rad == null) continue;
            ParticleUtil.spawnParticleEffect("HB_Biker_Staub", new Vector3d(b.ort).add(0, 0.5, 0), store);
            for (PlayerRef p : spieler) if (kenntBeute.add(p.getUuid())) melde(p, "rad", NotificationStyle.Success);
        }
    }

    /** Stehen zu viele herum, verschwinden die, die am weitesten von allen Spielern weg sind. */
    private void raederAufraeumen(List<PlayerRef> spieler, Store<EntityStore> store) {
        var raeder = new ArrayList<Ref<EntityStore>>();
        store.forEachChunk(NPCComponent.getComponentType(), (chunk, puffer) -> {
            for (int i = 0; i < chunk.size(); i++) if (Rad.istRad(chunk.getComponent(i, NPCComponent.getComponentType()).getRoleName())) raeder.add(chunk.getReferenceTo(i));
        });
        if (raeder.size() <= RAEDER) return;
        var weit = new HashMap<Ref<EntityStore>, Double>();
        for (var ref : raeder) {
            var ort = store.getComponent(ref, TransformComponent.getComponentType()).getPosition();
            weit.put(ref, spieler.stream().mapToDouble(p -> ort(p, store).distance(ort)).min().orElse(0));
        }
        raeder.sort((a, b) -> Double.compare(weit.get(b), weit.get(a)));
        for (var ref : raeder.subList(0, raeder.size() - RAEDER)) store.removeEntity(ref, RemoveReason.REMOVE);
    }

    /** Im Sattel kann man kein Schwert benutzen. Dafür wirft schnelles Fahren die Biker um. */
    private void rammen(List<PlayerRef> spieler, Store<EntityStore> store, float dt) {
        for (PlayerRef p : spieler) {
            if (Rad.von(store.getComponent(p.getReference(), Player.getComponentType()), store) == null) {
                gefahren.remove(p.getUuid());
                continue;
            }
            if (kenntRammen.add(p.getUuid())) melde(p, "rad.fahren", NotificationStyle.Default);
            var ort = new Vector3d(ort(p, store));
            var vorher = gefahren.put(p.getUuid(), ort);
            // Ein sehr weiter Sprung ist keine Fahrt, sondern eine Reise.
            if (vorher == null || dt <= 0 || ort.distance(vorher) < RAMMTEMPO * dt || ort.distance(vorher) > 6) continue;
            for (Biker b : gang) {
                if (b.schonzeit > 0 || !b.ref.isValid() || b.ort().distance(ort) > (b.art == Art.BOSS ? 2.8 : 2.2)) continue;
                b.schonzeit = 1.5f;
                DamageSystems.executeDamage(b.ref, store, new Damage(new Damage.EntitySource(p.getReference()), DamageCause.getAssetMap().getAsset("Physical"), RAMMSCHADEN));
                SoundUtil.playSoundEvent3d(SoundEvent.getAssetMap().getIndex("SFX_HB_Biker_Treffer"), SoundCategory.SFX, ort.x, ort.y + 1, ort.z, store);
                ParticleUtil.spawnParticleEffect("HB_Biker_Funken", new Vector3d(b.ort()).add(0, 1, 0), store);
            }
        }
    }

    private void etappeGeschafft(List<PlayerRef> spieler, Store<EntityStore> store) {
        if (etappe < Art.ANZAHL) {
            pause = 3.5f;
            klang("Etappe", store);
            return;
        }
        etappe = SIEG;
        konfetti = 12;
        aufbau = 0;
        for (PlayerRef p : spieler) heilen(p, store, Float.MAX_VALUE);
        titel(text("sieg"), text("sieg.unter"), 6);
        klang("Sieg", store);
    }

    private void feiern(List<PlayerRef> spieler, Store<EntityStore> store, float dt) {
        if (konfetti <= 0) return;
        float vorher = konfetti;
        konfetti -= dt;
        if ((int) (vorher / 0.8f) == (int) (konfetti / 0.8f)) return;
        var zufall = ThreadLocalRandom.current();
        ParticleUtil.spawnParticleEffect("HB_Biker_Konfetti", new Vector3d(zufall.nextDouble(-8, 8), Lager.BODEN + zufall.nextDouble(6, 10), zufall.nextDouble(-46, -36)), store);
        for (PlayerRef p : spieler) {
            ParticleUtil.spawnParticleEffect("HB_Biker_Konfetti", new Vector3d(ort(p, store)).add(zufall.nextDouble(-4, 4), zufall.nextDouble(3, 6), zufall.nextDouble(-4, 4)), store);
        }
    }

    /** Wer sieht wen? Höchstens zwei greifen denselben Spieler an, damit es ein Spiel bleibt. */
    private void angreiferWaehlen(List<PlayerRef> spieler, Store<EntityStore> store) {
        for (PlayerRef p : spieler) {
            var ort = ort(p, store);
            if (ort.z > Lager.SICHER) continue;
            long jaeger = gang.stream().filter(b -> b.art != Art.BOSS && b.opfer() == p).count();
            for (Biker b : gang) if (b.art == Art.BOSS && b.opfer() == null && b.sieht(ort) < Double.MAX_VALUE) b.jagen(p);
            while (jaeger < ANGREIFER) {
                Biker best = null;
                double weit = Double.MAX_VALUE;
                for (Biker b : gang) {
                    double d = b.opfer() == null ? b.sieht(ort) : Double.MAX_VALUE;
                    if (d < weit) {
                        weit = d;
                        best = b;
                    }
                }
                if (best == null) break;
                best.jagen(p);
                jaeger++;
            }
        }
    }

    /** Die Späher kommen auf der Straße, die Biker am Feuer, die Brocken aus der Garage und der Boss vor seiner Bühne. */
    private boolean holen(Wartend neu, Store<EntityStore> store) {
        var zufall = ThreadLocalRandom.current();
        Lager.Punkt p;
        if (etappe == 1) p = Lager.nah(0, zufall.nextDouble(40, 56), true);
        else if (neu.art == Art.BOSS) p = Lager.nah(0, -31, false);
        else if (neu.art == Art.BRUISER) p = Lager.nah(zufall.nextBoolean() ? 20 : 24, -30, false);
        else {
            double w = zufall.nextDouble(-Math.PI, 0);       // die nördliche Hälfte, damit niemand direkt vor dem Tor erscheint
            p = Lager.nah(Math.cos(w) * Lager.RUNDKURS, Lager.MITTE + Math.sin(w) * Lager.RUNDKURS, false);
        }
        var ort = new Vector3d(p.x(), Lager.BODEN + 0.1, p.z());
        for (Biker b : gang) if (b.ort().distance(ort) < 3) return false;
        // Blick nach Süden, den Spielern entgegen
        var npc = NPCPlugin.get().spawnNPC(store, neu.art.rolle(), null, ort, new Rotation3f(0, (float) Math.PI, 0));
        if (npc == null) return false;
        gang.add(new Biker(npc.first(), neu.art, etappe == 1, ort));
        if (neu.leben < 1) {
            var werte = store.getComponent(npc.first(), EntityStatMap.getComponentType());
            int leben = DefaultEntityStatTypes.getHealth();
            werte.setStatValue(leben, Math.max(1, werte.get(leben).getMax() * neu.leben));
        }
        ParticleUtil.spawnParticleEffect("HB_Biker_Staub", new Vector3d(ort).add(0, 0.5, 0), store);
        return true;
    }

    /** Der letzte Treffer: Niemand stirbt, der Spieler steht geheilt wieder im Außenposten. Besiegte Biker bleiben besiegt. */
    void besiegt(PlayerRef spieler) {
        var store = store();
        var ref = spieler.getReference();
        if (ref == null || !ref.isValid() || ref.getStore() != store) return;
        heilen(spieler, store, Float.MAX_VALUE);
        MountPlugin.checkDismountNpc(store, ref, store.getComponent(ref, Player.getComponentType()));
        store.putComponent(ref, Teleport.getComponentType(), Teleport.createForPlayer(new Vector3d(AUSSENPOSTEN), new Rotation3f(0, 0, 0)));
        for (Biker b : gang) if (b.opfer() == spieler) b.vergessen();
        EventTitleUtil.showEventTitleToPlayer(spieler, text("besiegt"), text("besiegt.unter"), EventTitleStyle.Major, null, 4, 0.4f, 0.6f);
        SoundUtil.playSoundEvent2dToPlayer(spieler, SoundEvent.getAssetMap().getIndex("SFX_HB_Biker_Verloren"), SoundCategory.SFX);
    }

    // ------------------------------------------------------------ Hupe, Schwertständer, Schatztruhe

    void hupe(PlayerRef spieler) {
        var store = store();
        klang("Hupe", store);
        if (etappe != SIEG) {
            melde(spieler, "hupe.laeuft", NotificationStyle.Default);
            return;
        }
        etappe = 0;
        pause = 4;
        konfetti = 0;
        hilfeGerufen = false;
        schatzGeholt.clear();
        aufbau = 0;
        titel(text("neu"), text("neu.unter"), 3);
    }

    void schwertHolen(PlayerRef p) {
        var store = store();
        var ref = p.getReference();
        if (ref == null || !ref.isValid() || ref.getStore() != store) return;
        if (anzahl(p, HELDENSCHWERT, store) > 0) {
            melde(p, "schwert.da", NotificationStyle.Default);
            return;
        }
        var rest = InventoryComponent.getCombined(store, ref, InventoryComponent.HOTBAR_FIRST).addItemStack(new ItemStack(HELDENSCHWERT, 1)).getRemainder();
        if (!ItemStack.isEmpty(rest)) {
            melde(p, "voll", NotificationStyle.Warning);
            return;
        }
        var leiste = store.getComponent(ref, InventoryComponent.Hotbar.getComponentType());
        for (short i = 0; leiste != null && i < leiste.getInventory().getCapacity(); i++) {
            var s = leiste.getInventory().getItemStack(i);
            if (ItemStack.isEmpty(s) || !s.getItemId().equals(HELDENSCHWERT)) continue;
            leiste.setActiveSlot((byte) i, ref, store);
            p.getPacketHandler().writeNoCache(new SetActiveSlot(InventoryComponent.HOTBAR_SECTION_ID, i));
            break;
        }
        geschenk(p, HELDENSCHWERT, text("schwert"));
    }

    void truhe(PlayerRef p) {
        var store = store();
        if (etappe != SIEG) {
            melde(p, "truhe.zu", NotificationStyle.Warning);
            return;
        }
        if (!schatzGeholt.add(p.getUuid())) {
            melde(p, "truhe.leer", NotificationStyle.Default);
            return;
        }
        if (anzahl(p, FLAMMENSCHWERT, store) == 0) geben(p, FLAMMENSCHWERT, store);
        if (anzahl(p, RUSTYS_RAD, store) == 0) geben(p, RUSTYS_RAD, store);
        geben(p, POKAL, store);
        klang("Etappe", store);
        ParticleUtil.spawnParticleEffect("HB_Biker_Konfetti", new Vector3d(TRUHE[0] + 0.5, TRUHE[1] + 1.5, TRUHE[2] + 0.5), store);
    }

    private void geben(PlayerRef p, String id, Store<EntityStore> store) {
        var ref = p.getReference();
        var rest = InventoryComponent.getCombined(store, ref, InventoryComponent.STORAGE_FIRST).addItemStack(new ItemStack(id, 1)).getRemainder();
        if (!ItemStack.isEmpty(rest)) {
            // Tasche voll: vor die Füße legen
            var liegt = ItemComponent.generateItemDrop(store, rest, new Vector3d(ort(p, store)).add(0, 1, 0), Rotation3f.IDENTITY, 0, 2, 0);
            if (liegt != null) store.addEntity(liegt, AddReason.SPAWN);
        }
        geschenk(p, id, text("truhe"));
    }

    private static void geschenk(PlayerRef p, String id, Message text) {
        NotificationUtil.sendNotification(p.getPacketHandler(), Message.translation("server.items." + id + ".name"), text, new ItemStack(id, 1).toPacket(), NotificationStyle.Success);
    }

    private static int anzahl(PlayerRef p, String id, Store<EntityStore> store) {
        return InventoryComponent.getCombined(store, p.getReference(), InventoryComponent.HOTBAR_FIRST).countItemStacks(s -> s.getItemId().equals(id));
    }

    // ------------------------------------------------------------ Tor, Fahne, Truhe

    /** Klappt etwas nicht, weil dieser Teil der Welt noch nicht geladen ist, kommt eine Sekunde später der nächste Versuch. */
    private void weltAnpassen(List<PlayerRef> spieler, Store<EntityStore> store) {
        // Wer schon im Lager ist, soll nicht eingesperrt werden.
        boolean offen = etappe >= 2 || spieler.stream().anyMatch(p -> ort(p, store).z < Lager.TOR + 4);
        if (torOffen == null || torOffen != offen) torOffen = bauen(Lager.TORBLOECKE, offen) ? (Boolean) offen : null;
        boolean gewonnen = etappe == SIEG;
        if (gewonnenGebaut == null || gewonnenGebaut != gewonnen) {
            boolean fertig = bauen(Lager.FAHNE, gewonnen) & setzen(TRUHE[0], TRUHE[1], TRUHE[2], gewonnen ? "HB_Biker_Truhe_Offen" : "HB_Biker_Truhe");
            gewonnenGebaut = fertig ? (Boolean) gewonnen : null;
        }
    }

    private boolean bauen(List<Lager.Block> bloecke, boolean held) {
        boolean alle = true;
        for (var b : bloecke) alle &= setzen(b.x(), b.y(), b.z(), held ? b.held() : b.gang());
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

    /** Biker, die zu keiner laufenden Etappe gehören, etwa nach einem Neustart mitten im Kampf. */
    private void fremdeEntfernen(Store<EntityStore> store) {
        var bekannt = new HashSet<Ref<EntityStore>>();
        for (Biker b : gang) bekannt.add(b.ref);
        var weg = new ArrayList<Ref<EntityStore>>();
        store.forEachChunk(NPCComponent.getComponentType(), (chunk, puffer) -> {
            for (int i = 0; i < chunk.size(); i++) {
                var ref = chunk.getReferenceTo(i);
                if (!bekannt.contains(ref) && istBiker(ref, puffer) && puffer.getComponent(ref, DeathComponent.getComponentType()) == null) weg.add(ref);
            }
        });
        for (var ref : weg) if (ref.isValid()) store.removeEntity(ref, RemoveReason.REMOVE);
    }

    private static boolean istBiker(Ref<EntityStore> ref, ComponentAccessor<EntityStore> zugriff) {
        NPCComponent npc = zugriff.getComponent(ref, NPCComponent.getComponentType());
        return npc != null && npc.getRoleName() != null && npc.getRoleName().startsWith(Art.ROLLE);
    }

    // ------------------------------------------------------------ Kleine Helfer

    private Store<EntityStore> store() {
        return welt.get().getEntityStore().getStore();
    }

    /** Alle Spieler, die gerade wirklich in dieser Welt stehen. */
    private List<PlayerRef> spieler(Store<EntityStore> store) {
        var liste = new ArrayList<PlayerRef>();
        for (PlayerRef p : welt.get().getPlayerRefs()) if (ort(p, store) != null) liste.add(p);
        return liste;
    }

    private static Vector3d ort(PlayerRef p, Store<EntityStore> store) {
        var ref = p.getReference();
        if (ref == null || !ref.isValid() || ref.getStore() != store) return null;
        // Beim Fahren meldet das Spiel nur, wo das Fahrzeug ist.
        var figur = store.getComponent(ref, Player.getComponentType());
        var fahrzeug = figur == null || figur.getMountEntityId() == 0 ? null : store.getExternalData().getRefFromNetworkId(figur.getMountEntityId());
        var lage = store.getComponent(fahrzeug != null && fahrzeug.isValid() ? fahrzeug : ref, TransformComponent.getComponentType());
        return lage == null ? null : lage.getPosition();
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
        NotificationUtil.sendNotification(p.getPacketHandler(), text(schluessel), art);
    }

    private void titel(Message oben, Message unten, float sekunden) {
        for (PlayerRef p : spieler(store())) EventTitleUtil.showEventTitleToPlayer(p, oben, unten, EventTitleStyle.Major, null, sekunden, 0.4f, 0.6f);
    }

    private static void klang(String name, Store<EntityStore> store) {
        SoundUtil.playSoundEvent2d(SoundEvent.getAssetMap().getIndex("SFX_HB_Biker_" + name), SoundCategory.SFX, store);
    }
}
