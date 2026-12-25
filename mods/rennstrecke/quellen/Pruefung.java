import com.hypixel.hytale.builtin.instances.InstancesPlugin;
import com.hypixel.hytale.component.*;
import com.hypixel.hytale.math.vector.*;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.fluid.Fluid;
import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.entity.UUIDComponent;
import com.hypixel.hytale.server.core.modules.entity.component.TransformComponent;
import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.chunk.section.*;
import com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.FlatWorldGenProvider;
import com.hypixel.hytale.server.npc.NPCPlugin;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Laedt die fertige Mod wie im Spiel als Reiseziel und vergleicht jeden Block mit den Blockdaten von welt.py. */
public class Pruefung extends JavaPlugin {
  static final int N = 512, H = 224; static final String WELT = "HytaleBuddy_Rennstrecke"; World w; UUID auto;
  public Pruefung(JavaPluginInit i) { super(i); }
  @Override protected void setup() { new Thread(() -> { try { Thread.sleep(6000); los(); } catch (Throwable t) { t.printStackTrace(); } finally { p("ENDE"); Runtime.getRuntime().halt(0); } }).start(); }
  void p(String s) { System.out.println("PRUEF " + s); }
  ByteBuffer lies(String n) throws Exception { return ByteBuffer.wrap(Files.readAllBytes(Path.of(System.getProperty("daten"), n))).order(ByteOrder.LITTLE_ENDIAN); }
  <T> T dort(Callable<T> c) throws Exception { CompletableFuture<T> f = new CompletableFuture<>(); w.execute(() -> { try { f.complete(c.call()); } catch (Throwable t) { t.printStackTrace(); f.complete(null); } }); return f.get(60, TimeUnit.SECONDS); }
  Ref<ChunkStore> teil(int cx, int cy, int cz) throws Exception { return w.getChunkStore().getChunkSectionReferenceAsync(cx, cy, cz, 4).get(60, TimeUnit.SECONDS); }

  void vergleich(String wann) throws Exception {
    ShortBuffer b = lies("blocks.bin").asShortBuffer(), f = lies("fill.bin").asShortBuffer(); byte[] r = lies("rot.bin").array(), wa = lies("fluid.bin").array(); List<String> namen = Files.readAllLines(Path.of(System.getProperty("daten"), "namen.txt"));
    int[] ids = namen.stream().mapToInt(n -> BlockType.getAssetMap().getIndex(n)).toArray(); int q = Fluid.getAssetMap().getIndex("Water_Source"), fa = Fluid.getAssetMap().getIndex("Water"); int[] z = new int[4]; ByteBuffer strecke = lies("strecke.bin");
    List<CompletableFuture<Ref<ChunkStore>>> alle = new ArrayList<>(); List<int[]> wo = new ArrayList<>();
    for (int cx = -8; cx < 8; cx++) for (int cz = -8; cz < 8; cz++) for (int cy = 0; cy < H / 32; cy++) { alle.add(w.getChunkStore().getChunkSectionReferenceAsync(cx, cy, cz, 4)); wo.add(new int[]{cx, cy, cz}); }
    CompletableFuture.allOf(alle.toArray(CompletableFuture[]::new)).get(200, TimeUnit.SECONDS);
    dort(() -> { Store<ChunkStore> s = w.getChunkStore().getStore();
      for (int k = 0; k < wo.size(); k++) { int[] c = wo.get(k); Ref<ChunkStore> ref = w.getChunkStore().getChunkSectionReference(c[0], c[1], c[2]); if (ref == null) { z[0] += 32768; continue; }
        BlockSection bs = s.getComponent(ref, BlockSection.getComponentType()); FluidSection fs = s.getComponent(ref, FluidSection.getComponentType());
        for (int y = 0; y < 32; y++) for (int zz = 0; zz < 32; zz++) for (int x = 0; x < 32; x++) { int i = ((c[1] * 32 + y) * N + c[2] * 32 + zz + 256) * N + c[0] * 32 + x + 256; int soll = ids[b.get(i) & 0xffff];
          if (bs.get(x, y, zz) != soll) z[0]++; else if (soll != 0 && (bs.getRotationIndex(x, y, zz) != r[i] || bs.getFiller(x, y, zz) != (f.get(i) & 0xffff))) z[1]++;
          int fl = fs == null ? 0 : fs.getFluidId(x, y, zz), ist = fl == 0 ? 0 : fl == q ? 1 : fl == fa ? 2 : 9;
          if (ist != wa[i]) { if (wa[i] == 0 && ist == 2) { z[3]++; if (strecke.get((c[2] * 32 + zz + 256) * N + c[0] * 32 + x + 256) != 0 || c[1] * 32 + y == 80 || c[1] * 32 + y == 81) p("  Rinnsal an falscher Stelle " + (c[0] * 32 + x) + " " + (c[1] * 32 + y) + " " + (c[2] * 32 + zz)); } else z[2]++; } }
      }
      return 0; });
    p(wann + ": falsche Bloecke " + z[0] + ", falsche Drehung " + z[1] + ", falsches Wasser " + z[2] + ", vom Server aufgefuelltes Uferwasser " + z[3] + " von " + (N * N * H));
  }

