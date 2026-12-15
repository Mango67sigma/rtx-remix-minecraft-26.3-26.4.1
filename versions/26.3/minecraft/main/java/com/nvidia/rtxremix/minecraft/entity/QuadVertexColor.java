/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.blaze3d.vertex.QuadInstance;

/**
 * The colour the running Minecraft writes to one vertex of a baked quad from the quad's
 * {@link QuadInstance}: the tint of the quad's layer with the shade of that corner, which for
 * a falling or piston-moved block is its ambient occlusion. The capture stores the same colour,
 * so an item, a block an entity carries and a moving block look as vanilla lights them.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 keeps one finished colour per vertex in the
 * instance, tint and shade already multiplied. Minecraft 26.4 keeps the tint once and a
 * brightness per vertex; its copy of this class, in the 26.4 Minecraft module, multiplies them
 * as 26.4's own {@code VertexConsumer.putBakedQuad} does.
 */
final class QuadVertexColor {

    private QuadVertexColor() {
    }

    /** The ARGB colour of corner {@code vertex}, 0 to 3, of the quad drawn with {@code instance}. */
    static int of(QuadInstance instance, int vertex) {
        return instance.getColor(vertex);
    }
}
