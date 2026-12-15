/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderGetter;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A block entity that sends a client everything it saves. Vanilla asks a block entity for its
 * update tag when it sends the chunk the block entity is in, and again for the block entity's
 * own update packet when it has one; the tag vanilla's own answer gives is empty.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. The method to override takes
 * the registries as a {@code HolderGetter.Provider} in 26.4 and as a
 * {@code HolderLookup.Provider} in Minecraft 26.3, so no one override serves both; each
 * version's copy of this class holds its own, and the block entities of the mod extend it.
 */
abstract class FullySyncedBlockEntity extends BlockEntity {

    FullySyncedBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    @Override
    public final CompoundTag getUpdateTag(HolderGetter.Provider registries) {
        return saveWithoutMetadata(registries);
    }
}
