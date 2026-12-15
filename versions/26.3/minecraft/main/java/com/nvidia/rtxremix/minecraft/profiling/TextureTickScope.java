/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.profiling;

/**
 * The profiling scope around the texture animation tick in {@code Minecraft.runTick},
 * {@code MinecraftClient.render.textureTick}.
 *
 * <p>The tick is a different call in each Minecraft version, so the mixin that brackets it,
 * {@code MinecraftTextureTickMixin}, has a copy per version, while {@code MinecraftClientMixin}
 * closes the scope with the other children of {@code runTick}. The scope is held here so that
 * both mixins reach it. Render thread only.
 */
public final class TextureTickScope {
    private static final String PHASE = "MinecraftClient.render.textureTick";
    private static final ThreadLocal<ProfileScope> SCOPE = new ThreadLocal<>();

    private TextureTickScope() {
    }

    /** Closes a scope still open and opens a new one when a Java scope is enabled. */
    public static void open() {
        close();
        // Guarded so that nothing is allocated per frame while no Java scope is enabled.
        if (ProfileScope.isJavaScopeEnabled()) {
            SCOPE.set(ProfileScope.begin(PHASE).plotOnClose("Java." + PHASE + ".ms"));
        }
    }

    /** Closes the scope if it is open. */
    public static void close() {
        ProfileScope scope = SCOPE.get();
        if (scope != null) {
            SCOPE.remove();
            scope.close();
        }
    }
}
