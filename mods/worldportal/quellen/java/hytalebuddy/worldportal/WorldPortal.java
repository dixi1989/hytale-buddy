package hytalebuddy.worldportal;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.server.OpenCustomUIInteraction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet das Menü an. Der Block HB_WorldPortal öffnet es über seine Interaktion "OpenCustomUI" mit der Id "HB_WorldPortal". */
public class WorldPortal extends JavaPlugin {
    public WorldPortal(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        OpenCustomUIInteraction.registerCustomPageSupplier(this, PortalSeite.class, "HB_WorldPortal",
                (ref, accessor, spieler, context) -> new PortalSeite(spieler));
    }
}
