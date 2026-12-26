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

/** Ruft das Monster mit einer Spieler-Attrappe und beobachtet es. -Dfall: nah, mittel, fern (Abstand des Spielers), ruhe (Kreativmodus), sieg (Spieler gewinnt). */
public class MonsterProbe extends JavaPlugin {
  static final String N = "HB_PoopMonster"; static final long T0 = System.currentTimeMillis();
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final Map<String, Integer> filme = new ConcurrentSkipListMap<>();
  public MonsterProbe(JavaPluginInit i) { super(i); }
  @Override protected void setup() { getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class, e -> e.setWorld(w)); Thread t = new Thread(() -> { try { Thread.sleep(5000); } catch (Exception e) { } run(); }); t.setDaemon(true); t.start(); }
  void p(String s) { System.out.printf(Locale.ROOT, "PROBE %5.1f %s%n", (System.currentTimeMillis() - T0) / 1000., s); }
  <T> T on(Callable<T> c) throws Exception { var f = new CompletableFuture<T>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(20, TimeUnit.SECONDS); }
  Store<EntityStore> s() { return w.getEntityStore().getStore(); }
  Object kanal(Object self, Method m, Object[] a) {
    if (m.getName().startsWith("write")) for (Object o : a[0] instanceof Object[] x ? x : new Object[]{a[0]}) if (o instanceof PlayInteractionFor q) filme.merge(name(q.interactionId), 1, Integer::sum);
    if (m.getName().equals("setupAuxiliaryChannels")) { for (NetworkChannel n : NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel, ChannelConnection>) a[1]).accept(n, (ChannelConnection) self); return CompletableFuture.completedFuture(null); }
    if (m.getName().equals("setChannelHandler")) griff = (com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler) a[0];
    if (m.getName().equals("execute")) { ((Runnable) a[0]).run(); return null; }
    if (m.getName().equals("hashCode")) return 1; if (m.getName().equals("equals")) return self == a[0]; if (m.getName().equals("toString")) return "Attrappe";
    Class<?> r = m.getReturnType(); if (r == boolean.class) return true; if (r == String.class) return "attrappe"; if (r == java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1", 1); return null; }
  /** Name der Bewegung, die das Spiel zu dieser Aktion zeigt. */
  String name(int nr) { var x = Interaction.getAssetMap().getAsset(nr); return x == null ? "?" : x.getEffects() == null || x.getEffects().getItemAnimationId() == null ? "ohne" : x.getEffects().getItemAnimationId(); }
  float leben(Ref<EntityStore> r) { return s().getComponent(r, EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get(); }
  Vector3d pos(Ref<EntityStore> r) { return s().getComponent(r, TransformComponent.getComponentType()).getPosition(); }
  List<Ref<EntityStore>> monster() { var l = new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(), (c, b) -> { for (int i = 0; i < c.size(); i++) if (c.getComponent(i, NPCComponent.getComponentType()).getRoleName().equals(N)) l.add(c.getReferenceTo(i)); }); return l; }
  String liste() { var l = new ArrayList<String>(); for (var r : monster()) { var v = pos(r); l.add(String.format(Locale.ROOT, "(%.1f %.1f %.1f) Leben %.0f", v.x, v.y, v.z, leben(r))); } return l.toString(); }
  int geschosse() { int[] n = {0}; s().forEachChunk(Projectile.getComponentType(), (c, b) -> { n[0] += c.size(); }); return n[0]; }
  String effekte() { var l = new TreeSet<String>(); for (int e : s().getComponent(spieler, EffectControllerComponent.getComponentType()).getActiveEffectIndexes()) l.add(EntityEffect.getAssetMap().getAsset(e).getId()); return l.toString(); }
  void stelle(double z) throws Exception { on(() -> { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(8.5, 10, z)); return 0; }); }
  void rufen() throws Exception { on(() -> { var m = s().getComponent(spieler, InteractionModule.get().getInteractionManagerComponent()); var c = InteractionContext.forInteraction(m, spieler, InteractionType.Secondary, s()); var b = new BlockPosition(8, 9, 8);
      c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK, b); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW, b); m.queueExecuteChain(m.initChain(InteractionType.Secondary, c, RootInteraction.getRootInteractionOrUnknown("Root_" + N + "_Rufen"), false)); return 0; }); Thread.sleep(1500); p("gerufen: " + on(this::liste)); }

  void run() { String fall = System.getProperty("fall"); try {
    var c = new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT, new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0, 10, "Env_Zone1_Plains", "Teststein")})); c.setDeleteOnRemove(true); w = Universe.get().makeWorld("probe", Path.of("probeworld"), c).get(20, TimeUnit.SECONDS);
    for (int x = -2; x < 2; x++) for (int z = -2; z < 2; z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x * 32 + 8, 8, z * 32 + 8, 4).get(20, TimeUnit.SECONDS);
    var ch = (ChannelConnection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class[]{ChannelConnection.class}, this::kanal);
    var fertig = Universe.get().addPlayer(ch, "en-US", new ProtocolVersion(0), new PlayerAuthentication(UUID.randomUUID(), "Test"), 4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, false));
    PlayerRef pr = fertig.get(20, TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true, true)); Thread.sleep(500); spieler = pr.getReference();
    on(() -> { var mensch = Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("Warp")); s().putComponent(spieler, ModelComponent.getComponentType(), new ModelComponent(mensch)); s().putComponent(spieler, BoundingBox.getComponentType(), new BoundingBox(new com.hypixel.hytale.math.shape.Box(-.3, 0, -.3, .3, 1.8, .3)));
      s().putComponent(spieler, InteractionModule.get().getInteractionManagerComponent(), new InteractionManager(null, new NPCInteractionSimulationHandler())); s().getComponent(spieler, com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).setGameMode(spieler, fall.equals("ruhe") ? GameMode.Creative : GameMode.Adventure, s()); return 0; });
    SelectInteraction.SNAPSHOT_SOURCE = SelectInteraction.SnapshotSource.SERVER;
    double weit = switch (fall) { case "nah" -> 3; case "mittel" -> 8.5; case "fern" -> 22; default -> 12; };
    stelle(12); rufen(); stelle(8.5 + weit); filme.clear();
    if (fall.equals("sieg")) { on(() -> { DamageSystems.executeDamage(monster().getFirst(), s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 100)); return 0; }); Thread.sleep(300); p("getroffen: " + on(this::liste));
      on(() -> { DamageSystems.executeDamage(monster().getFirst(), s(), new Damage(new Damage.EntitySource(spieler), DamageCause.getAssetMap().getAsset("Physical"), 300)); return 0; }); for (int i = 0; i < 8; i++) { Thread.sleep(600); p("besiegt: " + on(this::liste)); } return; }
    float schaden = 0; int treffer = 0, wuerfe = 0, vorher = 0; double gross = 0; var eff = new TreeSet<String>();
    if (System.getProperty("spur") != null) for (int i = 0; i < 120; i++) { Thread.sleep(50); p(on(() -> { var b = new StringBuilder("m " + pos(monster().getFirst()).z + " s " + pos(spieler).z + " Blick " + s().getComponent(monster().getFirst(), HeadRotation.getComponentType()).getRotation()); s().forEachChunk(Projectile.getComponentType(), (k, x) -> { for (int j = 0; j < k.size(); j++) { var v = pos(k.getReferenceTo(j)); b.append(String.format(Locale.ROOT, " (%.1f %.1f %.1f)", v.x, v.y, v.z)); } }); return b.toString(); })); }
    for (int i = 0; i < 200; i++) { Thread.sleep(100); int g = on(this::geschosse); if (g > vorher) wuerfe += g - vorher; vorher = g; if (i % 5 == 0) eff.add(on(this::effekte));
      // Der Spieler steht still und geht erst wieder auf Abstand, wenn das Monster zu nah ist. So kommt immer derselbe Angriff dran.
      float n = on(() -> { var m = pos(monster().getFirst()); if (!fall.equals("ruhe") && pos(spieler).z - m.z < weit * .66) { s().getComponent(spieler, TransformComponent.getComponentType()).setPosition(new Vector3d(m.x, 10, m.z + weit)); } float x = leben(spieler); s().getComponent(spieler, EntityStatMap.getComponentType()).setStatValue(DefaultEntityStatTypes.getHealth(), 100); return x; });
      if (n < 100) { schaden += 100 - n; treffer++; } if (i % 50 == 49) p(fall + " nach " + (i + 1) / 10 + " s: Geschosse " + wuerfe + ", Treffer " + treffer + ", Schaden " + schaden + ", Bewegungen " + filme + ", Effekte " + eff + ", " + on(this::liste)); }
  } catch (Throwable t) { t.printStackTrace(); } finally { p("ENDE"); Runtime.getRuntime().halt(0); } }
}
