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
 * Das Spielfeld aus Feldern von je 2 mal 2 Blöcken. Wie groß es ist, steht in Karte, wo Hecken oder Ruinen stehen, in der Felddatei.
 * Dieselbe Datei benutzt auch das Skript, das die Welt baut. Gegner kommen im Norden herein und wollen im Süden ins Burgtor.
 */
final class Feld {
    /** Höhe des Bodenblocks. Figuren und Gegner stehen darüber. */
    static final int BODEN = 80;
    static final int ZU_WEIT = Integer.MAX_VALUE;

    private final Karte karte;
    private final int breit;
    private final int tief;
    private final boolean[] hecke;
    private int[] weg;

    Feld(Karte karte) {
        this.karte = karte;
        breit = karte.breit;
        tief = karte.tief;
        hecke = new boolean[breit * tief];
        try (var strom = Feld.class.getResourceAsStream(karte.feldDatei)) {
            List<String> zeilen = new String(strom.readAllBytes(), StandardCharsets.UTF_8).lines().toList();
            for (int i = 0; i < hecke.length; i++) hecke[i] = zeilen.get(i / breit).charAt(i % breit) == '#';
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        weg = berechne(Set.of(), -1);
    }

    /** Nummer des Feldes an diesem Ort oder -1. */
    int zelle(double x, double z) {
        int spalte = Math.floorDiv((int) Math.floor(x) - karte.west, 2);
        int zeile = Math.floorDiv((int) Math.floor(z) - karte.nord, 2);
        return spalte < 0 || zeile < 0 || spalte >= breit || zeile >= tief ? -1 : zeile * breit + spalte;
    }

    /** Die westlichste und nördlichste Blockspalte des Feldes. */
    int blockX(int zelle) {
        return karte.west + 2 * (zelle % breit);
    }

    int blockZ(int zelle) {
        return karte.nord + 2 * (zelle / breit);
    }

    Vector3d mitte(int zelle, double y) {
        return new Vector3d(blockX(zelle) + 1, y, blockZ(zelle) + 1);
    }

    boolean istHecke(int zelle) {
        return hecke[zelle];
    }

    /** Schritte bis zum Burgtor. Vor dem Eingang ist es weiter als überall auf dem Feld, im Burgtor 0. */
    int schritte(double x, double z) {
        int zelle = zelle(x, z);
        if (zelle < 0) return z < karte.nord + 1 ? breit * tief : 0;
        return weg[zelle];
    }

    void neuBerechnen(Set<Integer> belegt) {
        weg = berechne(belegt, -1);
    }

    /** Bleibt ein Weg frei, wenn auf dieses Feld auch noch eine Figur kommt? Das gilt für neue und für schon laufende Gegner. */
    boolean bleibtFrei(Set<Integer> belegt, int neu, Iterable<Vector3d> gegner) {
        int[] probe = berechne(belegt, neu);
        boolean eingang = false;
        for (int s = karte.eingangSpalte; s < karte.eingangSpalte + Karte.TORBREITE; s++) eingang |= probe[s] != ZU_WEIT;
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

    /** Folgt dem kürzesten Weg so viele Felder weit. Gibt -1 zurück, wenn der Weg vorher am Burgtor endet oder es keinen gibt. */
    int voraus(int zelle, int schritte) {
        for (int i = 0; i < schritte && zelle >= 0; i++) zelle = naechste(zelle);
        return zelle;
    }

    int groesse() {
        return hecke.length;
    }

    private int[] berechne(Set<Integer> belegt, int neu) {
        int[] w = new int[breit * tief];
        Arrays.fill(w, ZU_WEIT);
        var offen = new ArrayDeque<Integer>();
        for (int s = karte.ausgangSpalte; s < karte.ausgangSpalte + Karte.TORBREITE; s++) {
            int zelle = (tief - 1) * breit + s;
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

    private int[] nachbarn(int zelle) {
        int s = zelle % breit;
        int z = zelle / breit;
        return new int[] {s > 0 ? zelle - 1 : -1, s < breit - 1 ? zelle + 1 : -1, z > 0 ? zelle - breit : -1, z < tief - 1 ? zelle + breit : -1};
    }
}
