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
/** Prüft die Waffen in einer echten Testwelt mit einer Spieler-Attrappe: Farbwechsel, Schaden, Regenbogen, Startpunkt der Strahlen. Aufgebaut wie MechProbe.java. */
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
    schiessen("Laser Blaster links",P,"Root_Laserblaster_Schiessen",15,1,0);
    schiessen("Laser Blaster links ganz nah",P,"Root_Laserblaster_Schiessen",1.2,1,0);
    schiessen("Laser Blaster rechts",S,"Root_Laserblaster_Super",15,1,0);
    schiessen("Rainbow Laser links, 9 Schuesse",P,"Root_RainbowLaser_Shoot",40,9,220);
    schiessen("Rainbow Laser links ganz nah",P,"Root_RainbowLaser_Shoot",1.2,1,0);
    schiessen("Rainbow Laser rechts",S,"Root_RainbowLaser_Rainbow",12,1,0); Thread.sleep(3000);
    schiessen("Rainbow Laser rechts nah",S,"Root_RainbowLaser_Rainbow",3,1,0);
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE"); Runtime.getRuntime().halt(0);} }
}
