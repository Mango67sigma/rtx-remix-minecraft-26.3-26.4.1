/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.world.item.DyeColor;

/**
 * The colour vanilla tints a texture with for a dye: the one a vanilla beacon's beam takes
 * from stained glass, and a banner pattern or a pet's collar from its dye. The Copper Beacon
 * tints its lens and its light with it.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 keeps that colour on the {@code DyeColor} itself.
 * Minecraft 26.4 moved the sixteen colours, unchanged, into a table beside the other common
 * colours; its copy of this class, in the 26.4 Minecraft module, reads the table.
 */
final class DyeTextureColor {

    private DyeTextureColor() {
    }

    /** The opaque ARGB texture tint of {@code dye}. */
    static int of(DyeColor dye) {
        return dye.getTextureDiffuseColor();
    }
}
