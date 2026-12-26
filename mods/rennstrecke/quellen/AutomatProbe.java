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
import com.hypixel.hytale.protocol.packets.interface_.*; import com.hypixel.hytale.server.core.entity.entities.Player;
import com.hypixel.hytale.server.core.modules.entity.item.ItemComponent; import com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType;
/**
 * Prüft den Fahrzeug-Automaten in der Rennwelt mit einer Spieler-Attrappe. -Dlauf=
 * alt: mit der veröffentlichten Version 1.0.1 eine Rennwelt anlegen und etwas bauen; neu: dieselbe Welt mit der neuen Version öffnen;
 * leer: neue Welt ohne Fahrzeug-Mods, der erste Platz ist zugebaut.
 */
public class AutomatProbe extends JavaPlugin {
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<CustomPage> seiten=Collections.synchronizedList(new ArrayList<>());
  public AutomatProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ com.hypixel.hytale.server.core.io.adapter.PacketAdapters.registerOutbound((com.hypixel.hytale.server.core.io.adapter.PacketWatcher)(h,p)->{ if(p instanceof CustomPage c) seiten.add(c); }); getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class,e->e.setWorld(w)); Thread t=new Thread(()->{try{Thread.sleep(5000);}catch(Exception e){} run();}); t.setDaemon(true); t.start(); }
  void p(String s){System.out.println("PROBE "+s);}
  <T> T on(Callable<T> c)throws Exception{ CompletableFuture<T> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); return f.get(20,TimeUnit.SECONDS); }
  Store<EntityStore> s(){return w.getEntityStore().getStore();}
  Object kanal(Object self,Method m,Object[] a){

    if(m.getName().equals("setupAuxiliaryChannels")) { for(NetworkChannel n:NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel,ChannelConnection>)a[1]).accept(n,(ChannelConnection)self); return CompletableFuture.completedFuture(null); }
    if(m.getName().equals("setChannelHandler")) griff=(com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler)a[0];
    if(m.getName().equals("execute")) { ((Runnable)a[0]).run(); return null; }
    if(m.getName().equals("hashCode")) return 1; if(m.getName().equals("equals")) return self==a[0]; if(m.getName().equals("toString")) return "Attrappe";
    Class<?> r=m.getReturnType(); if(r==boolean.class) return true; if(r==String.class) return "attrappe"; if(r==java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1",1); return null; }

  /** Bestätigt wie das echte Spiel den Empfang und gibt die zuletzt gesendete Seite zurück. */
  CustomPage empfangen()throws Exception{ Thread.sleep(400); var l=new ArrayList<>(seiten); seiten.clear(); for(var x:l) on(()->{ereignis(CustomPageEventType.Acknowledge,null);return 0;}); return l.isEmpty()?null:l.getLast(); }
  void ereignis(CustomPageEventType t,String d){ s().getComponent(spieler,Player.getComponentType()).getPageManager().handleLegacyCustomPageEvent(spieler,s(),new CustomPageEvent(t,d)); }
  CustomPage klick(String nr)throws Exception{ on(()->{ereignis(CustomPageEventType.Data,"{\"Nummer\":\""+nr+"\"}");return 0;}); return empfangen(); }
  String zeige(CustomPage p){ if(p==null) return "keine Antwort"; var b=new StringBuilder(); for(var c:p.commands) if(c.selector!=null&&(c.selector.contains("ItemId")||c.selector.contains("Meldung"))) b.append(" ; ").append(c.selector).append(" = ").append(c.data); return "Klickflaechen="+p.eventBindings.length+b; }
  String gegenstaende(){ var l=new ArrayList<String>(); s().forEachChunk(ItemComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var st=c.getComponent(i,ItemComponent.getComponentType()).getItemStack(); var o=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); l.add(st.getQuantity()+"x"+st.getItemId()+String.format("(%.1f %.1f %.1f)",o.x,o.y,o.z)); }}); return l.toString(); }
  String tasche(){ var r=new TreeMap<String,Integer>(); InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST).forEach((i,st)->{ if(!ItemStack.isEmpty(st)) r.merge(st.getItemId(),st.getQuantity(),Integer::sum); }); return r.toString(); }
  static final String WELT="HytaleBuddy_Rennstrecke"; static final int[][] PLAETZE={{-27,81,-16},{-27,81,-14},{-32,81,-11},{-27,81,-11}};
  String block(int x,int y,int z)throws Exception{ var r=w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x,y,z,4).get(20,TimeUnit.SECONDS); return on(()->BlockType.getAssetMap().getAsset(w.getChunkStore().getStore().getComponent(r,com.hypixel.hytale.server.core.universe.world.chunk.section.BlockSection.getComponentType()).get(x&31,y&31,z&31)).getId()); }
  void setze(int x,int y,int z,String b)throws Exception{ var r=w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x,y,z,4).get(20,TimeUnit.SECONDS); on(()->com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations.setBlock(w.getChunkStore(),r,x,y,z,BlockType.getAssetMap().getIndex(b),BlockType.getAssetMap().getAsset(b),0,0,0)); }
  String plaetze()throws Exception{ var b=new StringBuilder(); for(int[] o:PLAETZE) b.append(block(o[0],o[1],o[2])).append(' '); return b.toString(); }
  void run(){ String lauf=System.getProperty("lauf"); try{
    if(lauf.equals("neu")) w=Universe.get().loadWorld(WELT).get(60,TimeUnit.SECONDS);
    else { WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,80,"Env_Zone1_Plains","Soil_Grass")}));
      World heim=Universe.get().makeWorld("heim",Path.of("heim"),c).get(20,TimeUnit.SECONDS); w=com.hypixel.hytale.builtin.instances.InstancesPlugin.get().spawnInstance(WELT,WELT,heim,new com.hypixel.hytale.math.vector.Transform(0,90,0)).get(60,TimeUnit.SECONDS); }
    if(lauf.equals("alt")){ setze(5,82,-14,"HB_Ziel"); p("alte Welt angelegt, Plaetze: "+plaetze()+"gespeichert "+Universe.get().removeWorldAsync(WELT).get(60,TimeUnit.SECONDS)); return; }
    if(lauf.equals("neu")) p("selbst gebauter Block ist noch da: "+block(5,82,-14)); else setze(-27,81,-16,"HB_Ziel");
    p("ohne Spieler: "+plaetze());
    var ch=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var fertig=Universe.get().addPlayer(ch,"de-DE",new ProtocolVersion(0),new PlayerAuthentication(UUID.randomUUID(),"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(2500); spieler=pr.getReference(); p("Spieler da: "+(spieler!=null&&spieler.isValid())+" bei "+on(()->s().getComponent(spieler,TransformComponent.getComponentType()).getPosition()));
    p("mit Spieler: "+plaetze()); int[] o=null; for(int[] q:PLAETZE) if(block(q[0],q[1],q[2]).equals("HB_VehicleStation")) o=q;
    on(()->{ var mensch=com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp")); // Ersatz fuer die Spielerfigur
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch)); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,new NPCInteractionSimulationHandler())); return 0;});
    var ziel=new BlockPosition(o[0],o[1],o[2]); String wurzel=BlockType.getAssetMap().getAsset("HB_VehicleStation").getInteractions().get(InteractionType.Use); seiten.clear();
    on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var k=InteractionContext.forInteraction(m,spieler,InteractionType.Use,s());
      k.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,ziel); k.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,ziel); m.queueExecuteChain(m.initChain(InteractionType.Use,k,RootInteraction.getRootInteractionOrUnknown(wurzel),false)); return 0;});
    CustomPage auf=empfangen(); p("geoeffnet: "+zeige(auf));
    p("falsche Eingaben: "+zeige(klick("99"))+" / "+zeige(klick("-1"))+" / "+zeige(klick("abc")));
    p("Klick: "+zeige(klick("0"))); p("in der Welt: "+on(this::gegenstaende)); klick("1"); Thread.sleep(3000); p("Tasche: "+on(this::tasche)+" Welt: "+on(this::gegenstaende));
    on(()->{ereignis(CustomPageEventType.Dismiss,null);return 0;}); Thread.sleep(1500); p("spaeter: "+plaetze());
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE "+lauf); Runtime.getRuntime().halt(0);} }
}
