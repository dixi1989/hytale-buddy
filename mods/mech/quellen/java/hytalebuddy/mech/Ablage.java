package hytalebuddy.mech;

/**
 * Zählt, wie lange jemand im Mech schon einen anderen Gegenstand in der Hand hat.
 * Das ist der Weg nach draußen, der keine besondere Taste braucht. Wer nur kurz oder aus Versehen wechselt, bleibt drin.
 */
final class Ablage {
    /** Nach so vielen Sekunden kommt der Hinweis, und wer fliegt, sinkt ab dann. */
    private static final float HINWEIS = 1f;
    /** So viele Sekunden dauert es im Lauf-Mech bis zum Aussteigen. */
    private static final float AUSSTIEG = 3f;
    /** So lange darf jemand, der sinkt, nicht mehr tiefer kommen. Dann ist er unten, auch im Wasser oder auf einer Kante. */
    private static final float UNTEN = 1.5f;
    /** Weniger als so viele Blöcke tiefer zählt als stehen. */
    private static final double SPIEL = .5;

    /** Erst wenn der Gegenstand einmal in der Hand war. Wer ihn beim Einsteigen bekommt, hat ihn zuerst nur in der Tasche. */
    private boolean bereit;
    private float seit;
    private float ruht;
    private double hoehe;

    /** Zählt einen Takt weiter. Gibt true zurück, wenn jetzt der Hinweis fällig ist. */
    boolean zaehle(boolean inDerHand, double y, float dt) {
        if (inDerHand) {
            bereit = true;
            seit = 0;
            ruht = 0;
            return false;
        }
        if (!bereit) return false;
        boolean vorher = sinkt();
        seit += dt;
        if (!sinkt()) return false;
        if (!vorher || y < hoehe - SPIEL) {
            hoehe = y;
            ruht = 0;
        } else {
            hoehe = Math.max(hoehe, y);
            ruht += dt;
        }
        return !vorher;
    }

    boolean sinkt() {
        return seit >= HINWEIS;
    }

    /** Ob jemand, der sinkt, unten angekommen ist. */
    boolean unten() {
        return ruht >= UNTEN;
    }

    /** Ob es im Lauf-Mech Zeit zum Aussteigen ist. */
    boolean abgelaufen() {
        return seit >= AUSSTIEG;
    }
}
