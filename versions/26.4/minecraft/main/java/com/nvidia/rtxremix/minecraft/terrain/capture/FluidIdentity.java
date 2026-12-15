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
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 has one fluid per liquid,
 * whose states say through their {@code SOURCE} and {@code LEVEL} properties whether they are
 * still or flowing, so the same liquid is the same fluid and vanilla compares exactly that
 * ({@code neighborFluidState.is(fluidState.getType())}). Minecraft 26.3 has a source and a
 * flowing fluid per liquid and pairs them through {@code Fluid.isSame}, which 26.4 does not
 * have.
 */
public final class FluidIdentity {

    private FluidIdentity() {
    }

    /**
     * True when {@code fluid} is the liquid of {@code reference}, still or flowing: the test of
     * vanilla's {@code FluidRenderer.isNeighborSameFluid}.
     */
    public static boolean isSame(FluidState fluid, FluidState reference) {
        return fluid.is(reference.getType());
    }
}
