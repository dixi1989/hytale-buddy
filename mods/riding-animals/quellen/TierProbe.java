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
import com.hypixel.hytale.server.npc.NPCPlugin; import com.hypixel.hytale.server.npc.components.NPCComponent; import com.hypixel.hytale.server.npc.interactions.NPCInteractionSimulationHandler;
import com.hypixel.hytale.server.npc.role.support.StateSupport;
import com.hypixel.hytale.component.*; import com.hypixel.hytale.math.vector.*;
import java.lang.reflect.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prüft die Reittiere in einer echten Testwelt mit einer Spieler-Attrappe: rufen, aufsteigen, reiten, springen, absteigen, vertreiben. */
public class TierProbe extends JavaPlugin {
  static final String[] ALLE={"HB_Tiger"};
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> pakete=Collections.synchronizedList(new ArrayList<>());
  public TierProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class,e->e.setWorld(w)); Thread t=new Thread(()->{try{Thread.sleep(5000);}catch(Exception e){} run();}); t.setDaemon(true); t.start(); }
  void p(String s){System.out.println("PROBE "+s);}
  <T> T on(Callable<T> c)throws Exception{ CompletableFuture<T> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); return f.get(20,TimeUnit.SECONDS); }
  Store<EntityStore> s(){return w.getEntityStore().getStore();}
  Object kanal(Object self,Method m,Object[] a){
    if(m.getName().startsWith("write")) for(Object o:a[0] instanceof Object[] x?x:new Object[]{a[0]}){ if(o instanceof PlayAnimation q) pakete.add(q.slot+":"+q.itemAnimationsId+"/"+q.animationId); if(o instanceof CachedPacket<?> q&&(q.getPacketType()==PlayAnimation.class||q.getPacketType()==MountNPC.class)) pakete.add(q.getPacketType()==MountNPC.class?"AUFSTEIGEN":"HALTUNG ENDE"); }
    if(m.getName().equals("setupAuxiliaryChannels")) { for(NetworkChannel n:NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel,ChannelConnection>)a[1]).accept(n,(ChannelConnection)self); return CompletableFuture.completedFuture(null); }
    if(m.getName().equals("setChannelHandler")) griff=(com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler)a[0];
    if(m.getName().equals("execute")) { ((Runnable)a[0]).run(); return null; }
    if(m.getName().equals("hashCode")) return 1; if(m.getName().equals("equals")) return self==a[0]; if(m.getName().equals("toString")) return "Attrappe";
    Class<?> r=m.getReturnType(); if(r==boolean.class) return true; if(r==String.class) return "attrappe"; if(r==java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1",1); return null; }
  String npcs(){ var l=new ArrayList<String>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var n=c.getComponent(i,NPCComponent.getComponentType()); var o=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); var m=c.getComponent(i,ModelComponent.getComponentType());
      l.add(n.getRoleName()+String.format("(%.1f %.1f %.1f",o.x,o.y,o.z)+" Modell "+(m==null?null:m.getModel().getModelAssetId())+")"); }}); Collections.sort(l); return l.toString(); }
  int sitz(){ return s().getComponent(spieler,Player.getComponentType()).getMountEntityId(); }
  String tempo(){ var e=s().getComponent(spieler,MovementManager.getComponentType()).getSettings(); return e.baseSpeed+" Sprung "+e.jumpForce; }
  void weg()throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) l.add(c.getReferenceTo(i));}); for(var r:l) s().removeEntity(r,RemoveReason.REMOVE); return 0;}); }
  void bewege(int nr,double z,boolean lauf,boolean sprint)throws Exception{ bewege(nr,10,z,lauf,sprint); }
  void bewege(int nr,double y,double z,boolean lauf,boolean sprint)throws Exception{ var m=new MovementStates(); m.running=lauf; m.sprinting=sprint; m.onGround=y==10; m.jumping=y>10; m.idle=!lauf&&!sprint;
    on(()->{ s().tryRemoveComponent(spieler,com.hypixel.hytale.server.core.modules.entity.teleport.PendingTeleport.getComponentType()); griff.handleMountMovement(new MountMovement(new Position(12.5,y,z),new Direction(0,0,0),m),s().getComponent(spieler,PlayerRef.getComponentType()),spieler,w,s()); return 0;}); Thread.sleep(250); }
  List<String> neu(){ synchronized(pakete){ var l=List.copyOf(pakete); pakete.clear(); return l; } }
  /** Drueckt die Benutzen-Taste, so wie es das Spiel macht: mit der Aktion, die das NPC fuer "Use" meldet. Meldet es keine Benutzbarkeit, passiert nichts. */
  void druecke(String... rollen)throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) if(List.of(rollen).contains(k.getComponent(i,com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType()).getRoleName())) l.add(k.getReferenceTo(i));});
      if(l.isEmpty()||s().getComponent(l.get(0),com.hypixel.hytale.server.core.modules.entity.component.Interactable.getComponentType())==null){ p("FEHLER, kein Hinweis zum Einsteigen: "+List.of(rollen)+" "+l.size()); return 0; } var r=l.get(0);
      var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Use,s()); c.getMetaStore().putMetaObject(com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction.TARGET_ENTITY,r);
      m.queueExecuteChain(m.initChain(InteractionType.Use,c,RootInteraction.getRootInteractionOrUnknown(s().getComponent(r,com.hypixel.hytale.server.core.modules.interaction.Interactions.getComponentType()).getInteractionId(InteractionType.Use)),false)); return 0;}); Thread.sleep(900); }
  void modus(GameMode g)throws Exception{ on(()->{ com.hypixel.hytale.server.core.entity.entities.Player.setGameMode(spieler,g,s()); return 0;}); Thread.sleep(400); }
  void run(){ try{
    WorldConfig c0=new WorldConfig(); c0.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c0.setDeleteOnRemove(true); w=Universe.get().makeWorld("probe",Path.of("probeworld"),c0).get(20,TimeUnit.SECONDS);
    for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    for(String n:ALLE) p(n+": Gegenstand "+(Item.getAssetMap().getAsset(n)!=null));
    var ch=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var fertig=Universe.get().addPlayer(ch,"en-US",new ProtocolVersion(0),new PlayerAuthentication(UUID.randomUUID(),"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(500); spieler=pr.getReference(); p("Spieler da: "+(spieler!=null&&spieler.isValid()));
    on(()->{ var mensch=com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp")); // Ersatz fuer die Spielerfigur
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch)); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,new NPCInteractionSimulationHandler()));
      s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); return 0;});
    p("zu Fuss: Tempo "+on(this::tempo));
    for(var g:new GameMode[]{GameMode.Creative,GameMode.Adventure}) for(String n:ALLE){ if(on(this::sitz)!=0) griff.handle(new Dismount(on(this::sitz))); Thread.sleep(500); on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) l.add(k.getReferenceTo(i));}); for(var r:l) s().removeEntity(r,RemoveReason.REMOVE); return 0;}); modus(g); p("---- "+n+" "+g); neu();
      on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Secondary,s()); var b=new BlockPosition(12,9,8);
        c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,b); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,b); m.queueExecuteChain(m.initChain(InteractionType.Secondary,c,RootInteraction.getRootInteractionOrUnknown("Root_"+n+"_Rufen"),false)); return 0;});
      Thread.sleep(1500); p("gerufen: "+on(this::npcs));
      druecke(n); Thread.sleep(1200);
      int nr=on(this::sitz); p("aufgestiegen: "+(nr!=0)+", Tempo "+on(this::tempo)+", gesendet "+neu());
      bewege(nr,9,true,false); p("laeuft: "+on(this::npcs)+" gesendet "+neu()); bewege(nr,10,true,false); p("laeuft weiter: gesendet "+neu()); bewege(nr,11,false,true); p("rennt: gesendet "+neu()); bewege(nr,11,false,false); p("haelt an: gesendet "+neu());
      bewege(nr,14,12,true,false); p("springt: "+on(this::npcs)); bewege(nr,10,13,false,false);
      griff.handle(new Dismount(nr)); Thread.sleep(900); p("abgestiegen: "+(on(this::sitz)==0)+", Tempo "+on(this::tempo)+", "+on(this::npcs)+" gesendet "+neu());
      druecke(n); Thread.sleep(900); p("wieder aufgestiegen: "+(on(this::sitz)!=0)+" gesendet "+neu());
      on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) l.add(k.getReferenceTo(i));});
        for(var r:l) com.hypixel.hytale.server.core.modules.entity.damage.DeathComponent.tryAddComponent(s(),r,new com.hypixel.hytale.server.core.modules.entity.damage.Damage(com.hypixel.hytale.server.core.modules.entity.damage.Damage.NULL_SOURCE,com.hypixel.hytale.server.core.modules.entity.damage.DamageCause.PHYSICAL,100)); return 0;}); Thread.sleep(6000); p("Tier unter dem Reiter vertrieben: sitzt "+(on(this::sitz)!=0)+", Tempo "+on(this::tempo)+", "+on(this::npcs)); neu();
      on(()->NPCPlugin.get().spawnNPCWithSpaceValidation(s(),n,null,new org.joml.Vector3d(12.5,10,8.5),new Rotation3f(),null,true,false)); Thread.sleep(1200);
      druecke(n); Thread.sleep(900); p("auf ein neues Tier: Tempo "+on(this::tempo)+", "+on(this::npcs)+" gesendet "+neu()); }
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE"); Runtime.getRuntime().halt(0); } }
}
