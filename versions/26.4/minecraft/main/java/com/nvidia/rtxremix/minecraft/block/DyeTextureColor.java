/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.util.CommonColors;
import net.minecraft.world.item.DyeColor;

/**
 * The colour vanilla tints a texture with for a dye: the one a vanilla beacon's beam takes
 * from stained glass, and a banner pattern or a pet's collar from its dye. The Copper Beacon
 * tints its lens and its light with it.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 keeps the sixteen
 * colours in {@code CommonColors.TEXTURE_TINT_COLORS}, a collection with one entry per dye.
 * Minecraft 26.3 keeps the same values on the {@code DyeColor} itself, through an accessor 26.4
 * does not have.
 */
final class DyeTextureColor {

    private DyeTextureColor() {
    }

    /** The opaque ARGB texture tint of {@code dye}. */
    static int of(DyeColor dye) {
        return CommonColors.TEXTURE_TINT_COLORS.pick(dye);
    }
}
