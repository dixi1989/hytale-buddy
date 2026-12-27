package hytalebuddy.fahrzeuge;

import com.hypixel.hytale.server.core.Message;
import java.util.Locale;

/** Die Fahrzeuge, in die sich der Spieler selbst verwandelt, mit ihren Fahrwerten. Aussehen und Tasten stehen in raketenauto.py und bmx.py. */
enum Selbstfahrer {
    RAKETENAUTO("RocketCar", 14.5f, 29f, 1.7f, 2.5, 50 / 64.0, -8 / 64.0),
    BMX("BMX", 10f, 20f, 1.4f, 1.5, 46 / 64.0, -17 / 64.0);

    /** So heißt die NPC-Rolle des geparkten Fahrzeugs. Effekte, Haltungen und Klänge beginnen auch so. */
    final String id;
    /** Blöcke in der Sekunde. Zu Fuß sind es 5,5. */
    final float tempo;
    final float tempoTurbo;
    /** Das Tempo mal diesen Wert, wenn der Fahrer sprintet. */
    final float vollgas;
    /** So weit neben dem Spieler steht das Fahrzeug nach dem Aussteigen. */
    final double abstand;
    /** Lage des Sitzes in Blöcken von der Mitte des Fahrzeugs aus: nach oben und nach vorne. */
    final double sitzHoch;
    final double sitzVor;

    Selbstfahrer(String id, float tempo, float tempoTurbo, float vollgas, double abstand, double sitzHoch, double sitzVor) {
        this.id = id;
        this.tempo = tempo;
        this.tempoTurbo = tempoTurbo;
        this.vollgas = vollgas;
        this.abstand = abstand;
        this.sitzHoch = sitzHoch;
        this.sitzVor = sitzVor;
    }

    static Selbstfahrer von(String id) {
        for (var art : values()) if (art.id.equals(id)) return art;
        return null;
    }

    /** Name eines Effekts, zum Beispiel "BMX_Turbo". */
    String effekt(String name) {
        return id + "_" + name;
    }

    String gegenstand() {
        return "Vehicle_" + id;
    }

    /** Haltung der Figur beim Fahren. */
    String haltung() {
        return id + "_Fahren";
    }

    Message text(String name) {
        return Message.translation("server." + id.toLowerCase(Locale.ROOT) + "." + name);
    }
}
