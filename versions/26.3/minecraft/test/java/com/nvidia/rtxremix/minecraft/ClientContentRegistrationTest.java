/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import com.nvidia.rtxremix.minecraft.block.CopperBeaconBlockEntity;
import com.nvidia.rtxremix.minecraft.block.CopperBeaconScreenHandler;
import com.nvidia.rtxremix.minecraft.block.RegisteredBeaconContent;
import com.nvidia.rtxremix.minecraft.entity.CopperBeaconBlockEntityRenderer;
import com.nvidia.rtxremix.minecraft.screen.CopperBeaconScreen;
import net.minecraft.client.gui.screens.MenuScreens;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * What {@code RtxRemixMod.onInitializeClient} registers of the Copper Beacon reaches the
 * client: after {@link ClientContentRegistration} the beacon's menu has its screen.
 *
 * <p>This is the Minecraft 26.3 test. 26.3 keeps the screens and the block entity renderers in
 * maps that nothing outside their classes can read, so vanilla's own check of its menu
 * screens is the witness: it reports a menu type without a screen, which the beacon's is until
 * the client entry point has registered one. The renderer's map has no such check, and its
 * registration is only made. The 26.4 Minecraft module has a test of this name for the client
 * registries 26.4 keeps both in.
 *
 * <p>Runs under Fabric Loader's JUnit runner, which {@link RegisteredBeaconContent} needs, and
 * because registering a screen loads the screen classes, which the client-side class loader
 * has to define.
 */
@Tag("fabric")
class ClientContentRegistrationTest {

    @BeforeAll
    static void registerTheBeacon() {
        RegisteredBeaconContent.ensure();
    }

    @Test
    void theBeaconsMenuGetsItsScreen() {
        assertTrue(MenuScreens.selfTest(), "before registration the beacon's menu should be missing its screen");

        ClientContentRegistration.blockEntityRenderer(
                CopperBeaconBlockEntity.TYPE, CopperBeaconBlockEntityRenderer::new);
        ClientContentRegistration.menuScreen(CopperBeaconScreenHandler.TYPE, CopperBeaconScreen::new);

        assertFalse(MenuScreens.selfTest(), "every menu type, the beacon's included, should have its screen");
    }
}
