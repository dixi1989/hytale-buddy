import com.hypixel.hytale.builtin.instances.InstancesPlugin;
import com.hypixel.hytale.component.*;
import com.hypixel.hytale.math.vector.*;
import com.hypixel.hytale.protocol.BlockPosition;
import com.hypixel.hytale.protocol.FormattedMessage;
import com.hypixel.hytale.protocol.GameMode;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.protocol.NetworkChannel;
import com.hypixel.hytale.protocol.io.ChannelConnection;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.model.config.*;
import com.hypixel.hytale.server.core.auth.PlayerAuthentication;
import com.hypixel.hytale.server.core.entity.*;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.inventory.*;
import com.hypixel.hytale.server.core.io.ProtocolVersion;
import com.hypixel.hytale.server.core.modules.entity.component.*;
import com.hypixel.hytale.server.core.modules.entity.damage.*;
import com.hypixel.hytale.server.core.modules.entity.teleport.*;
import com.hypixel.hytale.server.core.modules.entitystats.*;
import com.hypixel.hytale.server.core.modules.entitystats.asset.DefaultEntityStatTypes;
import com.hypixel.hytale.server.core.modules.interaction.InteractionModule;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.*;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.none.SelectInteraction;
import com.hypixel.hytale.server.core.modules.projectile.component.Projectile;
import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.*;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.*;
import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.interactions.NPCInteractionSimulationHandler;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.joml.Vector3d;

