/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.gl;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.backend.opengl.GlDevice;
import com.mojang.renderpearl.frontend.FrontendGpuDevice;

/**
 * The OpenGL state Minecraft's GL backend caches, changed through that cache, in Minecraft
 * 26.4.
 *
 * <p>The backend skips a GL call whose value its cache already holds, so raw GL that changes
 * cached state leaves the backend drawing with a state it believes is another. The mod's raw
 * GL touches three pieces of it: the active texture unit, the colour write mask and, when a
 * texture the backend may have bound is deleted, the texture bindings. Each Minecraft
 * version has its own copy of this class with the same methods.
 *
 * <p>In 26.4 the cache is a {@code GlStateManager} the GL device owns. The device is the
 * backend of the frontend device {@code RenderSystem} hands out, and neither it nor its
 * class is public, so the access widener opens both. Minecraft creates one device for the
 * life of the process, and the renderer only initializes on the OpenGL backend, which is why
 * the backend is taken to be the GL device.
 */
public final class GlStateCache {

    private GlStateCache() {
    }

    /** The GL device behind {@code RenderSystem.getDevice()}. */
    static GlDevice device() {
        return (GlDevice) ((FrontendGpuDevice) RenderSystem.getDevice()).backend;
    }

    /**
     * Selects the active texture unit.
     *
     * @param textureUnit the GL enum, {@code GL_TEXTURE0} plus the unit's index
     */
    public static void activeTexture(int textureUnit) {
        device().stateManager()._activeTexture(textureUnit);
    }

    /**
     * Sets the colour write mask of one draw buffer.
     *
     * @param drawBuffer the draw buffer's index
     * @param writeMask  the channels to write, {@code ColorTargetState.WRITE_*} bits
     */
    public static void colorMask(int drawBuffer, int writeMask) {
        device().stateManager()._colorMask(drawBuffer, writeMask);
    }

    /** Deletes a GL texture and forgets it wherever the cache has it bound. */
    public static void deleteTexture(int texture) {
        device().stateManager()._deleteTexture(texture);
    }
}
