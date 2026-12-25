package hytalebuddy.mecharena;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Welche Roboter in welcher Welle kommen. */
final class Wellen {
    static final String KRABBLER = "HB_Arena_Krabbler";
    static final String SCHUETZE = "HB_Arena_Schuetze";
    static final String BROCKEN = "HB_Arena_Brocken";
    static final String TITAN = "HB_Arena_Titan";

    /** Je Welle: Krabbler, Schützen, Brocken, Titanen. */
    private static final int[][] PLAN = {
        {4, 0, 0, 0}, {7, 0, 0, 0}, {5, 2, 0, 0}, {4, 4, 0, 0}, {6, 0, 1, 0},
        {3, 5, 1, 0}, {10, 3, 1, 0}, {4, 4, 2, 0}, {10, 5, 2, 0}, {6, 2, 0, 1},
    };
    static final int ANZAHL = PLAN.length;

    private Wellen() {}

    /** Für jeden weiteren Spieler kommt die Hälfte dazu, aber es bleibt bei einem Titan. */
    static List<String> roboter(int welle, int spieler) {
        var liste = new ArrayList<String>();
        String[] rollen = {KRABBLER, SCHUETZE, BROCKEN};
        for (int i = 0; i < rollen.length; i++) {
            liste.addAll(Collections.nCopies((int) Math.ceil(PLAN[welle][i] * (1 + 0.5 * (spieler - 1))), rollen[i]));
        }
        Collections.shuffle(liste);
        for (int i = 0; i < PLAN[welle][3]; i++) liste.addFirst(TITAN);
        return liste;
    }

    static boolean mitTitan(int welle) {
        return PLAN[welle][3] > 0;
    }
}
