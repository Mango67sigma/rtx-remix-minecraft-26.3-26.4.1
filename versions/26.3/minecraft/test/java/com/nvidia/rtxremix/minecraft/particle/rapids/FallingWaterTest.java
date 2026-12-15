/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.particle.rapids;

import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.FluidState;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The rapids spawner tells the water of a falling column from the water that feeds it, for
 * the Minecraft version under test. A column gets the vertical spray and the mist around its
 * foot; water that only flows gets foam along its direction, and still water none.
 *
 * <p>The states come from the liquid blocks, the same way in every version: level 0 of a
 * liquid block is its source, 1 to 7 its flowing states and 8 to 15 the falling one. How a
 * version marks a falling state, by a property of its own or by amount alone, is what
 * {@link WaterRapidParticleSpawner#isFalling} does not depend on. That the liquid is water the
 * spawner asks of the fluid tag, which only a loaded data pack fills, so it is not asked here.
 *
 * <p>Runs under Fabric Loader's JUnit runner because the fluids exist only once the game's
 * registries are bootstrapped.
 */
@Tag("fabric")
class FallingWaterTest {

    @BeforeAll
    static void bootstrapMinecraft() {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
    }

    private static FluidState liquid(Block block, int level) {
        return block.defaultBlockState().setValue(LiquidBlock.LEVEL, level).getFluidState();
    }

    @Test
    void onlyTheFallingStatesOfALiquidAreFalling() {
        for (Block block : new Block[] {Blocks.WATER, Blocks.LAVA}) {
            assertTrue(liquid(block, 0).isSource(), block + " level 0");
            assertFalse(WaterRapidParticleSpawner.isFalling(liquid(block, 0)), block + " source");
            for (int level = 1; level <= 7; level++) {
                FluidState flowing = liquid(block, level);
                assertFalse(flowing.isSource(), block + " level " + level);
                assertFalse(WaterRapidParticleSpawner.isFalling(flowing), block + " flowing, level " + level);
            }
            for (int level = 8; level <= 15; level++) {
                FluidState falling = liquid(block, level);
                assertFalse(falling.isSource(), block + " level " + level);
                assertTrue(WaterRapidParticleSpawner.isFalling(falling), block + " falling, level " + level);
            }
        }
    }

    @Test
    void stillWaterInAWaterloggedBlockIsNotFalling() {
        FluidState waterlogged = Blocks.OAK_SLAB.defaultBlockState()
                .setValue(BlockStateProperties.WATERLOGGED, true)
                .getFluidState();

        assertTrue(waterlogged.isSource());
        assertFalse(WaterRapidParticleSpawner.isFalling(waterlogged));
    }

    @Test
    void aBlockWithoutFluidIsNotFalling() {
        assertFalse(WaterRapidParticleSpawner.isFalling(Blocks.AIR.defaultBlockState().getFluidState()));
        assertFalse(WaterRapidParticleSpawner.isFalling(Blocks.STONE.defaultBlockState().getFluidState()));
    }
}
