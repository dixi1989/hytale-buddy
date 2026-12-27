package hytalebuddy.fahrzeuge;

/** Die Tricks des BMX-Rads, in dieser Reihenfolge. Die Bewegungen dazu macht bmx.py, die Längen müssen übereinstimmen. */
enum Trick {
    WHEELIE("Wheelie", 84, false),
    SPIN("Spin360", 54, true),
    BACKFLIP("Backflip", 54, true),
    TAILWHIP("Tailwhip", 54, true),
    BARSPIN("Barspin", 54, true),
    SUPERMAN("Superman", 66, true);

    /** Für die Figur heißt die Bewegung "BMX_" und dieser Name, für das Rad "BMX_Rad_" und dieser Name. */
    final String name;
    final float sekunden;
    /** Ob das Rad dafür hochspringt. */
    final boolean sprung;

    Trick(String name, int bilder, boolean sprung) {
        this.name = name;
        this.sekunden = bilder / 60f;
        this.sprung = sprung;
    }
}
