package hytalebuddy.modspawner;

import com.hypixel.hytale.server.core.modules.interaction.interaction.config.server.OpenCustomUIInteraction;
import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

/** Meldet das Menü an. Der Block HB_ModSpawner öffnet es über seine Interaktion "OpenCustomUI" mit der Id "HB_ModSpawner". */
public class ModSpawner extends JavaPlugin {
    public ModSpawner(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        OpenCustomUIInteraction.registerCustomPageSupplier(this, SpawnerSeite.class, "HB_ModSpawner",
                (ref, accessor, spieler, context) -> {
                    var block = context.getTargetBlock();
                    return block == null ? null : new SpawnerSeite(spieler, block);
                });
    }
}
