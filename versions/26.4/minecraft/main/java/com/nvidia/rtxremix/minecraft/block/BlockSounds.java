/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.world.level.block.sounds.BlockSoundSets;
import net.minecraft.world.level.block.state.BlockBehaviour;

/**
 * The sounds a block of the mod makes when it is placed, hit, broken, walked on or landed on,
 * taken from vanilla so a beacon housing sounds like the metal blocks beside it.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 keeps block sounds in
 * data: a block names a {@code BlockSoundSet} by key, and vanilla's metal set holds the metal
 * break, step, place, hit and fall sounds at volume 1 and pitch 1.5. Minecraft 26.3 gives a
 * block the same sounds as a {@code SoundType} object, a class 26.4 does not have.
 */
final class BlockSounds {

    private BlockSounds() {
    }

    /** Gives {@code settings} vanilla's metal block sounds and returns it. */
    static BlockBehaviour.Properties metal(BlockBehaviour.Properties settings) {
        return settings.sound(BlockSoundSets.METAL);
    }
}
