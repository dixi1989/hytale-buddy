package hytalebuddy.football;

/** Maße des Spielfelds in Blöcken, passend zu welt.py. Das Tor der Gegner ist im Norden (kleines z), das eigene im Süden. */
final class Platz {
    static final double BODEN = 81;
    static final double MITTE = 0.5;
    static final double WEST = -20;
    static final double OST = 21;
    static final double NORD = -30;
    static final double SUED = 31;
    /** Vom Mittelpunkt bis zum Pfosten. */
    static final double TOR = 3.5;
    static final double TOR_HOCH = 3;
    static final double NETZ = 3;

    private Platz() {}

    static double begrenze(double wert, double von, double bis) {
        return Math.max(von, Math.min(bis, wert));
    }
}
