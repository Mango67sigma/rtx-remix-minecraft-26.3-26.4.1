/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.blaze3d.vertex.QuadInstance;
import net.minecraft.util.ARGB;

/**
 * The colour the running Minecraft writes to one vertex of a baked quad from the quad's
 * {@link QuadInstance}: the tint of the quad's layer with the shade of that corner, which for
 * a falling or piston-moved block is its ambient occlusion. The capture stores the same colour,
 * so an item, a block an entity carries and a moving block look as vanilla lights them.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 keeps the tint once in
 * the instance and a brightness of 0 to 255 per vertex, and its
 * {@code VertexConsumer.putBakedQuad} scales the tint's red, green and blue by that brightness
 * for each vertex; this is the same expression. Minecraft 26.3 keeps one finished colour per
 * vertex and has no brightness.
 */
final class QuadVertexColor {

    private QuadVertexColor() {
    }

    /** The ARGB colour of corner {@code vertex}, 0 to 3, of the quad drawn with {@code instance}. */
    static int of(QuadInstance instance, int vertex) {
        short brightness = instance.getBrightness(vertex);
        int tint = instance.getColor();
        return ARGB.scaleRGB(tint, brightness);
    }
}
