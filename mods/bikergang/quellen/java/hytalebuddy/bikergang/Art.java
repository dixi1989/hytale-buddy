package hytalebuddy.bikergang;

/** Die vier Arten von Bikern. Leben und Tempo stehen in quellen/figuren.py. */
enum Art {
    SCOUT("Scout", 4, 3.2),
    RIDER("Rider", 6, 3.4),
    BRUISER("Bruiser", 9, 3.8),
    BOSS("Boss", 12, 5.2);

    static final String ROLLE = "HB_Biker_";

    final String name;
    final float schaden;
    /** So weit reicht das Schwert. */
    final double reichweite;

    Art(String name, float schaden, double reichweite) {
        this.name = name;
        this.schaden = schaden;
        this.reichweite = reichweite;
    }

    String rolle() {
        return ROLLE + name;
    }

    /** Wie viele von jeder Art in jeder Etappe kommen: Späher, Biker, Brocken, Boss. */
    private static final int[][] ETAPPEN = {{3, 0, 0, 0}, {2, 5, 0, 0}, {0, 3, 3, 0}, {0, 2, 0, 1}};
    static final int ANZAHL = ETAPPEN.length;

    /** Für jeden weiteren Spieler kommt die Hälfte dazu, aber es bleibt bei einem Boss. */
    int anzahl(int etappe, int spieler) {
        int n = ETAPPEN[etappe - 1][ordinal()];
        return this == BOSS ? n : (int) Math.ceil(n * (1 + 0.5 * (spieler - 1)));
    }
}
