/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.MenuAccess;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderers;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;

/**
 * Tells the client which renderer draws a block entity of the mod and which screen opens for
 * a menu of the mod. The client initializer calls it once the block entity and menu types are
 * registered, which the common initializer does first.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 keeps both in maps keyed by the type, behind
 * {@code BlockEntityRenderers.register} and {@code MenuScreens.register}. Minecraft 26.4 keeps
 * them in client registries that those two methods must be handed; its copy of this class, in
 * the 26.4 Minecraft module, hands them over.
 */
public final class ClientContentRegistration {

    private ClientContentRegistration() {
    }

    /** Registers {@code renderer} as the renderer of block entities of {@code type}. */
    public static <T extends BlockEntity, S extends BlockEntityRenderState> void blockEntityRenderer(
            BlockEntityType<? extends T> type, BlockEntityRendererProvider<T, S> renderer) {
        BlockEntityRenderers.register(type, renderer);
    }

    /** Registers {@code screen} as the screen the client opens for a menu of {@code type}. */
    public static <M extends AbstractContainerMenu, U extends Screen & MenuAccess<M>> void menuScreen(
            MenuType<? extends M> type, MenuScreens.ScreenConstructor<M, U> screen) {
        MenuScreens.register(type, screen);
    }
}
