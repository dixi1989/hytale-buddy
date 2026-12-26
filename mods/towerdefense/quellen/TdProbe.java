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

/** Prüft die Burgverteidigung auf dem echten Server mit einer Spieler-Attrappe. -Dfall wählt, was gespielt wird. Fälle, die mit "dunkel" anfangen, laufen auf der Schattenburg. */
public class TdProbe extends JavaPlugin {
  static final boolean DUNKEL = System.getProperty("fall").startsWith("dunkel"); static final String WELT = "HytaleBuddy_TowerDefense" + (DUNKEL ? "_Dark" : ""); static final int BREIT = DUNKEL ? 19 : 13, NORD = DUNKEL ? -37 : -17; static final long T0 = System.currentTimeMillis();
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
  static final String FEIND = "Kobold|Ork|Troll|Wolf|Golem|Fledermaus|Gargoyle|Schattendrache", FREUND = "Ritter|Schuetze|Magier|Zwerg|Drache|Zentaur";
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
  void menue(int spalte, int zeile) throws Exception { knopf(InteractionType.Use, BlockType.getAssetMap().getAsset(DUNKEL ? "HB_TD_Moor_Hell" : "HB_TD_Feld_Hell").getInteractions().get(InteractionType.Use), new BlockPosition(-BREIT + 2 * spalte, 80, NORD + 2 * zeile), null); }
  com.hypixel.hytale.server.core.entity.entities.player.pages.PageManager seiten() { return s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getPageManager(); }
  /** Klickt im offenen Menü, so wie das Spiel es meldet. Gibt die rote Meldung im Menü zurück. */
  String klick(String aktion, int nr) throws Exception { int ab = befehle.size(); boolean auf = on(() -> { var p = seiten().getCustomPage(); if (p == null) return false; p.handleDataEvent(spieler, s(), "{\"Aktion\":\"" + aktion + "\",\"Nummer\":\"" + nr + "\"}"); return true; }); Thread.sleep(150);
    String m = ""; synchronized (befehle) { for (String b : befehle.subList(ab, befehle.size())) if (b.contains("#Meldung")) m = b.replaceAll(".*server\\.hb\\.td\\.(\\w+).*", "$1"); } return (auf ? "" : "KEIN MENÜ ") + (m.length() > 40 ? "" : m) + (on(() -> seiten().getCustomPage() != null) ? " [offen]" : " [zu]"); }
  String kauf(int spalte, int zeile, int art) throws Exception { menue(spalte, zeile); String x = klick("kaufen", art); if (x.contains("offen")) on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; }); return x; }
  String ausbau(int spalte, int zeile) throws Exception { menue(spalte, zeile); String x = klick("ausbauen", 0); on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; }); return x; }
  void run() { String fall = System.getProperty("fall"); try {
    var c = new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT, new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0, 80, "Env_Zone1_Plains", "Rock_Stone")})); heim = Universe.get().makeWorld("heim", Path.of("heim"), c).get(20, TimeUnit.SECONDS);
    w = InstancesPlugin.get().spawnInstance(WELT, WELT, heim, new Transform(0, 90, 0)).get(60, TimeUnit.SECONDS); p("Welt " + w.getName() + " Zeit steht=" + w.getWorldConfig().isGameTimePaused());
    for (int x = -2; x < 2; x++) for (int z = DUNKEL ? -3 : -2; z < 2; z++) for (int y = 2; y < 4; y++) w.getChunkStore().getChunkSectionReferenceAsync(x, y, z, 4).get(20, TimeUnit.SECONDS);
    var ch = (ChannelConnection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class[]{ChannelConnection.class}, this::kanal);
    var fertig = Universe.get().addPlayer(ch, "de-DE", new ProtocolVersion(0), new PlayerAuthentication(UUID.randomUUID(), "Test"), 6); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false));
    pr = fertig.get(20, TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(500); spieler = pr.getReference();
    on(() -> { var mensch = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("Warp")); s().putComponent(spieler, ModelComponent.getComponentType(), new ModelComponent(mensch)); s().putComponent(spieler, BoundingBox.getComponentType(), new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler, InteractionModule.get().getInteractionManagerComponent(), new InteractionManager(null, new NPCInteractionSimulationHandler())); s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).setGameMode(spieler, GameMode.Adventure, s()); return 0; });
    SelectInteraction.SNAPSHOT_SOURCE = SelectInteraction.SnapshotSource.SERVER;
    on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(18.5, 90, 19.5)); return 0; }); Thread.sleep(1500); p("angekommen: " + on(this::stand) + " HUD-Befehle " + befehle.size()); post();
    switch (fall) { case "menue" -> menue(); case "anfang" -> spielen(true, 0, 4); case "mitte" -> spielen(true, 4, 7); case "ende" -> spielen(true, 7, 10); case "mittel" -> spielen(true, 6, 10, true); case "verlieren" -> spielen(false, 0, 10); case "kraft" -> kraft(); case "luft" -> luft(); case "gepaeck" -> gepaeck(); case "umbau" -> umbau(); case "kombi" -> kombi(); case "dunkel" -> dunkel();
      case "dunkel1" -> spielen(true, 0, 6); case "dunkel2" -> spielen(true, 6, 10); case "dunkel3" -> spielen(true, 10, 13); case "dunkel4" -> spielen(true, 13, 15); case "dunkelohne" -> spielen(true, 12, 15, true); case "dunkelverl" -> spielen(false, 0, 15); }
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

  boolean kaufe(int[] k) throws Exception { String vor = turmText(k), x = ""; if (k[2] < 10) x = kauf(k[0], k[1], k[2]); else if (k[2] == 10) ausbau(k[0], k[1]); else kraft(k[0], k[1], k[2] - 20); if (x.contains("versperrt")) { p("versperrt " + Arrays.toString(k)); return true; } String nach = turmText(k); return k[2] < 10 ? !nach.equals("kein Turm") : !vor.equals(nach); }
  String turmText(int[] k) throws Exception { return on(() -> { var t = ((Map<Integer, ?>) wert("tuerme")).get(k[1] * BREIT + k[0]); if (t == null) return "kein Turm"; var a = t.getClass().getDeclaredField("stufe"); a.setAccessible(true); var b = t.getClass().getDeclaredField("element"); b.setAccessible(true); var c = t.getClass().getDeclaredField("zweites"); c.setAccessible(true); return "Stufe " + a.get(t) + " " + b.get(t) + "+" + c.get(t); }); }
  String kraft(int spalte, int zeile, int e) throws Exception { menue(spalte, zeile); String x = klick("element", e); on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; }); return x; }
  void setze(String n, Object v) throws Exception { on(() -> { var f = spiel().getClass().getDeclaredField(n); f.setAccessible(true); f.set(spiel(), v); return 0; }); }
  /** Spielt die Wellen von bis. Gut: kauft wie ein vernünftiger Spieler von seinem Geld, bei einem Start mittendrin mit dem Stand aus /tmp/sim. Schlecht: nur ein Ritter am Rand. */
  void spielen(boolean gut, int von, int bis) throws Exception { spielen(gut, von, bis, false); }
  /** Mittel: dieselben Plätze, aber keine Zauberkräfte und nichts über Stufe 2. */
  void spielen(boolean gut, int von, int bis, boolean mittel) throws Exception {
    int[] vorher = null; int letzte = DUNKEL ? 15 : 10;
    // Platz (Spalte, Zeile) und Art, der Reihe nach, sobald das Geld reicht. 10 heißt ausbauen, ab 20 kommen die Zauberkräfte.
    int[][] plan = gut ? new int[][]{{8, 5, 1}, {6, 5, 1}, {8, 4, 0}, {7, 8, 2}, {4, 8, 1}, {8, 5, 10}, {8, 5, 20}, {4, 9, 2}, {6, 9, 1}, {7, 8, 10}, {9, 10, 3}, {6, 5, 10}, {4, 8, 10}, {8, 5, 10}, {7, 8, 22}, {7, 12, 5}, {9, 8, 4}, {9, 10, 10}, {6, 5, 23}, {7, 12, 10}, {7, 12, 21}, {9, 8, 10}, {9, 8, 23}, {9, 8, 10}, {7, 12, 10}, {7, 8, 10}, {9, 10, 10}, {9, 10, 22}, {6, 5, 10}, {4, 8, 10}, {4, 12, 5}, {4, 12, 10}, {4, 12, 10}, {4, 12, 21}, {10, 12, 1}, {10, 12, 10}, {10, 12, 10}, {4, 9, 10}, {4, 9, 10}, {6, 9, 10}, {6, 9, 10}, {6, 6, 1}, {6, 6, 10}, {6, 6, 10}, {8, 6, 1}, {8, 6, 10}, {8, 6, 10}, {2, 6, 1}, {2, 6, 10}, {2, 6, 10}, {10, 6, 1}, {10, 6, 10}, {10, 6, 10}} : new int[][]{{0, 1, 0}};
    if (DUNKEL && gut) { var z = Files.readAllLines(Path.of(System.getProperty("plan"))); plan = Arrays.stream(z.get(mittel ? 3 : 1).split(" ")).map(x -> Arrays.stream(x.split(",")).mapToInt(Integer::parseInt).toArray()).toArray(int[][]::new); vorher = Arrays.stream(z.get(mittel ? 2 : 0).split(" ")).mapToInt(Integer::parseInt).toArray(); }
    else if (mittel) { var l = new ArrayList<int[]>(); var schonAusgebaut = new HashSet<Integer>(); for (int[] k : plan) if (k[2] < 10 || k[2] == 10 && schonAusgebaut.add(k[1] * BREIT + k[0])) l.add(k); plan = l.toArray(int[][]::new); }
    int n = 0; if (von > 0) { geld(99999); int schon = vorher != null ? vorher[von - 1] : von == 4 ? 15 : 33; while (n < Math.min(schon, plan.length)) kaufe(plan[n++]); geld(130); setze("welle", von); }
    for (int runde = von; runde < bis; runde++) {
      while (n < plan.length && kaufe(plan[n])) n++;
      p("vor Welle " + (runde + 1) + ": " + on(this::stand) + (runde == von ? " " + on(() -> liste(FREUND)) : "")); los(); String titel = post(); long t0 = System.currentTimeMillis(); int max = 0, schuss = 0, blicke = 0; long tick = w.getTick(); var hoch = new TreeMap<String, Double>(); var tief = new TreeMap<String, Double>();
      while (on(() -> wert("phase").toString()).equals("WELLE")) { Thread.sleep(200); if (blicke++ % 5 == 0) bahn(); max = Math.max(max, on(() -> npcs(FEIND).size())); schuss = Math.max(schuss, on(this::geschosse));
        on(() -> { for (var r : npcs("Fledermaus|Gargoyle|Schattendrache")) { var v = pos(r); if (v.z > NORD + 5) { String a = s().getComponent(r, NPCComponent.getComponentType()).getRoleName().substring(6); hoch.merge(a, v.y, Math::max); tief.merge(a, v.y, Math::min); } } return 0; });
        if (System.currentTimeMillis() - t0 > 200000) { p("DAUERT ZU LANGE " + on(() -> liste(FEIND))); break; } if (n < plan.length && kaufe(plan[n])) n++; }
      double sek = (System.currentTimeMillis() - t0) / 1000.; p(titel + String.format(Locale.ROOT, " %.0f s, höchstens %d Gegner und %d Geschosse, %.1f Takte je Sekunde, Flughöhe %s bis %s: ", sek, max, schuss, (w.getTick() - tick) / sek, tief, hoch) + post() + " // " + on(this::stand) + " Plan " + n);
      if (on(() -> wert("phase").toString()).equals("ENDE")) break; }
    if (bis == letzte) { menue(1, 1); p("Menü nach dem Ende: " + post()); los(); p("neues Spiel: " + post() + " // " + on(this::stand) + " " + on(() -> liste(FREUND + "|" + FEIND))); }
  }

  /** Wer trifft fliegende Gegner, was machen Eis, Blitz, Feuer und Gift, und kommt die nächste Welle von selbst? */
  void luft() throws Exception {
    p("Bewohner: " + on(() -> liste("Deko"))); bahn(); geld(5000); kauf(8, 5, 0); setze("welle", 0);
    var art = Class.forName("hytalebuddy.towerdefense.Wellen$Gegner", true, on(() -> spiel()).getClass().getClassLoader()); var arten = art.getEnumConstants();
    int[][] orte = {{6, 5}, {6, 8}}; 
    for (int f = 0; f < 6; f++) { for (var t : List.copyOf(on(() -> ((Map<Integer, ?>) wert("tuerme")).keySet()))) { menue(t % BREIT, t / BREIT); klick("verkaufen", 0); } kauf(5, 1, f); kauf(7, 1, f); on(() -> { ((ArrayDeque<Object>) wert("warten")).clear(); return 0; }); setze("bisZurWelle", 0f); los();
      on(() -> { var q = (ArrayDeque<Object>) wert("warten"); q.clear(); q.add(arten[7]); setze2("welle", 0); return 0; }); float voll = 1800; for (int i = 0; i < 9; i++) { Thread.sleep(1000); bahn(); } var d = on(() -> { float x = 9999; for (var r : npcs("Schattendrache")) x = Math.min(x, leben(r)); return x; }); p("Figur " + f + ": Leben des Drachen " + d + " von " + voll + " " + on(() -> liste("Schattendrache"))); weg(); }
  }
  void kraft() throws Exception {
    geld(5000); kauf(8, 5, 0); var arten = Class.forName("hytalebuddy.towerdefense.Wellen$Gegner", true, on(() -> spiel()).getClass().getClassLoader()).getEnumConstants();
    for (int e = 0; e < 4; e++) { for (var t : List.copyOf(on(() -> ((Map<Integer, ?>) wert("tuerme")).keySet()))) { menue(t % BREIT, t / BREIT); klick("verkaufen", 0); } kauf(4, 0, 1); String x = kraft(4, 0, e); String nochmal = kraft(4, 0, e); String sockel = on(() -> block(-5, 81, -17)); int stand = on(() -> (Integer) wert("geld")); los();
      on(() -> { var q = (ArrayDeque<Object>) wert("warten"); q.clear(); for (int i = 0; i < 4; i++) q.add(arten[3]); return 0; }); var l = new StringBuilder(); for (int i = 0; i < 5; i++) { Thread.sleep(2000); l.append(" | ").append(on(() -> liste("Golem"))); }
      p("Kraft " + e + ": " + x + nochmal + " " + sockel + " " + l + " Effekte " + on(() -> { int n = 0; for (var r : npcs("Golem")) n += s().getComponent(r, EffectControllerComponent.getComponentType()).getActiveEffects().size(); return n; })); weg(); }
    setze("bisZurWelle", 3f); Thread.sleep(1000); p("Uhr läuft: " + on(() -> wert("bisZurWelle"))); menue(1, 1); float a = on(() -> (Float) wert("bisZurWelle")); Thread.sleep(1000); p("steht im Menü: " + (a == on(() -> (Float) wert("bisZurWelle")))); klick("vonselbst", 0); p("ausgeschaltet: " + on(() -> wert("bisZurWelle"))); klick("vonselbst", 0); on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; }); setze("bisZurWelle", 1f); Thread.sleep(1500); p("von selbst gestartet: " + on(this::stand) + post());
  }
  /** Steckt ein fliegender Gegner im Fels? */
  void bahn() throws Exception { String x = on(() -> { var l = new StringBuilder(); for (var r : npcs("Fledermaus|Gargoyle|Schattendrache|Vogel")) { var v = pos(r); for (int h = 0; h < 2; h++) { String b = block((int) Math.floor(v.x), (int) Math.floor(v.y) + h, (int) Math.floor(v.z)); if (!b.equals("Empty")) l.append(b).append(String.format(Locale.ROOT, " %.0f/%.0f/%.0f ", v.x, v.y, v.z)); } } return l.toString(); }); if (!x.isEmpty()) p("IM FELS " + x); }
  Object[] arten() throws Exception { return Class.forName("hytalebuddy.towerdefense.Wellen$Gegner", true, on(() -> spiel()).getClass().getClassLoader()).getEnumConstants(); }
  void leer() throws Exception { for (var t : List.copyOf(on(() -> ((Map<Integer, ?>) wert("tuerme")).keySet()))) { menue(t % BREIT, t / BREIT); klick("verkaufen", 0); } }
  /** Startet die Welle, aber mit diesen Gegnern. */
  void welleAus(int... welche) throws Exception { var a = arten(); los(); on(() -> { var q = (ArrayDeque<Object>) wert("warten"); q.clear(); for (int i : welche) q.add(a[i]); return 0; }); }
  String effekte(String teil) throws Exception { return on(() -> { var m = new TreeMap<String, Integer>(); for (var r : npcs(teil)) for (var e : s().getComponent(r, EffectControllerComponent.getComponentType()).getActiveEffects().values()) m.merge(EntityEffect.getAssetMap().getAsset(e.getEntityEffectIndex()).getId().replace("HB_TD_", ""), 1, Integer::sum); return m.toString(); }); }
  /** Alle sechs Kombinationen: Preis, Sockel, Wirkung, und was beim Tod eines Gegners geschieht. */
  void kombi() throws Exception {
    int[][] paare = {{0, 1}, {0, 2}, {0, 3}, {1, 2}, {1, 3}, {2, 3}}; kauf(8, 5, 0); geld(5000);
    if (Boolean.getBoolean("kurz")) paare = new int[][]{{1, 3}, {2, 3}};
    for (int[] k : paare) { leer(); for (int art : new int[]{1, 2}) { leer(); kauf(4, 0, art); int vor = on(() -> (Integer) wert("geld")); String a = kraft(4, 0, k[0]) + kraft(4, 0, k[1]); int nach = on(() -> (Integer) wert("geld")); setze("welle", 0); welleAus(3, 3, 3, 3, 3); var l = new StringBuilder(); for (int i = 0; i < 6; i++) { Thread.sleep(1700); l.append(" | ").append(on(() -> liste("Golem").replaceAll("Golem\\(\\S+ \\S+ (\\S+)\\)", "$1:"))); if (i == 3) l.append(effekte("Golem")); }
        String vorTod = on(() -> liste("Golem").replaceAll("Golem\\(\\S+ \\S+ (\\S+)\\)", "$1:")); leer(); kauf(12, 12, 0); on(() -> { npcs("Golem").stream().min(Comparator.comparingDouble(this::leben)).ifPresent(g -> s().getComponent(g, EntityStatMap.getComponentType()).setStatValue(DefaultEntityStatTypes.getHealth(), 1)); return 0; }); Thread.sleep(700); String direkt = on(() -> liste("Golem").replaceAll("Golem\\(\\S+ \\S+ (\\S+)\\)", "$1:")); Thread.sleep(1500);
        p("Kombi " + Arrays.toString(k) + " Figur " + art + a + " kostet " + (vor - nach) + l + "\nPROBE   einer fällt: " + vorTod + " -> " + direkt + " -> " + on(() -> liste("Golem").replaceAll("Golem\\(\\S+ \\S+ (\\S+)\\)", "$1:")) + effekte("Golem")); weg(); } }
    leer(); kauf(4, 0, 1); geld(400); int[] t = {4, 0}; for (int e : new int[]{0, 0, 1, 0, 1, 3, 2}) { String x = kraft(4, 0, e); p("Kraft " + e + " dazu: " + x + " " + turmText(t) + " Sockel " + on(() -> block(-5, 81, -17)) + " Geld " + on(() -> wert("geld"))); }
  }
  /** Schattenburg: Weg der Gegner durch den Irrgarten, Umleiten, Flieger, Lichtmenge, Menü. */
  void dunkel() throws Exception {
    p("Bewohner: " + on(() -> liste("Deko"))); bahn(); p("Ruine: " + kauf(0, 0, 0) + kauf(1, 3, 0) + on(this::stand)); kauf(18, 26, 0); geld(5000);
    menue(1, 1); p("Menü auf: " + klick("nichts", 0)); on(() -> { seiten().setPage(spieler, s(), com.hypixel.hytale.protocol.packets.interface_.Page.None); return 0; });
    p("Startknöpfe: " + on(() -> { int n = 0; for (int x = -40; x < 40; x++) for (int z = -45; z < 45; z++) for (int y = 80; y < 94; y++) if (block(x, y, z).equals("HB_TD_Start")) n++; return n; }));
    welleAus(1, 0, 3, 4, 5, 7); var wege = new TreeMap<String, StringBuilder>(); long t0 = System.currentTimeMillis(); boolean zu = false;
    while (on(() -> wert("phase").toString()).equals("WELLE") && System.currentTimeMillis() - t0 < 240000) { Thread.sleep(1000); bahn(); on(() -> { for (var r : npcs(FEIND)) { var v = pos(r); wege.computeIfAbsent(s().getComponent(r, NPCComponent.getComponentType()).getRoleName().substring(6), k -> new StringBuilder()).append(String.format(Locale.ROOT, "(%.0f %.0f %.0f)", (v.x + 19) / 2 - .5, (v.z + 37) / 2 - .5, v.y)); s().getComponent(r, EntityStatMap.getComponentType()).setStatValue(DefaultEntityStatTypes.getHealth(), 35); } return 0; });
      if (!zu && System.currentTimeMillis() - t0 > 14000) { zu = true; p("mitten in der Welle umleiten: " + kauf(Integer.getInteger("sx", 7), Integer.getInteger("sz", 16), 0) + on(this::stand)); } }
    wege.forEach((k, v) -> p(k + " " + v)); p("fertig nach " + (System.currentTimeMillis() - t0) / 1000 + " s, " + on(this::stand) + post());
  }
  void setze2(String n, Object v) throws Exception { var f = spiel().getClass().getDeclaredField(n); f.setAccessible(true); f.set(spiel(), v); }
  void weg() throws Exception { on(() -> { var m = spiel().getClass().getDeclaredMethod("gegnerWeg", Store.class); m.setAccessible(true); m.invoke(spiel(), s()); return 0; }); Thread.sleep(400); post(); }

  /** Die Gegenstände: unsichtbar in der Burg, unverändert zu Hause. Erst mit freiem Fach, dann mit voller Leiste, dann ganz voll. */
  String inventar(World wo) throws Exception { var f = new CompletableFuture<String>(); wo.execute(() -> { try { var st = wo.getEntityStore().getStore(); var r = pr.getReference(); var sb = new StringBuilder(); for (int sek : new int[]{-1, -2}) { var c = InventoryUtils.getSectionById(r, sek, st); for (short i = 0; i < c.getCapacity(); i++) { var d = c.getItemStack(i); if (!ItemStack.isEmpty(d)) sb.append(sek == -1 ? "L" : "T").append(i).append('=').append(d.getItemId()).append('x').append(d.getQuantity()).append(' '); } }
      var h = st.getComponent(r, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getHudManager(); f.complete("Fach " + InventoryUtils.getActiveSlot(r, -1, st) + " Hand " + InventoryComponent.getItemInHand(st, r) + " Leiste sichtbar " + h.getVisibleHudComponents().contains(com.hypixel.hytale.protocol.packets.interface_.HudComponent.Hotbar) + " | " + sb); } catch (Throwable t) { f.complete("" + t); } }); return f.get(10, TimeUnit.SECONDS); }
  void reise(World von, World nach) throws Exception { var f = new CompletableFuture<Integer>(); von.execute(() -> { von.drainPlayersTo(nach, List.of(pr), com.hypixel.hytale.server.core.Message.raw("weg"), false); f.complete(0); }); f.get(); Thread.sleep(1200); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false)); Thread.sleep(400); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(1800); }
  void gepaeck() throws Exception {
    for (int fall = 0; fall < 3; fall++) { int voll = fall; reise(w, heim); var f = new CompletableFuture<Integer>(); heim.execute(() -> { var st = heim.getEntityStore().getStore(); var r = pr.getReference(); for (int sek : new int[]{-1, -2}) { var c = InventoryUtils.getSectionById(r, sek, st); c.clear(); for (short i = 0; i < c.getCapacity(); i++) if (sek == -1 ? voll > 0 || i < 4 : voll > 1 || i < 3) c.setItemStackForSlot(i, new ItemStack(i % 2 == 0 ? "Rock_Stone" : "Fahrkarte_TowerDefense", i % 2 == 0 ? 10 + i : 1)); } st.getComponent(r, InventoryComponent.Hotbar.getComponentType()).setActiveSlot((byte) 2, r, st); f.complete(0); }); f.get(); Thread.sleep(300);
      String vor = inventar(heim); reise(heim, w); spieler = pr.getReference(); String dort = inventar(w); on(() -> { s().getComponent(pr.getReference(), InventoryComponent.Hotbar.getComponentType()).setActiveSlot((byte) 1, pr.getReference(), s()); return 0; }); Thread.sleep(500); String nachRad = inventar(w); reise(w, heim); String nach = inventar(heim);
      p("Fall " + fall + "\nPROBE  vorher  " + vor.substring(0, Math.min(170, vor.length())) + "\nPROBE  Burg    " + dort.substring(0, Math.min(170, dort.length())) + "\nPROBE  Mausrad ändert nichts: " + nachRad.equals(dort) + (nachRad.equals(dort) ? "" : " " + dort + " >> " + nachRad) + "\nPROBE  nachher gleich: " + nach.equals(vor) + (nach.equals(vor) ? "" : " " + nach)); if (fall < 2) reise(heim, w); }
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
