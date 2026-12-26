package hytalebuddy.football;

import org.joml.Vector3d;

/** Rollen, Fliegen und Abprallen. Rechnet nur mit den Maßen aus Platz, darum ist die Bande auch über dem Zaun dicht und der Ball geht nie verloren. */
final class Ball {
    static final double RADIUS = 0.3;
    private static final double SCHWERKRAFT = 22;
    private static final double BODENPRALL = 0.55;
    private static final double BANDENPRALL = 0.6;
    /** Unter diesem Tempo springt der Ball nicht mehr hoch, sondern rollt. */
    private static final double SPRINGT_AB = 2.2;
    private static final double ROLLBREMSE = 2.6;
    private static final double LUFTBREMSE = 0.12;
    /** Weiter bewegt sich der Ball nie in einem Schritt, sonst käme er durch die Bande. */
    private static final double SCHRITT = 0.15;

    enum Treffer { NICHTS, BANDE, PFOSTEN }

    final Vector3d ort = new Vector3d();
    final Vector3d tempo = new Vector3d();

    void lege(double x, double z) {
        ort.set(x, Platz.BODEN + RADIUS, z);
        tempo.set(0, 0, 0);
    }

    /** Freier Ball. */
    Treffer rolle(double dt) {
        boolean liegt = ort.y <= Platz.BODEN + RADIUS + 0.01 && Math.abs(tempo.y) < 0.01;
        if (!liegt) tempo.y -= SCHWERKRAFT * dt;
        double waagerecht = Math.hypot(tempo.x, tempo.z);
        if (waagerecht > 0) {
            double rest = Math.max(0, waagerecht * (1 - LUFTBREMSE * dt) - (liegt ? ROLLBREMSE * dt : 0));
            tempo.x *= rest / waagerecht;
            tempo.z *= rest / waagerecht;
        }
        return bewege(dt);
    }

    /** Ball am Fuß: läuft zu diesem Punkt, aber nicht durch Bande oder Pfosten. */
    void folge(double x, double z, double dt) {
        double schnell = Math.min(14, 0.8 / dt);
        tempo.set((x - ort.x) * schnell, (Platz.BODEN + RADIUS - ort.y) * schnell, (z - ort.z) * schnell);
        double t = tempo.length();
        if (t > 25) tempo.mul(25 / t);
        bewege(dt);
        tempo.y = 0;
    }

    private Treffer bewege(double dt) {
        var treffer = Treffer.NICHTS;
        int teile = (int) Math.ceil(tempo.length() * dt / SCHRITT);
        for (int i = 0; i < teile; i++) {
            ort.fma(dt / teile, tempo);
            var t = pralle();
            if (t.compareTo(treffer) > 0) treffer = t;
        }
        return treffer;
    }

    private Treffer pralle() {
        var treffer = Treffer.NICHTS;
        if (ort.y < Platz.BODEN + RADIUS) {
            ort.y = Platz.BODEN + RADIUS;
            tempo.y = tempo.y < -SPRINGT_AB ? -tempo.y * BODENPRALL : 0;
        }
        double quer = ort.x - Platz.MITTE;
        double tief = Math.max(Platz.NORD - ort.z, ort.z - Platz.SUED);    // größer als 0: hinter der Torlinie
        int seite = ort.z < 0 ? -1 : 1;
        if (tief > 0) {                                                    // im Tor, rundherum ist das Netz
            double breit = Platz.TOR - RADIUS;
            double hoch = Platz.BODEN + Platz.TOR_HOCH - RADIUS;
            if (Math.abs(quer) > breit) {
                ort.x = Platz.MITTE + Math.signum(quer) * breit;
                tempo.x *= -0.2;
            }
            if (ort.y > hoch) {
                ort.y = hoch;
                tempo.y = Math.min(0, tempo.y);
            }
            if (tief > Platz.NETZ - RADIUS) {
                ort.z -= seite * (tief - Platz.NETZ + RADIUS);
                tempo.z *= -0.1;
                tempo.x *= 0.3;
            }
            return treffer;
        }
        if (ort.x < Platz.WEST + RADIUS || ort.x > Platz.OST - RADIUS) {
            ort.x = Platz.begrenze(ort.x, Platz.WEST + RADIUS, Platz.OST - RADIUS);
            if (tempo.x * quer > 0) tempo.x *= -BANDENPRALL;
            treffer = Treffer.BANDE;
        }
        if (tief > -RADIUS) {
            double hoch = ort.y - Platz.BODEN;
            boolean passt = Math.abs(quer) < Platz.TOR - RADIUS && hoch < Platz.TOR_HOCH - RADIUS;
            if (!passt) {
                ort.z -= seite * (tief + RADIUS);
                if (tempo.z * seite > 0) tempo.z *= -BANDENPRALL;
                boolean pfosten = Math.abs(quer) < Platz.TOR + 1 + RADIUS && hoch < Platz.TOR_HOCH + 1 + RADIUS;
                treffer = pfosten ? Treffer.PFOSTEN : Treffer.BANDE;
            }
        }
        return treffer;
    }

    /** -1: im Tor im Norden, 1: im Tor im Süden, 0: im Spiel. */
    int imTor() {
        return ort.z < Platz.NORD - RADIUS ? -1 : ort.z > Platz.SUED + RADIUS ? 1 : 0;
    }

    double waagerecht() {
        return Math.hypot(tempo.x, tempo.z);
    }

    double abstand(Vector3d figur) {
        return Math.hypot(ort.x - figur.x, ort.z - figur.z);
    }
}
