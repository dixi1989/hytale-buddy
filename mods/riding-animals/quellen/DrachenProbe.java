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
/** Prüft den Feuerdrachen in einer echten Testwelt mit einer Spieler-Attrappe: aufsteigen, fliegen, Feuer, Feuerball, schneller Flug, absteigen, Jetpack, Tiger und Mech. */
public class DrachenProbe extends JavaPlugin {
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> nachrichten=Collections.synchronizedList(new ArrayList<>());
  public DrachenProbe(JavaPluginInit i){super(i);}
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
  String zustand(){ var ec=s().getComponent(spieler,EffectControllerComponent.getComponentType()); var l=new ArrayList<String>(); for(var e:ec.getActiveEffects().values()) l.add(com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect.getAssetMap().getAsset(e.getEntityEffectIndex()).getId());
    Collections.sort(l); var m=s().getComponent(spieler,ModelComponent.getComponentType()); return "effekte="+l+" aussehen="+(m==null?null:m.getModel().getModelAssetId())+" box="+s().getComponent(spieler,BoundingBox.getComponentType()).getBoundingBox()+" steuerung="+anzahl()+" flug="+flug(); }
  String flug(){ var e=s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager.getComponentType()).getSettings(); return e.fly+"/"+e.horizontalFlySpeed+"/"+e.verticalFlySpeed+" bremse="+e.dragCoefficient+" fliegt="+s().getComponent(spieler,MovementStatesComponent.getComponentType()).getMovementStates().flying; }
  int sitz(){ return s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getMountEntityId(); }
  String tempo(){ var e=s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager.getComponentType()).getSettings(); return "Tempo "+e.baseSpeed+" Sprung "+e.jumpForce+" "+flug(); }
  void weg()throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) l.add(c.getReferenceTo(i));}); for(var r:l) s().removeEntity(r,RemoveReason.REMOVE); return 0;}); }
  int anzahl(){ return com.hypixel.hytale.server.npc.util.InventoryHelper.countItems(InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST),List.of("HB_Dragon")); }
  int npcs(String rolle){ int[] n={0}; s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) if(c.getComponent(i,NPCComponent.getComponentType()).getRoleName().equals(rolle)) n[0]++;}); return n[0]; }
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
  void einsteigen()throws Exception{ on(()->{ s().forEachChunk(NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) StateSupport.get(k.getReferenceTo(i),s()).addInteraction(spieler);}); return 0;}); Thread.sleep(800); }
  void schiessen(InteractionType art,String wurzel,String was,double weit)throws Exception{
    Ref<EntityStore> ziel=on(()->npc("Empty_Role",8.5,8.5+weit)); Thread.sleep(700); float vor=on(()->leben(ziel)); knopf(art,wurzel,null);
    Set<String> g=new LinkedHashSet<>(); Set<Ref<EntityStore>> alt=new HashSet<>(); long ende=System.currentTimeMillis()+2600; double[] nah={99};
    while(System.currentTimeMillis()<ende){ on(()->{ s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var pos=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); var r=c.getReferenceTo(i);
         if(alt.add(r)) g.add(c.getComponent(i,ModelComponent.getComponentType()).getModel().getModelAssetId()+String.format("(%.2f %.2f %.2f)",pos.x,pos.y,pos.z)); if(Math.abs(pos.z-8.5-weit)<2.5) nah[0]=Math.min(nah[0],Math.hypot(pos.x-8.5,pos.y-13)); }}); return 0;}); Thread.sleep(25);}
    float nach=on(()->leben(ziel)); p(was+": Ziel in "+weit+" Bloecken, Leben "+vor+" -> "+nach+", Geschosse "+alt.size()+" "+g+String.format(", Abstand zur Blicklinie am Ziel %.2f",nah[0]));
    on(()->{ if(ziel.isValid()) s().removeEntity(ziel,RemoveReason.REMOVE); return 0;}); }
  void hoehe(double y)throws Exception{ on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,y,8.5)); return 0;}); }
  void taste(InputActionTrigger t)throws Exception{ griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientInputAction("HytaleBuddy_Dragon_Down",t)); Thread.sleep(200); }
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
      s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); s().putComponent(spieler,HeadRotation.getComponentType(),new HeadRotation(new Rotation3f(0,(float)Math.PI,0))); return 0;});
    final BlockPosition boden=new BlockPosition(12,9,8); final var rechts=InteractionType.Secondary; final String knopf="Root_HB_Dragon_Sekundaer";
    p("vorher: "+on(this::zustand)); knopf(InteractionType.Primary,"Root_HB_Dragon_Primaer",null); Thread.sleep(300); p("Schuss ohne Drachen, Nachricht: "+nachrichten);
    knopf(rechts,knopf,boden); Thread.sleep(1200); p("hingestellt: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand));
    einsteigen(); p("eingestiegen: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand));
    schiessen(InteractionType.Primary,"Root_HB_Dragon_Primaer","Feuer nah",5); schiessen(InteractionType.Primary,"Root_HB_Dragon_Primaer","Feuer weit",9); schiessen(InteractionType.Primary,"Root_HB_Dragon_Primaer","Feuer zu weit",16);
    knopf(InteractionType.Ability1,"Root_HB_Dragon_Schub",null); Thread.sleep(300); schiessen(InteractionType.Primary,"Root_HB_Dragon_Primaer","Feuer im schnellen Flug",5); Thread.sleep(3500);
    schiessen(InteractionType.Secondary,"Root_HB_Dragon_Sekundaer","Feuerball",24);
    p("Leben des Spielers "+on(()->leben(spieler)));
    knopf(InteractionType.Ability1,"Root_HB_Dragon_Schub",null); Thread.sleep(400); p("Turbo an: "+on(this::flug)); Thread.sleep(2800); p("Turbo aus: "+on(this::flug));
    nachrichten.clear(); halten=5; knopf(rechts,knopf,null); Thread.sleep(1500); p("Aussteigen in der Luft: "+nachrichten+" "+on(this::zustand));
    on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); return 0;}); // zurueck auf den Boden, sonst ist der Block zu weit weg
    halten=.1f; knopf(rechts,knopf,boden); Thread.sleep(1200); einsteigen(); halten=5; knopf(rechts,knopf,boden); Thread.sleep(1500); p("Aussteigen am Boden: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand));
    // Sinken mit der eigenen Taste (Controller), landen und durch Weiterhalten aussteigen. Die Attrappe faellt nicht selbst, sie wird versetzt.
    halten=.1f; nachrichten.clear(); einsteigen(); p("Hinweis beim Einsteigen: "+nachrichten); hoehe(20); taste(InputActionTrigger.Started); p("Taste gedrueckt: "+on(this::flug)); Thread.sleep(1500); p("noch in der Luft, noch drin: "+on(()->zustand().contains("HB_Dragon_Drin")));
    taste(InputActionTrigger.Completed); p("Taste losgelassen: "+on(this::flug)); taste(InputActionTrigger.Started); hoehe(10); Thread.sleep(400); p("gerade gelandet, noch drin: "+on(()->zustand().contains("HB_Dragon_Drin")));
    Thread.sleep(1300); p("am Boden weiter gehalten: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand)); taste(InputActionTrigger.Completed); taste(InputActionTrigger.Started); taste(InputActionTrigger.Completed); p("Taste ohne Drachen: "+on(this::flug));
    einsteigen(); hoehe(10); on(()->{ s().getComponent(spieler,MovementStatesComponent.getComponentType()).getMovementStates().crouching=true; return 0;}); Thread.sleep(1500); p("Ducken am Boden: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand));
    on(()->{ s().getComponent(spieler,MovementStatesComponent.getComponentType()).getMovementStates().crouching=false; return 0;}); Thread.sleep(1000);
    einsteigen(); on(()->{ s().getComponent(spieler,EffectControllerComponent.getComponentType()).clearEffects(spieler,s()); return 0;}); Thread.sleep(300); p("Befehl effect clear: "+on(this::zustand));
    knopf(rechts,knopf,boden); Thread.sleep(1200); einsteigen(); var karte=com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect.getAssetMap();
    // Neu geladene Welt: Der Effekt kommt aus dem Speicher zurueck, das Aussehen und die Flugwerte sind weg.
    on(()->{ var e=s().getComponent(spieler,EffectControllerComponent.getComponentType()); var neu=new EffectControllerComponent(); neu.addActiveEntityEffects(e.getAllActiveEntityEffects()); s().putComponent(spieler,EffectControllerComponent.getComponentType(),neu);
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp")))); return 0;}); Thread.sleep(300); p("Welt neu geladen: "+on(this::zustand));
    // Mech dazu: Der Drache geht und wartet daneben.
    on(()->{ var e=s().getComponent(spieler,EffectControllerComponent.getComponentType()); e.addInfiniteEffect(spieler,karte.getIndex("Mech_Drin"),karte.getAsset("Mech_Drin"),s()); return 0;}); Thread.sleep(500); p("Lauf-Mech dazu: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand));
    on(()->{ s().getComponent(spieler,EffectControllerComponent.getComponentType()).clearEffects(spieler,s()); return 0;}); Thread.sleep(500);
    // Jetpack auf dem Ruecken: Es ruht auf dem Drachen und geht danach wieder.
    on(()->{ s().getComponent(spieler,InventoryComponent.Armor.getComponentType()).getInventory().setItemStackForSlot((short)ItemArmorSlot.Chest.ordinal(),new ItemStack("HB_Jetpack",1)); return 0;}); Thread.sleep(400); p("mit Jetpack zu Fuss: "+on(this::flug));
    einsteigen(); p("mit Jetpack auf dem Drachen: "+on(this::zustand)); taste(InputActionTrigger.Started); hoehe(20); Thread.sleep(200); p("sinkt: "+on(this::flug)); hoehe(10); Thread.sleep(1500); taste(InputActionTrigger.Completed); p("abgestiegen, Jetpack geht wieder: Drachen="+on(()->npcs("HB_Dragon"))+" "+on(this::zustand));
    // Auf dem Drachen den Tiger anklicken: Man bleibt auf dem Drachen. Nach dem Absteigen laesst sich der Tiger ganz normal reiten.
    weg(); on(()->npc("HB_Dragon",12.5,8.5)); Thread.sleep(900); einsteigen(); p("auf dem Drachen: "+on(this::tempo)); on(()->npc("HB_Tiger",5,8.5)); Thread.sleep(900); einsteigen(); Thread.sleep(300);
    p("Tiger angeklickt: sitzt "+(on(this::sitz)!=0)+", "+on(this::tempo)+", Tiger="+on(()->npcs("HB_Tiger"))+" "+on(this::zustand));
    taste(InputActionTrigger.Started); Thread.sleep(1500); taste(InputActionTrigger.Completed); p("abgestiegen: "+on(this::tempo)+", Drachen="+on(()->npcs("HB_Dragon")));
    on(()->{ s().forEachChunk(NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) if(k.getComponent(i,NPCComponent.getComponentType()).getRoleName().equals("HB_Tiger")) StateSupport.get(k.getReferenceTo(i),s()).addInteraction(spieler);}); return 0;}); Thread.sleep(900); p("danach auf dem Tiger: sitzt "+(on(this::sitz)!=0)+", "+on(this::tempo));
  }catch(Throwable t){t.printStackTrace();} finally{ p("ENDE"); Runtime.getRuntime().halt(0);} }
}
