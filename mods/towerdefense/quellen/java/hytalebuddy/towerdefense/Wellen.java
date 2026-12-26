package hytalebuddy.towerdefense;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Welche Gegner in welcher Welle kommen. Eine neue Welle ist eine neue Zeile. */
final class Wellen {
    enum Gegner {
        //         Rolle      Münzen, Leben im Ziel, Flugtempo (0 = läuft, Tempo steht in gen.py), Abstand zum nächsten
        KOBOLD("Kobold", 7, 1, 0, 1.0f),
        WOLF("Wolf", 7, 1, 0, 0.9f),
        ORK("Ork", 14, 2, 0, 1.6f),
        GOLEM("Golem", 30, 3, 0, 1.8f),
        FLEDERMAUS("Fledermaus", 8, 1, 3.4f, 1.0f),
        GARGOYLE("Gargoyle", 18, 2, 2.6f, 1.6f),
        TROLL("Troll", 100, 8, 0, 2.5f),
        DRACHE("Schattendrache", 120, 8, 1.8f, 2.5f);

        final String rolle;
        final int lohn;
        final int schaden;
        final boolean fliegt;
        final float flugtempo;
        final float abstand;

        Gegner(String name, int lohn, int schaden, float flugtempo, float abstand) {
            this.rolle = "HB_TD_" + name;
            this.lohn = lohn;
            this.schaden = schaden;
            this.fliegt = flugtempo > 0;
            this.flugtempo = flugtempo;
            this.abstand = abstand;
        }
    }

    /** Zahl der Gegner je Welle, in der Reihenfolge von oben. Die letzten beiden sind die Endgegner. */
    private static final int[][] BURG = {
        {10, 0, 0, 0, 0, 0, 0, 0},
        {10, 4, 3, 0, 0, 0, 0, 0},
        {10, 0, 5, 0, 6, 0, 0, 0},
        {8, 10, 6, 1, 4, 0, 0, 0},
        {10, 0, 8, 0, 8, 2, 1, 0},
        {14, 12, 8, 2, 6, 2, 0, 0},
        {10, 8, 12, 3, 12, 4, 0, 0},
        {16, 14, 12, 5, 8, 7, 0, 0},
        {16, 16, 18, 6, 14, 9, 1, 0},
        {14, 16, 20, 8, 14, 12, 2, 1}};

    /** Die Schattenburg: längerer Weg, dafür mehr und zähere Gegner. */
    private static final int[][] SCHATTEN = {
        {12, 0, 0, 0, 0, 0, 0, 0},
        {8, 8, 2, 0, 0, 0, 0, 0},
        {10, 0, 7, 0, 6, 0, 0, 0},
        {10, 14, 6, 2, 0, 0, 0, 0},
        {8, 6, 8, 0, 12, 2, 0, 0},
        {12, 0, 14, 4, 6, 2, 0, 0},
        {0, 30, 10, 0, 10, 4, 0, 0},
        {14, 10, 12, 4, 8, 6, 1, 0},
        {16, 0, 20, 8, 10, 6, 0, 0},
        {10, 20, 16, 4, 22, 8, 0, 0},
        {20, 16, 20, 10, 8, 10, 0, 0},
        {16, 20, 18, 8, 16, 14, 2, 0},
        {24, 24, 24, 12, 16, 10, 0, 0},
        {16, 20, 24, 14, 20, 20, 2, 0},
        {20, 24, 26, 16, 20, 18, 3, 2}};

    static final int LEBEN = 20;
    /** Zeit zum Bauen, bevor die nächste Welle von selbst kommt. */
    static final float BAUZEIT = 45;

    final int startgeld;
    private final int[][] wellen;
    /** Um diesen Teil halten die Gegner mit jeder Welle mehr aus. */
    private final float haerter;
    /** So viel näher rücken die Gegner mit jeder Welle zusammen. */
    private final float enger;

    private Wellen(int[][] wellen, int startgeld, float haerter, float enger) {
        this.wellen = wellen;
        this.startgeld = startgeld;
        this.haerter = haerter;
        this.enger = enger;
    }

    static Wellen fuer(Karte karte) {
        return karte == Karte.SCHATTEN ? new Wellen(SCHATTEN, 300, 0.4f, 0.035f) : new Wellen(BURG, 200, 0.25f, 0.05f);
    }

    int anzahl() {
        return wellen.length;
    }

    float dichte(int welle) {
        return 0.9f - enger * welle;
    }

    int belohnung(int welle) {
        return 60 + 5 * welle;
    }

    /** Wer die Welle früher startet, bekommt für je zwei Sekunden eine Münze. */
    static int fruehstart(float rest) {
        return Math.max(0, (int) (rest / 2));
    }

    float haerte(int welle) {
        return 1 + haerter * welle;
    }

    /** Hinweis beim Start der Welle oder null. */
    String warnung(int welle) {
        if (hat(welle, Gegner.DRACHE)) return "boss.drache";
        if (hat(welle, Gegner.TROLL)) return "boss";
        for (Gegner g : Gegner.values()) if (g.fliegt && hat(welle, g)) return "flieger";
        return null;
    }

    /** Fliegen in dieser Welle Gegner mit? */
    boolean mitFliegern(int welle) {
        for (Gegner g : Gegner.values()) if (g.fliegt && hat(welle, g)) return true;
        return false;
    }

    private boolean hat(int welle, Gegner g) {
        return wellen[welle][g.ordinal()] > 0;
    }

    /** Die Gegner in der Reihenfolge, in der sie kommen: gut gemischt, die Endgegner zuletzt. */
    List<Gegner> gegner(int welle) {
        record Platz(double wann, Gegner art) {}
        var plaetze = new ArrayList<Platz>();
        for (Gegner g : Gegner.values()) {
            int anzahl = wellen[welle][g.ordinal()];
            boolean endgegner = g == Gegner.TROLL || g == Gegner.DRACHE;
            for (int i = 0; i < anzahl; i++) plaetze.add(new Platz(endgegner ? 2 + g.ordinal() : (i + 0.5) / anzahl, g));
        }
        plaetze.sort(Comparator.comparingDouble(Platz::wann));
        return plaetze.stream().map(Platz::art).toList();
    }
}
