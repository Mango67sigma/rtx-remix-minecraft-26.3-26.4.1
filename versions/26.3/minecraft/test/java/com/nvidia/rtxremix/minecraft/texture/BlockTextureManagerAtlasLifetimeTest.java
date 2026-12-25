/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.nvidia.rtxremix.TextureFormat;
import com.nvidia.rtxremix.TexturePurpose;
import com.nvidia.rtxremix.minecraft.asset.RemixTexture;
import com.nvidia.rtxremix.minecraft.util.DirectBufferPool;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import org.junit.jupiter.api.Test;

class BlockTextureManagerAtlasLifetimeTest {
    @Test
    void reloadKeepsAtlasTexturesButRendererCleanupReleasesThem() throws Exception {
        PersistentTextures.Uploader uncreated = new PersistentTextures.Uploader() {
            @Override
            public RemixTexture create(String name, byte[] pixels, int width, int height, int format, int purpose) {
                return new RemixTexture(width, height, format, purpose, DirectBufferPool.acquire(pixels.length));
            }

            @Override
            public void overwrite(RemixTexture texture, byte[] pixels, int width, int height, int format) {
            }
        };
        BlockTextureManager manager = new BlockTextureManager(null, uncreated);
        Field field = BlockTextureManager.class.getDeclaredField("atlasTextures");
        field.setAccessible(true);
        PersistentTextures slots = (PersistentTextures) field.get(manager);
        RemixTexture albedo = slots.upload(
                "atlas_albedo", new byte[4], 1, 1, TextureFormat.RGBA8_UNORM, TexturePurpose.COLOR);
        // This port keeps the item atlas, which 1.21.1 does not have, in the same store.
        RemixTexture itemAlbedo = slots.upload(
                "item_atlas_albedo", new byte[4], 1, 1, TextureFormat.RGBA8_UNORM, TexturePurpose.COLOR);
        Method cleanup = BlockTextureManager.class.getDeclaredMethod("cleanup", boolean.class);
        cleanup.setAccessible(true);

        cleanup.invoke(manager, false);
        assertFalse(albedo.isDeleted());
        assertFalse(itemAlbedo.isDeleted());

        cleanup.invoke(manager, true);
        assertTrue(albedo.isDeleted());
        assertTrue(itemAlbedo.isDeleted());
    }
}
