/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;

/**
 * The sounds a block of the mod makes when it is placed, hit, broken, walked on or landed on,
 * taken from vanilla so a beacon housing sounds like the metal blocks beside it.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 gives a block its sounds as a {@code SoundType}
 * object. Minecraft 26.4 has no {@code SoundType}: a block names a data-driven
 * {@code BlockSoundSet} by key, and its copy of this class, in the 26.4 Minecraft module, names
 * vanilla's metal set, which holds the same five sounds at the same volume and pitch.
 */
final class BlockSounds {

    private BlockSounds() {
    }

    /** Gives {@code settings} vanilla's metal block sounds and returns it. */
    static BlockBehaviour.Properties metal(BlockBehaviour.Properties settings) {
        return settings.sound(SoundType.METAL);
    }
}