/** Prüft die Motorradgang auf dem echten Server mit einer Spieler-Attrappe. -Dfall wählt, was gespielt wird, siehe run(). */
public class BikerProbe extends JavaPlugin {
  static final String WELT = "HytaleBuddy_BikerGang"; static final long T0 = System.currentTimeMillis();
  World w, heim; Ref<EntityStore> spieler; PlayerRef pr; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> post = Collections.synchronizedList(new ArrayList<>());
  public BikerProbe(JavaPluginInit i) { super(i); }
  @Override protected void setup() { getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class, e -> e.setWorld(w)); Thread t = new Thread(() -> { try { Thread.sleep(5000); } catch (Exception e) { } run(); }); t.setDaemon(true); t.start(); }
  void p(String s) { System.out.printf(Locale.ROOT, "PROBE %5.1f %s%n", (System.currentTimeMillis() - T0) / 1000., s); }
  <T> T on(Callable<T> c) throws Exception { var f = new CompletableFuture<T>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(20, TimeUnit.SECONDS); }
  Store<EntityStore> s() { return w.getEntityStore().getStore(); }
  Object kanal(Object self, Method m, Object[] a) {
    if (m.getName().startsWith("write")) for (Object o : a[0] instanceof Object[] x ? x : new Object[]{a[0]}) { String n = o.getClass().getSimpleName(); if (n.equals("Notification") || n.equals("ShowEventTitle") || n.equals("SetActiveSlot")) post.add(n + ":" + kurz(o)); }
    if (m.getName().equals("setupAuxiliaryChannels")) { for (NetworkChannel n : NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel, ChannelConnection>) a[1]).accept(n, (ChannelConnection) self); return CompletableFuture.completedFuture(null); }
    if (m.getName().equals("setChannelHandler")) griff = (com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler) a[0];
    if (m.getName().equals("execute")) { ((Runnable) a[0]).run(); return null; }
    if (m.getName().equals("hashCode")) return 1; if (m.getName().equals("equals")) return self == a[0]; if (m.getName().equals("toString")) return "Attrappe";
    Class<?> r = m.getReturnType(); if (r == boolean.class) return true; if (r == String.class) return "attrappe"; if (r == java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1", 1); return null; }
  String kurz(Object o) { var b = new StringBuilder(); try { for (Field f : o.getClass().getFields()) { Object v = f.get(o); if (v instanceof FormattedMessage x) b.append(x.messageId).append(x.params == null ? "" : x.params.keySet()).append(' '); else if (f.getName().equals("activeSlot")) b.append(v); } } catch (Exception e) { b.append(e); } return b.toString().replace("server.hb.biker.", "").trim(); }
  String post() { synchronized (post) { var x = String.join(" | ", post); post.clear(); return x; } }
  String zustand() { var ec = s().getComponent(spieler, EffectControllerComponent.getComponentType()); var l = new TreeSet<String>(); for (int e : ec.getActiveEffectIndexes()) l.add(EntityEffect.getAssetMap().getAsset(e).getId());
    var hand = InventoryComponent.getItemInHand(s(), spieler); return "effekte=" + l + " aussehen=" + s().getComponent(spieler, ModelComponent.getComponentType()).getModel().getModelAssetId() + " hand=" + (hand == null ? null : hand.getItemId()) + " leben=" + leben(spieler) + " ort=" + ort(spieler) + " tasche=" + tasche(); }
  String tasche() { var r = new TreeMap<String, Integer>(); InventoryComponent.getCombined(s(), spieler, InventoryComponent.HOTBAR_FIRST).forEach((i, st) -> { if (!ItemStack.isEmpty(st)) r.merge(st.getItemId().replace("HB_Abzeichen_", "A"), st.getQuantity(), Integer::sum); }); return r.toString(); }
  float leben(Ref<EntityStore> r) { return s().getComponent(r, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get(); }
  Vector3d pos(Ref<EntityStore> r) { return s().getComponent(r, TransformComponent.getComponentType()).getPosition(); }
  String ort(Ref<EntityStore> r) { var v = pos(r); return String.format(Locale.ROOT, "(%.1f %.1f %.1f)", v.x, v.y, v.z); }
  List<Ref<EntityStore>> bots() { var l = new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(), (c, b) -> { for (int i = 0; i < c.size(); i++) if (c.getComponent(i, NPCComponent.getComponentType()).getRoleName().startsWith("HB_Biker_") && !c.getArchetype().contains(DeathComponent.getComponentType())) l.add(c.getReferenceTo(i)); }); return l; }
  String botliste() { var l = new ArrayList<String>(); for (var r : bots()) l.add(s().getComponent(r, NPCComponent.getComponentType()).getRoleName().substring(9) + ort(r) + Math.round(leben(r))); return l.toString(); }
  int geschosse() { int[] n = {0}; s().forEachChunk(Projectile.getComponentType(), (c, b) -> { n[0] += c.size(); }); return n[0]; }
  void knopf(InteractionType t, String wurzel, BlockPosition ziel) throws Exception { on(() -> { var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, t, s());
      if (ziel != null) { c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK, ziel); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW, ziel); } m.queueExecuteChain(m.initChain(t, c, RootInteraction.getRootInteractionOrUnknown(wurzel), false)); return 0; }); }
  void block(String b, int x, int y, int z) throws Exception { knopf(InteractionType.Use, BlockType.getAssetMap().getAsset(b).getInteractions().get(InteractionType.Use), new BlockPosition(x, y, z)); Thread.sleep(600); }
  void hin(double x, double y, double z) throws Exception { on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(x, y, z)); return 0; }); }
  Object spiel() throws Exception { Class<?> k = Class.forName("hytalebuddy.bikergang.Spiel", true, PluginManager.get().getPlugin(new com.hypixel.hytale.common.plugin.PluginIdentifier("HytaleBuddy", "BikerGang")).getClass().getClassLoader()); var von = k.getDeclaredMethod("von", World.class); von.setAccessible(true); return von.invoke(null, w); }
  void feld(String n, Object v) throws Exception { on(() -> { var o = spiel(); var f = o.getClass().getDeclaredField(n); f.setAccessible(true); f.set(o, v); return 0; }); }
  Object feld(String n) throws Exception { return on(() -> { var o = spiel(); var f = o.getClass().getDeclaredField(n); f.setAccessible(true); return f.get(o); }); }
  /** Stellt das Spiel so ein, dass gleich diese Etappe beginnt. */
  void etappe(int nr) throws Exception { feld("etappe", nr - 1); feld("pause", .3f); }
  String was(int x, int y, int z) throws Exception { return on(() -> { var t = w.getChunkStore().getChunkSectionReferenceAtBlock(x, y, z); if (t == null) return "nicht geladen"; var b = w.getChunkStore().getStore().getComponent(t, com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection.getComponentType()).get(x & 31, y & 31, z & 31); return BlockType.getAssetMap().getAsset(b).getId(); }); }
  String bau() throws Exception { return "Tor=" + was(0, 82, 32) + "/" + was(-5, 87, 32) + " Fahne=" + was(3, 105, -49) + " Truhe=" + was(0, 83, -42); }
  Ref<EntityStore> naechster() { Ref<EntityStore> z = null; double best = 1e9; for (var r : bots()) { double d = pos(r).distance(pos(spieler)); if (d < best) { best = d; z = r; } } return z; }
  void gucken(Ref<EntityStore> r) { var d = new Vector3d(pos(r)).sub(pos(spieler)); var b = new Rotation3f(0, (float) Math.atan2(-d.x, -d.z), 0); s().putComponent(spieler, HeadRotation.getComponentType(), new HeadRotation(b)); }

  void run() { String fall = System.getProperty("fall"); try {
    var c = new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT, new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0, 80, "Env_Zone1_Plains", "Rock_Stone")})); heim = Universe.get().makeWorld("heim", Path.of("heim"), c).get(20, TimeUnit.SECONDS);
    w = InstancesPlugin.get().spawnInstance(WELT, WELT, heim, new Transform(0, 90, 0)).get(60, TimeUnit.SECONDS); p("Welt " + w.getName() + " Zeit steht=" + w.getWorldConfig().isGameTimePaused());
    for (int x = -2; x < 2; x++) for (int z = -2; z < 2; z++) for (int y = 2; y < 4; y++) w.getChunkStore().getChunkSectionReferenceAsync(x, y, z, 4).get(20, TimeUnit.SECONDS);
    var ch = (ChannelConnection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class[]{ChannelConnection.class}, this::kanal);
    var fertig = Universe.get().addPlayer(ch, "de-DE", new ProtocolVersion(0), new PlayerAuthentication(UUID.randomUUID(), "Test"), 6); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false));
    pr = fertig.get(20, TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(500); spieler = pr.getReference();
    on(() -> { var mensch = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("Warp")); s().putComponent(spieler, ModelComponent.getComponentType(), new ModelComponent(mensch)); s().putComponent(spieler, BoundingBox.getComponentType(), new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler, InteractionModule.get().getInteractionManagerComponent(), new InteractionManager(null, new NPCInteractionSimulationHandler())); s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).setGameMode(spieler, GameMode.Adventure, s()); return 0; });
    SelectInteraction.SNAPSHOT_SOURCE = SelectInteraction.SnapshotSource.SERVER;
    p("angekommen: " + on(this::zustand)); post();
    if (!fall.equals("ankunft")) { feld("pause", 999f); Thread.sleep(2600); p("Begrüßung: " + post() + " // " + on(this::zustand)); }
    switch (fall) { case "ankunft" -> ankunft(); case "e1" -> kampf(1); case "e2" -> kampf(2); case "e3" -> kampf(3); case "e4" -> kampf(4); case "flamme" -> flamme(); case "opfer" -> opfer(); case "knoepfe" -> knoepfe(); case "heim" -> heim(); case "rad" -> rad(); }
  } catch (Throwable t) { t.printStackTrace(); } finally { p("ENDE"); Runtime.getRuntime().halt(0); } }

  /** Von selbst: Begrüßung, Schwert, erste Etappe. Fahren die Späher nur auf der Straße, und lassen sie den Außenposten in Ruhe? */
  void ankunft() throws Exception {
    double nord = 99, sued = -99, weit = 0; var alt = new HashMap<Ref<EntityStore>, Vector3d>(); float min = 100;
    for (int i = 0; i < 100; i++) { Thread.sleep(300); String x = post(); if (!x.isEmpty()) p(x + " // " + on(this::zustand)); min = Math.min(min, on(() -> leben(spieler)));
      for (var e : on(() -> { var m = new HashMap<Ref<EntityStore>, Vector3d>(); for (var r : bots()) m.put(r, new Vector3d(pos(r))); return m; }).entrySet()) { var v = e.getValue(); nord = Math.min(nord, v.z); sued = Math.max(sued, v.z); if (alt.containsKey(e.getKey())) weit += alt.get(e.getKey()).distance(v); alt.put(e.getKey(), v); }
      if (i % 25 == 24) p("Späher " + on(this::botliste) + " " + bau()); }
    p(String.format(Locale.ROOT, "Späher zwischen z=%.1f und %.1f, zusammen %.0f Blöcke gefahren, niedrigstes Leben %.0f", nord, sued, weit, min));
  }

  /** Wirklich kämpfen: zum nächsten Biker laufen und mit dem Heldenschwert schlagen. Läuft durch, bis die Etappe geschafft ist. */
  void kampf(int nr) throws Exception { spielen(nr, "HB_HeroSword", 75); }
  void flamme() throws Exception { feld("etappe", 3); spielen(3, "HB_FlameSword", 60); }
  void spielen(int nr, String schwert, int sekunden) throws Exception {
    hin(.5, 81, nr == 1 ? 60 : 6); etappe(nr); long start = System.currentTimeMillis(), wirbel = 0, hieb = 0; float min = 999, weg = 0, alt = 100; int besiegt = 0; boolean fertig = false;
    while (System.currentTimeMillis() - start < sekunden * 1000L && !fertig) {
      float l = on(() -> { var r = naechster(); if (r != null) { gucken(r); var d = new Vector3d(pos(r)).sub(pos(spieler)); d.y = 0; double weit = d.length(); if (weit > 2.4 && weit < 30) { var o = new Vector3d(pos(spieler)).add(d.mul(Math.min(.5, weit - 2.2) / weit)); o.y = 81; s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(o); } } return leben(spieler); });
      if (l < alt) weg += alt - l; alt = l; min = Math.min(min, l);
      double nah = on(() -> { var r = naechster(); return r == null ? 99. : pos(r).distance(pos(spieler)); });
      if (nah < 5 && System.currentTimeMillis() - wirbel > 4000) { knopf(InteractionType.Secondary, "Root_" + schwert + "_Wirbel", null); wirbel = System.currentTimeMillis(); } else if (nah < 5 && System.currentTimeMillis() - hieb > 800) { hieb = System.currentTimeMillis(); knopf(InteractionType.Primary, "Root_" + schwert + "_Hieb", null); }
      Thread.sleep(90); String x = post(); if (!x.isEmpty()) { p(x + "  niedrigstes Leben " + min + ", Schaden bisher " + weg + " " + on(this::botliste)); if (x.contains("besiegt")) { besiegt++; Thread.sleep(500); hin(.5, 81, nr == 1 ? 60 : 6); } }
      fertig = nr == 4 ? (int) feld("etappe") == 5 : (int) feld("etappe") >= nr && (float) feld("pause") > 0;
    }
    p((fertig ? "GESCHAFFT nach " : "NICHT geschafft in ") + (System.currentTimeMillis() - start) / 1000 + " s, Schaden " + weg + ", " + besiegt + "-mal zurück im Außenposten, übrig " + on(this::botliste)); Thread.sleep(1200); p(bau() + " " + post());
  }

  /** Der Spieler steht nur da: Wie oft wird er getroffen, was passiert beim letzten Treffer, und bleibt der Stand erhalten? */
  void opfer() throws Exception {
    hin(.5, 81, 8); etappe(2); long t = System.currentTimeMillis(); float alt = 100; int treffer = 0; int fest = 0; var letzte = new HashMap<Ref<EntityStore>, Vector3d>(); int gemessen = 0;
    while (System.currentTimeMillis() - t < 55000) { Thread.sleep(200); float l = on(() -> leben(spieler)); if (l < alt) treffer++; alt = l;
      if ((System.currentTimeMillis() - t) / 200 % 5 == 0) for (var e : on(() -> { var m = new HashMap<Ref<EntityStore>, Vector3d>(); for (var r : bots()) m.put(r, new Vector3d(pos(r))); return m; }).entrySet()) { var v = letzte.put(e.getKey(), e.getValue()); if (v != null) { gemessen++; if (v.distance(e.getValue()) < .8) fest++; } }
      String x = post(); if (!x.isEmpty()) p(x + " // " + on(this::zustand)); if (x.contains("besiegt")) { p("letzter Treffer nach " + (System.currentTimeMillis() - t) / 1000 + " s und " + treffer + " Treffern"); Thread.sleep(1500); p("danach " + on(this::zustand) + " tot=" + on(() -> s().getComponent(spieler, DeathComponent.getComponentType()) != null) + " " + on(this::botliste)); treffer = 0; break; } }
    p("standen still in " + fest + " von " + gemessen + " Messungen; " + on(this::botliste));
    // Auf der Bühne und auf einem Turm: nichts darf hängen bleiben
    hin(.5, 83, -43); Thread.sleep(9000); p("Spieler auf der Bühne: " + on(this::botliste)); hin(-30.5, 92, 8.5); Thread.sleep(9000); p("Spieler auf dem Turm: " + on(this::botliste));
  }

  void knoepfe() throws Exception {
    p("vorher " + bau()); block("HB_Biker_Hupe", 6, 82, 80); p("Hupe zu früh: " + post()); block("HB_Biker_Truhe", 0, 83, -42); p("Truhe zu früh: " + post()); block("HB_Biker_Waffen", -6, 82, 80); p("Schwertständer: " + post() + on(this::tasche));
    feld("etappe", 5); hin(.5, 83, -38); Thread.sleep(2500); p("gewonnen: " + bau() + " " + post()); block("HB_Biker_Truhe_Offen", 0, 83, -42); p("Truhe: " + post() + " " + on(this::tasche)); block("HB_Biker_Truhe_Offen", 0, 83, -42); p("Truhe noch einmal: " + post() + " " + on(this::tasche));
    block("HB_Biker_Hupe", 6, 82, 80); p("Hupe: " + post()); Thread.sleep(1500); p("Spieler noch im Lager: " + bau()); hin(.5, 81, 92); Thread.sleep(6000); p("im Außenposten: " + bau() + " " + post() + " " + on(this::botliste));
  }

  /** Mitten im Kampf nach Hause und wieder zurück; ein Biker verschwindet, einer steht draußen in der Wüste. */
  void heim() throws Exception {
    hin(.5, 81, 85); etappe(2); Thread.sleep(6500); p("im Kampf " + on(this::botliste) + " " + bau());
    on(() -> { var l = bots(); s().getComponent(l.get(0), TransformComponent.getComponentType()).setPosition(new Vector3d(120, 100, 0)); s().removeEntity(l.get(1), RemoveReason.REMOVE); return 0; }); Thread.sleep(3500); p("wieder da " + on(this::botliste));
    on(() -> { DamageSystems.executeDamage(spieler, s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 30)); return 0; }); p("Schwert eines Mitspielers: Leben " + on(() -> leben(spieler)));
