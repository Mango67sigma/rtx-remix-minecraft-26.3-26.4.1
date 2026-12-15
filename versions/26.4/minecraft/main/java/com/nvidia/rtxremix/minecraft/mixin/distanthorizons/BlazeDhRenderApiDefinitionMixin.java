/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin.distanthorizons;

import com.nvidia.rtxremix.minecraft.lod.LodCapture;
import com.seibel.distanthorizons.api.enums.rendering.EDhApiTerrainVertexFormat;
import com.seibel.distanthorizons.common.render.blaze.BlazeDhRenderApiDefinition;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Holds Distant Horizons to its 16-byte terrain vertex format while its terrain is
 * captured.
 *
 * <p>Distant Horizons 3.4.1 builds its terrain in the vertex format its render definition
 * names. The Blaze3D definition, the only one it has on Minecraft 26.4, names a 24-byte
 * format that adds block models, sloped fluid surfaces and textured grass tops, none of
 * which the LOD capture reads. Asked while capturing, the definition names the 16-byte
 * format instead, the API's default, in which Distant Horizons builds whole axis-aligned
 * boxes vertex for vertex as 3.3.4 did. Every reader of the format asks the definition, the
 * section builder and the block-model switch as well as the check that discards a buffer
 * container whose format no longer matches, so they agree, and Distant Horizons itself
 * rebuilds whatever a flip leaves in the other format.
 *
 * <p>Distant Horizons' Blaze3D pipeline draws only the 24-byte layout, so outside capture,
 * when it draws, its own answer stands. Asked from its render-loading threads and the
 * render thread; the capture flag is volatile.
 */
@Mixin(BlazeDhRenderApiDefinition.class)
public abstract class BlazeDhRenderApiDefinitionMixin {

    @Inject(method = "getTerrainVertexFormat", at = @At("HEAD"), cancellable = true)
    private void rtxremix$capturedFormat(CallbackInfoReturnable<EDhApiTerrainVertexFormat> cir) {
        if (LodCapture.shared().isCapturing()) {
            cir.setReturnValue(EDhApiTerrainVertexFormat.POS_META_COLOR_MATERIAL_NORMAL_TEXTURE);
        }
    }
}
