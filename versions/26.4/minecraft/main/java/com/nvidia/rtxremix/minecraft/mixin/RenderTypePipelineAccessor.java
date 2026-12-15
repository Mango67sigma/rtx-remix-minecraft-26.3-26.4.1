/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import net.minecraft.client.renderer.rendertype.RenderType;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/**
 * The pipeline a render type draws with outside order-independent transparency, for
 * {@code RenderLayerPipelines}, in Minecraft 26.4.
 *
 * <p>26.3 returns it from the public {@code RenderType.pipeline()}. 26.4 removed that method
 * and keeps the pipeline in the private field {@code nonOitPipeline}, which the constructor
 * fills from the render setup's pipeline provider with no stage. Only 26.4 has the field, so
 * it is read through this accessor rather than through the access widener, which both
 * versions share.
 */
@Mixin(RenderType.class)
public interface RenderTypePipelineAccessor {
    @Accessor("nonOitPipeline")
    RenderPipeline rtxremix$nonOitPipeline();
}
