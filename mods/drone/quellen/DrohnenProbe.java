import com.hypixel.hytale.server.core.plugin.*;
import com.hypixel.hytale.server.core.universe.*;
import com.hypixel.hytale.server.core.universe.world.*;
import com.hypixel.hytale.server.core.universe.world.storage.*;
import com.hypixel.hytale.server.core.universe.world.worldgen.provider.*;
import com.hypixel.hytale.server.core.modules.entity.component.*; import com.hypixel.hytale.server.core.modules.entity.damage.*;
import com.hypixel.hytale.server.core.modules.entitystats.*;
import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect; import com.hypixel.hytale.server.core.asset.type.item.config.Item;
import com.hypixel.hytale.server.core.entity.*; import com.hypixel.hytale.server.core.entity.effect.*;
import com.hypixel.hytale.server.core.entity.entities.player.movement.MovementManager; import com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent;
import com.hypixel.hytale.server.core.inventory.*; import com.hypixel.hytale.server.core.auth.PlayerAuthentication;
import com.hypixel.hytale.server.core.io.ProtocolVersion; import com.hypixel.hytale.protocol.*; import com.hypixel.hytale.protocol.io.ChannelConnection;
import com.hypixel.hytale.server.core.modules.interaction.InteractionModule; import com.hypixel.hytale.server.core.modules.interaction.interaction.config.RootInteraction; import com.hypixel.hytale.server.npc.interactions.NPCInteractionSimulationHandler;
import com.hypixel.hytale.component.*; import com.hypixel.hytale.math.vector.*;
import com.hypixel.hytale.server.core.asset.type.model.config.*; import com.hypixel.hytale.server.core.asset.type.model.config.Model; import java.lang.reflect.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prüft die Drohne in einer echten Testwelt mit einer Spieler-Attrappe: starten, sinken, zurückkehren, Sonderfälle.
 * Die Attrappe bewegt sich nicht selbst. Was das Spiel melden würde (Sprung, Ducken, Höhe), setzt der Test. */
