import com.hypixel.hytale.server.core.HytaleServer;
import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.*;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.*;
import com.hypixel.hytale.server.core.modules.entity.component.*;
import com.hypixel.hytale.server.core.entity.entities.Player; import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager;
import com.hypixel.hytale.server.core.asset.type.item.config.Item; import com.hypixel.hytale.server.core.asset.type.itemanimation.config.ItemPlayerAnimations;
import com.hypixel.hytale.server.core.modules.interaction.*; import com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction; import com.hypixel.hytale.server.core.modules.interaction.interaction.config.RootInteraction; import com.hypixel.hytale.server.core.entity.*;
import com.hypixel.hytale.server.core.auth.PlayerAuthentication;
import com.hypixel.hytale.server.core.io.ProtocolVersion; import com.hypixel.hytale.protocol.*; import com.hypixel.hytale.protocol.io.ChannelConnection;
import com.hypixel.hytale.protocol.packets.entities.*; import com.hypixel.hytale.protocol.packets.interaction.*;
import com.hypixel.hytale.server.core.modules.projectile.component.Projectile; import com.hypixel.hytale.server.core.modules.entitystats.EntityStatMap; import com.hypixel.hytale.server.core.modules.entitystats.asset.DefaultEntityStatTypes; import com.hypixel.hytale.server.core.entity.knockback.KnockbackComponent; import com.hypixel.hytale.protocol.packets.player.ClientInputAction;
import com.hypixel.hytale.server.npc.NPCPlugin; import com.hypixel.hytale.server.npc.components.NPCComponent; import com.hypixel.hytale.server.npc.interactions.NPCInteractionSimulationHandler;
import com.hypixel.hytale.server.npc.role.support.StateSupport;
import com.hypixel.hytale.component.*; import com.hypixel.hytale.math.vector.*;
import java.lang.reflect.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prüft alle Fahrzeuge in einer echten Testwelt mit einer Spieler-Attrappe: hinstellen, einsteigen, fahren, Haltung, Raketen, aussteigen.
 *  -Dfahrzeuge=RocketCar prüft nur dieses. -Dmodus=alt legt mit den alten Mods eine Welt mit geparkten Fahrzeugen an, -Dmodus=neu öffnet sie mit der neuen Mod. */
