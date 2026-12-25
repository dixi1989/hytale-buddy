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

/** Prüft die Burgverteidigung auf dem echten Server mit einer Spieler-Attrappe. -Dfall wählt, was gespielt wird: menue, gewinnen, verlieren, umbau. */
public class TdProbe extends JavaPlugin {
  static final String WELT = "HytaleBuddy_TowerDefense"; static final long T0 = System.currentTimeMillis();
  World w, heim; Ref<EntityStore> spieler; PlayerRef pr; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> post = Collections.synchronizedList(new ArrayList<>());
  public TdProbe(JavaPluginInit i) { super(i); }
  @Override protected void setup() { getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class, e -> e.setWorld(w)); Thread t = new Thread(() -> { try { Thread.sleep(5000); } catch (Exception e) { } run(); }); t.setDaemon(true); t.start(); }
  void p(String s) { System.out.printf(Locale.ROOT, "PROBE %5.1f %s%n", (System.currentTimeMillis() - T0) / 1000., s); }
  <T> T on(Callable<T> c) throws Exception { var f = new CompletableFuture<T>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(20, TimeUnit.SECONDS); }
  Store<EntityStore> s() { return w.getEntityStore().getStore(); }
  Object kanal(Object self, Method m, Object[] a) {
    if (m.getName().startsWith("write")) for (Object o : a[0] instanceof Object[] x ? x : new Object[]{a[0]}) { String n = o.getClass().getSimpleName(); if (n.equals("Notification") || n.equals("ShowEventTitle") || n.equals("SetActiveSlot")) post.add(n + ":" + kurz(o)); if (o instanceof com.hypixel.hytale.protocol.packets.interface_.CustomPage x) ui(x.commands); if (o instanceof com.hypixel.hytale.protocol.packets.interface_.CustomHud x) ui(x.commands); }
    if (m.getName().equals("setupAuxiliaryChannels")) { for (NetworkChannel n : NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel, ChannelConnection>) a[1]).accept(n, (ChannelConnection) self); return CompletableFuture.completedFuture(null); }
    if (m.getName().equals("setChannelHandler")) griff = (com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler) a[0];
    if (m.getName().equals("execute")) { ((Runnable) a[0]).run(); return null; }
    if (m.getName().equals("hashCode")) return 1; if (m.getName().equals("equals")) return self == a[0]; if (m.getName().equals("toString")) return "Attrappe";
    Class<?> r = m.getReturnType(); if (r == boolean.class) return true; if (r == String.class) return "attrappe"; if (r == java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1", 1); return null; }
  String kurz(Object o) { var b = new StringBuilder(); try { for (Field f : o.getClass().getFields()) { Object v = f.get(o); if (v instanceof FormattedMessage x) b.append(x.messageId).append(x.params == null ? "" : x.params.keySet()).append(' '); else if (f.getName().equals("activeSlot")) b.append(v); } } catch (Exception e) { b.append(e); } return b.toString().replace("server.hb.td.", "").trim(); }
  String post() { synchronized (post) { var x = String.join(" | ", post); post.clear(); return x; } }
  /** Schreibt alle Menübefehle für pruefe_menue.py mit und merkt sich die Zahlen aus der Anzeige. */
  void ui(com.hypixel.hytale.protocol.packets.interface_.CustomUICommand[] l) { if (l != null) for (var c : l) { befehle.add(c.type + "\t" + c.selector + "\t" + c.text + "\t" + String.valueOf(c.data).replaceAll("\\s+", " ")); } }
  final List<String> befehle = Collections.synchronizedList(new ArrayList<>());
  Vector3d pos(Ref<EntityStore> r) { return s().getComponent(r, TransformComponent.getComponentType()).getPosition(); }
  float leben(Ref<EntityStore> r) { return s().getComponent(r, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get(); }
  List<Ref<EntityStore>> npcs(String teil) { var l = new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(), (c, b) -> { for (int i = 0; i < c.size(); i++) if (c.getComponent(i, NPCComponent.getComponentType()).getRoleName().matches("HB_TD_(" + teil + ").*") && !c.getArchetype().contains(DeathComponent.getComponentType())) l.add(c.getReferenceTo(i)); }); return l; }
  static final String FEIND = "Kobold|Ork|Troll", FREUND = "Ritter|Schuetze|Magier";
  String liste(String teil) { var l = new ArrayList<String>(); for (var r : npcs(teil)) { var v = pos(r); l.add(s().getComponent(r, NPCComponent.getComponentType()).getRoleName().substring(6) + String.format(Locale.ROOT, "(%.1f %.1f %.1f)", v.x, v.y, v.z) + Math.round(leben(r)) + (teil.equals(FREUND) ? String.format(Locale.ROOT, "/Blick %.1f", s().getComponent(r, TransformComponent.getComponentType()).getRotation().yaw()) : "")); } return l.toString(); }
  int geschosse() { int[] n = {0}; s().forEachChunk(Projectile.getComponentType(), (c, b) -> { n[0] += c.size(); }); return n[0]; }
  Object spiel() throws Exception { Class<?> k = Class.forName("hytalebuddy.towerdefense.Spiel", true, PluginManager.get().getPlugin(new com.hypixel.hytale.common.plugin.PluginIdentifier("HytaleBuddy", "TowerDefense")).getClass().getClassLoader()); var m = k.getDeclaredMethod("von", World.class); m.setAccessible(true); return m.invoke(null, w); }
  Object wert(String n) throws Exception { var f = spiel().getClass().getDeclaredField(n); f.setAccessible(true); return f.get(spiel()); }
  String stand() throws Exception { return "Phase " + wert("phase") + " Welle " + wert("welle") + " Geld " + wert("geld") + " Leben " + wert("leben") + " Figuren " + ((Map<?, ?>) wert("tuerme")).size(); }
  String block(int x, int y, int z) { return BlockType.getAssetMap().getAsset(w.getChunkStore().getStore().getComponent(w.getChunkStore().getChunkSectionReferenceAtBlock(x, y, z), com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection.getComponentType()).get(x & 31, y & 31, z & 31)).getId(); }
  void knopf(InteractionType t, String wurzel, BlockPosition ziel, Ref<EntityStore> figur) throws Exception { on(() -> { var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, t, s());
      if (ziel != null) { c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK, ziel); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW, ziel); } if (figur != null) c.getMetaStore().putMetaObject(Interaction.TARGET_ENTITY, figur);
      m.queueExecuteChain(m.initChain(t, c, RootInteraction.getRootInteractionOrUnknown(wurzel), false)); return 0; }); Thread.sleep(500); }
  void los() throws Exception { knopf(InteractionType.Use, BlockType.getAssetMap().getAsset("HB_TD_Start").getInteractions().get(InteractionType.Use), new BlockPosition(5, 82, 26), null); }
  void menue(int spalte, int zeile) throws Exception { knopf(InteractionType.Use, BlockType.getAssetMap().getAsset("HB_TD_Feld_Hell").getInteractions().get(InteractionType.Use), new BlockPosition(-13 + 2 * spalte, 80, -17 + 2 * zeile), null); }
  com.hypixel.hytale.server.core.entity.entities.player.pages.PageManager seiten() { return s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getPageManager(); }
  /** Klickt im offenen Menü, so wie das Spiel es meldet. Gibt die rote Meldung im Menü zurück. */
  String klick(String aktion, int nr) throws Exception { int ab = befehle.size(); boolean auf = on(() -> { var p = seiten().getCustomPage(); if (p == null) return false; p.handleDataEvent(spieler, s(), "{\"Aktion\":\"" + aktion + "\",\"Nummer\":\"" + nr + "\"}"); return true; }); Thread.sleep(150);
    String m = ""; synchronized (befehle) { for (String b : befehle.subList(ab, befehle.size())) if (b.contains("#Meldung")) m = b.replaceAll(".*server\\.hb\\.td\\.(\\w+).*", "$1"); } return (auf ? "" : "KEIN MENÜ ") + (m.length() > 40 ? "" : m) + (on(() -> seiten().getCustomPage() != null) ? " [offen]" : " [zu]"); }
  String kauf(int spalte, int zeile, int art) throws Exception { menue(spalte, zeile); String x = klick("kaufen", art); if (x.contains("offen")) on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; }); return x; }
  String ausbau(int spalte, int zeile) throws Exception { menue(spalte, zeile); String x = klick("ausbauen", 0); on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; }); return x; }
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
    on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(18.5, 90, 19.5)); return 0; }); Thread.sleep(1500); p("angekommen: " + on(this::stand) + " HUD-Befehle " + befehle.size()); post();
    switch (fall) { case "menue" -> menue(); case "gewinnen" -> spielen(true); case "verlieren" -> spielen(false); case "umbau" -> umbau(); }
    Files.write(Path.of("befehle.txt"), befehle);
  } catch (Throwable t) { t.printStackTrace(); } finally { p("ENDE"); try { Thread.sleep(800); } catch (InterruptedException e) { } Runtime.getRuntime().halt(0); } }


  void menue() throws Exception {
    los(); p("Start ohne Figur: " + post() + " // " + on(this::stand));
    p("Kauf Schütze: " + kauf(6, 5, 1) + " " + on(this::stand) + " Block " + on(() -> block(-1, 81, -7)) + "/" + on(() -> block(0, 81, -6)) + " " + on(() -> liste(FREUND)));
    p("noch einmal dort: " + ausbau(6, 5) + " " + on(this::stand) + " " + on(() -> liste(FREUND)));
    p("zu teuer: " + kauf(5, 5, 2) + " " + on(this::stand)); p("Hecke: " + kauf(2, 3, 0));
    geld(5000); for (int i = 0; i < 4; i++) p("Reihe zubauen " + i + ": " + kauf(8 + i, 3, 0)); p("letzte Lücke: " + kauf(12, 3, 0) + " " + on(this::stand));
    var figur = on(() -> npcs("Schuetze").getFirst()); p("Benutzen an der Figur: " + on(() -> { var i = s().getComponent(figur, com.hypixel.hytale.server.core.modules.interaction.Interactions.getComponentType()); return i.getInteractionId(InteractionType.Use) + " " + i.getInteractionHint(); }));
    knopf(InteractionType.Use, "Root_HB_TD_Bauen", null, figur); p("Stufe 3 über die Figur: " + klick("ausbauen", 0) + " " + on(this::stand) + " " + on(() -> liste("Schuetze"))); p("höher geht nicht: " + klick("ausbauen", 0)); p("verkaufen: " + klick("verkaufen", 0) + " " + on(this::stand) + " Block " + on(() -> block(-1, 81, -7)));
    on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(-3, 81, -1)); return 0; }); p("Spieler steht im Weg: " + kauf(5, 8, 2)); Thread.sleep(400); p("Spieler jetzt auf Höhe " + on(() -> pos(spieler).y));
    float l = on(() -> leben(spieler)); on(() -> { DamageSystems.executeDamage(spieler, s(), new Damage(Damage.NULL_SOURCE, DamageCause.getAssetMap().getAsset("Physical"), 50)); var f = npcs(FREUND).getFirst(); DamageSystems.executeDamage(f, s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 50)); return 0; }); p("Schutz: Spieler " + l + " -> " + on(() -> leben(spieler)) + ", Figuren " + on(() -> liste(FREUND)));
    on(() -> { var e = new com.hypixel.hytale.server.core.event.events.ecs.PlaceBlockEvent(w.getChunkStore(), new ItemStack("Rock_Stone", 1), new org.joml.Vector3i(0, 81, 0), com.hypixel.hytale.server.core.asset.type.blocktype.config.RotationTuple.NONE); s().invoke(spieler, e); p("Block setzen verboten: " + e.isCancelled()); return 0; });
    los(); p("Start: " + post()); Thread.sleep(6000); on(() -> { var g = npcs(FEIND).getFirst(); float v = leben(g); DamageSystems.executeDamage(g, s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 5)); p("Spieler schlägt Gegner: " + v + " -> " + leben(g)); return 0; });
    los(); p("Start während der Welle: " + post()); menue(1, 1); p("Welle starten im Menü: " + klick("starten", 0) + post());
  }
  void geld(int n) throws Exception { on(() -> { var f = spiel().getClass().getDeclaredField("geld"); f.setAccessible(true); f.setInt(spiel(), n); return 0; }); }

  /** Spielt drei Wellen. Gut: kauft wie ein vernünftiger Spieler von seinem Geld. Schlecht: nur ein Ritter am Rand. */
  void spielen(boolean gut) throws Exception {
    // Platz (Spalte, Zeile) und Art, der Reihe nach, sobald das Geld reicht. Art 3 heißt ausbauen.
    int[][] plan = gut ? new int[][]{{8, 5, 1}, {6, 5, 1}, {7, 4, 2}, {5, 9, 1}, {4, 8, 2}, {8, 5, 3}, {7, 4, 3}, {6, 5, 3}, {8, 10, 0}, {4, 8, 3}, {5, 9, 3}, {7, 4, 3}, {8, 5, 3}, {4, 8, 3}} : new int[][]{{0, 1, 0}};
    int n = 0; for (int runde = 0; runde < 4; runde++) {
      while (n < plan.length) { int g = on(() -> (Integer) wert("geld")); int[] k = plan[n]; String x = k[2] == 3 ? ausbau(k[0], k[1]) : kauf(k[0], k[1], k[2]); if (g == on(() -> (Integer) wert("geld"))) { if (!x.contains("zuteuer")) p("? " + x); break; } n++; }
      p("vor Welle " + (runde + 1) + ": " + on(this::stand) + " " + on(() -> liste(FREUND))); los(); p(post()); long t0 = System.currentTimeMillis(); int max = 0, schuss = 0; var ber = new StringBuilder(); float tief = 1e9f; long tick = w.getTick(); float blick = 0;
      while (on(() -> wert("phase").toString()).equals("WELLE")) { Thread.sleep(200); max = Math.max(max, on(() -> npcs(FEIND).size())); schuss = Math.max(schuss, on(this::geschosse)); if ((System.currentTimeMillis() - t0) / 200 % 25 == 0) ber.append(on(() -> liste(FEIND))).append('\n'); if (System.currentTimeMillis() - t0 > 150000) { p("DAUERT ZU LANGE"); break; }
        // mitten in der Welle nachkaufen
        if (gut && n < plan.length && on(() -> (Integer) wert("geld")) > 120) { int[] k = plan[n]; int g = on(() -> (Integer) wert("geld")); String x = k[2] == 3 ? ausbau(k[0], k[1]) : kauf(k[0], k[1], k[2]); if (on(() -> (Integer) wert("geld")) < g) n++; } }
      double sek = (System.currentTimeMillis() - t0) / 1000.; p(String.format(Locale.ROOT, "Welle dauerte %.0f s, höchstens %d Gegner und %d Geschosse gleichzeitig, %.1f Takte je Sekunde, Ende: ", sek, max, schuss, (w.getTick() - tick) / sek) + post() + " // " + on(this::stand)); if (runde == 0) p("unterwegs:\n" + ber);
      if (on(() -> wert("phase").toString()).equals("ENDE")) break; }
    menue(1, 1); p("Menü nach dem Ende: " + post()); los(); p("neues Spiel: " + post() + " // " + on(this::stand) + " " + on(() -> liste(FREUND + "|" + FEIND)));
  }

  /** Während der Welle den Weg zubauen, einen Gegner festhalten, Figuren verschwinden lassen, nach Hause gehen. */
  void umbau() throws Exception {
    geld(3000); for (int i = 9; i < 12; i++) kauf(i, 3, 0); kauf(0, 0, 0); kauf(0, 1, 0); p("Lücken bei 8 und 12 frei: " + on(this::stand)); los(); Thread.sleep(3600); var g = on(() -> npcs(FEIND).getFirst());
    p("Gegner bei " + on(() -> pos(g).toString()) + " auf einen Gegner bauen: " + on(() -> { var m = spiel().getClass().getDeclaredMethod("kaufen", int.class, Class.forName("hytalebuddy.towerdefense.Figur", true, spiel().getClass().getClassLoader())); m.setAccessible(true); var v = pos(g); int zelle = Math.floorDiv((int) Math.floor(v.z) + 17, 2) * 13 + Math.floorDiv((int) Math.floor(v.x) + 13, 2); var x = (com.hypixel.hytale.server.core.Message) m.invoke(spiel(), zelle, m.getParameterTypes()[1].getEnumConstants()[0]); return x == null ? "ging" : x.getMessageId(); }));
    p("Lücke 8 zu: " + kauf(8, 3, 0)); var weg = new StringBuilder(); for (int i = 0; i < 60; i++) { Thread.sleep(400); var v = on(() -> { if (!g.isValid()) return null; s().getComponent(g, EntityStatMap.getComponentType()).setStatValue(DefaultEntityStatTypes.getHealth(), 40); return new Vector3d(pos(g)); }); if (v == null) break; weg.append(String.format(Locale.ROOT, "(%.0f %.0f)", v.x, v.z)); } p("Weg " + weg + " " + on(this::stand));
    on(() -> { s().removeEntity(npcs(FREUND).getFirst(), RemoveReason.REMOVE); return 0; }); int rest = on(() -> npcs(FREUND).size()); Thread.sleep(2000); p("Figur verschwunden: " + rest + " -> " + on(() -> npcs(FREUND).size()));
    p("vor der Heimreise " + on(this::stand) + ", Gegner " + on(() -> npcs(FEIND).size())); on(() -> { w.drainPlayersTo(heim, List.of(pr), com.hypixel.hytale.server.core.Message.raw("weg"), false); return 0; }); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false)); Thread.sleep(500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(1500); p("nach der Heimreise " + on(this::stand) + ", Gegner " + on(() -> npcs(FEIND).size()) + ", Spieler hier " + w.getPlayerCount());
    var da = new CompletableFuture<String>(); heim.execute(() -> { try { var h = heim.getEntityStore().getStore().getComponent(pr.getReference(), com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getHudManager(); da.complete("Anzeige daheim noch da: " + (h.getCustomHud("HytaleBuddy.TowerDefense") != null)); } catch (Throwable t) { da.complete("" + t); } }); p(da.get(10, TimeUnit.SECONDS));
  }
}