public class DrohnenProbe extends JavaPlugin {
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; int fehler; final Map<String,Integer> pakete=new ConcurrentHashMap<>(); final List<String> nachrichten=Collections.synchronizedList(new ArrayList<>());
  public DrohnenProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class,e->e.setWorld(w)); Thread t=new Thread(()->{try{Thread.sleep(5000);}catch(Exception e){} run();}); t.setDaemon(true); t.start(); }
  void p(String s){System.out.println("PROBE "+s);}
  <T> T on(Callable<T> c)throws Exception{ CompletableFuture<T> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); return f.get(20,TimeUnit.SECONDS); }
  Store<EntityStore> s(){return w.getEntityStore().getStore();}
  Object kanal(Object self,Method m,Object[] a){
    if(m.getName().startsWith("write")) for(Object o:a[0] instanceof Object[] x?x:new Object[]{a[0]}){ pakete.merge(o instanceof CachedPacket<?> k?k.getPacketType().getSimpleName():o.getClass().getSimpleName(),1,Integer::sum); if(o.getClass().getSimpleName().equals("ServerMessage")) nachrichten.add(text(o)); }
    if(m.getName().equals("setupAuxiliaryChannels")) { for(NetworkChannel n:NetworkChannel.values()) ((java.util.function.BiConsumer<NetworkChannel,ChannelConnection>)a[1]).accept(n,(ChannelConnection)self); return CompletableFuture.completedFuture(null); }
    if(m.getName().equals("setChannelHandler")) griff=(com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler)a[0];
    if(m.getName().equals("execute")) { ((Runnable)a[0]).run(); return null; }
    if(m.getName().equals("hashCode")) return 1; if(m.getName().equals("equals")) return self==a[0]; if(m.getName().equals("toString")) return "Attrappe";
    Class<?> r=m.getReturnType(); if(r==boolean.class) return true; if(r==String.class) return "attrappe"; if(r==java.net.SocketAddress.class) return new java.net.InetSocketAddress("127.0.0.1",1); return null; }
  String text(Object o){ try{ Object m=o.getClass().getField("message").get(o); return String.valueOf(m.getClass().getField("messageId").get(m)); }catch(Exception e){return e.toString();} }
  MovementStates lage(){ return s().getComponent(spieler,MovementStatesComponent.getComponentType()).getMovementStates(); }
  EffectControllerComponent effekte(){ return s().getComponent(spieler,EffectControllerComponent.getComponentType()); }
  /** Zum Beispiel "Allowed fliegt Flammen" */
  String ist()throws Exception{ return on(()->{ var e=s().getComponent(spieler,MovementManager.getComponentType()).getSettings(); var l=new TreeSet<String>(); for(var x:effekte().getActiveEffects().values()) l.add(EntityEffect.getAssetMap().getAsset(x.getEntityEffectIndex()).getId().replace("HB_Drone_",""));
    return e.fly+" "+(int)e.horizontalFlySpeed+(e.dragCoefficient>s().getComponent(spieler,MovementManager.getComponentType()).getDefaultSettings().dragCoefficient?" gebremst":"")+(lage().flying?" fliegt":"")+" "+l; }); }
  void soll(String was,String soll)throws Exception{ gleich(was,ist(),soll); }
  void gleich(String was,Object ist,Object soll){ boolean gut=String.valueOf(ist).equals(String.valueOf(soll)); if(!gut) fehler++; p((gut?"gut    ":"FEHLER ")+was+": "+ist+(gut?"":"   erwartet: "+soll)); }
  void setze(java.util.function.Consumer<MovementStates> f)throws Exception{ on(()->{f.accept(lage());return 0;}); Thread.sleep(200); }
  void hoehe(double y)throws Exception{ on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,y,8.5)); return 0;}); Thread.sleep(200); }
  void taste(InputActionTrigger t)throws Exception{ taste("Drone",t); }
  void taste(String mod,InputActionTrigger t)throws Exception{ griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientInputAction("HytaleBuddy_"+mod+"_Down",t)); Thread.sleep(200); }
  void slot(int n)throws Exception{ on(()->{ s().getComponent(spieler,InventoryComponent.Hotbar.getComponentType()).setActiveSlot((byte)n,spieler,s()); return 0;}); Thread.sleep(300); angekommen(); }
  void ruestung(String id)throws Exception{ on(()->{ var i=s().getComponent(spieler,InventoryComponent.Armor.getComponentType()).getInventory(); short f=(short)ItemArmorSlot.Chest.ordinal(); if(id==null) i.removeItemStackFromSlot(f); else i.setItemStackForSlot(f,new ItemStack(id,1)); return 0;}); Thread.sleep(250); }
  void inHand(String id)throws Exception{ on(()->{ var h=s().getComponent(spieler,InventoryComponent.Hotbar.getComponentType()); h.getInventory().setItemStackForSlot((short)0,new ItemStack(id,1)); h.setActiveSlot((byte)0,spieler,s()); return 0;}); Thread.sleep(200); }
  float leben()throws Exception{ return on(()->s().getComponent(spieler,EntityStatMap.getComponentType()).get(com.hypixel.hytale.server.core.modules.entitystats.asset.EntityStatType.getAssetMap().getIndex("Health")).get()); }
  float schaden(String art,float n)throws Exception{ float vor=leben(); on(()->{ DamageSystems.executeDamage(spieler,s(),new Damage(Damage.NULL_SOURCE,com.hypixel.hytale.server.core.modules.entity.damage.DamageCause.getAssetMap().getAsset(art),n)); return 0;}); Thread.sleep(300); return vor-leben(); }
  int sitz()throws Exception{ return on(()->s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getMountEntityId()); }
  /** Alle Bewegungswerte, so wie sie der Spieler zuletzt bekommen hat. */
  String werte()throws Exception{ return on(()->{ var e=s().getComponent(spieler,MovementManager.getComponentType()).getSettings(); var t=new StringBuilder(); for(Field f:e.getClass().getFields()) if(!java.lang.reflect.Modifier.isStatic(f.getModifiers())) t.append(f.getName()).append('=').append(f.get(e)).append(' '); return t.toString(); }); }
  /** Drueckt die Benutzen-Taste, so wie es das Spiel macht: mit der Aktion, die das NPC fuer "Use" meldet. Meldet es keine Benutzbarkeit, passiert nichts. */
  void druecke(String... rollen)throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) if(List.of(rollen).contains(k.getComponent(i,com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType()).getRoleName())) l.add(k.getReferenceTo(i));});
      if(l.isEmpty()){ p("FEHLER, kein Fahrzeug da"); return 0; } var r=l.get(0);
      if(s().getComponent(r,com.hypixel.hytale.server.core.modules.entity.component.Interactable.getComponentType())==null){ com.hypixel.hytale.server.npc.role.support.StateSupport.get(r,s()).addInteraction(spieler); return 0; } // Kids-Vehicles bis 2.1.0: Einsteigen ueber die NPC-Rolle
      var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Use,s()); c.getMetaStore().putMetaObject(com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction.TARGET_ENTITY,r);
      m.queueExecuteChain(m.initChain(InteractionType.Use,c,RootInteraction.getRootInteractionOrUnknown(s().getComponent(r,com.hypixel.hytale.server.core.modules.interaction.Interactions.getComponentType()).getInteractionId(InteractionType.Use)),false)); return 0;}); Thread.sleep(900); }
  void aufsteigen()throws Exception{ druecke("Sportwagen","Traktor","Motorcycle","EScooter","RocketCar"); }
  void absteigen()throws Exception{ on(()->{ com.hypixel.hytale.builtin.mounts.MountPlugin.checkDismountNpc(s(),spieler,s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.Player.getComponentType())); return 0;}); Thread.sleep(500); }
  static final org.joml.Vector3d START=new org.joml.Vector3d(8.5,10,8.5);
  /** Ein echter Druck auf den Knopf des Gegenstands, über die Interaktionen des Spiels. */
  void knopf(InteractionType t,String wurzel)throws Exception{ on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); m.queueExecuteChain(m.initChain(t,InteractionContext.forInteraction(m,spieler,t,s()),RootInteraction.getRootInteractionOrUnknown(wurzel),false)); return 0;}); Thread.sleep(500); angekommen(); }
  void rechts()throws Exception{ Thread.sleep(1200); rechtsSofort(); }
  void rechtsSofort()throws Exception{ boolean fliegt=modell().equals("HB_Drone"); halten=fliegt?5:.1f; knopf(InteractionType.Secondary,"Root_HB_Drone_Knopf"); if(fliegt) Thread.sleep(700); angekommen(); halten=.1f; }
  /** So lange haelt die Attrappe den Knopf gedrueckt (Sekunden). */
  volatile float halten=.1f;
  com.hypixel.hytale.server.core.modules.interaction.IInteractionSimulationHandler knopfdruck(){ var art=com.hypixel.hytale.server.core.modules.interaction.IInteractionSimulationHandler.class; var npc=new NPCInteractionSimulationHandler();
    return art.cast(Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{art},(x,m,a)->m.getName().equals("isCharging")?(Object)((Float)a[1]<halten):m.getName().equals("getChargeValue")?a[1]:m.invoke(npc,a))); }
  /** Das Spiel bestätigt jedes Versetzen, die Attrappe kann das nicht selbst. */
  void angekommen()throws Exception{ on(()->{ s().tryRemoveComponent(spieler,com.hypixel.hytale.server.core.modules.entity.teleport.PendingTeleport.getComponentType()); return 0;}); }
  org.joml.Vector3d ort()throws Exception{ return on(()->new org.joml.Vector3d(s().getComponent(spieler,TransformComponent.getComponentType()).getPosition())); }
  String wo()throws Exception{ var o=ort(); return String.format(Locale.ROOT,"%.1f %.1f %.1f",o.x,o.y,o.z); }
  String modell()throws Exception{ return on(()->s().getComponent(spieler,ModelComponent.getComponentType()).getModel().getModelAssetId()); }
  /** Alle Figuren, die an einem Startplatz stehen: Ort, Aussehen, Gegenstand in der Hand, Rüstung. */
  String figuren()throws Exception{ return on(()->{ var l=new ArrayList<String>(); s().forEachChunk(Query(),(c,b)->{ for(int i=0;i<c.size();i++){ var o=c.getComponent(i,TransformComponent.getComponentType()).getPosition(); var r=c.getComponent(i,InventoryComponent.Armor.getComponentType()).getInventory().getItemStack((short)1);
      l.add(String.format(Locale.ROOT,"%.1f %.1f %.1f %s %s %s",o.x,o.y,o.z,c.getComponent(i,ModelComponent.getComponentType()).getModel().getModelAssetId(),InventoryComponent.getItemInHand(s(),c.getReferenceTo(i)).getItemId(),r==null||r.isEmpty()?"-":r.getItemId())); }}); return l.toString(); }); }
  com.hypixel.hytale.component.query.Query<EntityStore> Query(){ var t=com.hypixel.hytale.component.query.Query.<EntityStore>and(InventoryComponent.Hotbar.getComponentType(),InventoryComponent.Armor.getComponentType(),ModelComponent.getComponentType(),TransformComponent.getComponentType(),com.hypixel.hytale.component.query.Query.not(PlayerRef.getComponentType()),com.hypixel.hytale.component.query.Query.not(com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType())); return t; }
  void effekt(String id,boolean an)throws Exception{ on(()->{ var k=EntityEffect.getAssetMap(); if(an) effekte().addEffect(spieler,k.getAsset(id),s()); else effekte().removeEffect(spieler,k.getIndex(id),s()); return 0;}); Thread.sleep(300); angekommen(); }
  void ohneEffekte()throws Exception{ on(()->{effekte().clearEffects(spieler,s());return 0;}); Thread.sleep(200); }
  /** Drei Testwelten laufen gleichzeitig, jede prüft einen Teil. */
  final int teil=Integer.getInteger("teil");
  final UUID id=UUID.randomUUID(); ChannelConnection leitung;
  PlayerRef verbinde()throws Exception{ var fertig=Universe.get().addPlayer(leitung,"de-DE",new ProtocolVersion(0),new PlayerAuthentication(id,"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); spieler=pr.getReference(); return pr; }
  void bereit(PlayerRef pr)throws Exception{ griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(700); spieler=pr.getReference(); angekommen(); }
  void setze(int x,int y,int z,String b){ var t=com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType.getAssetMap(); com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations.setBlock(w.getChunkStore(),w.getChunkStore().getChunkSectionReference(x>>5,y>>5,z>>5),x,y,z,t.getIndex(b),t.getAsset(b),0,0,0); }
  Model mensch(){ return Model.createUnitScaleModel(ModelAsset.getAssetMap().getAsset("Warp")); } // Ersatz für die Spielerfigur
  void ausstatten()throws Exception{ on(()->{ s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch())); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch().getBoundingBox()));
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,knopfdruck())); s().putComponent(spieler,HeadRotation.getComponentType(),new HeadRotation(new Rotation3f(0,(float)Math.PI,0))); return 0;}); Thread.sleep(200); }
  /** Beim echten Spiel meldet das Spiel, welches Lebewesen gemeint ist. Die Attrappe kann das nicht, deshalb kommt die Angabe hier aus dem Test. */
  void meldeZiel(String wurzel)throws Exception{ var f=RootInteraction.class.getDeclaredField("operations"); f.setAccessible(true); var o=(Object[])f.get(RootInteraction.getRootInteractionOrUnknown(wurzel)); var art=com.hypixel.hytale.server.core.modules.interaction.interaction.operation.Operation.class;
    for(int i=0;i<o.length;i++){ var alt=(com.hypixel.hytale.server.core.modules.interaction.interaction.operation.Operation)o[i]; if(alt.getInnerOperation() instanceof com.hypixel.hytale.server.core.modules.interaction.interaction.config.client.UseEntityInteraction) o[i]=Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{art},(x,m,a)->{
      if(m.getName().equals("simulateTick")) for(Object y:a) if(y instanceof InteractionContext k) { var wen=k.getTargetEntity(); if(wen!=null) k.getState().entityId=s().getComponent(wen,com.hypixel.hytale.server.core.modules.entity.tracker.NetworkId.getComponentType()).getId(); k.getEntry().setClientState(k.getState()); } return m.invoke(alt,a); }); } }
  void run(){ try{
    WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c.setDeleteOnRemove(true);
    w=Universe.get().makeWorld("probe",Path.of("probeworld"),c).get(20,TimeUnit.SECONDS);
    for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    leitung=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var pr=verbinde(); bereit(pr); p("Spieler da: "+(spieler!=null&&spieler.isValid())); ausstatten(); hoehe(10); inHand("HB_Drone");
    final String FIGUR="[8.5 10.0 8.5 Warp HB_Drone -]", FLIEGT="Forced 12 fliegt [Drin]"; String ohne=ist(); String zuFuss=werte(); String da=ohne.replace("[]","[Fallschutz]"); p("zu Fuß: "+ohne); nachrichten.clear();
    meldeZiel("Root_HB_Drone_Benutzen");
    if(teil==1){
    knopf(InteractionType.Primary,"Root_HB_Drone_Hupe"); soll("Hupe am Boden macht nichts",ohne);
    hoehe(14); rechts(); soll("Start in der Luft geht nicht",ohne); gleich("Hinweis",nachrichten,"[server.drone.ground]"); gleich("keine Figur",figuren(),"[]"); nachrichten.clear(); hoehe(10);
    // Hin und zurück
    rechts(); soll("gestartet",FLIEGT); gleich("sieht aus wie",modell(),"HB_Drone"); gleich("startet vor der Figur",wo(),"8.5 11.6 10.0"); gleich("Figur",figuren(),FIGUR); gleich("Hinweis",nachrichten,"[server.drone.start]"); nachrichten.clear();
    int einst=pakete.getOrDefault("UpdateMovementSettings",0); int kl=pakete.getOrDefault("PlaySoundEvent3D",0); Thread.sleep(1000); gleich("keine Flut an Bewegungswerten",pakete.getOrDefault("UpdateMovementSettings",0)-einst,0);
    gleich("Schaden als Drohne",schaden("Physical",30)+schaden("Fall",30),0f); knopf(InteractionType.Primary,"Root_HB_Drone_Hupe"); soll("Hupe im Flug",FLIEGT);
    hoehe(40); taste(InputActionTrigger.Started); soll("Taste runter","Disabled 12 gebremst [Drin]"); Thread.sleep(1300); taste(InputActionTrigger.Completed); soll("losgelassen",FLIEGT); gleich("noch oben",wo(),"8.5 40.0 8.5");
    on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(20.5,30,-9.5)); return 0;}); rechts(); soll("Rechtsklick gehalten bringt zurück",da); gleich("steht wieder am Start",wo(),"8.5 10.0 8.5"); gleich("sieht aus wie",modell(),"Warp"); gleich("Figur weg",figuren(),"[]"); gleich("Bewegung wie vorher",werte().equals(zuFuss),true); gleich("Meldung",nachrichten,"[server.drone.back]"); ohneEffekte();
    gleich("Schaden zu Fuß",schaden("Physical",5),5f);
    // Landen und weiter halten
    rechts(); hoehe(10.2); Thread.sleep(600); soll("gerade gelandet",FLIEGT); for(int i=0;i<10;i++){ double x=8.5+i*.5; on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(x,10,8.5)); return 0;}); Thread.sleep(200); } soll("fliegt dicht über dem Boden weiter",FLIEGT);
    Thread.sleep(1700); angekommen(); soll("gelandet, ohne Taste",da); gleich("Ort und Figur",wo()+figuren(),"8.5 10.0 8.5[]"); ohneEffekte();
    rechts(); hoehe(10.4); Thread.sleep(2000); soll("schwebt knapp darüber",FLIEGT); on(()->{ for(int y=10;y<=14;y++) setze(9,y,8,"Teststein"); s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.61,12,8.5)); return 0;}); Thread.sleep(2000); soll("streift in der Luft eine Wand",FLIEGT); on(()->{ for(int y=10;y<=14;y++) setze(9,y,8,"Empty"); return 0;}); Thread.sleep(200);
    slot(1); Thread.sleep(300); slot(0); Thread.sleep(900); soll("kurz ein anderer Gegenstand in der Hand",FLIEGT); slot(1); Thread.sleep(1000); angekommen(); soll("anderer Gegenstand in der Hand",da); gleich("Ort und Figur",wo()+figuren(),"8.5 10.0 8.5[]"); slot(0); ohneEffekte();
    rechts(); hoehe(20); Thread.sleep(1200); nachrichten.clear(); knopf(InteractionType.Secondary,"Root_HB_Drone_Knopf"); soll("kurzer Rechtsklick im Flug",FLIEGT); gleich("Hinweis",nachrichten,"[server.drone.hold]");
    knopf(InteractionType.Ability1,"Root_HB_Drone_Turbo"); soll("Turbo","Forced 24 fliegt [Drin, Turbo]"); Thread.sleep(2600); soll("Turbo vorbei",FLIEGT); knopf(InteractionType.Use,"Root_HB_Drone_Benutzen"); soll("Benutzen-Taste",da); gleich("Ort",wo(),"8.5 10.0 8.5"); ohneEffekte(); knopf(InteractionType.Use,"Root_HB_Drone_Benutzen"); knopf(InteractionType.Ability1,"Root_HB_Drone_Turbo"); soll("zu Fuß machen beide nichts",ohne);
    rechts(); effekt("HB_Drone_Knopf",true); effekt("HB_Drone_Knopf",true); soll("Startknopf im Flug macht nichts",FLIEGT); effekt("HB_Drone_Heim",true); effekt("HB_Drone_Knopf",true); soll("zurück, startet nicht gleich neu",da); ohneEffekte();
    rechts(); hoehe(40); taste("Mech",InputActionTrigger.Started); soll("Knopf kommt als Mech-Aktion an","Disabled 12 gebremst [Drin]"); taste("Mech",InputActionTrigger.Completed); soll("losgelassen",FLIEGT);
    hoehe(10); taste(InputActionTrigger.Started); Thread.sleep(300); gleich("kurz gehalten, noch Drohne",modell(),"HB_Drone"); Thread.sleep(700); angekommen(); soll("lange gehalten",da); gleich("Ort",wo(),"8.5 10.0 8.5"); taste(InputActionTrigger.Completed); ohneEffekte();
    rechts(); hoehe(10); setze(l->l.crouching=true); Thread.sleep(1300); angekommen(); soll("mit Ducken",da); setze(l->l.crouching=false); ohneEffekte();
    // Effekt von außen entfernt oder gegeben
    rechts(); ohneEffekte(); Thread.sleep(200); angekommen(); soll("Befehl effect clear",da); gleich("Ort und Figur",wo()+figuren(),"8.5 10.0 8.5[]"); ohneEffekte(); effekt("HB_Drone_Drin",true); soll("Effekt ohne Start",ohne); gleich("sieht aus wie",modell(),"Warp");
    }
    if(teil==3){ int einst;
    // Rüstung und Jetpack: Figur trägt sie, Jetpack ruht und geht danach wieder
    ruestung("HB_Jetpack"); String jet=ist(); p("Jetpack: "+jet); rechts(); soll("Drohne mit Jetpack",FLIEGT); gleich("Figur mit Jetpack",figuren(),FIGUR.replace("-","HB_Jetpack")); einst=pakete.getOrDefault("UpdateMovementSettings",0); Thread.sleep(800); gleich("kein Streit um die Bewegungswerte",pakete.getOrDefault("UpdateMovementSettings",0)-einst,0);
    rechts(); soll("danach geht das Jetpack",jet.replace("[]","[Fallschutz]")); hoehe(14); setze(l->l.extraJumpsUsed=1); soll("hebt wieder ab","Allowed 13 fliegt [Fallschutz, HB_Jetpack_Flammen]".replace("[Fallschutz, HB_Jetpack_Flammen]",ist().substring(ist().indexOf('[')))); setze(l->l.extraJumpsUsed=0); nachrichten.clear(); rechts(); gleich("Start aus dem Jetpackflug",nachrichten+modell(),"[server.drone.ground]Warp"); ruestung(null); ohneEffekte(); setze(l->l.flying=false); hoehe(10);
    // Mech: Start darin geht nicht, Einsteigen als Drohne beendet den Flug
    for(String mech:List.of("Mech","Flugmech")){ nachrichten.clear(); effekt(mech+"_Drin",true); String imMech=ist(); nachrichten.clear(); rechts(); soll("Start im "+mech,imMech); gleich("Hinweis",nachrichten,"[server.drone.busy]"); effekt(mech+"_Drin",false); ohneEffekte(); setze(l->l.flying=false);
      rechts(); hoehe(12); effekt(mech+"_Drin",true); gleich("als Drohne in den "+mech,modell()+" "+wo()+figuren(),mech+" 8.5 12.0 8.5[]"); if(mech.equals("Flugmech")) gleich("fliegt als Flug-Mech",ist().startsWith("Forced 15 fliegt"),true); effekt(mech+"_Drin",false); ohneEffekte(); setze(l->l.flying=false); hoehe(10); soll("ausgestiegen",ohne); }
    }
    if(teil==2){ // Fahrzeug: Start darin geht nicht, eine Drohne kann nicht aufsteigen
    on(()->com.hypixel.hytale.server.npc.NPCPlugin.get().spawnNPCWithSpaceValidation(s(),"Sportwagen",null,new org.joml.Vector3d(11.5,10,8.5),new Rotation3f(),null,true,false)); Thread.sleep(700);
    aufsteigen(); String fahrt=werte(); nachrichten.clear(); rechts(); gleich("Start beim Fahren",nachrichten+" "+werte().equals(fahrt)+" "+(sitz()!=0),"[server.drone.busy] true true"); absteigen(); hoehe(10); soll("abgestiegen",ohne);
    rechts(); aufsteigen(); angekommen(); soll("als Drohne aufgestiegen",da); gleich("sitzt nicht, steht am Start",sitz()+" "+wo()+figuren(),"0 8.5 10.0 8.5[]"); gleich("Bewegung wie vorher",werte().equals(zuFuss),true); ohneEffekte();
    // Figur verschwunden, weil der Startplatz entladen war: kommt wieder
    rechts(); on(()->{ s().forEachChunk(Query(),(k,b)->{for(int i=0;i<k.size();i++) b.removeEntity(k.getReferenceTo(i),RemoveReason.UNLOAD);}); return 0;}); Thread.sleep(300); gleich("Figur kommt wieder",figuren(),FIGUR); rechts(); ohneEffekte();
    // Unter einer niedrigen Decke
    on(()->{ for(int x=6;x<=10;x++)for(int z=6;z<=12;z++) setze(x,12,z,"Teststein"); return 0;}); Thread.sleep(500); rechts(); gleich("unter einer Decke",wo(),"8.5 10.6 10.0"); rechts(); on(()->{ for(int x=6;x<=10;x++)for(int z=6;z<=12;z++) setze(x,12,z,"Empty"); return 0;}); ohneEffekte();
    // Kreativmodus
    on(()->{ com.hypixel.hytale.server.core.entity.entities.Player.setGameMode(spieler,GameMode.Creative,s()); return 0;}); Thread.sleep(300); String kreativ=werte(); rechts(); soll("Kreativmodus",FLIEGT); rechts(); gleich("danach wie vorher",werte().equals(kreativ),true); on(()->{ com.hypixel.hytale.server.core.entity.entities.Player.setGameMode(spieler,GameMode.Adventure,s()); return 0;}); setze(l->l.flying=false); ohneEffekte();
    // Mitten im Flug das Spiel verlassen und wiederkommen
    rechts(); on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(20.5,30,-9.5)); return 0;}); Universe.get().removePlayer(pr); Thread.sleep(1500); gleich("verlassen, Figur weg",figuren(),"[]");
    pr=verbinde(); Thread.sleep(300); gleich("wieder da, noch nicht bereit",on(()->effekte().hasEffect(EntityEffect.getAssetMap().getIndex("HB_Drone_Drin")))+" "+wo(),"true 20.5 30.0 -9.5"); on(()->{ if(s().getComponent(spieler,ModelComponent.getComponentType())==null) s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch())); if(s().getComponent(spieler,BoundingBox.getComponentType())==null) s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch().getBoundingBox())); return 0;});
    bereit(pr); soll("wieder im Spiel",da); gleich("steht am Start",wo()+figuren(),"8.5 10.0 8.5[]"); ausstatten(); ohneEffekte();
    // Mitten im Flug die Welt wechseln
    rechts(); var alt=w; WorldConfig c2=new WorldConfig(); c2.setWorldGenProvider(c.getWorldGenProvider()); c2.setDeleteOnRemove(true); var neu=Universe.get().makeWorld("probe2",Path.of("probeworld2"),c2).get(20,TimeUnit.SECONDS); neu.getChunkStore().getChunkSectionReferenceAtBlockAsync(8,8,8,4).get(20,TimeUnit.SECONDS);
    on(()->{ s().putComponent(spieler,com.hypixel.hytale.server.core.modules.entity.teleport.Teleport.getComponentType(),com.hypixel.hytale.server.core.modules.entity.teleport.Teleport.createForPlayer(neu,new org.joml.Vector3d(3.5,10,3.5),new Rotation3f())); return 0;}); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false)); Thread.sleep(500);
    gleich("alte Welt aufgeräumt",figuren(),"[]"); w=neu; bereit(pr); on(()->{ if(s().getComponent(spieler,ModelComponent.getComponentType())==null) s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch())); return 0;}); Thread.sleep(300); soll("in der neuen Welt",da); gleich("bleibt dort",wo()+figuren(),"3.5 10.0 3.5[]");
    ausstatten(); ohneEffekte(); on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); return 0;}); rechts(); soll("dort neu gestartet",FLIEGT); rechts(); gleich("und zurück",wo(),"8.5 10.0 8.5"); ohneEffekte();
    // Tod im Flug
    rechts(); hoehe(20); on(()->{ s().putComponent(spieler,DeathComponent.getComponentType(),DeathComponent.class.getDeclaredConstructors().length>0?tod():null); return 0;}); Thread.sleep(400); gleich("gestorben, Figur weg",figuren()+" "+on(()->effekte().hasEffect(EntityEffect.getAssetMap().getIndex("HB_Drone_Drin"))),"[] false");
    }
  }catch(Throwable t){fehler++; t.printStackTrace(); p("ABBRUCH "+t);} finally{ p("ENDE, Fehler: "+fehler); Runtime.getRuntime().halt(0);} }
  static DeathComponent tod()throws Exception{ var k=DeathComponent.class.getDeclaredConstructor(); k.setAccessible(true); return k.newInstance(); }
}
