/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.entity.BeaconBeamSpin;
import net.minecraft.client.renderer.blockentity.TheEndGatewayRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Mixin(TheEndGatewayRenderer.class)
public abstract class TheEndGatewayRendererMixin {

    /**
     * Wraps the gateway beam's clock after a whole turn rather than a quarter,
     * see {@link BeaconBeamSpin}. The gateway draws its beam through the
     * beacon's, but since 26.2 it sets the beam's clock itself, with the same
     * quarter-turn period, so {@link BeaconRendererMixin} does not reach it.
     * Unconditional: the beam draws the same either way.
     */
    @ModifyArg(
            method = "extractRenderState(Lnet/minecraft/world/level/block/entity/TheEndGatewayBlockEntity;"
                    + "Lnet/minecraft/client/renderer/blockentity/state/EndGatewayRenderState;"
                    + "FLnet/minecraft/world/phys/Vec3;"
                    + "Lnet/minecraft/client/renderer/feature/ModelFeatureRenderer$CrumblingOverlay;)V",
            at = @At(value = "INVOKE", target = "Ljava/lang/Math;floorMod(JI)I"),
            index = 1)
    private int rtxremix$wrapBeamClockAfterAWholeTurn(int vanillaPeriod) {
        return BeaconBeamSpin.PERIOD_TICKS;
    }
}
