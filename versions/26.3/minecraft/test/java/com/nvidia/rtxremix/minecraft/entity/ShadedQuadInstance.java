/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.blaze3d.vertex.QuadInstance;
import net.minecraft.util.ARGB;

/**
 * Builds the {@link QuadInstance} vanilla's block lighting hands a quad of a tinted block:
 * one tint for the quad and a shade per corner, the ambient occlusion of a falling or
 * piston-moved block. For the tests of what the capture makes of it.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3's {@code BlockModelLighter} writes each corner's
 * shade into the instance as a grey colour, and {@code ModelBlockRenderer} multiplies the
 * tint into all four; this does the same. Minecraft 26.4 keeps tint and shade apart in the
 * instance, so the 26.4 Minecraft module has its own copy of this class.
 */
final class ShadedQuadInstance {

    private ShadedQuadInstance() {
    }

    /**
     * A quad instance tinted {@code tint}, opaque ARGB, whose corners 0 to 3 are shaded
     * {@code cornerShades}, each from 0 for black to 1 for unshaded.
     */
    static QuadInstance of(int tint, float... cornerShades) {
        QuadInstance instance = new QuadInstance();
        for (int vertex = 0; vertex < cornerShades.length; vertex++) {
            instance.setColor(vertex, ARGB.gray(cornerShades[vertex]));
        }
        instance.multiplyColor(tint);
        return instance;
    }
}
