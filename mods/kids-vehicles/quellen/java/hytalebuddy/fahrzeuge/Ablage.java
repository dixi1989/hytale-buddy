package hytalebuddy.fahrzeuge;

/**
 * Zählt, wie lange jemand im Raketenauto oder auf dem BMX-Rad schon einen anderen Gegenstand in der Hand hat.
 * Das ist der Weg nach draußen, der keine besondere Taste braucht. Wer nur kurz oder aus Versehen wechselt, bleibt drin.
 */
final class Ablage {
    /** Nach so vielen Sekunden kommt der Hinweis. */
    private static final float HINWEIS = 1f;
    /** So viele Sekunden dauert es bis zum Aussteigen. */
    private static final float AUSSTIEG = 3f;

    /** Erst wenn der Gegenstand einmal in der Hand war. Wer ihn beim Einsteigen bekommt, hat ihn zuerst nur in der Tasche. */
    private boolean bereit;
    private float seit;
    private float drin;

    /** Zählt einen Takt weiter. Gibt true zurück, wenn jetzt der Hinweis fällig ist. */
    boolean zaehle(boolean inDerHand, float dt) {
        drin += dt;
        if (inDerHand) {
            bereit = true;
            seit = 0;
            return false;
        }
        if (!bereit) return false;
        boolean vorher = seit >= HINWEIS;
        seit += dt;
        return !vorher && seit >= HINWEIS;
    }

    /** Seit wie vielen Sekunden jemand schon fährt. */
    float drin() {
        return drin;
    }

    boolean abgelaufen() {
        return seit >= AUSSTIEG;
    }
}
