import com.hypixel.hytale.component.*;
import com.hypixel.hytale.math.vector.*;
import com.hypixel.hytale.protocol.BlockPosition;
import com.hypixel.hytale.protocol.GameMode;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.protocol.NetworkChannel;
import com.hypixel.hytale.protocol.io.ChannelConnection;
import com.hypixel.hytale.protocol.packets.interaction.PlayInteractionFor;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import com.hypixel.hytale.server.core.asset.type.model.config.*;
import com.hypixel.hytale.server.core.auth.PlayerAuthentication;
import com.hypixel.hytale.server.core.entity.*;
import com.hypixel.hytale.server.core.entity.effect.EffectControllerComponent;
import com.hypixel.hytale.server.core.io.ProtocolVersion;
import com.hypixel.hytale.server.core.modules.entity.component.*;
import com.hypixel.hytale.server.core.modules.entity.damage.*;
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

/** Prüft den Bodyguard in einer echten Testwelt mit einer Spieler-Attrappe. -Dfall: folgen, kampf, laser, pause, frieden. Was das Spiel melden würde (am Boden), setzt der Test. */
public class WachenProbe extends JavaPlugin {
  static final String N = "HB_Bodyguard"; static final long T0 = System.currentTimeMillis(); int fehler;
  World w; Ref<EntityStore> spieler; PlayerRef pr; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> texte = Collections.synchronizedList(new ArrayList<>()), filme = Collections.synchronizedList(new ArrayList<>());
  public WachenProbe(JavaPluginInit i) { super(i); }
  @Override protected void setup() { getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class, e -> e.setWorld(w)); Thread t = new Thread(() -> { try { Thread.sleep(5000); } catch (Exception e) { } run(); }); t.setDaemon(true); t.start(); }
  void p(String s) { System.out.printf(Locale.ROOT, "PROBE %5.1f %s%n", (System.currentTimeMillis() - T0) / 1000., s); }
  void soll(String was, boolean gut, Object ist) { if (!gut) fehler++; p((gut ? "gut    " : "FEHLER ") + was + ": " + ist); }
  <T> T on(Callable<T> c) throws Exception { var f = new CompletableFuture<T>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(20, TimeUnit.SECONDS); }
  Store<EntityStore> s() { return w.getEntityStore().getStore(); }
  String text(Object o) { try { Object m = o.getClass().getField("message").get(o); return String.valueOf(m.getClass().getField("messageId").get(m)).replace("server.bodyguard.", ""); } catch (Exception e) { return e.toString(); } }
  String film(Object o) { try { return String.valueOf(o.getClass().getField("animationId").get(o)); } catch (Exception e) { return e.toString(); } }
  Object kanal(Object self, Method m, Object[] a) {
    if (m.getName().startsWith("write")) for (Object o : a[0] instanceof Object[] x ? x : new Object[]{a[0]}) { if (o.getClass().getSimpleName().equals("ServerMessage")) texte.add(text(o)); if (o.getClass().getSimpleName().equals("PlayAnimation")) filme.add(film(o)); }
    if (m.getName().equals("setupAuxiliaryChannels")) { for (NetworkChannel n : NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel, ChannelConnection>) a[1]).accept(n, (ChannelConnection) self); return CompletableFuture.completedFuture(null); }
    if (m.getName().equals("setChannelHandler")) griff = (com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler) a[0];
    if (m.getName().equals("execute")) { ((Runnable) a[0]).run(); return null; }
    if (m.getName().equals("hashCode")) return 1; if (m.getName().equals("equals")) return self == a[0]; if (m.getName().equals("toString")) return "Attrappe";
    Class<?> r = m.getReturnType(); if (r == boolean.class) return true; if (r == String.class) return "attrappe"; if (r == java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1", 1); return null; }
  float leben(Ref<EntityStore> r) { return s().getComponent(r, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get(); }
  Vector3d pos(Ref<EntityStore> r) { return s().getComponent(r, TransformComponent.getComponentType()).getPosition(); }
  List<Ref<EntityStore>> alle(World welt, String rolle) { var st = welt.getEntityStore().getStore(); var l = new ArrayList<Ref<EntityStore>>(); st.forEachChunk(NPCComponent.getComponentType(), (c, b) -> { for (int i = 0; i < c.size(); i++) if (c.getComponent(i, NPCComponent.getComponentType()).getRoleName().equals(rolle) && c.getComponent(i, DeathComponent.getComponentType()) == null) l.add(c.getReferenceTo(i)); }); return l; }
  Ref<EntityStore> wache() { var l = alle(w, N); return l.isEmpty() ? null : l.getFirst(); }
  double abstand() throws Exception { return on(() -> wache() == null ? 999. : pos(wache()).distance(pos(spieler))); }
  String lage() throws Exception { return on(() -> { var b = new StringBuilder("Spieler " + kurz(pos(spieler))); for (var r : alle(w, N)) b.append(" Wache ").append(kurz(pos(r))).append(String.format(Locale.ROOT, " Leben %.0f", leben(r))); return b.toString(); }); }
  String kurz(Vector3d v) { return String.format(Locale.ROOT, "(%.1f %.1f %.1f)", v.x, v.y, v.z); }
  void stelle(double x, double y, double z) throws Exception { on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(x, y, z)); boden(true); return 0; }); }
  void boden(boolean ja) { s().getComponent(spieler, com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent.getComponentType()).getMovementStates().onGround = ja; }
  void funke(String knopf) throws Exception { texte.clear(); on(() -> { RootInteraction wurzel = RootInteraction.getRootInteractionOrUnknown("Test_" + knopf); var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, InteractionType.Secondary, s()); m.queueExecuteChain(m.initChain(InteractionType.Secondary, c, wurzel, false)); return 0; }); Thread.sleep(1200); }
  Ref<EntityStore> npc(String rolle, double x, double y, double z) throws Exception { return on(() -> com.hypixel.hytale.server.npc.NPCPlugin.get().spawnNPC(s(), rolle, null, new Vector3d(x, y, z), new Rotation3f()).left()); }
  void schade(Ref<EntityStore> wem, Ref<EntityStore> von, float n) throws Exception { on(() -> { DamageSystems.executeDamage(wem, s(), new Damage(von == null ? Damage.NULL_SOURCE : new Damage.EntitySource(von), DamageCause.getAssetMap().getAsset("Physical"), n)); return 0; }); Thread.sleep(250); }
  World welt(String name) throws Exception { var c = new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT, new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0, 10, "Env_Zone1_Plains", "Teststein")})); c.setDeleteOnRemove(true); return Universe.get().makeWorld(name, Path.of(name), c).get(20, TimeUnit.SECONDS); }
  void stein(int x, int y, int z) { var art = com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType.getAssetMap(); int nr = art.getIndex("Teststein"); var teil = w.getChunkStore().getChunkSectionReference(Math.floorDiv(x, 32), Math.floorDiv(y, 32), Math.floorDiv(z, 32));
    com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations.setBlock(w.getChunkStore(), teil, x, y, z, nr, art.getAsset(nr), 0, 0, 0); }
  void lade(World welt) throws Exception { for (int x = -3; x < 3; x++) for (int z = -3; z < 3; z++) welt.getChunkStore().getChunkSectionReferenceAtBlockAsync(x * 32 + 8, 8, z * 32 + 8, 4).get(20, TimeUnit.SECONDS); }

  void run() { String fall = System.getProperty("fall"); try {
    w = welt("probe"); lade(w);
    var ch = (ChannelConnection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class[]{ChannelConnection.class}, this::kanal);
    var fertig = Universe.get().addPlayer(ch, "en-US", new ProtocolVersion(0), new PlayerAuthentication(UUID.randomUUID(), "Test"), 4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false));
    pr = fertig.get(20, TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(500); spieler = pr.getReference();
    on(() -> { var mensch = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("Warp")); s().putComponent(spieler, ModelComponent.getComponentType(), new ModelComponent(mensch)); s().putComponent(spieler, BoundingBox.getComponentType(), new BoundingBox(new com.hypixel.hytale.math.shape.Box(-.3, 0, -.3, .3, 1.8, .3)));
      s().putComponent(spieler, InteractionModule.get().getInteractionManagerComponent(), new InteractionManager(null, new NPCInteractionSimulationHandler())); s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).setGameMode(spieler, GameMode.Adventure, s()); return 0; });
    stelle(8.5, 10, 8.5); funke("Rufen");
    soll("er kommt nach dem Rufen", abstand() < 4 && texte.contains("da"), lage() + " " + texte);
    switch (fall) { case "folgen" -> folgen(); case "kampf" -> kampf(); case "laser" -> laser(); case "pause" -> pause(); default -> frieden(); }
  } catch (Throwable t) { fehler++; t.printStackTrace(); } finally { p("ENDE, Fehler: " + fehler); try { Thread.sleep(800); } catch (Exception e) { } Runtime.getRuntime().halt(0); } }

  void folgen() throws Exception {
    double weitester = 0; for (int i = 0; i < 40; i++) { stelle(8.5 + i * .7, 10, 8.5); Thread.sleep(100); weitester = Math.max(weitester, abstand()); } Thread.sleep(1500);
    soll("folgt beim Rennen (7 Blöcke je Sekunde)", weitester < 9 && abstand() < 5.5, String.format("höchstens %.1f Blöcke weg, am Ende %.1f", weitester, abstand()));
    on(() -> { for (int z = -4; z < 24; z++) for (int y = 10; y < 13; y++) stein(20, y, z); return 0; }); stelle(12.5, 10, 8.5); Thread.sleep(5000); soll("findet um eine Mauer herum oder erscheint neu", abstand() < 5.5, lage());
    stelle(-60, 10, -40); Thread.sleep(2500); soll("holt nach einem weiten Sprung auf", abstand() < 5.5 && on(() -> alle(w, N).size()) == 1, lage());
    on(() -> { boden(false); s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(-60, 40, -40)); return 0; }); Thread.sleep(4500); soll("bleibt unten, solange der Spieler fliegt", on(() -> pos(wache()).y) < 11, lage());
    stelle(8.5, 10, 8.5); Thread.sleep(2000); funke("Rufen"); soll("bewacht den Platz", texte.contains("bleib"), texte); stelle(20.5, 10, 28.5); Thread.sleep(2500); soll("bleibt am Platz", on(() -> pos(wache()).distance(new Vector3d(8.5, 10, 8.5))) < 3, lage());
    funke("Rufen"); Thread.sleep(3500); soll("folgt wieder", texte.contains("folge") && abstand() < 5.5, lage() + texte);
    var alt = w; var neu = welt("probe2"); lade(neu); alt.execute(() -> alt.getEntityStore().getStore().addComponent(spieler, com.hypixel.hytale.server.core.modules.entity.teleport.Teleport.getComponentType(), com.hypixel.hytale.server.core.modules.entity.teleport.Teleport.createForPlayer(neu, new Vector3d(8.5, 10, 8.5), new Rotation3f())));
    for (int i = 0; i < 80 && (pr.getReference() == null || pr.getReference().getStore() != neu.getEntityStore().getStore()); i++) { Thread.sleep(100); if (i % 5 == 4 && pr.getReference() == null) griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false)); }
    griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(500); w = neu; spieler = pr.getReference(); soll("Spieler ist in der anderen Welt", spieler != null && spieler.getStore() == s(), neu.getName()); stelle(8.5, 10, 8.5); Thread.sleep(2500);
    int drueben = CompletableFuture.supplyAsync(() -> alle(alt, N).size(), alt).get(); soll("kommt mit in die andere Welt", abstand() < 5.5 && drueben == 0, lage() + ", in der alten Welt " + drueben);
    on(() -> { s().putComponent(spieler, InteractionModule.get().getInteractionManagerComponent(), new InteractionManager(null, new NPCInteractionSimulationHandler())); return 0; }); funke("Heim"); soll("geht nach Hause", on(() -> wache() == null) && texte.contains("heim"), texte);
    funke("Rufen"); soll("kommt wieder", abstand() < 5.5, lage()); Universe.get().removePlayer(pr); Thread.sleep(1500); soll("verschwindet, wenn der Spieler geht", on(() -> wache() == null), "");
  }
  void kampf() throws Exception {
    var m = npc("HB_PoopMonster", 8.5, 10, 22); on(() -> s().getComponent(spieler, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get()); filme.clear(); int s = 0; float verlust = 0;
    for (; s < 300 && on(() -> m.isValid() && s().getComponent(m, DeathComponent.getComponentType()) == null); s++) { Thread.sleep(100); if (s % 20 == 0) p("Monster " + on(() -> m.isValid() ? kurz(pos(m)) + " " + leben(m) : "weg") + " " + lage()); verlust += on(() -> { float x = leben(spieler); s().getComponent(spieler, EntityStatMap.getComponentType()).setStatValue(DefaultEntityStatTypes.getHealth(), 100); return 100 - x; }); }
    soll("besiegt das Poop Monster", s < 300, s / 10. + " Sekunden, Spieler verlor " + verlust); soll("schlägt und schießt", filme.contains("Schlag") && filme.contains("Laser"), new TreeSet<>(filme)); Thread.sleep(3000); soll("ist danach wieder beim Spieler", abstand() < 5.5, lage());
  }
  void laser() throws Exception { // ein Feind auf einem hohen Turm, dann einer hinter einer Wand
    on(() -> { for (int x = 7; x < 11; x++) for (int z = 16; z < 20; z++) for (int y = 10; y < 15; y++) stein(x, y, z); return 0; }); var m = npc("HB_PoopMonster", 9, 15, 18); Thread.sleep(6000); float l = on(() -> m.isValid() ? leben(m) : 0f); soll("trifft einen Feind auf dem Turm", l < 350, "Leben " + l + " " + lage());
    if (m.isValid()) schade(m, spieler, 999); Thread.sleep(3000); on(() -> { for (int x = 3; x < 15; x++) for (int z = 21; z < 33; z++) for (int y = 10; y < 15; y++) if (x == 3 || x == 14 || z == 21 || z == 32 || y == 14) stein(x, y, z); return 0; });
    stelle(8.5, 10, 13.5); var n = npc("HB_PoopMonster", 9, 10, 27); Thread.sleep(6000); soll("schießt nicht durch Wände", on(() -> leben(n)) == 350, on(() -> kurz(pos(n)) + leben(n)) + " " + lage()); double nah = 99; for (int i = 0; i < 50; i++) { Thread.sleep(100); nah = Math.min(nah, abstand()); } soll("wartet nicht ewig an der Wand, sondern kommt zurück", nah < 4, nah);
  }
  void pause() throws Exception {
    var ich = on(this::wache); schade(ich, spieler, 50); schade(ich, null, 50); soll("Spieler und Stürze tun ihm nichts", on(() -> leben(ich)) == 400, on(() -> leben(ich)));
    var m = npc("Sportwagen", 30, 10, 30); schade(ich, m, 100); soll("Monster tun ihm etwas", on(() -> leben(ich)) == 300, on(() -> leben(ich))); on(() -> { s().removeEntity(m, RemoveReason.REMOVE); return 0; });
    Thread.sleep(8000); soll("erholt sich", on(() -> leben(ich)) > 330, on(() -> leben(ich)));
    var k = npc("Sportwagen", 30, 10, 30); texte.clear(); filme.clear(); schade(ich, k, 9999); Thread.sleep(500); soll("stirbt nicht, sondern ruht sich aus", on(() -> ich.isValid() && leben(ich) > 0) && texte.contains("pause") && filme.contains("Pause"), texte + " " + filme); schade(ich, k, 9999);
    Thread.sleep(12500); soll("ist danach wieder fit", on(() -> leben(ich)) == 400 && texte.contains("fit"), on(() -> leben(ich)) + " " + texte);
  }
  void frieden() throws Exception { // Fahrzeuge und Beute bleiben unbehelligt, bis eines jemanden verletzt
    var t = npc("Sportwagen", 12, 10, 14); var b = npc("Test_Beute", 5, 10, 14); var f = npc("Test_Schlaefer", 8, 10, 16); float t0 = on(() -> leben(t)); Thread.sleep(5000);
    soll("lässt Fahrzeuge, Beute und ahnungslose Monster in Ruhe", on(() -> leben(t) == t0 && leben(b) == 500 && leben(f) == 500), on(() -> leben(t) + " " + leben(b) + " " + leben(f)));
    on(() -> { com.hypixel.hytale.server.npc.role.support.MarkedEntitySupport.get(f, s()).setMarkedEntity("LockedTarget", spieler); return 0; }); Thread.sleep(3500); soll("greift an, sobald das Monster den Spieler sieht", on(() -> leben(f)) < 500, on(() -> leben(f))); on(() -> { s().removeEntity(f, RemoveReason.REMOVE); return 0; });
    schade(spieler, b, 5); Thread.sleep(3500); soll("greift an, wer den Spieler verletzt", on(() -> !b.isValid() || leben(b) < 500), on(() -> b.isValid() ? leben(b) : 0)); soll("das Fahrzeug bleibt heil", on(() -> leben(t)) == t0, "");
  }
}
