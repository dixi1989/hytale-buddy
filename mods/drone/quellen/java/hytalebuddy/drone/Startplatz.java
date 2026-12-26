package hytalebuddy.drone;

import com.hypixel.hytale.codec.Codec;
import com.hypixel.hytale.codec.KeyedCodec;
import com.hypixel.hytale.codec.builder.BuilderCodec;
import com.hypixel.hytale.component.Component;
import com.hypixel.hytale.math.vector.Rotation3f;
import com.hypixel.hytale.server.core.universe.world.storage.EntityStore;
import org.joml.Vector3d;

/** Von hier ist der Spieler mit der Drohne gestartet. Wird mit dem Spieler gespeichert, damit er auch nach dem Beenden des Spiels zurückfindet. */
final class Startplatz implements Component<EntityStore> {
    static final BuilderCodec<Startplatz> CODEC = BuilderCodec.builder(Startplatz.class, Startplatz::new)
            .append(new KeyedCodec<>("World", Codec.STRING), (s, w) -> s.welt = w, s -> s.welt).add()
            .append(new KeyedCodec<>("X", Codec.DOUBLE), (s, w) -> s.x = w, s -> s.x).add()
            .append(new KeyedCodec<>("Y", Codec.DOUBLE), (s, w) -> s.y = w, s -> s.y).add()
            .append(new KeyedCodec<>("Z", Codec.DOUBLE), (s, w) -> s.z = w, s -> s.z).add()
            .append(new KeyedCodec<>("Pitch", Codec.FLOAT), (s, w) -> s.neigung = w, s -> s.neigung).add()
            .append(new KeyedCodec<>("Yaw", Codec.FLOAT), (s, w) -> s.richtung = w, s -> s.richtung).add()
            .build();

    private String welt = "";
    private double x;
    private double y;
    private double z;
    private float neigung;
    private float richtung;

    Startplatz() {
    }

    Startplatz(String welt, Vector3d ort, Rotation3f blick) {
        this.welt = welt;
        x = ort.x;
        y = ort.y;
        z = ort.z;
        neigung = blick.pitch();
        richtung = blick.yaw();
    }

    String welt() {
        return welt;
    }

    Vector3d ort() {
        return new Vector3d(x, y, z);
    }

    Rotation3f blick() {
        return new Rotation3f(neigung, richtung, 0);
    }

    @Override
    public Startplatz clone() {
        return new Startplatz(welt, ort(), blick());
    }
}
