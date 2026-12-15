/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.renderpearl.api.textures.GpuTexture;
import net.minecraft.resources.Identifier;

/**
 * Feeds {@link DynamicTextureCache} in Minecraft 26.4.
 *
 * <p>26.4 has no texture objects. The feature that owns a dynamic texture creates its GPU
 * resources itself, registers them with the texture manager through an
 * {@code ExternalTextureProvider}, and fills them with {@code NativeImage.writeToGpuTexture}
 * from an image it closes straight afterwards. The cache therefore tracks the
 * {@code GpuTexture}, and the two events it needs arrive in either order:
 * <ul>
 *   <li>A map registers its texture empty and writes a fresh image into it whenever the map
 *       changes. Each write finds the texture registered and is snapshotted there.</li>
 *   <li>A downloaded skin, a server or world icon, a pack icon and the missing texture come
 *       from {@code TextureResources.from2dImage}, which uploads the image before its caller
 *       registers the result, inside the try-with-resources that then closes the image. The
 *       write finds no registration, so the image is remembered and snapshotted by the
 *       registration that follows.</li>
 * </ul>
 *
 * <p>Only a texture its owner provides is tracked. The texture manager builds every other
 * texture itself and builds it anew at each resource reload, so tracking one would hold on
 * to a texture the reload closed; a provided texture comes through a reload as the same
 * object. The remembered write is matched by the texture's identity alone and its image is
 * read only while still open, so a write nothing registers is never used.
 *
 * <p>Both events fire on the render thread, which alone records GPU commands and changes
 * the texture manager, so the remembered write carries no synchronisation.
 */
public final class DynamicTextureCapture {

    /** The unregistered texture a whole image was last written to, and that image. */
    private static GpuTexture writtenTexture;
    private static NativeImage writtenImage;

    private DynamicTextureCapture() {
    }

    /**
     * Notes that {@code image} is about to replace the whole of {@code destination}. A
     * registered texture is snapshotted from it; for any other, the write is remembered for
     * the registration that may follow. Only an RGBA image can be read back, which is every
     * image vanilla fills a dynamic texture from.
     */
    public static void onWholeImageWrite(GpuTexture destination, NativeImage image) {
        if (image.format() != NativeImage.Format.RGBA) {
            return;
        }
        if (!DynamicTextureCache.captureFromUpload(destination, image)) {
            writtenTexture = destination;
            writtenImage = image;
        }
    }

    /**
     * Notes that {@code texture}, which its owner provides, is about to be registered under
     * {@code id}, and snapshots the image just written to it if that image is still open.
     */
    public static void onRegister(Identifier id, GpuTexture texture) {
        DynamicTextureCache.onRegisterTexture(id, texture, null);
        if (texture != writtenTexture) {
            return;
        }
        NativeImage image = writtenImage;
        writtenTexture = null;
        writtenImage = null;
        if (DynamicTextureCache.isOpen(image)) {
            DynamicTextureCache.captureFromUpload(texture, image);
        }
    }
}
