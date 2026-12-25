/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.nvidia.rtxremix.ErrorCode;
import com.nvidia.rtxremix.TextureFormat;
import com.nvidia.rtxremix.TexturePurpose;
import com.nvidia.rtxremix.minecraft.RenderOrigin;
import com.nvidia.rtxremix.minecraft.asset.RemixTexture;
import com.nvidia.rtxremix.minecraft.texture.PersistentTextures;
import com.nvidia.rtxremix.minecraft.util.DirectBufferPool;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.Map;
import net.minecraft.resources.Identifier;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/**
 * The runtime keeps the image of a destroyed texture that a material used, so the submitter must overwrite an
 * entity texture on a reload, not destroy and recreate it.
 */
class RemixEntitySubmitterTextureLifetimeTest {
    private static final Identifier CREEPER =
            Identifier.withDefaultNamespace("textures/entity/creeper/creeper.png");

    private RemixEntitySubmitter submitter;

    @BeforeEach
    void createSubmitter() {
        // Textures are never created natively, so destroying one needs no API.
        PersistentTextures uncreated = new PersistentTextures(new PersistentTextures.Uploader() {
            @Override
            public RemixTexture create(String name, byte[] pixels, int width, int height, int format, int purpose) {
                return new RemixTexture(width, height, format, purpose, DirectBufferPool.acquire(pixels.length));
            }

            @Override
            public void overwrite(RemixTexture texture, byte[] pixels, int width, int height, int format) {
            }
        });
        submitter = new RemixEntitySubmitter(
                null, null, new RenderOrigin((ox, oy, oz) -> ErrorCode.SUCCESS), uncreated);
    }

    @Test
    void reloadsAndInvalidationsKeepAnEntityTextureAndCloseDestroysIt() throws Exception {
        RemixTexture albedo = uploadCreeperSet();

        invalidate(CREEPER);
        assertFalse(albedo.isDeleted());
        assertSame(albedo, uploadCreeperSet());

        submitter.reloadMaterials();
        assertFalse(albedo.isDeleted());
        assertSame(albedo, uploadCreeperSet());

        submitter.close();
        assertTrue(albedo.isDeleted());
    }

    @Test
    void aTextureThatAWholeWorldNeverUsedIsDestroyedWhenThatWorldIsLeft() throws Exception {
        RemixTexture albedo = uploadCreeperSet();

        submitter.clear();
        assertFalse(albedo.isDeleted());

        upload("entity_a_minecraft:textures/entity/pig/pig.png");
        submitter.clear();
        assertTrue(albedo.isDeleted());

        submitter.close();
    }

    @Test
    void aReloadKeepsABakedGlintEmission() throws Exception {
        // Only this port bakes a glint's emission. It is uploaded under a name of its own, so a reload must
        // leave it to be overwritten like any other entity texture.
        RemixTexture emission = upload("entity_glint_ITEM_64x64");

        submitter.reloadMaterials();
        assertFalse(emission.isDeleted());
        assertSame(emission, upload("entity_glint_ITEM_64x64"));

        submitter.close();
        assertTrue(emission.isDeleted());
    }

    /** Uploads the creeper albedo and registers a texture set that owns it, as building its material does. */
    private RemixTexture uploadCreeperSet() throws Exception {
        RemixTexture albedo = upload("entity_a_" + CREEPER);
        Class<?> setClass = Class.forName(RemixEntitySubmitter.class.getName() + "$EntityTextureSet");
        Constructor<?> constructor = setClass.getDeclaredConstructor();
        constructor.setAccessible(true);
        Object set = constructor.newInstance();
        Method own = setClass.getDeclaredMethod("own", RemixTexture.class);
        own.setAccessible(true);
        own.invoke(set, albedo);
        Field sets = RemixEntitySubmitter.class.getDeclaredField("textureSets");
        sets.setAccessible(true);
        @SuppressWarnings("unchecked")
        Map<Identifier, Object> textureSets = (Map<Identifier, Object>) sets.get(submitter);
        textureSets.put(CREEPER, set);
        return albedo;
    }

    private RemixTexture upload(String name) throws Exception {
        Method upload = RemixEntitySubmitter.class.getDeclaredMethod(
                "uploadPixels", String.class, byte[].class, int.class, int.class, int.class, int.class);
        upload.setAccessible(true);
        return (RemixTexture) upload.invoke(
                submitter, name, new byte[4], 1, 1, TextureFormat.RGBA8_UNORM, TexturePurpose.COLOR);
    }

    private void invalidate(Identifier textureId) throws Exception {
        Method invalidate = RemixEntitySubmitter.class.getDeclaredMethod(
                "invalidateMaterialTexture", Identifier.class);
        invalidate.setAccessible(true);
        invalidate.invoke(submitter, textureId);
    }
}
