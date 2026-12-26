import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.math.vector.Transform;
import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
import com.hypixel.hytale.server.core.asset.type.environment.config.Environment;
import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.storage.provider.DefaultChunkStorageProvider;
import com.hypixel.hytale.server.core.universe.world.worldgen.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.IWorldGenProvider;
import com.hypixel.hytale.server.core.work.WorkItem;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;

/** Macht aus den Blockdaten von welt.py mit dem echten Server die Weltdateien (Ordner bauwelt/chunks). */
public class Weltbau extends JavaPlugin {
  static final int N = 256, H = 160;
  static ShortBuffer block; static IntBuffer tint; static int[] ids; static int env;

  public Weltbau(JavaPluginInit i) { super(i); }

  @Override protected void setup() {
    IWorldGenProvider.CODEC.register("HBFootballbau", Bau.class, Bau.CODEC);
    new Thread(() -> { try { Thread.sleep(6000); bauen(); } catch (Throwable t) { t.printStackTrace(); } finally { System.out.println("BAU ENDE"); Runtime.getRuntime().halt(0); } }).start();
  }

  static ByteBuffer lies(String n) throws Exception { return ByteBuffer.wrap(Files.readAllBytes(Path.of(System.getProperty("daten"), n))).order(ByteOrder.LITTLE_ENDIAN); }

  void bauen() throws Exception {
    block = lies("blocks.bin").asShortBuffer(); tint = lies("tint.bin").asIntBuffer();
    List<String> namen = Files.readAllLines(Path.of(System.getProperty("daten"), "namen.txt")); ids = new int[namen.size()];
    for (int i = 0; i < ids.length; i++) { ids[i] = BlockType.getAssetMap().getIndex(namen.get(i)); if (ids[i] < 0) throw new IllegalStateException("Block fehlt: " + namen.get(i)); }
    env = Environment.getAssetMap().getIndex("Env_Zone1_Plains"); if (env < 0) throw new IllegalStateException("Umgebung fehlt");
    WorldConfig c = new WorldConfig(); c.setWorldGenProvider(new Bau()); c.setChunkStorageProvider(new DefaultChunkStorageProvider()); c.setTicking(false); c.setSaveNewChunks(true);
    World w = Universe.get().makeWorld("bauwelt", Path.of("bauwelt"), c).get(20, TimeUnit.SECONDS);
    List<CompletableFuture<?>> f = new ArrayList<>();
    for (int cx = -N / 64; cx < N / 64; cx++) for (int cz = -N / 64; cz < N / 64; cz++) for (int cy = 0; cy < 10; cy++) f.add(w.getChunkStore().getChunkSectionReferenceAsync(cx, cy, cz, 4));
    CompletableFuture.allOf(f.toArray(CompletableFuture[]::new)).get(200, TimeUnit.SECONDS);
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
          GeneratedBlockChunk b = new GeneratedBlockChunk(index, cx, cz); var sec = GeneratedChunk.makeSections();
          int ox = cx * 32 + N / 2, oz = cz * 32 + N / 2; if (ox < 0 || oz < 0 || ox >= N || oz >= N) return WorkItem.completed(new GeneratedChunk(b, new GeneratedEntityChunk(), sec));
          for (int x = 0; x < 32; x++) for (int z = 0; z < 32; z++) {
            b.setTint(x, z, tint.get((oz + z) * N + ox + x)); b.setEnvironmentColumn(x, z, env);
            for (int y = 0; y < H; y++) { int k = block.get((y * N + oz + z) * N + ox + x) & 0xffff; if (k != 0) b.setBlock(x, y, z, ids[k], 0, 0); }
          }
          return WorkItem.completed(new GeneratedChunk(b, new GeneratedEntityChunk(), sec));
        }
      };
    }
  }
}
