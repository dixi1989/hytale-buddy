package hytalebuddy.football;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.protocol.InteractionType;
import com.hypixel.hytale.server.core.entity.InteractionContext;
import com.hypixel.hytale.server.core.modules.interaction.interaction.CooldownHandler;
import com.hypixel.hytale.server.core.modules.interaction.interaction.config.SimpleInstantInteraction;
import com.hypixel.hytale.server.core.universe.PlayerRef;

/** Alles, was ein Spieler drücken kann. Außerhalb des Stadions passiert nichts. */
abstract class Knopf extends SimpleInstantInteraction {
    abstract void druecken(Spiel spiel, PlayerRef spieler);

    @Override
    protected void firstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {
        var puffer = context.getCommandBuffer();
        if (puffer == null) return;
        PlayerRef spieler = puffer.getComponent(context.getEntity(), PlayerRef.getComponentType());
        var welt = puffer.getExternalData().getWorld();
        if (spieler == null || !Spiel.istStadion(welt)) return;
        welt.execute(() -> druecken(Spiel.von(welt), spieler));
    }

    /** Die Vorhersage soll nichts auslösen, sonst zählt ein Druck doppelt. */
    @Override
    protected void simulateFirstRun(InteractionType art, InteractionContext context, CooldownHandler pause) {}

    public static class Schuss extends Knopf {
        public static final BuilderCodec<Schuss> CODEC = BuilderCodec.builder(Schuss.class, Schuss::new, SimpleInstantInteraction.CODEC)
                .append(new KeyedCodec<>("Kraft", Codec.INTEGER), (s, k) -> s.kraft = k, s -> s.kraft).add().build();
        private int kraft;

        @Override
        void druecken(Spiel spiel, PlayerRef spieler) {
            spiel.schuss(spieler, kraft > 0);
        }
    }

    public static class Trick extends Knopf {
        public static final BuilderCodec<Trick> CODEC = BuilderCodec.builder(Trick.class, Trick::new, SimpleInstantInteraction.CODEC).build();

        @Override
        void druecken(Spiel spiel, PlayerRef spieler) {
            spiel.trick(spieler);
        }
    }

    public static class Start extends Knopf {
        public static final BuilderCodec<Start> CODEC = BuilderCodec.builder(Start.class, Start::new, SimpleInstantInteraction.CODEC)
                .append(new KeyedCodec<>("Stufe", Codec.INTEGER), (s, n) -> s.stufe = n, s -> s.stufe).add().build();
        private int stufe = 1;

        @Override
        void druecken(Spiel spiel, PlayerRef spieler) {
            spiel.starten(spieler, stufe);
        }
    }
}
