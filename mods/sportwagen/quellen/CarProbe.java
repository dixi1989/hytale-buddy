import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.Universe;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.events.AllWorldsLoadedEvent;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.*;
import com.hypixel.hytale.server.core.modules.entity.component.*;
import com.hypixel.hytale.server.npc.NPCPlugin; import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.role.support.StateSupport; import com.hypixel.hytale.server.npc.systems.RoleChangeSystem;
import com.hypixel.hytale.server.core.entity.UUIDComponent; import com.hypixel.hytale.component.*; import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.server.core.asset.type.item.config.Item; import com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset;
import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prueft den Sportwagen in einer echten Testwelt: hinstellen, fallen/stehen, einsteigen (Rollenwechsel), aussteigen. */
public class CarProbe extends JavaPlugin {
  World w; UUID id; 
  public CarProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ new Thread(()->{try{Thread.sleep(7000);}catch(Exception e){} run();}).start(); }
  void p(String s){System.out.println("PROBE "+s);}
  void on(Callable<?> c)throws Exception{ CompletableFuture<Object> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); f.get(20,TimeUnit.SECONDS); }
  Ref<EntityStore> car(){ return w.getEntityStore().getRefFromUUID(id); }
  void state(String when)throws Exception{ on(()->{ Store<EntityStore> s=w.getEntityStore().getStore(); Ref<EntityStore> r=car(); if(r==null||!r.isValid()){p(when+": AUTO FEHLT");return 0;}
     NPCComponent n=s.getComponent(r,NPCComponent.getComponentType()); p(when+": rolle="+n.getRoleName()+" zustand="+StateSupport.get(r,s).getStateName()+" pos="+s.getComponent(r,TransformComponent.getComponentType()).getPosition()+" box="+s.getComponent(r,BoundingBox.getComponentType()).getBoundingBox()); return 0;}); }
  void change(String role,String st)throws Exception{ on(()->{ Store<EntityStore> s=w.getEntityStore().getStore(); Ref<EntityStore> r=car(); RoleChangeSystem.requestRoleChange(r,s.getComponent(r,NPCComponent.getComponentType()).getRole(),NPCPlugin.get().getIndex(role),false,st,null,s); return 0;}); Thread.sleep(700);}
  void run(){ try{
    Item it=Item.getAssetMap().getAsset("Vehicle_Sportwagen"); p("item="+(it!=null)+" model="+(ModelAsset.getAssetMap().getAsset("Sportwagen")!=null));
    WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c.setDeleteOnRemove(true);
    w=Universe.get().makeWorld("probe",Path.of("probeworld"),c).get(20,TimeUnit.SECONDS);
    for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    for(double y:new double[]{8,10}){ double yy=y; on(()->{ Store<EntityStore> s=w.getEntityStore().getStore();
      p("hinstellen bei y="+yy+": "+NPCPlugin.get().spawnNPCWithSpaceValidation(s,"Sportwagen",null,new org.joml.Vector3d(8.5,yy,8.5),new Rotation3f(),(n,r,st)->id=st.getComponent(r,UUIDComponent.getComponentType()).getUuid(),true,false)); return 0;}); }
    state("sofort"); Thread.sleep(2500); state("nach 2,5 s"); change("Empty_Role",null); state("eingestiegen"); change("Sportwagen","Idle"); state("ausgestiegen"); Thread.sleep(1000); state("spaeter");
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE"); Runtime.getRuntime().halt(0);} }
}
