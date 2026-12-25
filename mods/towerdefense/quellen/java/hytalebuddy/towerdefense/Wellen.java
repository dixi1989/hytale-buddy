package hytalebuddy.towerdefense;

import java.util.ArrayList;
import java.util.List;

/** Welche Gegner in welcher Welle kommen. Eine neue Welle ist eine neue Zeile in WELLEN. */
final class Wellen {
    enum Gegner {
        //      Münzen, Leben, die er im Ziel kostet
        KOBOLD("Kobold", 7, 1),
        ORK("Ork", 14, 2),
        TROLL("Troll", 100, 10);

        final String rolle;
        final int lohn;
        final int schaden;

        Gegner(String name, int lohn, int schaden) {
            this.rolle = "HB_TD_" + name;
            this.lohn = lohn;
            this.schaden = schaden;
        }
    }

    /** Zahl der Kobolde, Orks und Trolle je Welle. */
    private static final int[][] WELLEN = {{10, 0, 0}, {12, 6, 0}, {14, 8, 1}};

    static final int ANZAHL = WELLEN.length;
    static final int STARTGELD = 180;
    static final int LEBEN = 20;
    static final int BELOHNUNG = 80;

    private Wellen() {}

    static boolean mitTroll(int welle) {
        return WELLEN[welle][2] > 0;
    }

    /** Die Gegner in der Reihenfolge, in der sie kommen: gut gemischt, der Troll zuletzt. */
    static List<Gegner> gegner(int welle) {
        int kobolde = WELLEN[welle][0];
        int orks = WELLEN[welle][1];
        var liste = new ArrayList<Gegner>();
        int alle = kobolde + orks;
        for (int i = 0; i < alle; i++) {
            liste.add((i + 1) * orks / alle > i * orks / alle ? Gegner.ORK : Gegner.KOBOLD);
        }
        for (int i = 0; i < WELLEN[welle][2]; i++) liste.add(Gegner.TROLL);
        return liste;
    }
}