  String block(int x, int y, int z) throws Exception { Ref<ChunkStore> r = teil(x >> 5, y >> 5, z >> 5); return dort(() -> BlockType.getAssetMap().getAsset(w.getChunkStore().getStore().getComponent(r, BlockSection.getComponentType()).get(x & 31, y & 31, z & 31)).getId()); }

  void autoDa(String wann) throws Exception { dort(() -> { Ref<EntityStore> a = w.getEntityStore().getRefFromUUID(auto); p("Auto nach " + wann + ": " + (a == null ? "FEHLT" : "" + w.getEntityStore().getStore().getComponent(a, TransformComponent.getComponentType()).getPosition()) + ", Stelle geladen: " + (w.getChunkStore().getChunkSectionReference(-1, 2, -1) != null)); return 0; }); }

  void los() throws Exception {
    boolean zweiter = Boolean.getBoolean("zweiter");
    if (zweiter) {      // Neustart: Die Rennwelt muss noch da sein, mit dem Block, der beim ersten Lauf gebaut wurde
      w = Universe.get().getWorld(WELT); p("nach Neustart schon geladen: " + (w != null)); if (w == null) w = Universe.get().loadWorld(WELT).get(60, TimeUnit.SECONDS);
      p("eigener Block nach Neustart: " + block(0, 82, 60) + " (erwartet HB_Ziel)"); return;
    }
    for (String n : new String[]{"Fahrkarte_Rennstrecke", "HB_Asphalt", "HB_Heimreise", "Vehicle_Sportwagen"}) p("Gegenstand " + n + ": " + (Item.getAssetMap().getAsset(n) != null));
    p("Reiseziel vorhanden: " + InstancesPlugin.doesInstanceAssetExist(WELT));
    WorldConfig c = new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT, new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0, 80, "Env_Zone1_Plains", "Soil_Grass")})); World heim = Universe.get().makeWorld("heim", Path.of("heim"), c).get(20, TimeUnit.SECONDS);
    long t = System.nanoTime(); w = InstancesPlugin.get().spawnInstance(WELT, WELT, heim, new Transform(0, 90, 0)).get(60, TimeUnit.SECONDS); p("Welt geladen in ms " + (System.nanoTime() - t) / 1000000);
    Transform st = w.getWorldConfig().getSpawnProvider().getSpawnPointAsync(w, UUID.randomUUID()).get(20, TimeUnit.SECONDS); p("Startpunkt " + st.getPosition() + " Blick " + st.getDirection() + " Boden " + block(-30, 80, -14) + " darueber " + block(-30, 81, -14));
    p("zweimal reisen ergibt dieselbe Welt: " + (InstancesPlugin.get().spawnInstance(WELT, WELT, heim, new Transform(0, 90, 0)).get(60, TimeUnit.SECONDS) == w));
    vergleich("nach dem Laden"); p("ausserhalb: " + block(300, 80, 0) + " / " + block(300, 81, 0) + " / " + block(-300, 79, -400));
    w.getWorldConfig().getChunkConfig().setKeepLoadedRegion(new com.hypixel.hytale.math.shape.Box(-96, 0, -96, 64, 223, 64));
    dort(() -> { p("Auto hinstellen: " + NPCPlugin.get().spawnNPCWithSpaceValidation(w.getEntityStore().getStore(), "Sportwagen", null, new org.joml.Vector3d(-19.5, 81.5, -29.5), new Rotation3f(), (n, r, s) -> auto = s.getComponent(r, UUIDComponent.getComponentType()).getUuid(), true, false)); return 0; });
    Ref<ChunkStore> r = teil(0, 2, 1); dort(() -> { p("Block bauen: " + BlockOperations.setBlock(w.getChunkStore(), r, 0, 82, 60, BlockType.getAssetMap().getIndex("HB_Ziel"), BlockType.getAssetMap().getAsset("HB_Ziel"), 0, 0, 0)); return 0; });
    // Ohne Spieler in der Naehe legt der Server die Umgebung samt Auto schlafen. Darum hier wach halten, wie es ein Spieler taete.
    for (int k = 1; k <= 40; k++) { Thread.sleep(500);
      dort(() -> { for (int cx = -3; cx <= 1; cx++) for (int cz = -3; cz <= 1; cz++) for (int cy = 0; cy < 7; cy++) { Ref<ChunkStore> tt = w.getChunkStore().getChunkSectionReference(cx, cy, cz); if (tt != null) { ChunkSection cs = w.getChunkStore().getStore().getComponent(tt, ChunkSection.getComponentType()); cs.resetKeepAlive(); cs.resetActiveTimer(); } } return 0; });
      if (k % 10 == 0) autoDa(k / 2 + " s"); }
    Thread.sleep(20000); autoDa("20 s ohne Spieler (schlaeft, FEHLT ist richtig)"); Ref<ChunkStore> ort = teil(-1, 2, -1);
    dort(() -> { Store<ChunkStore> cs = w.getChunkStore().getStore(); cs.getComponent(ort, ChunkSection.getComponentType()).resetActiveTimer(); cs.tryRemoveComponent(ort, ChunkStore.REGISTRY.getNonTickingComponentType()); return 0; }); Thread.sleep(300); autoDa("Rueckkehr");
    vergleich("nach 20 s Laufzeit (1 Block selbst gebaut)");
    p("gespeichert " + Universe.get().removeWorldAsync(WELT).get(60, TimeUnit.SECONDS));
  }
}
