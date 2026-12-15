/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.terrain.capture;

import net.minecraft.world.level.material.FluidState;

/**
 * Whether two fluid states hold the same liquid, asked the way the running Minecraft's own
 * {@code FluidRenderer} asks it, so the fluid faces the capture culls and the surface heights
 * it averages are the ones vanilla would draw.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 registers each liquid as two fluids, a source and a
 * flowing one ({@code WATER} and {@code FLOWING_WATER}), and pairs them through
 * {@code Fluid.isSame}, which a modded fluid overrides for its own pair. Minecraft 26.4 has one
 * fluid per liquid and no {@code isSame}; its copy of this class, in the 26.4 Minecraft module,
 * compares the fluid itself.
 */
public final class FluidIdentity {

    private FluidIdentity() {
    }

    /**
     * True when {@code fluid} is the liquid of {@code reference}, still or flowing. The question
     * goes to {@code fluid}'s type about {@code reference}'s, the direction vanilla's
     * {@code FluidRenderer.isNeighborSameFluid} asks it in.
     */
    public static boolean isSame(FluidState fluid, FluidState reference) {
        return fluid.getType().isSame(reference.getType());
    }
}
