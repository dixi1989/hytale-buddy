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
import com.hypixel.hytale.server.core.inventory.*; import com.hypixel.hytale.server.core.entity.effect.*; import com.hypixel.hytale.server.core.asset.type.entityeffect.config.EntityEffect;
import java.lang.reflect.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prüft alle Fahrzeuge in einer echten Testwelt mit einer Spieler-Attrappe: hinstellen, einsteigen, fahren, Haltung, Raketen, Tricks, aussteigen.
 *  -Dfahrzeuge=RocketCar prüft nur dieses. -Dmodus=alt legt mit den alten Mods eine Welt mit geparkten Fahrzeugen an, -Dmodus=neu öffnet sie mit der neuen Mod. */
public class FahrzeugProbe extends JavaPlugin {
  static final String[] ALLE=System.getProperty("fahrzeuge","Sportwagen,Traktor,Motorcycle,EScooter,RocketCar,BMX").split(","); static final String MODUS=System.getProperty("modus","");
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; final List<String> hinweise=Collections.synchronizedList(new ArrayList<>()); final List<String> pakete=Collections.synchronizedList(new ArrayList<>());
  public FahrzeugProbe(JavaPluginInit i){super(i);}
  @Override protected void setup(){ getEventRegistry().registerGlobal(com.hypixel.hytale.server.core.event.events.player.PlayerConnectEvent.class,e->e.setWorld(w)); Thread t=new Thread(()->{try{Thread.sleep(5000);}catch(Exception e){} run();}); t.setDaemon(true); t.start(); }
  void p(String s){System.out.println("PROBE "+s);}
  <T> T on(Callable<T> c)throws Exception{ CompletableFuture<T> f=new CompletableFuture<>(); w.execute(()->{try{f.complete(c.call());}catch(Throwable t){t.printStackTrace();f.complete(null);}}); return f.get(20,TimeUnit.SECONDS); }
  Store<EntityStore> s(){return w.getEntityStore().getStore();}
  Object kanal(Object self,Method m,Object[] a){
    if(m.getName().startsWith("write")) for(Object o:a[0] instanceof Object[] x?x:new Object[]{a[0]}){ if(o instanceof EntityUpdates q&&q.updates!=null) for(var u:q.updates) if(u.updates!=null) for(var k:u.updates){ if(k instanceof InteractableUpdate i) hinweise.add(u.networkId+" F-Hinweis "+i.interactionHint); if(k instanceof InteractionsUpdate i) hinweise.add(u.networkId+" F "+(i.interactions==null?null:i.interactions.get(InteractionType.Use))+" "+i.interactionHint); }
      if(o.getClass().getSimpleName().equals("ServerMessage")) nachrichten.add(text(o)); if(o.getClass().getSimpleName().equals("Notification")) meldungen.add(text(o)); if(o instanceof ChangeVelocity q) stoesse.add(q.changeType+" "+q.y); if(o instanceof PlayAnimation q) pakete.add(q.slot+":"+q.itemAnimationsId+"/"+q.animationId); if(o instanceof CachedPacket<?> q&&(q.getPacketType()==PlayAnimation.class||q.getPacketType()==MountNPC.class)) pakete.add(q.getPacketType()==MountNPC.class?"AUFSTEIGEN":"HALTUNG ENDE"); }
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
  final List<String> meldungen=Collections.synchronizedList(new ArrayList<>()),stoesse=Collections.synchronizedList(new ArrayList<>());
  final List<String> nachrichten=Collections.synchronizedList(new ArrayList<>());
  String text(Object o){ try{ for(Field f:o.getClass().getFields()) if(f.getName().equals("message")){ Object m=f.get(o); return String.valueOf(m.getClass().getField("messageId").get(m)).replace("server.rocketcar.","").replace("server.bmx.",""); } }catch(Exception e){return e.toString();} return "?"; }
  /** So lange haelt die Attrappe den Knopf gedrueckt (Sekunden). */
  volatile float halten=.1f;
  Object laden(Object ziel,Method m,Object[] a)throws Throwable{ if(m.getName().equals("isCharging")) return (Float)a[1]<halten; if(m.getName().equals("getChargeValue")) return a[1]; return m.invoke(ziel,a); }
  com.hypixel.hytale.server.core.modules.interaction.IInteractionSimulationHandler knopfdruck(){ var art=com.hypixel.hytale.server.core.modules.interaction.IInteractionSimulationHandler.class; var npc=new NPCInteractionSimulationHandler();
    return art.cast(Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{art},(x,m,a)->laden(npc,m,a))); }
  /** Drueckt einen Knopf mit dem Gegenstand, den die Attrappe in der Hand hat: mit der Aktion, die in diesem Gegenstand steht. */
  void knopf(InteractionType t,BlockPosition ziel)throws Exception{ on(()->{ var hand=InventoryComponent.getItemInHand(s(),spieler); var wurzel=hand==null?null:hand.getItem().getInteractions().get(t); if(wurzel==null){ p("FEHLER, kein "+t+" am Gegenstand in der Hand"); return 0; }
      var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,t,s()); if(ziel!=null){ c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,ziel); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,ziel); }
      var kette=m.initChain(t,c,RootInteraction.getRootInteractionOrUnknown(wurzel),false);
      if(t==InteractionType.Use) for(int i=0;i<4;i++){ var antwort=new InteractionSyncData(); antwort.entityId=-1; var feld=InteractionEntry.class.getDeclaredField("clientState"); feld.setAccessible(true); feld.set(kette.getOrCreateInteractionEntry(i),antwort); } // Das echte Spiel meldet, was der Spieler anschaut. Hier: nichts.
      m.queueExecuteChain(kette); return 0;}); }
  void gleich(String was,Object ist,Object soll){ boolean g=String.valueOf(ist).equals(String.valueOf(soll)); p((g?"gut    ":"FEHLER ")+was+": "+ist+(g?"":", erwartet "+soll)); }
  void fach(int n)throws Exception{ on(()->{ s().getComponent(spieler,InventoryComponent.Hotbar.getComponentType()).setActiveSlot((byte)n,spieler,s()); return 0;}); }
  void inFach(int n,String id)throws Exception{ on(()->{ s().getComponent(spieler,InventoryComponent.Hotbar.getComponentType()).getInventory().setItemStackForSlot((short)n,id==null?ItemStack.EMPTY:new ItemStack(id,1)); return 0;}); }
  EffectControllerComponent effekte(){ return s().getComponent(spieler,EffectControllerComponent.getComponentType()); }
  boolean hat(String e){ int i=EntityEffect.getAssetMap().getIndex(e); return i!=Integer.MIN_VALUE&&effekte().hasEffect(i); }
  int rollen(String name){ int[] n={0}; s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) if(c.getComponent(i,NPCComponent.getComponentType()).getRoleName().equals(name)) n[0]++;}); return n[0]; }
  /** Figuren am Lenkrad: alles, was mitfaehrt. */
  int figuren(){ int[] n={0}; s().forEachChunk(com.hypixel.hytale.builtin.mounts.MountedComponent.getComponentType(),(c,b)->{n[0]+=c.size();}); return n[0]; }
  /** Das BMX-Rad: einsteigen wie beim Raketenauto, links klicken macht einen Trick nach dem anderen. */
  String rad()throws Exception{ return on(()->(hat("BMX_Drin")?"drin":"draussen")+" "+rollen("BMX")+" "+figuren()+" "+s().getComponent(spieler,ModelComponent.getComponentType()).getModel().getModelAssetId()+" "+tempo()); }
  void boden(boolean ja)throws Exception{ on(()->{ var m=new MovementStates(); m.onGround=ja; m.running=true; s().getComponent(spieler,com.hypixel.hytale.server.core.entity.movement.MovementStatesComponent.getComponentType()).setMovementStates(m); return 0;}); }
  void aufsRad()throws Exception{ aufraeumen(); inFach(0,"Vehicle_BMX"); fach(0); stelleHin("BMX",12.5,8.5); einsteigen(); }
  void bmxrad()throws Exception{ String drin="drin 0 1 BMX_Fahrt 10.0",draussen="draussen 1 0 Warp 5.5",weg="draussen 0 0 Warp 5.5";
    for(var g:new GameMode[]{GameMode.Adventure,GameMode.Creative}){ modus(g); aufraeumen(); inFach(0,"Vehicle_BMX"); fach(0); neu(); meldungen.clear();
      knopf(InteractionType.Primary,null); Thread.sleep(300); gleich(g+" Trick zu Fuss",nachrichten+" "+neu()+" "+meldungen,"[hinweis] [] []"); nachrichten.clear();
      knopf(InteractionType.Secondary,BODEN); Thread.sleep(1500); gleich("hingestellt",rad(),draussen); einsteigen(); gleich("aufgestiegen",rad()+" "+nachrichten,drin+" [start]");
      knopf(InteractionType.Use,null); Thread.sleep(700); gleich("Benutzen-Taste steigt ab",rad(),draussen); }
    modus(GameMode.Adventure); aufsRad(); Thread.sleep(500); String[] tricks={"Wheelie","Spin360","Backflip","Tailwhip","Barspin","Superman","Wheelie"};
    for(int i=0;i<tricks.length;i++){ boden(true); neu(); stoesse.clear(); meldungen.clear(); boolean halb=i==1; knopf(InteractionType.Primary,null); Thread.sleep(350); if(halb){ knopf(InteractionType.Primary,null); Thread.sleep(350); }
      String t=tricks[i]; var p=new ArrayList<>(neu()); p.removeIf(x->x.endsWith("BMX_Fahren")); gleich("Trick "+(i+1)+(halb?", zweiter Druck mittendrin zaehlt nicht":""),p+" "+meldungen+" "+stoesse,"[Action:HytaleBuddy_Fahrer/BMX_Rad_"+t+", Action:HytaleBuddy_Fahrer/BMX_"+t+"] [trick."+t+"] "+(t.equals("Wheelie")?"[]":"[Add 15.0]"));
      Thread.sleep(1500); p("  danach "+neu()); }
    boden(false); stoesse.clear(); neu(); knopf(InteractionType.Primary,null); Thread.sleep(1400); gleich("Trick in der Luft: kein zweiter Sprung",stoesse+" "+neu().size(),"[] 3"); boden(true);
    knopf(InteractionType.Primary,null); Thread.sleep(300); neu(); fach(1); on(()->{ effekte().clearEffects(spieler,s()); return 0;}); Thread.sleep(300); gleich("Absteigen mitten im Trick",rad()+" "+neu(),weg+" [HALTUNG ENDE]"); fach(0);
    aufsRad(); knopf(InteractionType.Ability1,null); Thread.sleep(500); gleich("Turbo",on(this::tempo),"20.0"); Thread.sleep(2700); gleich("Turbo vorbei",on(this::tempo),"10.0");
    halten=5; knopf(InteractionType.Secondary,BODEN); Thread.sleep(1500); gleich("rechts halten",rad(),draussen); halten=.1f;
    aufsRad(); fach(1); Thread.sleep(3600); gleich("laenger weggelegt",rad(),draussen); fach(0);
    aufsRad(); stelleHin("RocketCar",4.5,8.5); einsteigen(); gleich("auf dem Rad ins Raketenauto",rad()+" "+on(()->hat("RocketCar_Drin")),drin+" false"); aufraeumen(); inFach(0,null); }
  /** Drin, geparkte Raketenautos, Figuren am Lenkrad, Aussehen, Tempo. */
  String auto()throws Exception{ return on(()->(hat("RocketCar_Drin")?"drin":"draussen")+" "+rollen("RocketCar")+" "+figuren()+" "+s().getComponent(spieler,ModelComponent.getComponentType()).getModel().getModelAssetId()+" "+tempo()); }
  static final String DRIN="drin 0 1 RocketCar_Fahrt 14.5",DRAUSSEN="draussen 1 0 Warp 5.5",EINGEPACKT="draussen 0 0 Warp 5.5";
  void aufraeumen()throws Exception{ on(()->{ effekte().clearEffects(spieler,s()); return 0;}); Thread.sleep(200); weg(); ort(8.5,10,8.5); nachrichten.clear(); }
  void ort(double x,double y,double z)throws Exception{ on(()->{ s().tryRemoveComponent(spieler,com.hypixel.hytale.server.core.modules.entity.teleport.PendingTeleport.getComponentType()); s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(x,y,z)); return 0;}); }
  void blick(float hoch,float kurs)throws Exception{ on(()->{ s().getComponent(spieler,HeadRotation.getComponentType()).setRotation(new Rotation3f((float)Math.toRadians(hoch),kurs,0)); s().getComponent(spieler,TransformComponent.getComponentType()).setRotation(new Rotation3f(0,kurs,0)); return 0;}); }
  void stelleHin(String art,double x,double z)throws Exception{ on(()->NPCPlugin.get().spawnNPCWithSpaceValidation(s(),art,null,new org.joml.Vector3d(x,10,z),new Rotation3f(),null,true,false)); Thread.sleep(700); }
  static final BlockPosition BODEN=new BlockPosition(12,9,8);
  void rein()throws Exception{ aufraeumen(); inFach(0,"Vehicle_RocketCar"); fach(0); stelleHin("RocketCar",12.5,8.5); einsteigen(); }
  /** Das Raketenauto: Der Spieler wird selbst zum Auto, so wie im Mech. */
  void raketenauto()throws Exception{
    var menschlich=on(this::tempo); gleich("zu Fuss",menschlich,"5.5");
    for(var g:new GameMode[]{GameMode.Adventure,GameMode.Creative}){ modus(g); aufraeumen(); inFach(0,"Vehicle_RocketCar"); fach(0);
      knopf(InteractionType.Primary,null); Thread.sleep(300); gleich(g+" Feuern zu Fuss",nachrichten+" "+raketen(200),"[hinweis] 0 Raketen"); nachrichten.clear();
      knopf(InteractionType.Secondary,BODEN); Thread.sleep(1500); gleich("hingestellt",auto(),DRAUSSEN); einsteigen(); gleich("eingestiegen",auto()+" "+nachrichten,DRIN+" [start]"); nachrichten.clear();
      gleich("fliegt nicht",on(()->s().getComponent(spieler,MovementManager.getComponentType()).getSettings().fly),"Disabled");
      knopf(InteractionType.Use,null); Thread.sleep(700); gleich("Benutzen-Taste steigt aus",auto(),DRAUSSEN);
      gleich("Fliegen wie vorher",on(()->s().getComponent(spieler,MovementManager.getComponentType()).getSettings().fly),g==GameMode.Creative?"Allowed":"Disabled"); }
    modus(GameMode.Adventure);
    rein(); halten=5; knopf(InteractionType.Secondary,BODEN); Thread.sleep(1500); gleich("rechts halten, Blick auf den Boden",auto(),DRAUSSEN);
    rein(); nachrichten.clear(); knopf(InteractionType.Secondary,null); Thread.sleep(1500); gleich("rechts halten, Blick in die Luft",auto()+" "+nachrichten,EINGEPACKT+" [eingepackt]"); halten=.1f;
    rein(); nachrichten.clear(); knopf(InteractionType.Secondary,BODEN); Thread.sleep(900); gleich("rechts kurz",auto()+" "+nachrichten,DRIN+" [start]");
    nachrichten.clear(); fach(1); Thread.sleep(1500); gleich("weggelegt",auto()+" "+nachrichten,DRIN+" [weggelegt]"); fach(0); Thread.sleep(2200); gleich("wieder in der Hand",auto(),DRIN);
    fach(1); Thread.sleep(3500); gleich("laenger weggelegt",auto(),DRAUSSEN); fach(0);
    rein(); knopf(InteractionType.Ability1,null); Thread.sleep(500); gleich("Turbo",on(this::tempo),"29.0"); Thread.sleep(2700); gleich("Turbo vorbei",on(this::tempo),"14.5");
    modus(GameMode.Creative); gleich("Modus beim Fahren gewechselt",auto(),DRIN); modus(GameMode.Adventure); gleich("und zurueck",auto(),DRIN);
    aufraeumen(); Thread.sleep(300); gleich("Befehl effect clear",auto(),EINGEPACKT);
    // Steuerung nicht im Inventar: kommt von selbst in die Tasche, solange Platz ist
    on(()->{ var t=InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST); for(short i=0;i<t.getCapacity();i++) t.setItemStackForSlot(i,ItemStack.EMPTY); return 0;}); stelleHin("RocketCar",12.5,8.5); einsteigen();
    gleich("ohne Gegenstand eingestiegen",auto()+" "+on(()->InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST).countItemStacks(x->x.getItemId().equals("Vehicle_RocketCar"))),DRIN+" 1"); aufraeumen();
    on(()->{ var t=InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST); for(short i=0;i<t.getCapacity();i++) t.setItemStackForSlot(i,new ItemStack("Vehicle_Traktor",1)); return 0;}); stelleHin("RocketCar",12.5,8.5); einsteigen();
    gleich("Inventar voll",auto()+" "+nachrichten,DRAUSSEN+" [voll]"); on(()->{ var t=InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST); for(short i=0;i<t.getCapacity();i++) t.setItemStackForSlot(i,ItemStack.EMPTY); return 0;});
    rein(); stelleHin("Traktor",4.5,8.5); einsteigen(); gleich("im Auto auf den Traktor",auto()+" "+on(this::sitz),DRIN+" 0");
    rein(); raketentest(); aufraeumen(); on(()->{ var t=InventoryComponent.getCombined(s(),spieler,InventoryComponent.HOTBAR_FIRST); for(short i=0;i<t.getCapacity();i++) t.setItemStackForSlot(i,ItemStack.EMPTY); return 0;}); blick(0,0); }
  void block(int x,int y,int z,String art){ var teil=w.getChunkStore().getChunkSectionReferenceAtBlock(x,y,z); var arten=com.hypixel.hytale.server.core.asset.type.blocktype.config.BlockType.getAssetMap(); int nr=arten.getIndex(art);
    com.hypixel.hytale.server.core.universe.world.chunk.BlockOperations.setBlock(w.getChunkStore(),teil,x,y,z,nr,arten.getAsset(nr),0,0,0); }
  float leben(Ref<EntityStore> r){ return r.isValid()&&s().getComponent(r,EntityStatMap.getComponentType())!=null?s().getComponent(r,EntityStatMap.getComponentType()).get(DefaultEntityStatTypes.getHealth()).get():-1; }
  /** Sammelt ms Millisekunden lang alle Raketen: Startort, Richtung und Zahl. */
  String raketen(int ms)throws Exception{ var alt=new HashSet<Ref<EntityStore>>(); on(()->{ s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) if(c.getComponent(i,TransformComponent.getComponentType()).getPosition().distance(s().getComponent(spieler,TransformComponent.getComponentType()).getPosition())>15) alt.add(c.getReferenceTo(i));}); return 0;}); var erst=new LinkedHashMap<Ref<EntityStore>,org.joml.Vector3d>(); var letzt=new HashMap<Ref<EntityStore>,org.joml.Vector3d>(); long e=System.currentTimeMillis()+ms;
    while(System.currentTimeMillis()<e){ on(()->{ s().forEachChunk(Projectile.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++){ var o=new org.joml.Vector3d(c.getComponent(i,TransformComponent.getComponentType()).getPosition()); if(alt.contains(c.getReferenceTo(i))) continue; erst.putIfAbsent(c.getReferenceTo(i),o); letzt.put(c.getReferenceTo(i),o); }}); return 0;}); Thread.sleep(12); }
    var t=new StringBuilder(erst.size()+" Raketen"); erst.forEach((r,a)->{ var z=letzt.get(r); t.append(String.format(" [%.1f %.1f %.1f nach %.1f %.1f %.1f]",a.x,a.y,a.z,z.x,z.y,z.z)); }); return t.toString(); }
  void raketentest()throws Exception{ fach(0);
    for(int i=0;i<4;i++){ float yaw=(float)(i*Math.PI/2); blick(0,yaw); knopf(InteractionType.Primary,null); p("Raketen, Kurs "+i*90+" Grad: "+on(()->PhysicsRichtung(yaw))+" "+raketen(500)); Thread.sleep(500); }
    blick(30,0); knopf(InteractionType.Primary,null); p("Blick 30 Grad hoch: "+raketen(350)); Thread.sleep(600); blick(-20,0); knopf(InteractionType.Primary,null); p("Blick 20 Grad nach unten: "+raketen(350)); Thread.sleep(600); blick(0,0);
    // Ziel: ein Traktor zehn Blöcke voraus, Kurs 0
    float vorher=on(()->leben(spieler)); stelleHin("Traktor",8.5,-3.5);
    var ziel=on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(NPCComponent.getComponentType(),(c,b)->{for(int i=0;i<c.size();i++) if("Traktor".equals(c.getComponent(i,NPCComponent.getComponentType()).getRoleName())) l.add(c.getReferenceTo(i));}); return l.get(0);});
    float zv=on(()->leben(ziel)); knopf(InteractionType.Primary,null); Thread.sleep(900); p("Ziel vorher "+zv+", nach zwei Raketen "+on(()->leben(ziel))); on(()->{ if(ziel.isValid()) s().removeEntity(ziel,RemoveReason.REMOVE); return 0;});
    // Wand direkt vor dem Auto
    for(double weit:new double[]{.85,1.5,2.5}){ int z=(int)Math.floor(8.5-weit)-1+(weit<1?1:0); ort(8.5,10,z+1+weit); on(()->{ for(int x=5;x<13;x++)for(int y=10;y<14;y++) block(x,y,z,"Teststein"); return 0;}); Thread.sleep(200); knopf(InteractionType.Primary,null); String r=raketen(700);
      p("Wand "+weit+" Bloecke vor der Mitte: "+r+" Stoss "+on(()->s().getComponent(spieler,KnockbackComponent.getComponentType())!=null)); on(()->{ for(int x=5;x<13;x++)for(int y=10;y<14;y++) block(x,y,z,"Empty"); return 0;}); Thread.sleep(300); }
    gleich("Fahrer heil",on(()->leben(spieler)),vorher); gleich("noch drin",auto(),DRIN); }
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
      s().putComponent(spieler,InteractionModule.get().getInteractionManagerComponent(),new InteractionManager(null,knopfdruck()));
      s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,10,8.5)); return 0;});
    p("zu Fuss: Tempo "+on(this::tempo));
    for(var g:new GameMode[]{GameMode.Adventure,GameMode.Creative}) for(String n:ALLE){ modus(g); if(n.equals("RocketCar")){ if(g==GameMode.Adventure){ p("---- "+n); raketenauto(); } continue; } if(n.equals("BMX")){ if(g==GameMode.Adventure){ p("---- "+n); bmxrad(); } continue; } p("---- "+n+" "+g); neu(); hinweise.clear();
      on(()->{ var m=s().getComponent(spieler,InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Secondary,s()); var b=new BlockPosition(12,9,8);
        c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK,b); c.getMetaStore().putMetaObject(Interaction.TARGET_BLOCK_RAW,b); m.queueExecuteChain(m.initChain(InteractionType.Secondary,c,RootInteraction.getRootInteractionOrUnknown("Root_"+n+"_Hinstellen"),false)); return 0;});
      Thread.sleep(1500); p("hingestellt: "+on(this::npcs));
      p("Hinweise "+hinweise); hinweise.clear(); einsteigen();
      int nr=on(this::sitz); p("aufgestiegen: "+(nr!=0)+", Tempo "+on(this::tempo)+", gesendet "+neu());
      bewege(nr,9,true,false); p("faehrt: "+on(this::npcs)+" gesendet "+neu()); bewege(nr,10,true,false); p("faehrt weiter: gesendet "+neu()); bewege(nr,11,false,true); p("Vollgas: gesendet "+neu()); bewege(nr,11,false,false); p("haelt an: gesendet "+neu());
      griff.handle(new Dismount(nr)); Thread.sleep(900); p("abgestiegen: "+(on(this::sitz)==0)+", Tempo "+on(this::tempo)+", "+on(this::npcs)+" gesendet "+neu());
      einsteigen(); p("wieder aufgestiegen: "+(on(this::sitz)!=0)+" gesendet "+neu());
      weg(); Thread.sleep(500); p("Fahrzeug unter dem Fahrer kaputt: sitzt "+(on(this::sitz)!=0)+", Tempo "+on(this::tempo)+" gesendet "+neu()); }
  }catch(Throwable t){t.printStackTrace();} finally{ if(!MODUS.equals("alt")){ p("ENDE"); Runtime.getRuntime().halt(0);} } }
}
