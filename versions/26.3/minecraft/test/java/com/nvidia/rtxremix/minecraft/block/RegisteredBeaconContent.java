/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

/**
 * Registers the Copper Beacon's block, item, block entity type and menu type for a test: what
 * {@code RtxRemixCommonMod.onInitialize} registers of the beacon, in its order. It does so once
 * per test JVM, because registering an id a second time fails and the Fabric-tagged tests share
 * one JVM.
 *
 * <p>It works only under Fabric Loader's JUnit runner. A block is created against the block
 * registry, which vanilla's bootstrap freezes; Fabric API keeps the game's registries open
 * past the bootstrap, as it does in the game until the mods have initialized.
 */
public final class RegisteredBeaconContent {

    private static boolean registered;

    private RegisteredBeaconContent() {
    }

    /** Bootstraps the game's registries and registers the beacon's content, unless a test already has. */
    public static synchronized void ensure() {
        if (registered) {
            return;
        }
        registered = true;
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        SpotLightBlock.registerAll();
        CopperBeaconScreenHandler.register();
    }
}
