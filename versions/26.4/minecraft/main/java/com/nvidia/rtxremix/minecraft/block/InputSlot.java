/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.block;

import net.minecraft.world.Container;
import net.minecraft.world.inventory.Slot;

/**
 * A menu slot the player puts an ingredient into, such as the Copper Beacon's dye slot. A menu
 * subclasses it for what the slot accepts.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 asks every slot which
 * section of the menu it belongs to, and groups a screen's slots by section for keyboard
 * navigation and narration; an ingredient slot is in the input section, as vanilla's beacon
 * payment slot and loom dye slot are. In Minecraft 26.3 a slot has no section.
 */
class InputSlot extends Slot {

    InputSlot(Container container, int slot, int x, int y) {
        super(container, slot, x, y, Slot.Section.INPUT);
    }
}
