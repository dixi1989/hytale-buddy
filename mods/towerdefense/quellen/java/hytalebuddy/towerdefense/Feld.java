package hytalebuddy.towerdefense;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import org.joml.Vector3d;

/**
 * Das Spielfeld: 13 mal 17 Felder aus je 2 mal 2 Blöcken. Welche davon Hecken sind, steht in feld.txt,
 * dieselbe Datei benutzt auch welt.py. Gegner kommen im Norden herein und wollen im Süden ins Burgtor.
 */
final class Feld {
    static final int BREIT = 13;
    static final int TIEF = 17;
    static final int WEST = -13;
    static final int NORD = -17;
    /** Höhe des Bodenblocks. Figuren und Gegner stehen darüber. */
    static final int BODEN = 80;
    static final int ZU_WEIT = Integer.MAX_VALUE;
    /** Durch diese drei Spalten führen Eingang und Ausgang. */
    private static final int TOR_VON = 5;
    private static final int TOR_BIS = 7;

    private final boolean[] hecke = new boolean[BREIT * TIEF];
    private int[] weg;

    Feld() {
        try (var strom = Feld.class.getResourceAsStream("feld.txt")) {
            List<String> zeilen = new String(strom.readAllBytes(), StandardCharsets.UTF_8).lines().toList();
            for (int i = 0; i < hecke.length; i++) hecke[i] = zeilen.get(i / BREIT).charAt(i % BREIT) == '#';
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        weg = berechne(Set.of(), -1);
    }

    /** Nummer des Feldes an diesem Ort oder -1. */
    static int zelle(double x, double z) {
        int spalte = Math.floorDiv((int) Math.floor(x) - WEST, 2);
        int zeile = Math.floorDiv((int) Math.floor(z) - NORD, 2);
        return spalte < 0 || zeile < 0 || spalte >= BREIT || zeile >= TIEF ? -1 : zeile * BREIT + spalte;
    }

    /** Die westlichste und nördlichste Blockspalte des Feldes. */
    static int blockX(int zelle) {
        return WEST + 2 * (zelle % BREIT);
    }

    static int blockZ(int zelle) {
        return NORD + 2 * (zelle / BREIT);
    }

    static Vector3d mitte(int zelle, double y) {
        return new Vector3d(blockX(zelle) + 1, y, blockZ(zelle) + 1);
    }

    /** Dunkle und helle Felder wechseln sich ab wie auf einem Schachbrett. Passt zu welt.py. */
    static String boden(int zelle) {
        return (zelle % BREIT + zelle / BREIT) % 2 == 0 ? "HB_TD_Feld_Hell" : "HB_TD_Feld_Dunkel";
    }

    boolean istHecke(int zelle) {
        return hecke[zelle];
    }

    /** Schritte bis zum Burgtor. Vor dem Eingang ist es weiter als überall auf dem Feld, im Burgtor 0. */
    int schritte(double x, double z) {
        int zelle = zelle(x, z);
        if (zelle < 0) return z < 0 ? BREIT * TIEF : 0;
        return weg[zelle];
    }

    void neuBerechnen(Set<Integer> belegt) {
        weg = berechne(belegt, -1);
    }

    /** Bleibt ein Weg frei, wenn auf dieses Feld auch noch eine Figur kommt? Das gilt für neue und für schon laufende Gegner. */
    boolean bleibtFrei(Set<Integer> belegt, int neu, Iterable<Vector3d> gegner) {
        int[] probe = berechne(belegt, neu);
        boolean eingang = false;
        for (int s = TOR_VON; s <= TOR_BIS; s++) eingang |= probe[s] != ZU_WEIT;
        if (!eingang) return false;
        for (Vector3d ort : gegner) {
            int zelle = zelle(ort.x, ort.z);
            if (zelle >= 0 && probe[zelle] == ZU_WEIT) return false;
        }
        return true;
    }

    /** Das nächste Feld auf dem kürzesten Weg oder -1, wenn es keines gibt. */
    int naechste(int zelle) {
        int beste = -1;
        for (int n : nachbarn(zelle)) if (n >= 0 && weg[n] < weg[zelle] && (beste < 0 || weg[n] < weg[beste])) beste = n;
        return beste;
    }

    private int[] berechne(Set<Integer> belegt, int neu) {
        int[] w = new int[BREIT * TIEF];
        Arrays.fill(w, ZU_WEIT);
        var offen = new ArrayDeque<Integer>();
        for (int s = TOR_VON; s <= TOR_BIS; s++) {
            int zelle = (TIEF - 1) * BREIT + s;
            if (zelle == neu || belegt.contains(zelle) || hecke[zelle]) continue;
            w[zelle] = 1;
            offen.add(zelle);
        }
        while (!offen.isEmpty()) {
            int zelle = offen.remove();
            for (int n : nachbarn(zelle)) {
                if (n < 0 || w[n] != ZU_WEIT || n == neu || hecke[n] || belegt.contains(n)) continue;
                w[n] = w[zelle] + 1;
                offen.add(n);
            }
        }
        return w;
    }

    private static int[] nachbarn(int zelle) {
        int s = zelle % BREIT;
        int z = zelle / BREIT;
        return new int[] {s > 0 ? zelle - 1 : -1, s < BREIT - 1 ? zelle + 1 : -1, z > 0 ? zelle - BREIT : -1, z < TIEF - 1 ? zelle + BREIT : -1};
    }
}
