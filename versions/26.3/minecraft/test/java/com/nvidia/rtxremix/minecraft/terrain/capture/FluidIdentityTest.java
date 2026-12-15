/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.terrain.capture;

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

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * {@link FluidIdentity} answers for the Minecraft version under test what the fluid capture
 * asks of it: every state of one liquid is the same liquid, still or flowing, and nothing else
 * is. The capture culls the faces between two cells of a liquid, joins their surfaces and
 * floods covered water on that answer, so a version whose copy got it wrong would draw a wall
 * inside every waterfall or drop the faces between water and lava.
 *
 * <p>The states come from the liquid blocks, the same way in every version: level 0 of a
 * liquid block is its source, 1 to 7 its flowing states and 8 and above the falling one. How a
 * version tells those apart, by two fluids or by one fluid's properties, is exactly what the
 * class under test hides.
 *
 * <p>Runs under Fabric Loader's JUnit runner because the fluids exist only once the game's
 * registries are bootstrapped.
 */
@Tag("fabric")
class FluidIdentityTest {

    private static final int[] FLOWING_LEVELS = {1, 2, 3, 4, 5, 6, 7};
    private static final int FALLING_LEVEL = 8;

    @BeforeAll
    static void bootstrapMinecraft() {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
    }

    private static FluidState liquid(Block block, int level) {
        return block.defaultBlockState().setValue(LiquidBlock.LEVEL, level).getFluidState();
    }

    private static FluidState empty() {
        return Blocks.AIR.defaultBlockState().getFluidState();
    }

    /**
     * The states the other tests compare are the ones their names say, with the heights the
     * capture's surface and ceiling tests count on: a source and a falling state fill eight
     * ninths of the block, a flowing state less.
     */
    @Test
    void liquidBlockLevelsAreSourceFlowingAndFalling() {
        for (Block block : new Block[] {Blocks.WATER, Blocks.LAVA}) {
            FluidState source = liquid(block, 0);
            assertTrue(source.isSource(), block + " level 0");
            assertEquals(8.0f / 9.0f, source.getOwnHeight(), 1e-6f, block + " level 0");
            for (int level : FLOWING_LEVELS) {
                FluidState flowing = liquid(block, level);
                assertFalse(flowing.isSource(), block + " level " + level);
                assertFalse(flowing.isEmpty(), block + " level " + level);
                assertEquals((8 - level) / 9.0f, flowing.getOwnHeight(), 1e-6f, block + " level " + level);
            }
            FluidState falling = liquid(block, FALLING_LEVEL);
            assertFalse(falling.isSource(), block + " falling");
            assertEquals(8.0f / 9.0f, falling.getOwnHeight(), 1e-6f, block + " falling");
        }
        assertTrue(empty().isEmpty());
    }

    @Test
    void aSourceAndItsFlowingStatesAreOneLiquidInBothDirections() {
        for (Block block : new Block[] {Blocks.WATER, Blocks.LAVA}) {
            FluidState source = liquid(block, 0);
            assertTrue(FluidIdentity.isSame(source, source), block + " source against itself");
            for (int level : FLOWING_LEVELS) {
                FluidState flowing = liquid(block, level);
                assertTrue(FluidIdentity.isSame(flowing, source), block + " level " + level + " beside a source");
                assertTrue(FluidIdentity.isSame(source, flowing), block + " source beside level " + level);
            }
        }
    }

    /** A waterfall: falling water over falling water, under a source, and beside the flow that feeds it. */
    @Test
    void fallingLiquidJoinsTheSourceAndTheFlowAroundIt() {
        for (Block block : new Block[] {Blocks.WATER, Blocks.LAVA}) {
            FluidState falling = liquid(block, FALLING_LEVEL);
            assertTrue(FluidIdentity.isSame(falling, falling), block + " falling over falling");
            assertTrue(FluidIdentity.isSame(falling, liquid(block, 0)), block + " falling under a source");
            assertTrue(FluidIdentity.isSame(liquid(block, 0), falling), block + " source over falling");
            for (int level : FLOWING_LEVELS) {
                assertTrue(FluidIdentity.isSame(falling, liquid(block, level)), block + " falling beside level " + level);
                assertTrue(FluidIdentity.isSame(liquid(block, level), falling), block + " level " + level + " beside falling");
            }
        }
    }

    /** A lava edge: neither liquid hides the face it shares with the other, whatever their states. */
    @Test
    void waterAndLavaAreDifferentLiquids() {
        for (int waterLevel = 0; waterLevel <= FALLING_LEVEL; waterLevel++) {
            for (int lavaLevel = 0; lavaLevel <= FALLING_LEVEL; lavaLevel++) {
                FluidState water = liquid(Blocks.WATER, waterLevel);
                FluidState lava = liquid(Blocks.LAVA, lavaLevel);
                assertFalse(FluidIdentity.isSame(water, lava), "water " + waterLevel + " beside lava " + lavaLevel);
                assertFalse(FluidIdentity.isSame(lava, water), "lava " + lavaLevel + " beside water " + waterLevel);
            }
        }
    }

    /** Air, and any block without a fluid, is no part of a liquid: the face towards it is drawn. */
    @Test
    void noFluidIsNeverTheLiquidBesideIt() {
        for (Block block : new Block[] {Blocks.WATER, Blocks.LAVA}) {
            for (int level = 0; level <= FALLING_LEVEL; level++) {
                assertFalse(FluidIdentity.isSame(empty(), liquid(block, level)), block + " level " + level);
                assertFalse(FluidIdentity.isSame(Blocks.STONE.defaultBlockState().getFluidState(), liquid(block, level)),
                        block + " level " + level + " beside stone");
            }
        }
    }

    /** Covered-water culling floods through still water wherever it stands, waterlogged blocks included. */
    @Test
    void aWaterloggedBlockHoldsStillWater() {
        FluidState waterlogged = Blocks.OAK_SLAB.defaultBlockState()
                .setValue(BlockStateProperties.WATERLOGGED, true)
                .getFluidState();

        assertTrue(waterlogged.isSource());
        assertTrue(FluidIdentity.isSame(waterlogged, liquid(Blocks.WATER, 0)));
        assertTrue(FluidIdentity.isSame(liquid(Blocks.WATER, 0), waterlogged));
        assertTrue(FluidIdentity.isSame(liquid(Blocks.WATER, 5), waterlogged));
        assertFalse(FluidIdentity.isSame(waterlogged, liquid(Blocks.LAVA, 0)));
    }
}
