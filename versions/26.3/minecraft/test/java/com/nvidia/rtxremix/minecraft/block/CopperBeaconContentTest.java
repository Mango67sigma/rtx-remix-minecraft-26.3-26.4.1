/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.EntityEquipment;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.FluidState;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The Copper Beacon's content, on the Minecraft version under test: the common entry point's
 * registrations go through, a waterlogged beacon holds the water a waterlogged lantern holds,
 * and the menu lays its slots out where the screen draws them.
 *
 * <p>The versions differ in each. How a block names its sounds, what state still water in a
 * block is, and how a slot is added to a menu all changed between Minecraft 26.3 and 26.4, so
 * each is asked here in terms that hold for both.
 *
 * <p>Runs under Fabric Loader's JUnit runner, which {@link RegisteredBeaconContent} needs.
 */
@Tag("fabric")
class CopperBeaconContentTest {

    /** Pixels from one slot to the next, in both directions. */
    private static final int SLOT_PITCH = 18;
    /** Pixels from the top of the first inventory row to the top of the hotbar. */
    private static final int HOTBAR_OFFSET_Y = 58;

    @BeforeAll
    static void registerTheBeacon() {
        RegisteredBeaconContent.ensure();
    }

    @Test
    void aWaterloggedBeaconHoldsTheWaterAWaterloggedLanternHolds() {
        BlockState dry = CopperBeaconBlock.INSTANCE.defaultBlockState();
        BlockState waterlogged = dry.setValue(CopperBeaconBlock.WATERLOGGED, true);
        FluidState lanternWater = Blocks.LANTERN.defaultBlockState()
                .setValue(BlockStateProperties.WATERLOGGED, true)
                .getFluidState();

        assertTrue(lanternWater.isSource());
        assertSame(lanternWater, CopperBeaconBlock.INSTANCE.getFluidState(waterlogged));
        assertTrue(CopperBeaconBlock.INSTANCE.getFluidState(dry).isEmpty());
    }

    /**
     * The dye slot first, then the player's three inventory rows and the hotbar, at the
     * positions the screen's panel is drawn around. Shift-clicking moves stacks between those
     * index ranges, so their order is part of the menu's behaviour.
     */
    @Test
    void theMenuHoldsTheDyeSlotThenThePlayersInventoryAndHotbar() {
        Inventory inventory = new Inventory(null, new EntityEquipment());
        CopperBeaconBlockEntity beacon = new CopperBeaconBlockEntity(
                BlockPos.ZERO, CopperBeaconBlock.INSTANCE.defaultBlockState());

        CopperBeaconScreenHandler menu = new CopperBeaconScreenHandler(1, inventory, beacon);

        assertEquals(1 + 27 + 9, menu.slots.size());

        Slot dye = menu.slots.get(0);
        assertSame(beacon, dye.container);
        assertEquals(0, dye.getContainerSlot());
        assertEquals(CopperBeaconScreenHandler.DYE_SLOT_X, dye.x);
        assertEquals(CopperBeaconScreenHandler.DYE_SLOT_Y, dye.y);
        assertEquals(1, dye.getMaxStackSize());

        for (int row = 0; row < 3; row++) {
            for (int column = 0; column < 9; column++) {
                Slot slot = menu.slots.get(1 + row * 9 + column);
                String where = "inventory row " + row + ", column " + column;
                assertSame(inventory, slot.container, where);
                assertEquals(9 + row * 9 + column, slot.getContainerSlot(), where);
                assertEquals(CopperBeaconScreenHandler.PLAYER_INVENTORY_X + column * SLOT_PITCH, slot.x, where);
                assertEquals(CopperBeaconScreenHandler.PLAYER_INVENTORY_Y + row * SLOT_PITCH, slot.y, where);
            }
        }
        for (int column = 0; column < 9; column++) {
            Slot slot = menu.slots.get(1 + 27 + column);
            String where = "hotbar column " + column;
            assertSame(inventory, slot.container, where);
            assertEquals(column, slot.getContainerSlot(), where);
            assertEquals(CopperBeaconScreenHandler.PLAYER_INVENTORY_X + column * SLOT_PITCH, slot.x, where);
            assertEquals(CopperBeaconScreenHandler.PLAYER_INVENTORY_Y + HOTBAR_OFFSET_Y, slot.y, where);
        }
    }
}
