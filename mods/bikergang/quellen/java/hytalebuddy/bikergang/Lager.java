package hytalebuddy.bikergang;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ThreadLocalRandom;
import org.joml.Vector3d;

/** Was das Programm über die Welt weiß. Die Datei lager.txt schreibt welt.py. */
final class Lager {
    record Punkt(double x, double z) {}

    record Block(int x, int y, int z, String gang, String held) {}

    /** Höhe, auf der man steht. */
    static final double BODEN = 81;
    static final double MITTE = -10;
    static final double RADIUS = 41;
    static final double RUNDKURS = 22;
    /** Südlich davon beginnt der Außenposten, dort greift niemand an. */
    static final double SICHER = 73;
    /** Südlich davon liegt die Straße, nördlich das Lager. */
    static final double TOR = 32;

    static final List<Punkt> PUNKTE = new ArrayList<>();
    static final List<Block> TORBLOECKE = new ArrayList<>();
    static final List<Block> FAHNE = new ArrayList<>();

    static {
        try (var strom = Lager.class.getResourceAsStream("lager.txt")) {
            for (String zeile : new String(strom.readAllBytes(), StandardCharsets.UTF_8).split("\n")) {
                String[] t = zeile.trim().split(" ");
                switch (t[0]) {
                    case "W" -> PUNKTE.add(new Punkt(Integer.parseInt(t[1]) + 0.5, Integer.parseInt(t[2]) + 0.5));
                    case "T" -> TORBLOECKE.add(new Block(Integer.parseInt(t[1]), Integer.parseInt(t[2]), Integer.parseInt(t[3]), "HB_Biker_Tor", "Empty"));
                    case "F" -> FAHNE.add(new Block(Integer.parseInt(t[1]), Integer.parseInt(t[2]), Integer.parseInt(t[3]), t[4], t[5]));
                    default -> { }
                }
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private Lager() {}

    static boolean imLager(Vector3d ort) {
        return Math.hypot(ort.x, ort.z - MITTE) < RADIUS;
    }

    /** Der freie Punkt, der am nächsten an (x, z) liegt. */
    static Punkt nah(double x, double z, boolean strasse) {
        Punkt best = null;
        double weit = Double.MAX_VALUE;
        for (Punkt p : PUNKTE) {
            double d = Math.hypot(p.x - x, p.z - z);
            if (p.z > TOR == strasse && d < weit) {
                weit = d;
                best = p;
            }
        }
        return best;
    }

    /** Ein freier Punkt etwa in Fahrtrichtung, damit das Motorrad am Spieler vorbeirauscht und einen Bogen fährt. */
    static Punkt voraus(Vector3d ort, double dx, double dz, boolean nurStrasse) {
        double l = Math.max(0.01, Math.hypot(dx, dz));
        Punkt best = null;
        double wert = -Double.MAX_VALUE;
        for (Punkt p : PUNKTE) {
            double x = p.x - ort.x;
            double z = p.z - ort.z;
            double d = Math.hypot(x, z);
            if (d < 9 || d > 17 || nurStrasse && p.z < TOR) continue;
            double w = (x * dx + z * dz) / (d * l) + ThreadLocalRandom.current().nextDouble(0.6);
            if (w > wert) {
                wert = w;
                best = p;
            }
        }
        return best != null ? best : nah(ort.x, ort.z, ort.z > TOR);
    }

    static Punkt irgendwo(boolean strasse) {
        while (true) {
            Punkt p = PUNKTE.get(ThreadLocalRandom.current().nextInt(PUNKTE.size()));
            if (p.z > TOR == strasse) return p;
        }
    }
}
