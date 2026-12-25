import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.asset.LoadAssetEvent;
import com.hypixel.hytale.assetstore.*;
import com.hypixel.hytale.server.core.schema.SchemaGenerator;
import java.nio.file.*; import java.util.*;
public class Probe extends JavaPlugin {
  public Probe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ getEventRegistry().register((short)32000, LoadAssetEvent.class, e->run()); }
  void run(){
    try{ SchemaGenerator.writeSchemas(SchemaGenerator.generateAssetSchemas(), Path.of(System.getProperty("probe.schema"))); System.out.println("PROBE schema ok"); }catch(Throwable t){ t.printStackTrace(); }
    load(Path.of("/home/user/srv/stub/Server"),new String[]{"DamageCause","ParticleSystem","ItemPlayerAnimations","ItemSoundSet","ItemQuality","SoundEvent"}); load(Path.of(System.getProperty("probe.pack"),"Server"),new String[]{"SoundEvent","ModelAsset","ProjectileConfig","Interaction","RootInteraction","Item"}); }
  void load(Path root,String[] order){
    List<AssetStore> st=new ArrayList<>(AssetRegistry.getStoreMap().values());
    for(String o:order) for(AssetStore s:st) if(s.getAssetClass().getSimpleName().equals(o)){
      Path d=root.resolve(s.getPath()); if(!Files.isDirectory(d)) {System.out.println("PROBE no dir "+d);continue;}
      try{ AssetLoadResult r=s.loadAssetsFromDirectory("HytaleBuddy:Laserblaster",d);
        System.out.println("PROBE "+o+" loaded="+r.getLoadedAssets().keySet()+" failedKeys="+r.getFailedToLoadKeys()+" failedPaths="+r.getFailedToLoadPaths());
      }catch(Throwable t){System.out.println("PROBE "+o+" EXC "+t);} }
  }
}
