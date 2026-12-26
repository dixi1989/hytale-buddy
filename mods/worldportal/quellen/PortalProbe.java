import com.hypixel.hytale.builtin.instances.InstancesPlugin;
import com.hypixel.hytale.component.*;
import com.hypixel.hytale.math.vector.*;
import com.hypixel.hytale.protocol.*;
import com.hypixel.hytale.protocol.io.ChannelConnection;
import com.hypixel.hytale.protocol.packets.interface_.*;
import com.hypixel.hytale.protocol.packets.player.ClientReady;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.model.config.Model;
import com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset;
import com.hypixel.hytale.server.core.auth.PlayerAuthentication;
import com.hypixel.hytale.server.core.entity.*;
import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.io.ProtocolVersion;
import com.hypixel.hytale.server.core.modules.entity.component.*;
import com.hypixel.hytale.server.core.modules.entity.teleport.*;
import com.hypixel.hytale.server.core.modules.interaction.InteractionModule;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.RootInteraction;
import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.*;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations;
import com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.*;
import com.hypixel.hytale.server.npc.interactions.NPCInteractionSimulationHandler;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Reist auf dem echten Server mit einer Spieler-Attrappe durch das Weltportal. -Dfall=reise: alle Welten, -Dfall=liste: nur das Menü ansehen. */
public class PortalProbe extends JavaPlugin {
  static final long T0 = System.currentTimeMillis();
  World heim; PlayerRef pr; volatile com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<CustomPage> seiten = Collections.synchronizedList(new ArrayList<>()); final List<String> befehle = new ArrayList<>(); int fehler;
  public PortalProbe(JavaPluginInit i) { super(i); }
  @Override protected void setup() { com.hypixel.hytale.server.core.io.adapter.PacketAdapters.registerOutbound((com.hypixel.hytale.server.core.io.adapter.PacketWatcher) (h, x) -> { if (x instanceof CustomPage c) seiten.add(c); }); getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class, e -> e.setWorld(heim)); Thread t = new Thread(() -> { try { Thread.sleep(5000); } catch (Exception e) { } run(); }); t.setDaemon(true); t.start(); }
  void p(String s) { System.out.printf(Locale.ROOT, "PROBE %5.1f %s%n", (System.currentTimeMillis() - T0) / 1000., s); }
  void pruefe(String was, boolean gut) { if (!gut) fehler++; p((gut ? "ok      " : "FEHLER  ") + was); }
  Ref<EntityStore> ich() { return pr.getReference(); }
  World welt() { var r = ich(); return r == null || !r.isValid() ? null : r.getStore().getExternalData().getWorld(); }
  <T> T on(World w, Callable<T> c) throws Exception { var f = new CompletableFuture<T>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(20, TimeUnit.SECONDS); }
  Object kanal(Object self, Method m, Object[] a) {
    if (m.getName().equals("setupAuxiliaryChannels")) { for (NetworkChannel n : NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel, ChannelConnection>) a[1]).accept(n, (ChannelConnection) self); return CompletableFuture.completedFuture(null); }
    if (m.getName().equals("setChannelHandler")) griff = (com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler) a[0];
    if (m.getName().equals("execute")) { ((Runnable) a[0]).run(); return null; }
    if (m.getName().equals("hashCode")) return 1; if (m.getName().equals("equals")) return self == a[0]; if (m.getName().equals("toString")) return "Attrappe";
    Class<?> r = m.getReturnType(); if (r == boolean.class) return true; if (r == String.class) return "attrappe"; if (r == java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1", 1); return null; }

  /** Nach jeder Ankunft: melden, dass das Spiel geladen hat, und der Attrappe einen Körper geben. */
  void bereit() throws Exception { griff.handle(new ClientReady(true, false)); Thread.sleep(300); griff.handle(new ClientReady(true, true)); Thread.sleep(500);
    var w = welt(); on(w, () -> { var s = ich().getStore(); var k = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("Warp")); s.putComponent(ich(), ModelComponent.getComponentType(), new ModelComponent(k)); s.putComponent(ich(), BoundingBox.getComponentType(), new BoundingBox(k.getBoundingBox()));
      s.putComponent(ich(), InteractionModule.get().getInteractionManagerComponent(), new InteractionManager(null, new NPCInteractionSimulationHandler())); s.tryRemoveComponent(ich(), PendingTeleport.getComponentType()); return 0; }); }
  String ort() throws Exception { return on(welt(), () -> { var v = ich().getStore().getComponent(ich(), TransformComponent.getComponentType()).getPosition(); return String.format(Locale.ROOT, "%.1f %.1f %.1f", v.x, v.y, v.z); }); }
  /** Zwischen zwei Welten hat der Spieler keine Figur, dann wartet der Server auf die Meldung, dass das Spiel geladen hat. */
  boolean warteAuf(String name) throws Exception { for (int i = 0; i < 300; i++) { var w = welt(); if (w != null && w.getName().equals(name)) { bereit(); return true; } if (w == null && i % 5 == 4) griff.handle(new ClientReady(true, false)); Thread.sleep(100); } return false; }

  /** Drückt F am Portal, bestätigt wie das echte Spiel den Empfang und gibt die Seite zurück. */
  CustomPage oeffnen() throws Exception { seiten.clear(); var bt = BlockType.getAssetMap().getAsset("HB_WorldPortal"); var ziel = new BlockPosition(8, 10, 11);
    on(welt(), () -> { var s = ich().getStore(); var m = s.getComponent(ich(), InteractionModule.get().getInteractionManagerComponent()); var k = InteractionContext.forInteraction(m, ich(), InteractionType.Use, s);
      k.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK, ziel); k.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW, ziel); m.queueExecuteChain(m.initChain(InteractionType.Use, k, RootInteraction.getRootInteractionOrUnknown(bt.getInteractions().get(InteractionType.Use)), false)); return 0; });
    return empfangen(); }
  CustomPage empfangen() throws Exception { for (int i = 0; i < 50 && seiten.isEmpty(); i++) Thread.sleep(100); Thread.sleep(200); var l = new ArrayList<>(seiten); seiten.clear(); for (var x : l) { for (var c : x.commands) befehle.add(c.type + "\t" + c.selector + "\t" + c.text + "\t" + String.valueOf(c.data).replaceAll("\\s+", " ")); for (var b : x.eventBindings) befehle.add("Klick\t" + b.selector + "\t\t" + b.data); ereignis(CustomPageEventType.Acknowledge, null); } return l.isEmpty() ? null : l.getLast(); }
  void ereignis(CustomPageEventType t, String d) throws Exception { on(welt(), () -> { seitenVerwalter().handleLegacyCustomPageEvent(ich(), ich().getStore(), new CustomPageEvent(t, d)); return 0; }); }
  com.hypixel.hytale.server.core.entity.entities.player.pages.PageManager seitenVerwalter() { return ich().getStore().getComponent(ich(), Player.getComponentType()).getPageManager(); }
  void klick(String nr) throws Exception { ereignis(CustomPageEventType.Data, "{\"Welt\":\"" + nr + "\"}"); }
  String wert(CustomPage s, String ziel) { for (var c : s.commands) if (ziel.equals(c.selector)) return c.data.replaceAll("\\s+", " "); return ""; }
  int zeilen(CustomPage s) { return (int) Arrays.stream(s.commands).filter(c -> "HytaleBuddy/WorldPortalWelt.ui".equals(c.text)).count(); }
  int nummer(CustomPage s, String name) { for (int i = 0; i < zeilen(s); i++) if (wert(s, "#Welten[" + i + "] #Name.Text").contains("\"" + name + "\"")) return i; return -1; }
  void hin(String name, String schluessel) throws Exception { var s = oeffnen(); klick("" + nummer(s, name)); pruefe("Reise nach " + name, warteAuf(schluessel)); p("        angekommen bei " + ort()); }
  void heimwaerts() throws Exception { var w = welt(); on(w, () -> { InstancesPlugin.exitInstance(ich(), ich().getStore()); return 0; }); pruefe("blaues Tor führt aus " + w.getName() + " nach Hause", warteAuf("heim")); pruefe("Rückkehr zum Portal, Ort " + ort(), ort().equals("8.5 10.0 8.5")); }

  void run() { try {
    var c = new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT, new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0, 10, "Env_Zone1_Plains", "Teststein")}));
    heim = Universe.get().makeWorld("heim", Path.of("heim"), c).get(20, TimeUnit.SECONDS); var teil = heim.getChunkStore().getChunkSectionReferenceAtBlockAsync(8, 10, 11, 4).get(20, TimeUnit.SECONDS);
    int id = BlockType.getAssetMap().getIndex("HB_WorldPortal"); on(heim, () -> { BlockOperations.setBlock(heim.getChunkStore(), teil, 8, 10, 11, id, BlockType.getAssetMap().getAsset(id), 0, 0, 0); return 0; });
    on(heim, () -> { var b = heim.getChunkStore().getStore().getComponent(teil, BlockSection.getComponentType()); pruefe("Portal steht und ist zwei Blöcke hoch, einen breit", b.get(8, 10, 11) == id && b.get(8, 11, 11) == id && b.getFiller(8, 11, 11) != 0 && b.get(8, 12, 11) == 0 && b.get(9, 10, 11) == 0 && b.get(7, 10, 11) == 0); return 0; });
    var ch = (ChannelConnection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class[]{ChannelConnection.class}, this::kanal);
    var fertig = Universe.get().addPlayer(ch, "de-DE", new ProtocolVersion(0), new PlayerAuthentication(UUID.randomUUID(), "Test"), 4); Thread.sleep(1500); griff.handle(new ClientReady(true, false)); pr = fertig.get(20, TimeUnit.SECONDS); bereit();
    on(heim, () -> { ich().getStore().getComponent(ich(), TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5, 10, 8.5)); return 0; });
    var s = oeffnen(); int n = zeilen(s); p("Menü: " + n + " Welten, Meldung " + wert(s, "#Meldung.TextSpans"));
    for (int i = 0; i < n; i++) p("  " + i + ": " + wert(s, "#Welten[" + i + "] #Name.Text") + wert(s, "#Welten[" + i + "] #Text.Text") + wert(s, "#Welten[" + i + "] #Symbol.ItemId"));
    pruefe("Anzahl der Welten stimmt", n == Integer.getInteger("anzahl"));
    for (String x : new String[]{"99", "-1", "abc", ""}) klick(x); Thread.sleep(300); pruefe("falsche Eingaben ändern nichts", welt() == heim && on(heim, () -> seitenVerwalter().getCustomPage() != null)); ereignis(CustomPageEventType.Dismiss, null);
    if ("reise".equals(System.getProperty("fall"))) {
      String[][] alle = {{"Race Track", "HytaleBuddy_Rennstrecke"}, {"Mech Arena", "HytaleBuddy_Mecharena"}, {"Castle Defense", "HytaleBuddy_TowerDefense_V2"}, {"Shadow Castle", "HytaleBuddy_TowerDefense_Dark"}, {"Biker Gang Camp", "HytaleBuddy_BikerGang"}, {"Football Stadium", "HytaleBuddy_Football"}};
      for (var w : alle) { hin(w[0], w[1]); heimwaerts(); }
      hin("Race Track", "HytaleBuddy_Rennstrecke"); s = oeffnen(); int hier = nummer(s, "Race Track"); pruefe("Menü zeigt: You are here", wert(s, "#Welten[" + hier + "] #Hier.Visible").contains("true") && !wert(s, "#Welten[" + (hier == 0 ? 1 : 0) + "] #Hier.Visible").contains("true"));
      klick("" + hier); var m = empfangen(); pruefe("Klick auf die eigene Welt: " + (m == null ? "keine Antwort" : wert(m, "#Meldung.TextSpans")), m != null && welt().getName().equals("HytaleBuddy_Rennstrecke")); ereignis(CustomPageEventType.Dismiss, null);
      hin("Castle Defense", "HytaleBuddy_TowerDefense_V2"); heimwaerts();
      s = oeffnen(); int z = nummer(s, "Mech Arena"); on(heim, () -> { for (int i = 0; i < 2; i++) seitenVerwalter().handleLegacyCustomPageEvent(ich(), ich().getStore(), new CustomPageEvent(CustomPageEventType.Data, "{\"Welt\":\"" + z + "\"}")); return 0; }); pruefe("Doppelklick", warteAuf("HytaleBuddy_Mecharena")); heimwaerts();
      pruefe("jede Welt gibt es nur einmal: " + new TreeSet<>(Universe.get().getWorlds().keySet()), Universe.get().getWorlds().keySet().stream().filter(x -> x.toLowerCase().contains("hytalebuddy")).count() == 6);
    }
    Files.write(Path.of("befehle.txt"), befehle);
  } catch (Throwable t) { fehler++; t.printStackTrace(); } finally { p("ENDE, Fehler: " + fehler); try { Thread.sleep(800); } catch (Exception e) { } Runtime.getRuntime().halt(0); } }
}
