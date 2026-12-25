/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.terrain;

import com.nvidia.rtxremix.MaterialInfo;
import com.nvidia.rtxremix.minecraft.asset.RemixMaterial;
import com.nvidia.rtxremix.minecraft.terrain.capture.DirectQuadWriter;
import com.nvidia.rtxremix.minecraft.texture.BlockTextureManager;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertSame;

/**
 * Which material a terrain bucket takes. The port of NVIDIA's {@code TerrainMaterialSetTest}: here
 * {@link BlockMeshBuilder} resolves a bucket against the texture manager itself.
 */
class BlockMeshBuilderMaterialTest {

    private final RemixMaterial water = new RemixMaterial((MaterialInfo) null);
    private final RemixMaterial stillWater = new RemixMaterial((MaterialInfo) null);
    private final RemixMaterial atlas = new RemixMaterial((MaterialInfo) null);

    private final BlockTextureManager materials = new BlockTextureManager(null) {
        @Override
        public RemixMaterial getAtlasMaterial(int layerType) {
            return atlas;
        }

        @Override
        public RemixMaterial getAtlasMaterialSSS(int layerType) {
            return atlas;
        }

        @Override
        public RemixMaterial getWaterSurfaceMaterial() {
            return water;
        }

        @Override
        public RemixMaterial getStillWaterMaterial() {
            return stillWater;
        }
    };

    @Test
    void stillWaterTakesTheMaterialWithoutWaveNormals() {
        // A cauldron's water must not ripple like open water.
        assertSame(stillWater, BlockMeshBuilder.resolveMaterial(DirectQuadWriter.STILL_WATER_BUCKET, materials));
        assertSame(water, BlockMeshBuilder.resolveMaterial("water", materials));
        assertSame(atlas, BlockMeshBuilder.resolveMaterial("translucent", materials));
    }
}
