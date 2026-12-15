/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import net.minecraft.client.core.registries.BuiltInClientRegistries;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.MenuAccess;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderers;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.core.Registry;
import net.minecraft.core.WritableRegistry;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;

/**
 * Tells the client which renderer draws a block entity of the mod and which screen opens for
 * a menu of the mod. The client initializer calls it once the block entity and menu types are
 * registered, which the common initializer does first.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 keeps both in client
 * registries, {@code BuiltInClientRegistries.BLOCK_ENTITY_RENDERER} and {@code MENU_SCREEN},
 * under a key made of the type's own registry id, which is why the type has to be registered
 * first. {@code BlockEntityRenderers.register} and {@code MenuScreens.register} are the methods
 * vanilla fills the registries with; they take the registry as the writable one it is, though
 * the field declares it read-only. Minecraft 26.3 keeps plain maps behind methods of the same
 * names that take no registry.
 *
 * <p>The registries are still open when a client initializer runs. Vanilla fills and freezes
 * them in {@code ClientBootstrap}, before the {@code Minecraft} instance exists, but Fabric
 * API's registry sync has that first call only fill them and freezes them when the
 * {@code Minecraft} constructor returns, and Fabric Loader runs the initializers inside that
 * constructor.
 */
public final class ClientContentRegistration {

    private ClientContentRegistration() {
    }

    /** Registers {@code renderer} as the renderer of block entities of {@code type}. */
    public static <T extends BlockEntity, S extends BlockEntityRenderState> void blockEntityRenderer(
            BlockEntityType<? extends T> type, BlockEntityRendererProvider<T, S> renderer) {
        BlockEntityRenderers.register(writable(BuiltInClientRegistries.BLOCK_ENTITY_RENDERER), type, renderer);
    }

    /** Registers {@code screen} as the screen the client opens for a menu of {@code type}. */
    public static <M extends AbstractContainerMenu, U extends Screen & MenuAccess<M>> void menuScreen(
            MenuType<? extends M> type, MenuScreens.ScreenConstructor<M, U> screen) {
        MenuScreens.register(writable(BuiltInClientRegistries.MENU_SCREEN), type, screen);
    }

    /** A built-in registry as the writable registry it is created as, the cast {@code Registry.register} makes. */
    private static <V> WritableRegistry<V> writable(Registry<V> registry) {
        return (WritableRegistry<V>) registry;
    }
}
