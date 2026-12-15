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
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4's
 * {@code ModelBlockRenderer} sets the tint as the instance's one colour and
 * {@code BlockModelLighter} sets each corner's shade as its brightness, 0 to 255; this does
 * the same. Minecraft 26.3 has no brightness and multiplies both into a colour per corner.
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
        instance.setColor(tint);
        for (int vertex = 0; vertex < cornerShades.length; vertex++) {
            instance.setBrightness(vertex, (short) ARGB.as8BitChannel(cornerShades[vertex]));
        }
        return instance;
    }
}
