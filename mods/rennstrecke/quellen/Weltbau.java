import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Holder;
import com.hypixel.hytale.math.vector.Transform;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.environment.config.Environment;
import com.hypixel.hytale.server.core.asset.type.fluid.Fluid;
import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.work.WorkItem;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.chunk.section.FluidSection;
import com.hypixel.hytale.server.core.universe.world.storage.ChunkStore;
import com.hypixel.hytale.server.core.universe.world.storage.provider.DefaultChunkStorageProvider;
import com.hypixel.hytale.server.core.universe.world.worldgen.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.IWorldGenProvider;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Macht aus den Blockdaten von welt.py mit dem echten Server die Weltdateien (Ordner bauwelt/chunks). */
public class Weltbau extends JavaPlugin {
  static final int N = 512, H = 224;
  static ShortBuffer block, fill; static byte[] rot, fluid; static IntBuffer tint; static int[] ids; static int quelle, fall, env;

  public Weltbau(JavaPluginInit i) { super(i); }

  @Override protected void setup() {
    IWorldGenProvider.CODEC.register("HBWeltbau", Bau.class, Bau.CODEC);
    new Thread(() -> { try { Thread.sleep(6000); bauen(); } catch (Throwable t) { t.printStackTrace(); } finally { System.out.println("BAU ENDE"); Runtime.getRuntime().halt(0); } }).start();
  }

  static ByteBuffer lies(String n) throws Exception { return ByteBuffer.wrap(Files.readAllBytes(Path.of(System.getProperty("daten"), n))).order(ByteOrder.LITTLE_ENDIAN); }

  void bauen() throws Exception {
    block = lies("blocks.bin").asShortBuffer(); fill = lies("fill.bin").asShortBuffer(); rot = lies("rot.bin").array(); fluid = lies("fluid.bin").array(); tint = lies("tint.bin").asIntBuffer();
    List<String> namen = Files.readAllLines(Path.of(System.getProperty("daten"), "namen.txt")); ids = new int[namen.size()];
    for (int i = 0; i < ids.length; i++) { ids[i] = BlockType.getAssetMap().getIndex(namen.get(i)); if (ids[i] < 0) throw new IllegalStateException("Block fehlt: " + namen.get(i)); }
    quelle = Fluid.getAssetMap().getIndex("Water_Source"); fall = Fluid.getAssetMap().getIndex("Water"); env = Environment.getAssetMap().getIndex("Env_Zone1_Plains");
    if (quelle < 0 || fall < 0 || env < 0) throw new IllegalStateException("Wasser oder Umgebung fehlt");
    WorldConfig c = new WorldConfig(); c.setWorldGenProvider(new Bau()); c.setChunkStorageProvider(new DefaultChunkStorageProvider()); c.setTicking(false); c.setSaveNewChunks(true); c.setDisabledFluidTickers(java.util.Set.of("Fluid=Water"));
    World w = Universe.get().makeWorld("bauwelt", Path.of("bauwelt"), c).get(20, TimeUnit.SECONDS);
    List<CompletableFuture<?>> f = new ArrayList<>();
    for (int cx = -N / 64; cx < N / 64; cx++) for (int cz = -N / 64; cz < N / 64; cz++) for (int cy = 0; cy < 10; cy++) f.add(w.getChunkStore().getChunkSectionReferenceAsync(cx, cy, cz, 4));
    CompletableFuture.allOf(f.toArray(CompletableFuture[]::new)).get(240, TimeUnit.SECONDS);
    System.out.println("BAU geladen " + f.size()); Thread.sleep(3000);
    System.out.println("BAU gespeichert " + Universe.get().removeWorldAsync("bauwelt").get(120, TimeUnit.SECONDS));
  }

  public static class Bau implements IWorldGenProvider {
    public static final BuilderCodec<Bau> CODEC = BuilderCodec.builder(Bau.class, Bau::new).build();
    @Override public IWorldGen getGenerator() {
      return new IWorldGen() {
        @Override public WorldGenTimingsCollector getTimings() { return null; }
        @Override public Transform[] getSpawnPoints(int s) { return new Transform[]{new Transform(0, 90, 0)}; }
        @Override public WorkItem<GeneratedChunk> generate(int seed, long index, int cx, int cz) {
          GeneratedBlockChunk b = new GeneratedBlockChunk(index, cx, cz); Holder<ChunkStore>[] sec = GeneratedChunk.makeSections(); FluidSection[] fl = new FluidSection[10];
          int ox = cx * 32 + N / 2, oz = cz * 32 + N / 2; if (ox < 0 || oz < 0 || ox >= N || oz >= N) return WorkItem.completed(new GeneratedChunk(b, new GeneratedEntityChunk(), sec));
          for (int x = 0; x < 32; x++) for (int z = 0; z < 32; z++) {
            b.setTint(x, z, tint.get((oz + z) * N + ox + x)); b.setEnvironmentColumn(x, z, env);
            for (int y = 0; y < H; y++) {
              int i = (y * N + oz + z) * N + ox + x, k = block.get(i) & 0xffff;
              if (k != 0) b.setBlock(x, y, z, ids[k], rot[i], fill.get(i) & 0xffff);
              if (fluid[i] != 0) { int s = y >> 5; if (fl[s] == null) sec[s].putComponent(FluidSection.getComponentType(), fl[s] = new FluidSection()); fl[s].setFluid(x, y & 31, z, fluid[i] == 1 ? quelle : fall, (byte) (fluid[i] == 1 ? 1 : 8)); }
            }
          }
          return WorkItem.completed(new GeneratedChunk(b, new GeneratedEntityChunk(), sec));
        }
      };
    }
  }
}
