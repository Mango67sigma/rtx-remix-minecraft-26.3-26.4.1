/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import com.mojang.renderpearl.api.textures.GpuTexture;

/**
 * How the texture a dynamic texture is registered as tells that it has given up its pixels,
 * in Minecraft 26.4.
 *
 * <p>{@link DynamicTextureCache} keeps a texture's snapshot for as long as the texture is
 * live. What the game registers, and so what can be asked, differs between Minecraft
 * versions: each has its own copy of this class with the same methods.
 *
 * <p>26.4 has no texture objects. The feature that owns a dynamic texture registers its GPU
 * resources, and the cache tracks their {@code GpuTexture} ({@link DynamicTextureCapture}).
 * It counts as released once it is closed, which its owner does when it is done with the
 * texture or replaces it: the map manager as a map goes, the skin downloader, a server or
 * world icon and the pack screen as they replace or drop theirs. A closed texture reports so
 * at once, even while a view of it is still open. The image a texture was uploaded from says
 * nothing: its caller closes it as soon as the upload returns.
 */
final class DynamicTextureRelease {

    private DynamicTextureRelease() {
    }

    /** Whether {@code texture} is of the kind that tells its own release, a {@code GpuTexture}. */
    static boolean appliesTo(Object texture) {
        return texture instanceof GpuTexture;
    }

    /**
     * Whether a texture this class {@linkplain #appliesTo applies to} has given up its pixels.
     *
     * @param texture a {@code GpuTexture}
     */
    static boolean hasReleased(Object texture) {
        return ((GpuTexture) texture).isClosed();
    }
}
