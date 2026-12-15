/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.VanillaTerrainDraw;
import net.minecraft.client.renderer.chunk.ChunkSectionsToRender;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Keeps vanilla's terrain off the screen while Remix draws the world.
 *
 * <p>This is the Minecraft 26.4 mixin; it overrides the 26.3 one of the same name. Vanilla 26.4
 * draws every group of compiled sections through {@code ChunkSectionsToRender.renderLayers}:
 * {@code renderGroup}, which {@code LevelRenderer} calls for the opaque group and, in classic
 * transparency, for the translucent group, only fetches the lightmap and calls it, and under
 * improved transparency {@code LevelRenderer.executeOit} calls it directly, once per OIT stage,
 * inside the one render pass the stage shares with the features, the world border, the weather
 * and the cloud blit. 26.3's {@code renderOit}, which opens a pass of its own per stage, does
 * not exist here. So the draw is cancelled in one place, the head of {@code renderLayers},
 * before it binds a uniform, a sampler, an index buffer or a pipeline: the caller's render pass
 * is left exactly as it was, and the visibility walk, section compiles and uploads around the
 * draw keep running. The main traversal itself is never cancelled.
 */
@Mixin(ChunkSectionsToRender.class)
public abstract class ChunkSectionsToRenderMixin {

    @Inject(method = "renderLayers", at = @At("HEAD"), cancellable = true)
    private void rtxremix$skipVanillaTerrainLayers(CallbackInfo ci) {
        if (VanillaTerrainDraw.skipVanillaTerrain()) {
            ci.cancel();
        }
    }
}
