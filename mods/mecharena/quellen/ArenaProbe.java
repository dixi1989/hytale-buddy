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

/** Prüft die Arena auf dem echten Server mit einer Spieler-Attrappe. -Dfall wählt, was gespielt wird: ablauf, kampf, endkampf, schuetze, brocken, titan, verlieren. */
public class ArenaProbe extends JavaPlugin {
  static final String WELT = "HytaleBuddy_Mecharena"; static final long T0 = System.currentTimeMillis();
  World w, heim; Ref<EntityStore> spieler; PlayerRef pr; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> post = Collections.synchronizedList(new ArrayList<>());
  public ArenaProbe(JavaPluginInit i) { super(i); }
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
  String kurz(Object o) { var b = new StringBuilder(); try { for (Field f : o.getClass().getFields()) { Object v = f.get(o); if (v instanceof FormattedMessage x) b.append(x.messageId).append(x.params == null ? "" : x.params.keySet()).append(' '); else if (f.getName().equals("activeSlot")) b.append(v); } } catch (Exception e) { b.append(e); } return b.toString().replace("server.hb.arena.", "").trim(); }
  String post() { synchronized (post) { var x = String.join(" | ", post); post.clear(); return x; } }
  String zustand() { var ec = s().getComponent(spieler, EffectControllerComponent.getComponentType()); var l = new TreeSet<String>(); for (int e : ec.getActiveEffectIndexes()) l.add(EntityEffect.getAssetMap().getAsset(e).getId());
    var hand = InventoryComponent.getItemInHand(s(), spieler); return "effekte=" + l + " aussehen=" + s().getComponent(spieler, ModelComponent.getComponentType()).getModel().getModelAssetId() + " hand=" + (hand == null ? null : hand.getItemId()) + " leben=" + leben(spieler) + " ort=" + ort(spieler) + " tasche=" + tasche(); }
  String tasche() { var r = new TreeMap<String, Integer>(); InventoryComponent.getCombined(s(), spieler, InventoryComponent.HOTBAR_FIRST).forEach((i, st) -> { if (!ItemStack.isEmpty(st)) r.merge(st.getItemId().replace("HB_Abzeichen_", "A"), st.getQuantity(), Integer::sum); }); return r.toString(); }
  float leben(Ref<EntityStore> r) { return s().getComponent(r, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get(); }
  Vector3d pos(Ref<EntityStore> r) { return s().getComponent(r, TransformComponent.getComponentType()).getPosition(); }
  String ort(Ref<EntityStore> r) { var v = pos(r); return String.format(Locale.ROOT, "(%.1f %.1f %.1f)", v.x, v.y, v.z); }
  List<Ref<EntityStore>> bots() { var l = new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(), (c, b) -> { for (int i = 0; i < c.size(); i++) if (c.getComponent(i, NPCComponent.getComponentType()).getRoleName().startsWith("HB_Arena_") && !c.getArchetype().contains(DeathComponent.getComponentType())) l.add(c.getReferenceTo(i)); }); return l; }
  String botliste() { var l = new ArrayList<String>(); for (var r : bots()) l.add(s().getComponent(r, NPCComponent.getComponentType()).getRoleName().substring(9) + ort(r) + Math.round(leben(r))); return l.toString(); }
  int geschosse() { int[] n = {0}; s().forEachChunk(Projectile.getComponentType(), (c, b) -> { n[0] += c.size(); }); return n[0]; }
  void knopf(InteractionType t, String wurzel, BlockPosition ziel) throws Exception { on(() -> { var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, t, s());
      if (ziel != null) { c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK, ziel); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW, ziel); } m.queueExecuteChain(m.initChain(t, c, RootInteraction.getRootInteractionOrUnknown(wurzel), false)); return 0; }); }
  void druecken() throws Exception { knopf(InteractionType.Use, BlockType.getAssetMap().getAsset("HB_Arena_Start").getInteractions().get(InteractionType.Use), new BlockPosition(0, 82, 36)); Thread.sleep(700); p("Startknopf: " + post() + " // " + on(this::zustand)); }
  void hin(double x, double z) throws Exception { on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(x, 81, z)); return 0; }); }
  void effekt(String n) throws Exception { on(() -> { s().getComponent(spieler, EffectControllerComponent.getComponentType()).addEffect(spieler, EntityEffect.getAssetMap().getAsset(n), s()); return 0; }); }
  void welle(int nr) throws Exception { on(() -> { Class<?> k = Class.forName("hytalebuddy.mecharena.Runde", true, PluginManager.get().getPlugin(new com.hypixel.hytale.common.plugin.PluginIdentifier("HytaleBuddy", "MechArena")).getClass().getClassLoader()); var von = k.getDeclaredMethod("von", World.class); von.setAccessible(true); var f = k.getDeclaredField("welle"); f.setAccessible(true); f.setInt(von.invoke(null, w), nr - 1); return 0; }); }
  /** Schaut auf den nächsten Roboter und gibt seine Entfernung zurück. */
  double zielen() { double best = 1e9; Vector3d ich = new Vector3d(pos(spieler)).add(0, 3, 0), z = null; for (var r : bots()) { var v = new Vector3d(pos(r)).add(0, .6, 0); double d = v.distance(ich); if (d < best) { best = d; z = v; } }
    if (z != null) { var d = z.sub(ich); s().putComponent(spieler, HeadRotation.getComponentType(), new HeadRotation(new Rotation3f((float) Math.atan2(d.y, Math.hypot(d.x, d.z)), (float) Math.atan2(-d.x, -d.z), 0))); } return best; }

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
    switch (fall) { case "ablauf" -> ablauf(); case "kampf" -> kampf(1); case "endkampf" -> kampf(8); case "schuetze" -> gegner(4, "Schuetze"); case "brocken" -> gegner(5, "Brocken"); case "titan" -> gegner(10, "Titan"); case "verlieren" -> verlieren(); }
  } catch (Throwable t) { t.printStackTrace(); } finally { p("ENDE"); Runtime.getRuntime().halt(0); } }

  /** Alle zehn Wellen, die Roboter werden dabei sofort besiegt. */
  void ablauf() throws Exception {
    druecken(); long ende = System.currentTimeMillis() + 170000; int max = 0;
    while (System.currentTimeMillis() < ende) { Thread.sleep(250); max = Math.max(max, on(() -> { var l = bots(); if (!l.isEmpty()) { var r = l.getFirst(); if (l.size() > 5 || Math.random() < .5) DamageSystems.executeDamage(r, s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 9999)); } return l.size(); }));
      String x = post(); if (!x.isEmpty()) { p(x + "  (höchstens gleichzeitig " + max + ")  " + on(this::tasche)); max = 0; if (x.contains("sieg")) break; } }
    Thread.sleep(1500); p("danach: " + on(this::botliste)); druecken();
  }

  /** Ab dieser Welle wirklich kämpfen, der Spieler steht in der Mitte und schießt mit dem Laser. */
  void kampf(int nr) throws Exception {
    welle(nr); druecken(); hin(.5, 6.5); long ende = System.currentTimeMillis() + 100000; float min = 999;
    while (System.currentTimeMillis() < ende) { double weit = on(this::zielen); if (weit < 45) knopf(InteractionType.Primary, "Root_Mech_Feuern", null); Thread.sleep(120); min = Math.min(min, on(() -> leben(spieler)));
      String x = post(); if (!x.isEmpty()) { p(x + "  niedrigstes Leben " + min + " " + on(this::tasche)); min = 999; if (x.contains("verloren") || x.contains("sieg")) break; } }
  }

  /** Eine Roboterart beobachten: Kommt sie an, trifft sie, wie viel Leben kostet das? Der Spieler wehrt sich nicht. */
  void gegner(int nr, String art) throws Exception {
    welle(nr); druecken(); hin(10.5, 10.5); Thread.sleep(5500); post(); int g = 0; float weg = 0, l = 100;
    for (int i = 0; i < 140; i++) { Thread.sleep(250); g = Math.max(g, on(this::geschosse)); float n = on(() -> { for (var r : bots()) if (!s().getComponent(r, NPCComponent.getComponentType()).getRoleName().endsWith(art)) DamageSystems.executeDamage(r, s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 9999)); float x = leben(spieler); s().getComponent(spieler, EntityStatMap.getComponentType()).setStatValue(DefaultEntityStatTypes.getHealth(), 100); return x; });
      if (n < 100) { weg += 100 - n; p("Treffer " + (100 - n)); } if (i % 14 == 13) p(art + " nach " + (i + 1) / 4 + " s: Schaden bisher " + weg + ", Geschosse bis " + g + " " + on(this::botliste)); }
  }

  void verlieren() throws Exception {
    if (EntityEffect.getAssetMap().getAsset("Flugmech_Drin") != null) { effekt("Flugmech_Drin"); effekt("Flugmech_Waffe_Laser"); p("im Flug-Mech: " + on(this::zustand)); Thread.sleep(1700); p("danach: " + post() + " // " + on(this::zustand)); }
    welle(3); druecken(); druecken(); hin(.5, 6.5); Thread.sleep(8000); effektflug(); p("vor dem letzten Treffer: " + on(this::zustand) + " " + on(this::botliste));
    on(() -> { var r = bots().getFirst(); DamageSystems.executeDamage(r, s(), new Damage(new Damage.EntitySource(bots().getLast()), DamageCause.getAssetMap().getAsset("Physical"), 30)); p("Roboter trifft Roboter, Leben " + leben(r));
      DamageSystems.executeDamage(spieler, s(), new Damage(new Damage.EntitySource(r), DamageCause.getAssetMap().getAsset("Physical"), 5000)); return 0; }); Thread.sleep(900);
    p("besiegt: " + post() + " // " + on(this::zustand) + " tot=" + on(() -> s().getComponent(spieler, DeathComponent.getComponentType()) != null) + " " + on(this::botliste));
    Thread.sleep(500); druecken(); Thread.sleep(6500); p("noch einmal: " + post() + " " + on(this::botliste));
    // Ein Roboter steht außerhalb der Arena, einer verschwindet: beide müssen wiederkommen
    int vor = on(() -> { var l = bots(); s().getComponent(l.get(0), TransformComponent.getComponentType()).setPosition(new Vector3d(100, 81, 0)); s().removeEntity(l.get(1), RemoveReason.REMOVE); return l.size(); }); Thread.sleep(2500); p("vorher " + vor + ", nachher " + on(this::botliste));
    // Der Spieler geht mitten im Kampf nach Hause
    on(() -> { w.drainPlayersTo(heim, List.of(pr), com.hypixel.hytale.server.core.Message.raw("weg"), false); return 0; }); Thread.sleep(2500); p("Heimreise: Spieler in der Arena " + w.getPlayerCount() + ", Roboter " + on(this::botliste));
  }
  void effektflug() throws Exception { if (EntityEffect.getAssetMap().getAsset("Flugmech_Drin") == null) return; effekt("Flugmech_Drin"); Thread.sleep(1500); p("Flug-Mech im Kampf: " + post() + " // " + on(this::zustand)); }
}
