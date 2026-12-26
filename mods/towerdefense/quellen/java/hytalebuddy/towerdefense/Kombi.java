package hytalebuddy.towerdefense;

/** Zwei Zauberkräfte zusammen ergeben eine stärkere. Beide wirken weiter, dazu kommt etwas Eigenes. Namen wie in gen.py. */
enum Kombi {
    /** Springt auf vier Gegner über und bremst sie alle. */
    EISSTURM("Eissturm", Element.EIS, Element.BLITZ),
    /** Platzt und trifft alle ringsum. */
    DAMPF("Dampf", Element.EIS, Element.FEUER),
    /** Fast eingefroren, dazu stärkeres Gift. */
    FROSTGIFT("Frostgift", Element.EIS, Element.GIFT),
    /** Springt mit fast voller Kraft über und lässt alle brennen. */
    PLASMA("Plasma", Element.BLITZ, Element.FEUER),
    /** Fällt ein vergifteter Gegner, springt sein Gift auf die nächsten über. */
    GIFTSTURM("Giftsturm", Element.BLITZ, Element.GIFT),
    /** Wer besiegt wird, solange es noch wirkt, explodiert. */
    DRACHENFEUER("Drachenfeuer", Element.FEUER, Element.GIFT);

    /** Preis für die zweite Kraft. */
    static final int PREIS = 120;

    static final int EISSTURM_SPRUENGE = 4;
    static final int PLASMA_SPRUENGE = 3;
    static final float PLASMA_TEIL = 0.9f;
    /** Um so viel größer wird der Umkreis beim Dampf. Figuren ohne Umkreis treffen die anderen mit diesem Teil des Schadens. */
    static final double DAMPF_UMKREIS = 1.6;
    static final double DAMPF_EINZELN = 2.8;
    static final float DAMPF_TEIL = 0.6f;
    static final float FROST_TEMPO = 0.3f;
    static final float FROST_GIFT = 1.6f;
    static final int GIFTSTURM_ERBEN = 3;
    static final double GIFTSTURM_WEITE = 5;
    static final float FEUER_DAUER = 4;
    /** Die Explosion macht so viel Schaden wie so viele Treffer. */
    static final float EXPLOSION_TEIL = 1.5f;
    static final double EXPLOSION_WEITE = 3;

    final String kennung;
    final Element erste;
    final Element zweite;

    Kombi(String kennung, Element erste, Element zweite) {
        this.kennung = kennung;
        this.erste = erste;
        this.zweite = zweite;
    }

    /** Die Reihenfolge ist egal. Null, wenn eine der beiden fehlt oder beide gleich sind. */
    static Kombi aus(Element a, Element b) {
        for (Kombi k : values()) if (k.erste == a && k.zweite == b || k.erste == b && k.zweite == a) return k;
        return null;
    }
}
