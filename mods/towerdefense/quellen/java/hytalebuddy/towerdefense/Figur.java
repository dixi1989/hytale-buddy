package hytalebuddy.towerdefense;

/** Die Figuren zum Kaufen. Hier lassen sich Preise und Stärke leicht ändern. */
enum Figur {
    //       Rolle       Preis Schaden Weite Pause Umkreis Tempo des Geschosses
    RITTER("Ritter", 40, 16, 3.3, 0.8f, 0, 0),
    SCHUETZE("Schuetze", 60, 12, 9, 1.0f, 0, 40),
    MAGIER("Magier", 90, 14, 7, 1.8f, 2.6, 22);

    static final int STUFEN = 3;
    private static final double[] SCHADEN_JE_STUFE = {1, 1.8, 3.2};
    private static final double[] WEITE_JE_STUFE = {0, 0.6, 1.2};
    private static final double[] PREIS_JE_STUFE = {1, 1, 1.75};

    final String rolle;
    final float pause;
    /** 0 trifft nur einen Gegner, sonst alle in diesem Umkreis um den Einschlag. */
    final double umkreis;
    /** 0 heißt Nahkampf ohne Geschoss. Passt zu LaunchForce in gen.py. */
    final double tempo;
    private final int preis;
    private final int schaden;
    private final double weite;

    Figur(String rolle, int preis, int schaden, double weite, float pause, double umkreis, double tempo) {
        this.rolle = rolle;
        this.preis = preis;
        this.schaden = schaden;
        this.weite = weite;
        this.pause = pause;
        this.umkreis = umkreis;
        this.tempo = tempo;
    }

    /** Preis für diese Stufe: Stufe 1 ist der Kauf, 2 und 3 sind der Ausbau. */
    int preis(int stufe) {
        return (int) Math.round(preis * PREIS_JE_STUFE[stufe - 1]);
    }

    int schaden(int stufe) {
        return (int) Math.round(schaden * SCHADEN_JE_STUFE[stufe - 1]);
    }

    double weite(int stufe) {
        return weite + WEITE_JE_STUFE[stufe - 1];
    }

    /** Zurück gibt es 70 Prozent von allem, was die Figur gekostet hat. */
    int verkaufspreis(int stufe) {
        int summe = 0;
        for (int s = 1; s <= stufe; s++) summe += preis(s);
        return summe * 7 / 10;
    }

    String npc(int stufe) {
        return "HB_TD_" + rolle + "_" + stufe;
    }

    String bild(int stufe) {
        return "HB_TD_Bild_" + rolle + "_" + stufe;
    }
}
