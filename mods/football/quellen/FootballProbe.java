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

/** Prüft das Fußballstadion auf dem echten Server mit einer Spieler-Attrappe. -Dfall wählt, was gespielt wird: ablauf, bedienung, leicht, mittel, schwer, stehen. */
public class FootballProbe extends JavaPlugin {
  static final String WELT = "HytaleBuddy_Football"; static final long T0 = System.currentTimeMillis();
  World w, heim; Ref<EntityStore> spieler; PlayerRef pr; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final java.util.concurrent.atomic.AtomicInteger teilchen = new java.util.concurrent.atomic.AtomicInteger(); final List<String> post = Collections.synchronizedList(new ArrayList<>());
  public FootballProbe(JavaPluginInit i) { super(i); }
  @Override protected void setup() { getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class, e -> e.setWorld(w)); Thread t = new Thread(() -> { try { Thread.sleep(5000); } catch (Exception e) { } run(); }); t.setDaemon(true); t.start(); }
  void p(String s) { System.out.printf(Locale.ROOT, "PROBE %5.1f %s%n", (System.currentTimeMillis() - T0) / 1000., s); }
  <T> T on(Callable<T> c) throws Exception { var f = new CompletableFuture<T>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(20, TimeUnit.SECONDS); }
  Store<EntityStore> s() { return w.getEntityStore().getStore(); }
  Object kanal(Object self, Method m, Object[] a) {
    if (m.getName().startsWith("write")) for (Object o : a[0] instanceof Object[] x ? x : new Object[]{a[0]}) { String n = o.getClass().getSimpleName(); if (n.startsWith("Spawn") && n.contains("Particle")) teilchen.incrementAndGet(); if (n.equals("Notification") || n.equals("ShowEventTitle") || n.equals("SetActiveSlot")) post.add(n + ":" + kurz(o)); if (o instanceof com.hypixel.hytale.protocol.packets.interface_.CustomPage x) ui(x.commands); if (o instanceof com.hypixel.hytale.protocol.packets.interface_.CustomHud x) ui(x.commands); }
    if (m.getName().equals("setupAuxiliaryChannels")) { for (NetworkChannel n : NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel, ChannelConnection>) a[1]).accept(n, (ChannelConnection) self); return CompletableFuture.completedFuture(null); }
    if (m.getName().equals("setChannelHandler")) griff = (com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler) a[0];
    if (m.getName().equals("execute")) { ((Runnable) a[0]).run(); return null; }
    if (m.getName().equals("hashCode")) return 1; if (m.getName().equals("equals")) return self == a[0]; if (m.getName().equals("toString")) return "Attrappe";
    Class<?> r = m.getReturnType(); if (r == boolean.class) return true; if (r == String.class) return "attrappe"; if (r == java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1", 1); return null; }
  String kurz(Object o) { var b = new StringBuilder(); try { for (Field f : o.getClass().getFields()) { Object v = f.get(o); if (v instanceof FormattedMessage x) b.append(x.messageId).append(x.params == null ? "" : x.params.keySet()).append(' '); else if (f.getName().equals("activeSlot")) b.append(v); } } catch (Exception e) { b.append(e); } return b.toString().replace("server.hb.football.", "").trim(); }
  String post() { synchronized (post) { var x = String.join(" | ", post); post.clear(); return x; } }
  void ui(com.hypixel.hytale.protocol.packets.interface_.CustomUICommand[] l) { if (l != null) for (var c : l) { befehle.add(c.type + "\t" + c.selector + "\t" + c.text + "\t" + String.valueOf(c.data).replaceAll("\\s+", " ")); } }
  final List<String> befehle = Collections.synchronizedList(new ArrayList<>());
  Vector3d pos(Ref<EntityStore> r) { return s().getComponent(r, TransformComponent.getComponentType()).getPosition(); }

  Object spiel() throws Exception { Class<?> k = Class.forName("hytalebuddy.football.Spiel", true, PluginManager.get().getPlugin(new com.hypixel.hytale.common.plugin.PluginIdentifier("HytaleBuddy", "Football")).getClass().getClassLoader()); var m = k.getDeclaredMethod("von", World.class); m.setAccessible(true); return m.invoke(null, w); }
  Object feld(Object o, String n) throws Exception { if (o == null) return null; var f = o.getClass().getDeclaredField(n); f.setAccessible(true); return f.get(o); }
  Object wert(String n) throws Exception { return feld(spiel(), n); }
  Vector3d ball() throws Exception { return (Vector3d) feld(wert("ball"), "ort"); }
  Vector3d balltempo() throws Exception { return (Vector3d) feld(wert("ball"), "tempo"); }
  List<?> computer() throws Exception { return (List<?>) wert("computer"); }
  String v(Vector3d v) { return String.format(Locale.ROOT, "(%.1f %.1f %.1f)", v.x, v.y, v.z); }
  String wer(Object f) throws Exception { return f == null ? "-" : feld(f, "mensch") != null ? "ich" : ((boolean) feld(f, "blau") ? "B" : "R") + ((boolean) feld(f, "torwart") ? "T" : feld(f, "nummer")); }
  String stand() throws Exception { return wert("phase") + " " + wert("blau") + ":" + wert("rot") + " Uhr " + Math.round((float) wert("uhr")) + " Ball " + v(ball()) + " hat " + wer(wert("besitzer")) + " ich " + v(pos(spieler)); }
  String figuren() throws Exception { var b = new StringBuilder(); for (Object c : computer()) b.append(wer(c)).append(v(pos((Ref<EntityStore>) feld(c, "ref")))).append(' '); return b.toString(); }
  String tasche() { var r = new TreeMap<String, Integer>(); InventoryComponent.getCombined(s(), spieler, InventoryComponent.HOTBAR_FIRST).forEach((i, st) -> { if (!ItemStack.isEmpty(st)) r.merge(st.getItemId(), st.getQuantity(), Integer::sum); }); var h = InventoryComponent.getItemInHand(s(), spieler); return r + " Hand " + (h == null ? null : h.getItemId()); }
  String effekte() { var l = new TreeSet<String>(); for (int e : s().getComponent(spieler, com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent.getComponentType()).getActiveEffectIndexes()) l.add(com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect.getAssetMap().getAsset(e).getId()); return l.toString(); }
  String block(int x, int y, int z) { return BlockType.getAssetMap().getAsset(w.getChunkStore().getStore().getComponent(w.getChunkStore().getChunkSectionReferenceAtBlock(x, y, z), com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection.getComponentType()).get(x & 31, y & 31, z & 31)).getId(); }
  String tafel() throws Exception { var b = new StringBuilder(); for (int y = 101; y > 96; y--) { b.append(" / "); for (int x = -8; x < 9; x++) b.append(block(x, y, -50).contains("Ziffer") ? '#' : '.'); } return b.toString(); }
  void hin(double x, double z, double nachX, double nachZ, double neigung) { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(x, 81, z)); s().putComponent(spieler, HeadRotation.getComponentType(), new HeadRotation(new Rotation3f((float) neigung, (float) Math.atan2(x - nachX, z - nachZ), 0))); }
  void druecken(InteractionType t, String wurzel, BlockPosition ziel) throws Exception { on(() -> { var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, t, s());
      if (ziel != null) { c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK, ziel); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW, ziel); } m.queueExecuteChain(m.initChain(t, c, RootInteraction.getRootInteractionOrUnknown(wurzel), false)); return 0; }); }
  void ruf(String name, Object... a) throws Exception { for (Method m : spiel().getClass().getDeclaredMethods()) if (m.getName().equals(name) && m.getParameterCount() == a.length) { m.setAccessible(true); m.invoke(spiel(), a); return; } throw new IllegalStateException(name); }
  void start(int stufe) throws Exception { druecken(InteractionType.Use, BlockType.getAssetMap().getAsset("HB_Football_Start_" + stufe).getInteractions().get(InteractionType.Use), new BlockPosition(12 + 2 * stufe, 82, 37)); Thread.sleep(1200); p("Startknopf: " + post() + " // " + on(this::stand)); }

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
    Thread.sleep(1500); p("angekommen: " + on(this::stand) + " " + on(this::tasche) + " HUD-Befehle " + befehle.size() + " " + post());
    switch (fall) { case "ablauf" -> ablauf(); case "bedienung" -> bedienung(); case "leicht" -> spielen(1, true); case "mittel" -> spielen(2, true); case "schwer" -> spielen(3, true); case "stehen" -> spielen(2, false); }
    Files.write(Path.of("befehle.txt"), befehle);
  } catch (Throwable t) { t.printStackTrace(); } finally { p("ENDE"); try { Thread.sleep(800); } catch (InterruptedException e) { } Runtime.getRuntime().halt(0); } }

  /** Ball laufen lassen und zusehen. */
  void folgen(String was, int zehntel) throws Exception { var b = new StringBuilder(); for (int i = 0; i < zehntel; i++) { Thread.sleep(100); if (i % 3 == 0) b.append(on(() -> v(ball()))).append(' '); } p(was + ": " + b); }

  void bedienung() throws Exception {
    on(() -> { hin(.5, 1.4, .5, -30, 0); return 0; }); Thread.sleep(500); p("am Ball: " + on(this::stand) + " " + on(this::effekte));
    on(() -> { hin(5, -8, 5, -30, 0); return 0; }); Thread.sleep(300); p("Sprung weg, der Ball bleibt liegen: " + on(this::stand));
    on(() -> { hin(5, -8, 5, -30, 0); ruf("verliert", s()); ball().set(5, 81.3, -9); balltempo().zero(); return 0; }); Thread.sleep(500); p("wieder am Ball: " + on(this::stand));
    druecken(InteractionType.Secondary, "Root_HB_Football_Trick", null); Thread.sleep(250); p("Dribbling: " + on(this::effekte) + " Pause " + on(() -> feld(((Map<?, ?>) wert("menschen")).values().iterator().next(), "pause")) + " " + on(this::stand)); Thread.sleep(1500); p("danach: " + on(this::effekte));
    Thread.sleep(2500); druecken(InteractionType.Primary, "Root_HB_Football_Schuss", null); folgen("Schuss über die Taste", 12); p(on(this::stand));
    String[] n = {"flach", "hart", "hart mit Blick nach oben", "hart knapp am Tor vorbei (Zielhilfe)", "hart gegen die Bande"}; double[][] z = {{.5, -31, 0}, {.5, -31, 0}, {.5, -31, .4}, {5.2, -31, 0}, {-19, -31, 0}};
    for (int i = 0; i < n.length; i++) { int k = i; Thread.sleep(2600); on(() -> { hin(.5, -14, z[k][0], z[k][1], z[k][2]); ruf("verliert", s()); ball().set(.5, 81.3, -15); balltempo().zero(); return 0; }); Thread.sleep(250); on(() -> { hin(.5, -14, z[k][0], z[k][1], z[k][2]); ruf("schuss", pr, k > 0); hin(.5, -5, .5, -31, 0); return 0; }); folgen(n[i], 13); }
    // Wer mit dem Ball gegen die Bande läuft, verliert ihn nicht durch die Wand
    Thread.sleep(2500); on(() -> { hin(20, 0, 30, 0, 0); ruf("verliert", s()); ball().set(19.9, 81.3, 0); balltempo().zero(); return 0; }); Thread.sleep(700); p("an der Bande: " + on(this::stand));
  }

  void ablauf() throws Exception {
    start(1); start(1); p(on(this::figuren)); Thread.sleep(3200); p("nach dem Anpfiff: " + on(this::stand) + " " + post()); 
    var npc = on(() -> { var r = (Ref<EntityStore>) feld(computer().get(3), "ref"); s().removeEntity(r, RemoveReason.REMOVE); return 0; }); Thread.sleep(1600); p("Figur war weg: " + on(this::figuren));
    for (int i = 0; i < 5; i++) { while (!on(() -> wert("phase").toString()).equals("LAEUFT")) Thread.sleep(100); on(() -> { ruf("verliert", s()); teilchen.set(0); ball().set(.5, 81.5, -29.5); balltempo().set(0, 0, -20); ((Vector3d) feld(computer().get(1), "ort")).zero(); s().getComponent((Ref<EntityStore>) feld(computer().get(1), "ref"), TransformComponent.getComponentType()).setPosition(new Vector3d(15, 81, -25)); return 0; }); Thread.sleep(700); p("Teilchen-Effekte beim Tor: " + teilchen.getAndSet(0)); p("Tor " + (i + 1) + ": " + on(this::stand) + " " + post()); Thread.sleep(300); if (i == 1) { p("Tafel" + on(this::tafel)); } }
    Thread.sleep(4500); p("Ende: " + on(this::stand) + " " + post() + " " + on(this::tasche) + " Figuren " + on(this::figuren));
    p("Zweimal drücken beendet das Spiel"); start(3); start(3); start(3);
    start(2); while (!on(() -> wert("phase").toString()).equals("LAEUFT")) Thread.sleep(100); on(() -> { var f = spiel().getClass().getDeclaredField("uhr"); f.setAccessible(true); f.setFloat(spiel(), .5f); return 0; }); Thread.sleep(1200); p("Zeit abgelaufen: " + on(this::stand) + " " + post());
    on(() -> { hin(2, -29.4, 2, -40, 0); ruf("verliert", s()); ball().set(2, 81.3, -29.8); balltempo().zero(); return 0; }); Thread.sleep(300); on(() -> { hin(2, -31.5, 2, -40, 0); return 0; }); Thread.sleep(500); p("mit dem Ball ins Tor gelaufen: " + on(this::stand)); Thread.sleep(2500); p("danach liegt er in der Mitte: " + on(this::stand));
    p("vor der Heimreise " + on(this::tasche)); var hier = w; on(() -> { hier.drainPlayersTo(heim, List.of(pr), com.hypixel.hytale.server.core.Message.raw("weg"), false); return 0; }); Thread.sleep(500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false)); Thread.sleep(500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(2500);
    w = heim; spieler = pr.getReference(); p("zu Hause: " + on(this::tasche) + " Spieler im Stadion " + hier.getPlayerCount() + " Anzeige weg=" + on(() -> s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getHudManager().getCustomHud("HytaleBuddy.Football") == null));
  }

  /** Ein ganzes Spiel. Die Attrappe läuft wie ein Kind: zum Ball, geradeaus aufs Tor, dribbelt bei Gefahr und schießt aus der Nähe. */
  void spielen(int stufe, boolean mit) throws Exception {
    start(stufe); double tempo = 5.5; long letzt = System.nanoTime(), bericht = 0, ende = System.currentTimeMillis() + 330000; int verloren = 0, tricks = 0, schuesse = 0; String vorher = "-"; double weit = 0; var alt = new HashMap<Object, Vector3d>(); double schnellste = 0; double[] ich = {.5, 7.5};
    while (System.currentTimeMillis() < ende) {
      Thread.sleep(50); double dt = (System.nanoTime() - letzt) / 1e9; letzt = System.nanoTime(); String x = post();
      if (!x.isEmpty()) { p(x + " // " + on(this::stand)); if (x.matches("(?s).*(sieg|verloren|remis)\\b.*")) break; }
      String[] tat = {""}; String hat = on(() -> {
        String ph = wert("phase").toString(); if (!ph.equals("LAEUFT")) { ich[0] = .5; ich[1] = 7.5; hin(ich[0], ich[1], .5, -31, 0); return "-"; }
        Object b = wert("besitzer"); String h = wer(b); if (!mit) { hin(12, 20, .5, 0, 0); return h; }
        double zx, zz, t = tempo; if (h.equals("ich")) { zx = .5; zz = -31; t *= .9; Object nah = null; double d = 9; for (Object c : computer()) if (!(boolean) feld(c, "blau")) { var o = (Vector3d) feld(c, "ort"); double q = Math.hypot(o.x - ich[0], o.z - ich[1]); if (q < d) { d = q; nah = c; } }
          if (nah != null && d < 3.2) { ruf("trick", pr); if ((double) feld(((Map<?, ?>) wert("menschen")).values().iterator().next(), "schutz") > 1.2) tat[0] = "T"; var o = (Vector3d) feld(nah, "ort"); zx = ich[0] + (o.x > ich[0] ? -6 : 6); }
          if (ich[1] < -17) { hin(ich[0], ich[1], .5 + (Math.random() < .5 ? -2.6 : 2.6) + Math.random() - .5, -31, .05); ruf("schuss", pr, true); tat[0] = "S"; return h; } }
        else if (h.equals("RT") || h.equals("BT")) { zx = .5; zz = h.equals("RT") ? -8 : 8; } else { zx = ball().x; zz = ball().z; if (Math.hypot(zx - ich[0], zz - ich[1]) < 2.5 && h.startsWith("R")) ruf("trick", pr); }
        double l = Math.hypot(zx - ich[0], zz - ich[1]); if (l > .3) { double w = Math.min(l, t * dt) / l; ich[0] = Math.max(-19.6, Math.min(20.6, ich[0] + (zx - ich[0]) * w)); ich[1] = Math.max(-29.6, Math.min(30.6, ich[1] + (zz - ich[1]) * w)); } hin(ich[0], ich[1], zx, zz, 0); return h; });
      if (tat[0].equals("T")) tricks++; if (tat[0].equals("S")) schuesse++; if (vorher.equals("ich") && hat.startsWith("R")) verloren++; vorher = hat;
      if (System.currentTimeMillis() - bericht > 15000) { bericht = System.currentTimeMillis(); p(on(this::stand) + " // " + on(this::figuren)); }
    }
    p("Ergebnis Stufe " + stufe + ": Dribblings " + tricks + ", Schüsse " + schuesse + ", Ball verloren " + verloren + " " + on(this::stand) + " " + on(this::tasche));
  }
}
