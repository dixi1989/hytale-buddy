package hytalebuddy.towerdefense;

/** Zauberkräfte, die eine Figur zusätzlich bekommen kann. Farbe des Sockels, Teilchen und Effekt heißen in gen.py genauso. */
enum Element {
    EIS("Eis"),
    BLITZ("Blitz"),
    FEUER("Feuer"),
    GIFT("Gift");

    /** Preis für eine Figur, auch beim Wechseln. */
    static final int PREIS = 60;

    /** So lange läuft ein Gegner nach einem Eistreffer langsamer. Wie viel langsamer, steht in gen.py. */
    static final float EIS_DAUER = 2;
    /** Für fliegende Gegner. Für laufende steht es in gen.py. */
    static final float EIS_TEMPO = 0.5f;

    /** Der Blitz springt auf so viele weitere Gegner über, so weit und mit diesem Teil des Schadens. */
    static final int BLITZ_SPRUENGE = 2;
    static final double BLITZ_WEITE = 4.5;
    static final float BLITZ_TEIL = 0.6f;

    /** Brennen: kurz und kräftig, Teil des Treffers je Sekunde. */
    static final float FEUER_DAUER = 3;
    static final float FEUER_TEIL = 0.5f;

    /** Gift: lange und schwächer, dafür verstärkt es sich mit jedem Treffer. */
    static final float GIFT_DAUER = 8;
    static final float GIFT_TEIL = 0.14f;
    static final int GIFT_HOECHSTENS = 5;

    final String kennung;

    Element(String kennung) {
        this.kennung = kennung;
    }

    String effekt() {
        return "HB_TD_" + kennung;
    }

    String teilchen() {
        return "HB_TD_" + kennung;
    }
}
