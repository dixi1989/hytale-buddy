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
import com.hypixel.hytale.component.*; import com.hypixel.hytale.math.vector.*;
import java.lang.reflect.*; import java.nio.file.*; import java.util.*; import java.util.concurrent.*;
/** Prüft das Jetpack in einer echten Testwelt mit einer Spieler-Attrappe: anziehen, abheben, sinken, landen, ablegen, Sonderfälle.
 * Die Attrappe bewegt sich nicht selbst. Was das Spiel melden würde (Sprung, Ducken, Höhe), setzt der Test. */
public class JetpackProbe extends JavaPlugin {
  World w; Ref<EntityStore> spieler; com.hypixel.hytale.server.core.io.handlers.game.GamePacketHandler griff; int fehler; final Map<String,Integer> pakete=new ConcurrentHashMap<>(); final List<String> nachrichten=Collections.synchronizedList(new ArrayList<>());
  public JetpackProbe(JavaPluginInit i){super(i);}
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
  String ist()throws Exception{ return on(()->{ var e=s().getComponent(spieler,MovementManager.getComponentType()).getSettings(); var l=new TreeSet<String>(); for(var x:effekte().getActiveEffects().values()) l.add(EntityEffect.getAssetMap().getAsset(x.getEntityEffectIndex()).getId().replace("HB_Jetpack_",""));
    return e.fly+" "+(int)e.horizontalFlySpeed+(e.dragCoefficient>s().getComponent(spieler,MovementManager.getComponentType()).getDefaultSettings().dragCoefficient?" gebremst":"")+(lage().flying?" fliegt":"")+" "+l; }); }
  void soll(String was,String soll)throws Exception{ gleich(was,ist(),soll); }
  void gleich(String was,Object ist,Object soll){ boolean gut=String.valueOf(ist).equals(String.valueOf(soll)); if(!gut) fehler++; p((gut?"gut    ":"FEHLER ")+was+": "+ist+(gut?"":"   erwartet: "+soll)); }
  void setze(java.util.function.Consumer<MovementStates> f)throws Exception{ on(()->{f.accept(lage());return 0;}); Thread.sleep(200); }
  void hoehe(double y)throws Exception{ on(()->{ s().getComponent(spieler,TransformComponent.getComponentType()).setPosition(new org.joml.Vector3d(8.5,y,8.5)); return 0;}); Thread.sleep(200); }
  void taste(InputActionTrigger t)throws Exception{ griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientInputAction("HytaleBuddy_Jetpack_Down",t)); Thread.sleep(200); }
  void ruestung(String id)throws Exception{ on(()->{ var i=s().getComponent(spieler,InventoryComponent.Armor.getComponentType()).getInventory(); short f=(short)ItemArmorSlot.Chest.ordinal(); if(id==null) i.removeItemStackFromSlot(f); else i.setItemStackForSlot(f,new ItemStack(id,1)); return 0;}); Thread.sleep(250); }
  String traegt()throws Exception{ return on(()->{ var i=s().getComponent(spieler,InventoryComponent.Armor.getComponentType()).getInventory().getItemStack((short)1); return i==null||i.isEmpty()?"nichts":i.getItemId(); }); }
  String hand()throws Exception{ return on(()->{ var i=InventoryComponent.getItemInHand(s(),spieler); return i==null||i.isEmpty()?"nichts":i.getItemId(); }); }
  void inHand(String id)throws Exception{ on(()->{ var h=s().getComponent(spieler,InventoryComponent.Hotbar.getComponentType()); h.getInventory().setItemStackForSlot((short)0,new ItemStack(id,1)); h.setActiveSlot((byte)0,spieler,s()); return 0;}); Thread.sleep(200); }
  /** Macht dasselbe wie das "EquipItem" des Spiels. Mit einer Attrappe ohne echtes Spiel lässt sich diese Aktion selbst nicht auslösen. */
  void rechtsklick()throws Exception{ on(()->s().getComponent(spieler,InventoryComponent.Hotbar.getComponentType()).getInventory().moveItemStackFromSlot((short)0,1,s().getComponent(spieler,InventoryComponent.Armor.getComponentType()).getInventory())); Thread.sleep(300); }
  float leben()throws Exception{ return on(()->s().getComponent(spieler,EntityStatMap.getComponentType()).get(com.hypixel.hytale.server.core.modules.entitystats.asset.EntityStatType.getAssetMap().getIndex("Health")).get()); }
  float schaden(String art,float n)throws Exception{ float vor=leben(); on(()->{ DamageSystems.executeDamage(spieler,s(),new Damage(Damage.NULL_SOURCE,com.hypixel.hytale.server.core.modules.entity.damage.DamageCause.getAssetMap().getAsset(art),n)); return 0;}); Thread.sleep(300); return vor-leben(); }
  int sitz()throws Exception{ return on(()->s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.Player.getComponentType()).getMountEntityId()); }
  /** Alle Bewegungswerte, so wie sie der Spieler zuletzt bekommen hat. */
  String werte()throws Exception{ return on(()->{ var e=s().getComponent(spieler,MovementManager.getComponentType()).getSettings(); var t=new StringBuilder(); for(Field f:e.getClass().getFields()) if(!java.lang.reflect.Modifier.isStatic(f.getModifiers())) t.append(f.getName()).append('=').append(f.get(e)).append(' '); return t.toString(); }); }
  /** Drueckt die Benutzen-Taste, so wie es das Spiel macht: mit der Aktion, die das NPC fuer "Use" meldet. Meldet es keine Benutzbarkeit, passiert nichts. */
  void druecke(String... rollen)throws Exception{ on(()->{ var l=new ArrayList<Ref<EntityStore>>(); s().forEachChunk(com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType(),(k,b)->{for(int i=0;i<k.size();i++) if(List.of(rollen).contains(k.getComponent(i,com.hypixel.hytale.server.npc.components.NPCComponent.getComponentType()).getRoleName())) l.add(k.getReferenceTo(i));});
      if(l.isEmpty()){ p("FEHLER, kein Fahrzeug da"); return 0; } var r=l.get(0);
      if(s().getComponent(r,com.hypixel.hytale.server.core.modules.entity.component.Interactable.getComponentType())==null){ com.hypixel.hytale.server.npc.role.support.StateSupport.get(r,s()).addInteraction(spieler); return 0; } // Kids-Vehicles bis 2.1.0: Einsteigen ueber die NPC-Rolle
      var m=s().getComponent(spieler,com.hypixel.hytale.server.core.modules.interaction.InteractionModule.get().getInteractionManagerComponent()); var c=InteractionContext.forInteraction(m,spieler,InteractionType.Use,s()); c.getMetaStore().putMetaObject(com.hypixel.hytale.server.core.modules.interaction.interaction.config.Interaction.TARGET_ENTITY,r);
      m.queueExecuteChain(m.initChain(InteractionType.Use,c,com.hypixel.hytale.server.core.modules.interaction.interaction.config.RootInteraction.getRootInteractionOrUnknown(s().getComponent(r,com.hypixel.hytale.server.core.modules.interaction.Interactions.getComponentType()).getInteractionId(InteractionType.Use)),false)); return 0;}); Thread.sleep(900); }
  void aufsteigen()throws Exception{ druecke("Sportwagen","Traktor","Motorcycle","EScooter","RocketCar"); }
  void absteigen()throws Exception{ on(()->{ com.hypixel.hytale.builtin.mounts.MountPlugin.checkDismountNpc(s(),spieler,s().getComponent(spieler,com.hypixel.hytale.server.core.entity.entities.Player.getComponentType())); return 0;}); Thread.sleep(500); }
  void run(){ try{
    WorldConfig c=new WorldConfig(); c.setWorldGenProvider(new FlatWorldGenProvider(FlatWorldGenProvider.DEFAULT_TINT,new FlatWorldGenProvider.Layer[]{new FlatWorldGenProvider.Layer(0,10,"Env_Zone1_Plains","Teststein")})); c.setDeleteOnRemove(true);
    w=Universe.get().makeWorld("probe",Path.of("probeworld"),c).get(20,TimeUnit.SECONDS);
    for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++) w.getChunkStore().getChunkSectionReferenceAtBlockAsync(x*32+8,8,z*32+8,4).get(20,TimeUnit.SECONDS);
    var ch=(ChannelConnection)Proxy.newProxyInstance(getClass().getClassLoader(),new Class[]{ChannelConnection.class},this::kanal);
    var fertig=Universe.get().addPlayer(ch,"de-DE",new ProtocolVersion(0),new PlayerAuthentication(UUID.randomUUID(),"Test"),4); Thread.sleep(1500); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,false));
    PlayerRef pr=fertig.get(20,TimeUnit.SECONDS); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientReady(true,true)); Thread.sleep(500); spieler=pr.getReference(); p("Spieler da: "+(spieler!=null&&spieler.isValid()));
    on(()->{ var mensch=com.hypixel.hytale.server.core.asset.type.model.config.Model.createUnitScaleModel(com.hypixel.hytale.server.core.asset.type.model.config.ModelAsset.getAssetMap().getAsset("Warp"));
      s().putComponent(spieler,ModelComponent.getComponentType(),new ModelComponent(mensch)); s().putComponent(spieler,BoundingBox.getComponentType(),new BoundingBox(mensch.getBoundingBox())); return 0;}); hoehe(10);
    String ohne=ist(); p("ohne Jetpack: "+ohne); setze(l->l.extraJumpsUsed=1); soll("ohne Jetpack hebt nichts ab",ohne); setze(l->l.extraJumpsUsed=0); nachrichten.clear();
    inHand("HB_Jetpack"); soll("nur in der Hand",ohne); rechtsklick(); gleich("Rechtsklick zieht es an",traegt()+", Hand "+hand(),"HB_Jetpack, Hand nichts"); soll("angezogen","Allowed 13 []"); gleich("Hinweis",nachrichten,"[server.jetpack.start]");
    int vor=pakete.values().stream().mapToInt(i->i).sum(); int einst=pakete.getOrDefault("UpdateMovementSettings",0); Thread.sleep(1000); gleich("im Stand keine neuen Bewegungswerte",pakete.getOrDefault("UpdateMovementSettings",0)-einst,0);
    setze(l->l.extraJumpsUsed=1); soll("Sprungzähler am Boden","Allowed 13 []"); setze(l->l.extraJumpsUsed=0);
    hoehe(12); soll("normal gesprungen","Allowed 13 []"); setze(l->l.extraJumpsUsed=1); soll("in der Luft noch einmal gesprungen","Allowed 13 fliegt [Flammen]"); setze(l->l.extraJumpsUsed=0); hoehe(30); soll("oben","Allowed 13 fliegt [Flammen]");
    int kl=pakete.getOrDefault("PlaySoundEventEntity",0); Thread.sleep(3200); int neu=pakete.getOrDefault("PlaySoundEventEntity",0)-kl; gleich("Klang in 3,2 Sekunden wiederholt",neu==2||neu==3,true);
    setze(l->l.crouching=true); soll("ducken in der Luft (sinkt das Spiel selbst)","Allowed 13 fliegt [Flammen]"); hoehe(10); soll("mit Ducken gelandet","Allowed 13 []"); setze(l->l.crouching=false);
    hoehe(12); setze(l->l.flying=true); soll("Doppelsprung des Spiels","Allowed 13 fliegt [Flammen]"); hoehe(10); soll("Boden berührt, ohne runter zu drücken","Allowed 13 fliegt [Flammen]"); hoehe(30);
    Thread.sleep(2000); soll("oben stillgestanden","Allowed 13 fliegt [Flammen]"); for(int i=0;i<5;i++){ hoehe(10+.01*i); on(()->{ var o=s().getComponent(spieler,TransformComponent.getComponentType()); var q=new org.joml.Vector3d(o.getPosition()); q.x+=1.5; o.setPosition(q); return 0;}); Thread.sleep(300); } soll("dicht am Boden unterwegs","Allowed 13 fliegt [Flammen]");
    hoehe(10.2); Thread.sleep(1700); soll("gelandet und stillgestanden, ohne Taste","Allowed 13 []"); hoehe(30); setze(l->l.flying=true);
    for(String n:List.of("Mech","Dragon","Drone")){ var id="HytaleBuddy_"+n+"_Down"; griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientInputAction(id,InputActionTrigger.Started)); Thread.sleep(200); soll("Knopf kommt als "+n+" an","Disabled 13 gebremst [Flammen]"); griff.handle(new com.hypixel.hytale.protocol.packets.player.ClientInputAction(id,InputActionTrigger.Completed)); Thread.sleep(200); soll("losgelassen","Allowed 13 fliegt [Flammen]"); }
    taste(InputActionTrigger.Started); soll("Taste runter gehalten","Disabled 13 gebremst [Flammen]"); taste(InputActionTrigger.Completed); soll("losgelassen, schwebt wieder","Allowed 13 fliegt [Flammen]");
    taste(InputActionTrigger.Started); hoehe(10); soll("mit Taste gelandet","Allowed 13 []"); taste(InputActionTrigger.Canceled); soll("Taste danach los","Allowed 13 []");
    taste(InputActionTrigger.Started); hoehe(12); soll("Taste im normalen Sprung","Allowed 13 []"); taste(InputActionTrigger.Completed); setze(l->l.flying=true); setze(l->l.flying=false); soll("Doppelsprung schaltet in der Luft aus","Allowed 13 []");
    gleich("Fallschaden mit Jetpack",schaden("Fall",40),0f); float n=schaden("Physical",20); gleich("anderer Schaden 15 Prozent weniger",Math.round(n),17);
    hoehe(30); setze(l->l.flying=true); ruestung(null); soll("in der Luft abgelegt",ohne.replace("[]","[Fallschutz]")); gleich("Fallschaden danach",schaden("Fall",40),0f); on(()->{effekte().clearEffects(spieler,s());return 0;}); gleich("Fallschaden ohne alles",schaden("Fall",10),10f);
    hoehe(30); ruestung("HB_Jetpack"); setze(l->l.flying=true); taste(InputActionTrigger.Started); ruestung(null); soll("beim Sinken abgelegt",ohne.replace("[]","[Fallschutz]")); taste(InputActionTrigger.Completed); on(()->{effekte().clearEffects(spieler,s());return 0;});
    // Neu geladene Welt: Flugwerte weg, Flammen noch gespeichert
    ruestung("HB_Jetpack"); setze(l->l.flying=true); on(()->{ s().getComponent(spieler,MovementManager.getComponentType()).resetDefaultsAndUpdate(spieler,s()); lage().flying=false; return 0;}); Thread.sleep(200); soll("Welt neu geladen","Allowed 13 []");
    // Zusammen mit dem Flug-Mech: Das Jetpack ruht, danach geht es wieder
    var karte=EntityEffect.getAssetMap(); for(String mech:List.of("Flugmech_Drin","Mech_Drin")){ setze(l->l.flying=true); on(()->effekte().addInfiniteEffect(spieler,karte.getIndex(mech),karte.getAsset(mech),s())); Thread.sleep(400); String a=ist(); int u=pakete.getOrDefault("UpdateMovementSettings",0); Thread.sleep(700);
      soll(mech,mech.startsWith("Flug")?"Forced 15 fliegt [Flugmech_Drin]":a.contains("Allowed")||a.contains("Flammen")?"kein Jetpack":a); gleich("kein Streit um die Bewegungswerte",pakete.getOrDefault("UpdateMovementSettings",0)-u,0);
      on(()->{effekte().removeEffect(spieler,karte.getIndex(mech),s());return 0;}); Thread.sleep(400); setze(l->l.flying=false); soll("danach","Allowed 13 []"); }
    ruestung(null); on(()->{effekte().clearEffects(spieler,s());return 0;});
    // Kreativmodus: Fliegen bleibt nach dem Ablegen an
    on(()->{ com.hypixel.hytale.server.core.entity.entities.Player.setGameMode(spieler,GameMode.Creative,s()); return 0;}); Thread.sleep(300); setze(l->l.flying=true); String kreativ=ist(); ruestung("HB_Jetpack"); soll("Kreativmodus","Allowed 13 fliegt [Flammen]"); ruestung(null); soll("Kreativmodus, abgelegt",kreativ);
    // Auf einem Fahrzeug oder Reittier: Dort gelten dessen Bewegungswerte, das Jetpack darf sie nicht anfassen
    on(()->{ com.hypixel.hytale.server.core.entity.entities.Player.setGameMode(spieler,GameMode.Adventure,s()); return 0;}); setze(l->l.flying=false); hoehe(10);
    on(()->com.hypixel.hytale.server.npc.NPCPlugin.get().spawnNPCWithSpaceValidation(s(),"Sportwagen",null,new org.joml.Vector3d(11.5,10,8.5),new Rotation3f(),null,true,false)); Thread.sleep(700);
    String zuFuss=werte(); aufsteigen(); String fahrt=werte(); gleich("aufgestiegen, andere Bewegungswerte",!fahrt.equals(zuFuss)&&sitz()!=0,true);
    ruestung("HB_Jetpack"); gleich("Jetpack beim Fahren angezogen",werte().equals(fahrt),true); setze(l->l.extraJumpsUsed=1); setze(l->l.extraJumpsUsed=0); hoehe(12); setze(l->l.extraJumpsUsed=1); gleich("beim Fahren in der Luft gesprungen",werte().equals(fahrt)+" "+ist().contains("Flammen"),"true false"); setze(l->l.extraJumpsUsed=0);
    ruestung(null); gleich("beim Fahren abgelegt",werte().equals(fahrt),true); ruestung("HB_Jetpack"); hoehe(10); absteigen(); soll("abgestiegen","Allowed 13 []"); nachrichten.clear();
    hoehe(12); setze(l->l.extraJumpsUsed=1); soll("danach abgehoben","Allowed 13 fliegt [Flammen]"); setze(l->l.extraJumpsUsed=0); hoehe(10); aufsteigen(); { var a=fahrt.split(" "); var b=werte().split(" "); for(int i=0;i<a.length;i++) if(!a[i].equals(b[i])) p("anders: "+a[i]+" -> "+b[i]); } gleich("im Flug aufgestiegen",werte().equals(fahrt)+" "+ist().contains("Flammen"),"true false");
    absteigen(); setze(l->l.flying=false); soll("wieder abgestiegen","Allowed 13 []"); aufsteigen(); gleich("zu Fuß mit Jetpack aufgestiegen",werte().equals(fahrt),true); absteigen(); soll("und abgestiegen","Allowed 13 []"); gleich("kein neuer Hinweis beim Absteigen",nachrichten.contains("server.jetpack.start"),false); ruestung(null); gleich("abgelegt wie vorher zu Fuß",werte().equals(zuFuss),true);
    if(Item.getAssetMap().getAsset("Testpanzer")!=null){ ruestung("Testpanzer"); inHand("HB_Jetpack"); rechtsklick(); p("Rechtsklick mit angezogenem Brustpanzer: trägt "+traegt()+", Hand "+hand()); }
  }catch(Throwable t){fehler++; t.printStackTrace(); p("ABBRUCH "+t);} finally{ p("ENDE, Fehler: "+fehler); Runtime.getRuntime().halt(0);} }
}
