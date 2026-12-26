package hytalebuddy.football;

/**
 * Wie gut die Gegner sind. Wie schnell sie laufen, steht in gen.py unter TEMPO.
 *
 * @param spieler     Feldspieler ohne Torwart. Für jeden weiteren Mitspieler kommt einer dazu.
 * @param abnehmen    so viele Sekunden braucht ein Gegner am Ball, um ihn dem Spieler abzunehmen
 * @param halten      Anteil der Schüsse, die der gegnerische Torwart hält, wenn er drankommt
 * @param eigenerHaelt dasselbe für den eigenen Torwart
 * @param schuss      Tempo ihrer Schüsse
 * @param streuung    so weit schießen sie höchstens am Zielpunkt vorbei, in Blöcken
 */
record Stufe(int spieler, double abnehmen, double halten, double eigenerHaelt, double schuss, double streuung) {
    private static final Stufe[] ALLE = {
        new Stufe(2, 1.0, 0.45, 0.85, 13, 3.0),
        new Stufe(3, 0.65, 0.6, 0.7, 16, 2.0),
        new Stufe(4, 0.3, 0.8, 0.55, 19, 1.2)};

    static Stufe von(int nummer) {
        return ALLE[Math.max(1, Math.min(ALLE.length, nummer)) - 1];
    }
}
