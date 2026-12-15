/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.terrain.capture;

import net.minecraft.CrashReportCategory;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The details vanilla's section compiler adds to the crash report of a block it fails to
 * tesselate, for the capture to add when it fails on a block: the block's state and where it
 * is in the world, its section and its region file.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 keeps the helper, with the location formatter it
 * uses, on {@code CrashReportCategory}. Minecraft 26.4 keeps both in a {@code CrashReportUtil}
 * that 26.3 does not have; its copy of this class, in the 26.4 Minecraft module, calls that.
 */
public final class BlockCrashDetails {

    private BlockCrashDetails() {
    }

    /** Adds {@code state} and the location of {@code pos} to {@code category}. */
    public static void populate(
            CrashReportCategory category, LevelHeightAccessor level, BlockPos pos, BlockState state) {
        CrashReportCategory.populateBlockDetails(category, level, pos, state);
    }
}
