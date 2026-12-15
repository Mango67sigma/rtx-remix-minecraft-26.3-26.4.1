/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.world.item.DyeColor;
import org.junit.jupiter.api.Test;

import java.util.EnumMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * {@link DyeTextureColor} gives every dye the colour vanilla tints a texture with, whichever
 * way the Minecraft version under test keeps it. The sixteen values are the same in every
 * version the mod builds for, so a Copper Beacon's dyed lens and light keep their colour
 * across them.
 */
class DyeTextureColorTest {

    @Test
    void everyDyeHasVanillasTextureTint() {
        Map<DyeColor, Integer> expected = new EnumMap<>(DyeColor.class);
        expected.put(DyeColor.WHITE, 0xFFF9FFFE);
        expected.put(DyeColor.ORANGE, 0xFFF9801D);
        expected.put(DyeColor.MAGENTA, 0xFFC74EBD);
        expected.put(DyeColor.LIGHT_BLUE, 0xFF3AB3DA);
        expected.put(DyeColor.YELLOW, 0xFFFED83D);
        expected.put(DyeColor.LIME, 0xFF80C71F);
        expected.put(DyeColor.PINK, 0xFFF38BAA);
        expected.put(DyeColor.GRAY, 0xFF474F52);
        expected.put(DyeColor.LIGHT_GRAY, 0xFF9D9D97);
        expected.put(DyeColor.CYAN, 0xFF169C9C);
        expected.put(DyeColor.PURPLE, 0xFF8932B8);
        expected.put(DyeColor.BLUE, 0xFF3C44AA);
        expected.put(DyeColor.BROWN, 0xFF835432);
        expected.put(DyeColor.GREEN, 0xFF5E7C16);
        expected.put(DyeColor.RED, 0xFFB02E26);
        expected.put(DyeColor.BLACK, 0xFF1D1D21);

        assertEquals(DyeColor.values().length, expected.size(), "a dye this test does not know");
        for (DyeColor dye : DyeColor.values()) {
            assertEquals(Integer.toHexString(expected.get(dye)), Integer.toHexString(DyeTextureColor.of(dye)),
                    dye.getName());
        }
    }
}
