import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.*;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.*;
import com.hypixel.hytale.server.core.modules.entity.component.*;
import com.hypixel.hytale.server.core.modules.entitystats.*;
import com.hypixel.hytale.server.core.modules.interaction.InteractionModule;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction; import com.hypixel.hytale.server.core.modules.interaction.interaction.config.RootInteraction;
import com.hypixel.hytale.server.core.modules.projectile.component.Projectile;
import com.hypixel.hytale.server.core.entity.*; import com.hypixel.hytale.server.core.entity.effect.*;
import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.inventory.*; import com.hypixel.hytale.server.core.auth.PlayerAuthentication;
import com.hypixel.hytale.server.core.io.ProtocolVersion; import com.hypixel.hytale.protocol.*; import com.hypixel.hytale.protocol.io.ChannelConnection;
import com.hypixel.hytale.server.npc.NPCPlugin; import com.hypixel.hytale.server.npc.components.NPCComponent;
import com.hypixel.hytale.server.npc.interactions.NPCInteractionSimulationHandler; import com.hypixel.hytale.server.npc.role.support.StateSupport;
import com.hypixel.hytale.component.*; import com.hypixel.hytale.math.vector.*;
import java.lang.reflect.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prüft die Waffen in einer echten Testwelt mit einer Spieler-Attrappe: Farbwechsel, Schaden, Regenbogen, Startpunkt der Strahlen, Wellen der Water Cannon. Aufgebaut wie MechProbe.java. */
public class WaffenProbe extends JavaPlugin {
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> nachrichten=Collections.synchronizedList(new ArrayList<>());
  public WaffenProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class,e->e.setWorld(w)); Thread t=new Thread(()->{try{Thread.sleep(5000);}catch(Exception e){} run();}); t.setDaemon(true); t.start(); }
  void p(String s){System.out.println("PROBE "+s);}
  <T> T on(Callable<T> c)throws Exception{ CompletableFuture<T> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); return f.get(20,TimeUnit.SECONDS); }
  Store<EntityStore> s(){return w.getEntityStore().getStore();}
  Object kanal(Object self,Method m,Object[] a){
    if(m.getName().startsWith("write")) for(Object o:a[0] instanceof Object[] x?x:new Object[]{a[0]}) if(o.getClass().getSimpleName().equals("ServerMessage")) nachrichten.add(text(o));
    if(m.getName().equals("setupAuxiliaryChannels")) { for(NetworkChannel n:NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel,ChannelConnection>)a[1]).accept(n,(ChannelConnection)self); return CompletableFuture.completedFuture(null); }
    if(m.getName().equals("setChannelHandler")) griff=(com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler)a[0];
    if(m.getName().equals("execute")) { ((Runnable)a[0]).run(); return null; }
    if(m.getName().equals("hashCode")) return 1; if(m.getName().equals("equals")) return self==a[0]; if(m.getName().equals("toString")) return "Attrappe";
    Class<?> r=m.getReturnType(); if(r==boolean.class) return true; if(r==String.class) return "attrappe"; if(r==java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1",1); return null; }
  String text(Object o){ try{ for(Field f:o.getClass().getFields()) if(f.getName().equals("message")){ Object m=f.get(o); return String.valueOf(m.getClass().getField("messageId").get(m)); } }catch(Exception e){return e.toString();} return "?"; }
  Ref<EntityStore> npc(String rolle,double x,double z){ Ref<EntityStore>[] r=new Ref[1]; NPCPlugin.get().spawnNPCWithSpaceValidation(s(),rolle,null,new org.joml.Vector3d(x,10,z),new Rotation3f(),(n,e,st)->r[0]=e,true,false); return r[0]; }
  float leben(Ref<EntityStore> r){ return r==null||!r.isValid()?-1:s().getComponent(r,EntityStatMap.getComponentType()).get(com.hypixel.hytale.server.core.modules.entitystats.asset.EntityStatType.getAssetMap().getIndex("Health")).get(); }
  void knopf(InteractionType t,String wurzel,BlockPosition ziel)throws Exception{ on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent());
      var c=InteractionContext.forInteraction(m,spieler,t,s()); if(ziel!=null){ c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,ziel); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,ziel); }
      m.queueExecuteChain(m.initChain(t,c,RootInteraction.getRootInteractionOrUnknown(wurzel),false)); return 0;}); }
  /** So lange haelt die Attrappe den Knopf gedrueckt (Sekunden). */
  volatile float halten=.1f;
  Object laden(Object ziel,Method m,Object[] a)throws Throwable{ if(m.getName().equals("isCharging")) return (Float)a[1]<halten; if(m.getName().equals("getChargeValue")) return a[1]; return m.invoke(ziel,a); }
  com.hypixel.hytale.server.core.modules.interaction.IInteractionSimulationHandler knopfdruck(){ var art=com.hypixel.hytale.server.core.modules.interaction.IInteractionSimulationHandler.class; var npc=new NPCInteractionSimulationHandler();
    return art.cast(Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{art},(x,m,a)->laden(npc,m,a))); }
  record Geschoss(String art,double x,double y,double z){}
  /** Drückt den Knopf so oft wie angegeben und beobachtet Geschosse, Leben und Farbe des Ziels. */
  void schiessen(String was,InteractionType t,String wurzel,double weit,int mal,int pause)throws Exception{
    Ref<EntityStore> ziel=on(()->npc("Empty_Role",8.5,8.5+weit)); Thread.sleep(600); float vor=on(()->leben(ziel)); float ich=on(()->leben(spieler));
    var alt=new HashSet<Ref<EntityStore>>(); var erste=new ArrayList<Geschoss>(); var farben=new LinkedHashSet<String>(); var leben=new ArrayList<Float>();
    for(int n=0;n<mal;n++){ knopf(t,wurzel,null); long ende=System.currentTimeMillis()+(n==mal-1?1500:pause);
      while(System.currentTimeMillis()<ende){ on(()->{ s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var pos=c.getComponent(i,TransformComponent.getComponentType()).getPosition();
          if(alt.add(c.getReferenceTo(i))) erste.add(new Geschoss(c.getComponent(i,ModelComponent.getComponentType()).getModel().getModelAssetId(),pos.x,pos.y,pos.z)); }});
          if(ziel.isValid()){ var ec=s().getComponent(ziel,EffectControllerComponent.getComponentType()); if(ec!=null) for(var e:ec.getActiveEffects().values()) farben.add(com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect.getAssetMap().getAsset(e.getEntityEffectIndex()).getId()); }
          float l=leben(ziel); if(leben.isEmpty()||leben.get(leben.size()-1)!=l) leben.add(l); return 0;}); Thread.sleep(15);} }
    p(was+": Ziel in "+weit+" Bloecken, Leben "+vor+" -> "+leben+", ich "+ich+" -> "+on(()->leben(spieler))+", "+erste.size()+" Geschosse");
    for(var g:erste) p("   "+g.art+String.format(" zuerst gesehen %.2f rechts, %.2f hoch, %.2f vorn",8.5-g.x,g.y-12,g.z-8.5)); p("   Farben am Ziel: "+farben);
    on(()->{ if(ziel.isValid()) s().removeEntity(ziel,RemoveReason.REMOVE); s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) b.tryRemoveEntity(c.getReferenceTo(i),RemoveReason.REMOVE);}); return 0;}); Thread.sleep(200); }
  void block(int x,int y,int z,String b)throws Exception{ var r=w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x,y,z,4).get(20,TimeUnit.SECONDS); on(()->com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations.setBlock(w.getChunkStore(),r,x,y,z,com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType.getAssetMap().getIndex(b),com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType.getAssetMap().getAsset(b),0,0,0)); }
  /** Water Cannon gegen eine ganze Gruppe: Wer wird getroffen, wie weit gespült, wie weit und hoch läuft jede Welle? Die Attrappe steht am Boden (Höhe 10). */
  void welle(String was,InteractionType t,String wurzel,double[][] orte)throws Exception{
    var ziele=new ArrayList<Ref<EntityStore>>(); for(double[] o:orte) ziele.add(on(()->npc("Empty_Role",8.5+o[0],8.5+o[1]))); Thread.sleep(700);
    var vor=new ArrayList<org.joml.Vector3d>(); for(var z:ziele) vor.add(on(()->new org.joml.Vector3d(s().getComponent(z,TransformComponent.getComponentType()).getPosition()))); float ich=on(()->leben(spieler));
    var bahn=new LinkedHashMap<Ref<EntityStore>,double[]>(); var namen=new HashMap<Ref<EntityStore>,String>(); var nass=new HashSet<Integer>(); double[] hoch=new double[ziele.size()]; var weg=new StringBuilder(); long[] naechste={0}; long los=System.currentTimeMillis();
    knopf(t,wurzel,null); long ende=System.currentTimeMillis()+4000;
    while(System.currentTimeMillis()<ende){ on(()->{ s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var pos=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); var r=c.getReferenceTo(i);
          namen.putIfAbsent(r,c.getComponent(i,ModelComponent.getComponentType()).getModel().getModelAssetId()); double[] a=bahn.computeIfAbsent(r,k->new double[]{8.5-pos.x,pos.z-8.5,0,99,-99}); a[2]=pos.z-8.5; a[3]=Math.min(a[3],pos.y); a[4]=Math.max(a[4],pos.y); }});
        if(weg.length()<1500&&System.currentTimeMillis()>=naechste[0]&&ziele.get(0).isValid()){ naechste[0]=System.currentTimeMillis()+200; var q=s().getComponent(ziele.get(0),TransformComponent.getComponentType()).getPosition(); weg.append(String.format(" %d:%.1f/%.1f",System.currentTimeMillis()-los,q.z-vor.get(0).z,q.y-vor.get(0).y)); }
        for(int i=0;i<ziele.size();i++){ var z=ziele.get(i); if(!z.isValid()) continue; hoch[i]=Math.max(hoch[i],s().getComponent(z,TransformComponent.getComponentType()).getPosition().y-vor.get(i).y); var ec=s().getComponent(z,EffectControllerComponent.getComponentType()); if(ec!=null&&!ec.getActiveEffects().isEmpty()) nass.add(i); } return 0;}); Thread.sleep(20); }
    p(was+": ich "+ich+" -> "+on(()->leben(spieler))); p("   Weg des ersten Gegners (ms:vorn/hoch):"+weg);
    for(var e:bahn.entrySet()){ double[] a=e.getValue(); p(String.format("   %s: %.1f rechts, von %.1f bis %.1f vorn, Hoehe %.1f bis %.1f",namen.get(e.getKey()),a[0],a[1],a[2],a[3],a[4])); }
    for(int i=0;i<ziele.size();i++){ var z=ziele.get(i); var o=vor.get(i); var n=on(()->new org.joml.Vector3d(s().getComponent(z,TransformComponent.getComponentType()).getPosition()));
      p(String.format("   Gegner %.1f rechts %.1f vorn: Leben %.0f, gespuelt %.1f nach vorn, %.1f zur Seite, %.1f hoch, nass %b",-orte[i][0],orte[i][1],on(()->leben(z)),n.z-o.z,n.x-o.x,hoch[i],nass.contains(i))); }
    on(()->{ for(var z:ziele) if(z.isValid()) s().removeEntity(z,RemoveReason.REMOVE); int[] rest={0}; s().forEachChunk(Projectile.getComponentType(),(c,b)->{rest[0]+=c.size();}); p("   uebrige Wellen: "+rest[0]); return 0;}); Thread.sleep(300); }
  void run(){ try{
    WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c.setDeleteOnRemove(true);
    w=Universe.get().makeWorld("probe",Path.of("probeworld"),c).get(20,TimeUnit.SECONDS);
    for(int x=-1;x<=1;x++)for(int z=-1;z<=2;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    var ch=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var fertig=Universe.get().addPlayer(ch,"de-DE",new ProtocolVersion(0),new PlayerAuthentication(UUID.randomUUID(),"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(500); spieler=pr.getReference(); p("Spieler da: "+(spieler!=null&&spieler.isValid()));
    on(()->{ var mensch=com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp")); // Ersatz fuer die Spielerfigur
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch)); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,knopfdruck()));
      s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,12,8.5)); s().putComponent(spieler,HeadRotation.getComponentType(),new HeadRotation(new Rotation3f(0,(float)Math.PI,0))); return 0;});
    // Beim echten Spieler zaehlt das Spiel selbst mit, welche Farbe dran ist. Die Attrappe braucht dafuer den Zaehler schon vor dem ersten Schuss.
    on(()->{ s().ensureComponent(spieler,com.hypixel.hytale.server.core.modules.interaction.interaction.config.client.ChainingInteraction.Data.getComponentType()); return 0;});
    var P=InteractionType.Primary; var S=InteractionType.Secondary;
    if(System.getenv("NUR_WASSER")==null){
    schiessen("Laser Blaster links",P,"Root_Laserblaster_Schiessen",15,1,0);
    schiessen("Laser Blaster links ganz nah",P,"Root_Laserblaster_Schiessen",1.2,1,0);
    schiessen("Laser Blaster rechts",S,"Root_Laserblaster_Super",15,1,0);
    schiessen("Rainbow Laser links, 9 Schuesse",P,"Root_RainbowLaser_Shoot",40,9,220);
    schiessen("Rainbow Laser links ganz nah",P,"Root_RainbowLaser_Shoot",1.2,1,0);
    schiessen("Rainbow Laser rechts",S,"Root_RainbowLaser_Rainbow",12,1,0); Thread.sleep(3000);
    schiessen("Rainbow Laser rechts nah",S,"Root_RainbowLaser_Rainbow",3,1,0);
    }
    // Water Cannon: Augen 1,6 ueber dem Boden, wie beim echten Spieler
    on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,11.6,8.5)); return 0;}); Thread.sleep(300);
    double[][] gruppe={{0,6},{-1,6},{1,6},{-2.5,7},{2.5,7},{0,8},{0,10},{1.2,12},{-1.2,12},{6,8},{0,-4}};
    welle("Water Cannon links",P,"Root_WaterCannon_Shoot",gruppe); welle("Water Cannon links ganz nah",P,"Root_WaterCannon_Shoot",new double[][]{{0,1}});
    welle("Water Cannon rechts",S,"Root_WaterCannon_Giant",gruppe); welle("Water Cannon rechts ganz nah",S,"Root_WaterCannon_Giant",new double[][]{{0,1}});
    // Gelaende: rechts eine 2 hohe Stufe, links eine 4 hohe Wand, in der Mitte eine Grube
    for(int z=16;z<22;z++) for(int y=10;y<12;y++) for(int x=5;x<8;x++) block(x,y,z,"Teststein"); for(int y=10;y<14;y++) for(int x=10;x<13;x++) block(x,y,16,"Teststein");
    for(int z=18;z<21;z++) for(int y=7;y<10;y++) block(8,y,z,"Empty"); Thread.sleep(500);
    welle("Water Cannon rechts im Gelaende",S,"Root_WaterCannon_Giant",new double[][]{{0,4}});
    welle("Water Cannon links im Gelaende",P,"Root_WaterCannon_Shoot",new double[][]{{0,4}});
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE"); Runtime.getRuntime().halt(0);} }
}
