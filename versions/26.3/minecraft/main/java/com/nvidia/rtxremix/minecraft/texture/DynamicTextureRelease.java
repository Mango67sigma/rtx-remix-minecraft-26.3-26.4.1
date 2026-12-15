/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import net.minecraft.client.renderer.texture.DynamicTexture;

/**
 * How the texture a dynamic texture is registered as tells that it has given up its pixels,
 * in Minecraft 26.3.
 *
 * <p>{@link DynamicTextureCache} keeps a texture's snapshot for as long as the texture is
 * live. What the game registers, and so what can be asked, differs between Minecraft
 * versions: each has its own copy of this class with the same methods.
 *
 * <p>In 26.3 the game registers a texture object, and every dynamic one is a
 * {@code DynamicTexture}, which keeps the image it uploads from. It counts as released once
 * that image is closed: vanilla can close a map texture without removing it from the texture
 * manager, and a closed {@code DynamicTexture} keeps its closed image rather than nulling it.
 * The texture is judged by the image it currently holds, so a replaced image follows along.
 */
final class DynamicTextureRelease {

    private DynamicTextureRelease() {
    }

    /** Whether {@code texture} is of the kind that tells its own release, a {@code DynamicTexture}. */
    static boolean appliesTo(Object texture) {
        return texture instanceof DynamicTexture;
    }

    /**
     * Whether a texture this class {@linkplain #appliesTo applies to} has given up its pixels.
     *
     * @param texture a {@code DynamicTexture}
     */
    static boolean hasReleased(Object texture) {
        return !DynamicTextureCache.isOpen(((DynamicTexture) texture).getPixels());
    }
}
