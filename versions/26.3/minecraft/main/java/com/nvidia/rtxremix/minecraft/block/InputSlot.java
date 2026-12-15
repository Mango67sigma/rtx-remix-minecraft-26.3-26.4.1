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
 * <p>This is the Minecraft 26.3 copy, where a slot is its container, its index and its
 * position. Minecraft 26.4 also asks every slot which section of the menu it belongs to, for
 * keyboard navigation and narration; its copy of this class, in the 26.4 Minecraft module,
 * answers with the input section, as vanilla's beacon and loom slots do.
 */
class InputSlot extends Slot {

    InputSlot(Container container, int slot, int x, int y) {
        super(container, slot, x, y);
    }
}
