package hytalebuddy.football;

import com.hypixel.hytale.component.Ref;
import com.hypixel.hytale.server.core.universe.PlayerRef;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import org.joml.Vector3d;

/** Jemand auf dem Platz: ein echter Spieler (immer Blau) oder eine Figur des Computers. Alle Zeiten in Sekunden, sie laufen bis 0. */
final class Figur {
    final Ref<EntityStore> ref;
    /** null bei Figuren des Computers. */
    final PlayerRef mensch;
    final boolean blau;
    final boolean torwart;
    final int nummer;
    /** Ort der Füße, in jedem Takt neu. */
    final Vector3d ort = new Vector3d();
    float blick;
    float neigung;
    /** Wohin die Figur gerade läuft. */
    final Vector3d ziel = new Vector3d();

    /** So lange kommt die Figur nicht an den Ball. */
    double sperre;
    /** So lange kann ihr niemand den Ball abnehmen. */
    double schutz;
    /** So lange taumelt sie nach einem Dribbling. */
    double benommen;
    /** Bis zum nächsten Dribbling. */
    double pause;
    /** So lange steht sie schon beim Ball eines anderen. */
    double druck;
    /** Nummer des Schusses, bei dem der Torwart schon entschieden hat, ob er hält. */
    int geprueft = -1;

    Figur(Ref<EntityStore> ref, PlayerRef mensch, boolean blau, boolean torwart, int nummer) {
        this.ref = ref;
        this.mensch = mensch;
        this.blau = blau;
        this.torwart = torwart;
        this.nummer = nummer;
    }

    void warte(double dt) {
        sperre = Math.max(0, sperre - dt);
        schutz = Math.max(0, schutz - dt);
        benommen = Math.max(0, benommen - dt);
        pause = Math.max(0, pause - dt);
    }

    double abstand(Figur andere) {
        return Math.hypot(ort.x - andere.ort.x, ort.z - andere.ort.z);
    }
}
