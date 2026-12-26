package hytalebuddy.towerdefense;

import com.hypixel.hytale.server.core.universe.world.World;

/** Die beiden Orte, an denen gespielt wird. Alle Maße passen zu welt.py und welt_dunkel.py, die Hecken und Ruinen stehen in der Felddatei. */
enum Karte {
    /** Die Burg im Grünen. */
    BURG("HytaleBuddy_TowerDefense", "feld.txt", 13, 17, 5, 5, -23, 0, 9),
    /** Die Schattenburg: ein Irrgarten aus Ruinen in der Dämmerung. */
    SCHATTEN("HytaleBuddy_TowerDefense_Dark", "feld_dunkel.txt", 19, 27, 1, 8, -43, -14, 11);

    /** So viele Spalten breit sind Eingang und Ausgang. */
    static final int TORBREITE = 3;

    /** Name des Ordners unter Server/Instances. */
    final String ordner;
    final String feldDatei;
    final int breit;
    final int tief;
    /** Die nordwestliche Ecke des Feldes. Im Süden enden beide Felder an derselben Stelle vor dem Burgtor. */
    final int west;
    final int nord;
    /** Erste Spalte des Eingangs und des Ausgangs. */
    final int eingangSpalte;
    final int ausgangSpalte;
    /** Hier kommen die Gegner aus der Höhle. */
    final double eingangZ;
    final double eingangX;
    /** Fliegende verteilen sich so weit nach links und rechts. */
    final int bahnen;

    Karte(String ordner, String feldDatei, int breit, int tief, int eingangSpalte, int ausgangSpalte, double eingangZ, double eingangX, int bahnen) {
        this.ordner = ordner;
        this.feldDatei = feldDatei;
        this.breit = breit;
        this.tief = tief;
        this.west = -breit;
        this.nord = 17 - 2 * tief;
        this.eingangSpalte = eingangSpalte;
        this.ausgangSpalte = ausgangSpalte;
        this.eingangZ = eingangZ;
        this.eingangX = eingangX;
        this.bahnen = bahnen;
    }

    /**
     * Die Karte dieser Welt oder null. Der Name der Welt ist der InstanceKey aus gen.py: der Ordner, dahinter die Fassung.
     * Eine neue Fassung ist nötig, wenn sich die Blöcke ändern, denn eine schon besuchte Welt bekommt keine neuen Blöcke.
     */
    static Karte von(World welt) {
        String name = welt.getName().toLowerCase(java.util.Locale.ROOT);
        if (name.startsWith(SCHATTEN.ordner.toLowerCase(java.util.Locale.ROOT))) return SCHATTEN;
        return name.startsWith(BURG.ordner.toLowerCase(java.util.Locale.ROOT)) ? BURG : null;
    }
}