on(() -> { w.drainPlayersTo(heim, List.of(pr), com.hypixel.hytale.server.core.Message.raw("weg"), false); return 0; }); Thread.sleep(3000); p("Heimreise: Spieler in der Welt " + w.getPlayerCount() + ", Etappe bleibt " + feld("etappe"));
  }

  // ---------------------------------------------------------------- Motorräder der besiegten Biker
  int fehler; void pruefe(String was, boolean gut) { if (!gut) fehler++; p((gut ? "ok     " : "FEHLER ") + was); }
  com.hypixel.hytale.server.core.entity.entities.Player figur() { return s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()); }
  boolean sitzt() { return figur().getMountEntityId() != 0; }
  List<Ref<EntityStore>> raeder() { var l = new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(), (c, b) -> { for (int i = 0; i < c.size(); i++) if (c.getComponent(i, NPCComponent.getComponentType()).getRoleName().startsWith("HB_GangBike_")) l.add(c.getReferenceTo(i)); }); return l; }
  String radliste() { var l = new ArrayList<String>(); for (var r : raeder()) l.add(s().getComponent(r, NPCComponent.getComponentType()).getRoleName().substring(12) + ort(r)); return l.toString(); }
  void schaden(Ref<EntityStore> von, Ref<EntityStore> an, float n) { DamageSystems.executeDamage(an, s(), new Damage(new Damage.EntitySource(von), DamageCause.getAssetMap().getAsset("Physical"), n)); }
  void stirb() throws Exception { on(() -> { for (var r : bots()) schaden(spieler, r, 5000); return 0; }); }
  /** Drückt wirklich die Benutzen-Taste am Motorrad, so wie es das Spiel vom NPC liest. */
  void druecke(Ref<EntityStore> rad) throws Exception { on(() -> { var v = pos(rad); s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(v.x + 1.2, v.y, v.z)); return 0; }); Thread.sleep(300);
    String wurzel = on(() -> { var a = s().getComponent(rad, com.hypixel.hytale.server.core.modules.interaction.Interactions.getComponentType()); return s().getComponent(rad, Interactable.getComponentType()) == null || a == null ? null : a.getInteractionId(InteractionType.Use); }); pruefe("Motorrad ist benutzbar: " + wurzel, wurzel != null); if (wurzel == null) return;
    on(() -> { var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, InteractionType.Use, s()); c.getMetaStore().putMetaObject(Interaction.TARGET_ENTITY, rad); m.queueExecuteChain(m.initChain(InteractionType.Use, c, RootInteraction.getRootInteractionOrUnknown(wurzel), false)); return 0; }); Thread.sleep(900); }
  /** Nur das Fahrzeug bewegen, wie das Spiel beim Fahren. */
  void fahre(double x, double z) throws Exception { var m = new com.hypixel.hytale.protocol.MovementStates(); m.onGround = true; m.running = true; on(() -> { s().tryRemoveComponent(spieler, PendingTeleport.getComponentType()); griff.handleMountMovement(new com.hypixel.hytale.protocol.packets.entities.MountMovement(new com.hypixel.hytale.protocol.Position(x, 81, z), new com.hypixel.hytale.protocol.Direction(0, 0, 0), m), pr, spieler, w, s()); return 0; }); }
  void vorbei(Ref<EntityStore> biker, double schritt) throws Exception { for (double weg = 6; weg > -6; weg -= schritt) { on(() -> { s().getComponent(biker, TransformComponent.getComponentType()).setPosition(new Vector3d(.5, 81, 10)); return 0; }); fahre(1.5, 10 + weg); Thread.sleep(45); } }
  void absteigen() throws Exception { int nr = on(() -> figur().getMountEntityId()); griff.handle(new com.hypixel.hytale.protocol.packets.interaction.Dismount(nr)); Thread.sleep(900); }

  void rad() throws Exception {
    hin(.5, 81, 60); etappe(1); Thread.sleep(3500); int n = on(() -> bots().size()); stirb(); Thread.sleep(900); pruefe("Biker winken noch, kein Motorrad: " + on(this::radliste), on(() -> raeder().size()) == 0);
    feld("pause", 999f); Thread.sleep(2800); pruefe(n + " Späher besiegt, Motorräder: " + on(this::radliste) + " " + post(), on(() -> raeder().size()) == n);
    for (var modus : new GameMode[]{GameMode.Adventure, GameMode.Creative}) { on(() -> { figur().setGameMode(spieler, modus, s()); return 0; }); var r = on(() -> raeder().get(0)); druecke(r); pruefe("aufgestiegen in " + modus + ", Tempo " + on(() -> s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager.getComponentType()).getSettings().baseSpeed) + " " + post(), on(this::sitzt)); absteigen(); pruefe("abgestiegen, Motorrad steht wieder da", !on(this::sitzt) && on(() -> raeder().size()) == n); }
    on(() -> { figur().setGameMode(spieler, GameMode.Adventure, s()); for (var r : raeder()) schaden(spieler, r, 500); return 0; }); Thread.sleep(400); pruefe("Schwert macht Motorräder nicht kaputt", on(() -> raeder().size()) == n);
    // Rammen: schnell trifft, langsam nicht
    druecke(on(() -> raeder().get(0))); hin(.5, 81, 60); fahre(.5, 20); feld("etappe", 1); feld("pause", .3f); Thread.sleep(4000); fahre(1.5, 16); var opfer = on(() -> { var l = bots(); l.sort(Comparator.comparingDouble(r -> pos(r).distance(new Vector3d(.5, 81, 0)))); return l.get(0); });
    // Der Biker wird dabei festgehalten, sonst fährt er weg
    float vor = on(() -> leben(opfer)); vorbei(opfer, .12); float langsam = on(() -> leben(opfer)); pruefe("langsam gefahren: Leben " + vor + " -> " + langsam, vor == langsam);
    Thread.sleep(500); vorbei(opfer, .7); float schnell = on(() -> leben(opfer)); pruefe("schnell gerammt: Leben " + langsam + " -> " + schnell, schnell == langsam - 40);
    // Angriff auf den Fahrer und letzter Treffer im Sattel
    fahre(.5, 5); float l0 = on(() -> leben(spieler)); long t = System.currentTimeMillis(); boolean getroffen = false; while (System.currentTimeMillis() - t < 12000 && !getroffen) { Thread.sleep(200); fahre(.5, 5); getroffen = on(() -> leben(spieler)) < l0; } pruefe("Biker finden und treffen den Fahrer", getroffen);
    on(() -> { var b = bots().get(0); schaden(b, spieler, 500); return 0; }); Thread.sleep(1500); pruefe("letzter Treffer im Sattel: " + on(this::zustand), !on(this::sitzt) && on(() -> pos(spieler).z) > 90 && on(() -> leben(spieler)) == 100); pruefe("sein Motorrad steht noch im Lager: " + on(this::radliste), on(() -> raeder().size()) == n);
    // Alle übrigen besiegen: höchstens acht Motorräder bleiben stehen
    for (int i = 0; i < 6; i++) { stirb(); Thread.sleep(1200); } feld("pause", 999f); Thread.sleep(3500); pruefe("höchstens acht Motorräder: " + on(this::radliste), on(() -> raeder().size()) == 8);
    // Schatz: Rustys Motorrad als Gegenstand, abstellen und fahren
    feld("etappe", 5); hin(.5, 83, -38); Thread.sleep(1500); block("HB_Biker_Truhe_Offen", 0, 83, -42); pruefe("Truhe: " + on(this::tasche), on(this::tasche).contains("HB_RustyChopper=1"));
    on(() -> { for (var r : raeder()) s().removeEntity(r, RemoveReason.REMOVE); return 0; }); hin(.5, 81, 60); knopf(InteractionType.Secondary, "Root_HB_GangBike_Boss_Hinstellen", new BlockPosition(0, 80, 57)); Thread.sleep(1500); pruefe("Rustys Motorrad abgestellt: " + on(this::radliste), on(() -> raeder().size()) == 1);
    if (on(() -> raeder().size()) == 1) { druecke(on(() -> raeder().get(0))); pruefe("fährt mit Rustys Motorrad", on(this::sitzt)); }
    on(() -> { w.drainPlayersTo(heim, List.of(pr), com.hypixel.hytale.server.core.Message.raw("weg"), false); return 0; }); Thread.sleep(3000); pruefe("Heimreise aus dem Sattel, Motorrad bleibt da: " + on(this::radliste), w.getPlayerCount() == 0 && on(() -> raeder().size()) == 1); p("Fehler: " + fehler);
  }
}