public class FahrzeugProbe extends JavaPlugin {
  static final String[] ALLE=System.getProperty("fahrzeuge","Sportwagen,Traktor,Motorcycle,EScooter,RocketCar").split(","); static final String MODUS=System.getProperty("modus","");
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> hinweise=Collections.synchronizedList(new ArrayList<>()); final List<String> pakete=Collections.synchronizedList(new ArrayList<>());
  public FahrzeugProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class,e->e.setWorld(w)); Thread t=new Thread(()->{try{Thread.sleep(5000);}catch(Exception e){} run();}); t.setDaemon(true); t.start(); }
  void p(String s){System.out.println("PROBE "+s);}
  <T> T on(Callable<T> c)throws Exception{ CompletableFuture<T> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); return f.get(20,TimeUnit.SECONDS); }
  Store<EntityStore> s(){return w.getEntityStore().getStore();}
  Object kanal(Object self,Method m,Object[] a){
    if(m.getName().startsWith("write")) for(Object o:a[0] instanceof Object[] x?x:new Object[]{a[0]}){ if(o instanceof EntityUpdates q&&q.updates!=null) for(var u:q.updates) if(u.updates!=null) for(var k:u.updates){ if(k instanceof InteractableUpdate i) hinweise.add(u.networkId+" F-Hinweis "+i.interactionHint); if(k instanceof InteractionsUpdate i) hinweise.add(u.networkId+" F "+(i.interactions==null?null:i.interactions.get(InteractionType.Use))+" "+i.interactionHint); }
      if(o instanceof PlayAnimation q) pakete.add(q.slot+":"+q.itemAnimationsId+"/"+q.animationId); if(o instanceof CachedPacket<?> q&&(q.getPacketType()==PlayAnimation.class||q.getPacketType()==MountNPC.class)) pakete.add(q.getPacketType()==MountNPC.class?"AUFSTEIGEN":"HALTUNG ENDE"); }
    if(m.getName().equals("setupAuxiliaryChannels")) { for(NetworkChannel n:NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel,ChannelConnection>)a[1]).accept(n,(ChannelConnection)self); return CompletableFuture.completedFuture(null); }
    if(m.getName().equals("setChannelHandler")) griff=(com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler)a[0];
    if(m.getName().equals("execute")) { ((Runnable)a[0]).run(); return null; }
    if(m.getName().equals("hashCode")) return 1; if(m.getName().equals("equals")) return self==a[0]; if(m.getName().equals("toString")) return "Attrappe";
    Class<?> r=m.getReturnType(); if(r==boolean.class) return true; if(r==String.class) return "attrappe"; if(r==java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1",1); return null; }
  String npcs(){ var l=new ArrayList<String>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var n=c.getComponent(i,NPCComponent.getComponentType()); var o=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); var m=c.getComponent(i,ModelComponent.getComponentType());
      l.add(n.getRoleName()+String.format("(%.1f %.1f %.1f",o.x,o.y,o.z)+" Modell "+(m==null?null:m.getModel().getModelAssetId())+")"); }}); Collections.sort(l); return l.toString(); }
  int sitz(){ return s().getComponent(spieler,Player.getComponentType()).getMountEntityId(); }
  float tempo(){ return s().getComponent(spieler,MovementManager.getComponentType()).getSettings().baseSpeed; }
  void weg()throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) l.add(c.getReferenceTo(i));}); for(var r:l) s().removeEntity(r,RemoveReason.REMOVE); return 0;}); }
  void taste(InputActionTrigger t){ var a=new ClientInputAction(); a.actionId="HytaleBuddy_RocketCar_Fire"; a.trigger=t; griff.handle(a); }
  void stelle(double x,double z,float yaw)throws Exception{ var m=new MovementStates(); m.onGround=true; on(()->{ s().tryRemoveComponent(spieler,com.hypixel.hytale.server.core.modules.entity.teleport.PendingTeleport.getComponentType());
    s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(x,10.8,z));
    griff.handleMountMovement(new MountMovement(new Position(x,10,z),new Direction(yaw,0,0),m),s().getComponent(spieler,PlayerRef.getComponentType()),spieler,w,s()); return 0;}); Thread.sleep(150); }
  void block(int x,int y,int z,String art){ var teil=w.getChunkStore().getChunkSectionReferenceAtBlock(x,y,z); var arten=com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType.getAssetMap(); int nr=arten.getIndex(art);
    com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations.setBlock(w.getChunkStore(),teil,x,y,z,nr,arten.getAsset(nr),0,0,0); }
  float leben(Ref<EntityStore> r){ return r.isValid()&&s().getComponent(r,EntityStatMap.getComponentType())!=null?s().getComponent(r,EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get():-1; }
  /** Sammelt ms Millisekunden lang alle Raketen: Startort, Richtung und Zahl. */
  String raketen(int ms)throws Exception{ var erst=new LinkedHashMap<Ref<EntityStore>,org.joml.Vector3d>(); var letzt=new HashMap<Ref<EntityStore>,org.joml.Vector3d>(); long e=System.currentTimeMillis()+ms;
    while(System.currentTimeMillis()<e){ on(()->{ s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var o=new org.joml.Vector3d(c.getComponent(i,TransformComponent.getComponentType()).getPosition()); erst.putIfAbsent(c.getReferenceTo(i),o); letzt.put(c.getReferenceTo(i),o); }}); return 0;}); Thread.sleep(12); }
    var t=new StringBuilder(erst.size()+" Raketen"); erst.forEach((r,a)->{ var z=letzt.get(r); t.append(String.format(" [%.1f %.1f %.1f nach %.1f %.1f %.1f]",a.x,a.y,a.z,z.x,z.y,z.z)); }); return t.toString(); }
  void raketentest()throws Exception{
    var auto=on(()->s().getExternalData().getRefFromNetworkId(sitz()));
    for(int i=0;i<4;i++){ float yaw=(float)(i*Math.PI/2); stelle(8.5,8.5,yaw); taste(InputActionTrigger.Started); taste(InputActionTrigger.Completed); p("Rakete, Kurs "+i*90+" Grad: "+on(()->PhysicsRichtung(yaw))+" "+raketen(500)); Thread.sleep(200); }
    stelle(8.5,8.5,0); on(()->{ s().getComponent(spieler,HeadRotation.getComponentType()).setRotation(new Rotation3f((float)Math.toRadians(30),0,0)); return 0;}); taste(InputActionTrigger.Started); taste(InputActionTrigger.Completed); p("Blick 30 Grad hoch: "+raketen(350)); Thread.sleep(300);
    on(()->{ s().getComponent(spieler,HeadRotation.getComponentType()).setRotation(new Rotation3f((float)Math.toRadians(-30),0,0)); return 0;}); taste(InputActionTrigger.Started); p("Blick nach unten, Taste 2 s gehalten: "+raketen(2000)); taste(InputActionTrigger.Completed); Thread.sleep(300); p("losgelassen: "+raketen(700)); Thread.sleep(4500);
    // Ziel: ein Traktor zehn Blöcke voraus, Kurs 0
    float vorher=on(()->leben(spieler)),autoVorher=on(()->leben(auto));
    on(()->NPCPlugin.get().spawnNPCWithSpaceValidation(s(),"Traktor",null,new org.joml.Vector3d(8.5,10,-3.5),new Rotation3f(),null,true,false)); Thread.sleep(700);
    var ziel=on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) if("Traktor".equals(c.getComponent(i,NPCComponent.getComponentType()).getRoleName())) l.add(c.getReferenceTo(i));}); return l.get(0);});
    p("Ziel vorher "+on(()->leben(ziel))); taste(InputActionTrigger.Started); taste(InputActionTrigger.Completed); Thread.sleep(700); p("Ziel nach einer Rakete "+on(()->leben(ziel))+", danach "+on(this::npcs));
    // Wand direkt vor dem Auto
    for(double weit:new double[]{6.5,5.5,4.5}){ on(()->{ for(int x=5;x<13;x++)for(int y=10;y<14;y++) block(x,y,(int)Math.floor(weit),"Teststein"); return 0;}); Thread.sleep(200); taste(InputActionTrigger.Started); taste(InputActionTrigger.Completed); p("Wand "+(8.5-weit-.5)+" Bloecke vor der Mitte: "+raketen(600)+" Stoss "+on(()->s().getComponent(spieler,KnockbackComponent.getComponentType())!=null)+"/"+on(()->s().getComponent(auto,KnockbackComponent.getComponentType())!=null)+" Ort "+on(this::npcs));
      on(()->{ for(int x=5;x<13;x++)for(int y=10;y<14;y++) block(x,y,(int)Math.floor(weit),"Empty"); return 0;}); }
    p("Fahrer heil: "+vorher+" -> "+on(()->leben(spieler))+", Auto "+autoVorher+" -> "+on(()->leben(auto))); on(()->{ if(ziel.isValid()) s().removeEntity(ziel,RemoveReason.REMOVE); return 0;}); }
  static String PhysicsRichtung(float yaw){ var v=com.hypixel.hytale.server.core.modules.physics.util.PhysicsMath.vectorFromAngles(yaw,0,new org.joml.Vector3d()); return String.format("vorne ist (%.0f %.0f)",v.x,v.z); }
  /** Drueckt F auf dem ersten Fahrzeug, so wie es das Spiel macht: mit der Aktion, die das Fahrzeug fuer "Use" meldet. Meldet es keine Benutzbarkeit, passiert nichts. */
  void einsteigen()throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) l.add(k.getReferenceTo(i));}); var r=l.get(0);
      if(s().getComponent(r,Interactable.getComponentType())==null){ p("FEHLER, kein Hinweis zum Einsteigen"); return 0; }
      var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Use,s()); c.getMetaStore().putMetaObject(Interaction.TARGET_ENTITY,r);
      m.queueExecuteChain(m.initChain(InteractionType.Use,c,RootInteraction.getRootInteractionOrUnknown(s().getComponent(r,com.hypixel.hytale.server.core.modules.interaction.Interactions.getComponentType()).getInteractionId(InteractionType.Use)),false)); return 0;}); Thread.sleep(1200); }
  void modus(GameMode g)throws Exception{ on(()->{ Player.setGameMode(spieler,g,s()); return 0;}); Thread.sleep(400); }
  void bewege(int nr,double z,boolean lauf,boolean sprint)throws Exception{ var m=new MovementStates(); m.running=lauf; m.sprinting=sprint; m.onGround=true; m.idle=!lauf&&!sprint;
    on(()->{ s().tryRemoveComponent(spieler,com.hypixel.hytale.server.core.modules.entity.teleport.PendingTeleport.getComponentType()); griff.handleMountMovement(new MountMovement(new Position(12.5,10,z),new Direction(0,0,0),m),s().getComponent(spieler,PlayerRef.getComponentType()),spieler,w,s()); return 0;}); Thread.sleep(250); }
  List<String> neu(){ synchronized(pakete){ var l=List.copyOf(pakete); pakete.clear(); return l; } }
  void run(){ try{
    boolean lager=!MODUS.isEmpty(); Path ort=Path.of(lager?"universe/worlds/altwelt":"probeworld");
    if(MODUS.equals("neu")){ w=Universe.get().getWorld("altwelt"); if(w==null) w=Universe.get().loadWorld("altwelt").get(20,TimeUnit.SECONDS); }
    else { WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c.setDeleteOnRemove(!lager); w=Universe.get().makeWorld(lager?"altwelt":"probe",ort,c).get(20,TimeUnit.SECONDS); }
    for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    if(MODUS.equals("alt")){ for(int i=0;i<2;i++){ int n=i; on(()->NPCPlugin.get().spawnNPCWithSpaceValidation(s(),ALLE[n],null,new org.joml.Vector3d(4.5+n*8,10,8.5),new Rotation3f(),null,true,false)); }
      Thread.sleep(2000); p("alte Welt: "+on(this::npcs)); HytaleServer.get().shutdownServer(); return; }
    if(MODUS.equals("neu")){ Thread.sleep(2000); p("alte Welt mit neuer Mod: "+on(this::npcs)); return; }
    for(String n:ALLE) p(n+": Gegenstand "+(Item.getAssetMap().getAsset("Vehicle_"+n)!=null)); p("Haltungen: "+new TreeSet<>(ItemPlayerAnimations.getAssetMap().getAsset("HytaleBuddy_Fahrer").getAnimations().keySet()));
    var ch=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var fertig=Universe.get().addPlayer(ch,"en-US",new ProtocolVersion(0),new PlayerAuthentication(UUID.randomUUID(),"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(500); spieler=pr.getReference(); p("Spieler da: "+(spieler!=null&&spieler.isValid()));
    on(()->{ var mensch=com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp")); // Ersatz fuer die Spielerfigur
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch)); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,new NPCInteractionSimulationHandler()));
      s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); return 0;});
    p("zu Fuss: Tempo "+on(this::tempo));
    for(var g:new GameMode[]{GameMode.Adventure,GameMode.Creative}) for(String n:ALLE){ modus(g); p("---- "+n+" "+g); neu(); hinweise.clear();
      on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Secondary,s()); var b=new BlockPosition(12,9,8);
        c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,b); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,b); m.queueExecuteChain(m.initChain(InteractionType.Secondary,c,RootInteraction.getRootInteractionOrUnknown("Root_"+n+"_Hinstellen"),false)); return 0;});
      Thread.sleep(1500); p("hingestellt: "+on(this::npcs));
      p("Hinweise "+hinweise); hinweise.clear(); einsteigen();
      int nr=on(this::sitz); p("aufgestiegen: "+(nr!=0)+", Tempo "+on(this::tempo)+", gesendet "+neu());
      bewege(nr,9,true,false); p("faehrt: "+on(this::npcs)+" gesendet "+neu()); bewege(nr,10,true,false); p("faehrt weiter: gesendet "+neu()); bewege(nr,11,false,true); p("Vollgas: gesendet "+neu()); bewege(nr,11,false,false); p("haelt an: gesendet "+neu());
      if(n.equals("RocketCar")){ if(g==GameMode.Adventure) raketentest(); } else { taste(InputActionTrigger.Started); String r=raketen(300); taste(InputActionTrigger.Completed); if(!r.startsWith("0")) p("FEHLER, feuert auch: "+r); }
      griff.handle(new Dismount(nr)); Thread.sleep(900); p("abgestiegen: "+(on(this::sitz)==0)+", Tempo "+on(this::tempo)+", "+on(this::npcs)+" gesendet "+neu());
      einsteigen(); p("wieder aufgestiegen: "+(on(this::sitz)!=0)+" gesendet "+neu());
      weg(); Thread.sleep(500); p("Fahrzeug unter dem Fahrer kaputt: sitzt "+(on(this::sitz)!=0)+", Tempo "+on(this::tempo)+" gesendet "+neu()); }
  }catch(Throwable t){t.printStackTrace();} finally{ if(!MODUS.equals("alt")){ p("ENDE"); Runtime.getRuntime().halt(0);} } }
}
