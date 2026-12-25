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
/** Bedient den Mod-Spawner in einer echten Testwelt mit einer Spieler-Attrappe: öffnen, Mods wählen, blättern, ausgeben. */
public class SpawnerProbe extends JavaPlugin {
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<CustomPage> seiten=Collections.synchronizedList(new ArrayList<>());
  public SpawnerProbe(JavaPluginInit i){super(i);}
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
  CustomPage klick(String aktion,String nr)throws Exception{ on(()->{ereignis(CustomPageEventType.Data,"{\"Aktion\":\""+aktion+"\",\"Nummer\":\""+nr+"\"}");return 0;}); return empfangen(); }
  String zeige(CustomPage p){ if(p==null) return "keine Antwort"; int k=0; var b=new StringBuilder(); for(var c:p.commands){ if("HytaleBuddy/ModSpawnerGegenstand.ui".equals(c.text)) k++; else if(c.selector!=null&&(c.selector.contains("Name.Text")&&k<4||c.selector.matches("#(Meldung|Seite|Blaettern).*")||c.selector.contains("Gewaehlt")&&c.data.contains("true"))) b.append(" ; ").append(c.selector).append(" = ").append(c.data); } return "Kacheln="+k+" Klickflaechen="+p.eventBindings.length+b; }
  String gegenstaende(){ var l=new ArrayList<String>(); s().forEachChunk(ItemComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var st=c.getComponent(i,ItemComponent.getComponentType()).getItemStack(); var o=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); l.add(st.getQuantity()+"x"+st.getItemId()+String.format("(%.1f %.1f %.1f)",o.x,o.y,o.z)); }}); return l.toString(); }
  String tasche(){ var r=new TreeMap<String,Integer>(); InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST).forEach((i,st)->{ if(!ItemStack.isEmpty(st)) r.merge(st.getItemId(),st.getQuantity(),Integer::sum); }); return r.toString(); }
  void run(){ try{
    WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c.setDeleteOnRemove(true);
    w=Universe.get().makeWorld("probe",Path.of("probeworld"),c).get(20,TimeUnit.SECONDS);
    for(int x=-1;x<=1;x++)for(int z=-1;z<=2;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    var ch=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var fertig=Universe.get().addPlayer(ch,"de-DE",new ProtocolVersion(0),new PlayerAuthentication(UUID.randomUUID(),"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(500); spieler=pr.getReference(); p("Spieler da: "+(spieler!=null&&spieler.isValid()));
    on(()->{ var mensch=com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp")); // Ersatz fuer die Spielerfigur
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch)); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch.getBoundingBox()));
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,new NPCInteractionSimulationHandler()));
      s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); s().putComponent(spieler,HeadRotation.getComponentType(),new HeadRotation(new Rotation3f(0,(float)Math.PI,0))); return 0;});
    BlockType bt=BlockType.getAssetMap().getAsset("HB_ModSpawner"); p("Block da: "+(bt!=null)+" Hinweis="+bt.getInteractionHint()+" Aktionen="+bt.getInteractions());
    var ziel=new BlockPosition(8,10,11); String wurzel=bt.getInteractions().get(InteractionType.Use);
    on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var k=InteractionContext.forInteraction(m,spieler,InteractionType.Use,s());
      k.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,ziel); k.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,ziel); m.queueExecuteChain(m.initChain(InteractionType.Use,k,RootInteraction.getRootInteractionOrUnknown(wurzel),false)); return 0;});
    CustomPage auf=empfangen(); p("geoeffnet: "+zeige(auf)); if(auf!=null){ var f=new java.io.PrintWriter("befehle.txt","UTF-8"); for(var k:auf.commands) f.println(k.type+"\t"+k.selector+"\t"+k.text+"\t"+k.data); for(var k:auf.eventBindings) f.println("Klick\t"+k.selector+"\t"+k.data+"\t"); f.close(); }
    p("weiter: "+zeige(klick("blaettern","1"))); p("weiter: "+zeige(klick("blaettern","1"))); p("weiter am Ende: "+zeige(klick("blaettern","1")));
    for(int i=0;i<8;i++) p("Mod "+i+": "+zeige(klick("mod",""+i)));
    p("Gegenstand: "+zeige(klick("gegenstand","0"))); p("in der Welt: "+on(this::gegenstaende)); Thread.sleep(2500); p("Tasche spaeter: "+on(this::tasche)+" Welt: "+on(this::gegenstaende));
    klick("menge","2"); p("falsche Eingaben: "+zeige(klick("gegenstand","9999"))+" / "+zeige(klick("gegenstand","-1"))+" / "+zeige(klick("mod","abc"))+" / "+zeige(klick("unsinn","0")));
    for(int i=0;i<6;i++){ klick("mod",""+i); klick("gegenstand","1"); klick("menge","1"); klick("gegenstand","0"); klick("menge","2"); } p("Stapel in der Welt: "+on(this::gegenstaende)+" Tasche: "+on(this::tasche));
    on(()->{ereignis(CustomPageEventType.Dismiss,null);return 0;}); p("geschlossen: "+on(()->s().getComponent(spieler,Player.getComponentType()).getPageManager().getCustomPage()==null));
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE"); Runtime.getRuntime().halt(0);} }
}
