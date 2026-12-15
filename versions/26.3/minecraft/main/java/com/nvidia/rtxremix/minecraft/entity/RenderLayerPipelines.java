/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.rendertype.RenderType;

/**
 * Which of vanilla's render pipelines a layer draws with, in Minecraft 26.3.
 *
 * <p>{@link RenderLayerUtils} classifies a layer by its pipeline. What it reads from the
 * pipeline's state is the same on every Minecraft the mod supports; which pipeline object
 * stands for the eyes, the beacon beam or world text, and how a layer hands over its
 * pipeline, is not. Those identity checks are here, and each Minecraft version has its own
 * copy of this class with the same methods.
 *
 * <p>In 26.3 a layer returns its pipeline from {@code RenderType.pipeline()} and each kind of
 * surface has a pipeline constant in {@code net.minecraft.client.renderer.RenderPipelines}.
 */
final class RenderLayerPipelines {

    private RenderLayerPipelines() {
    }

    /** The pipeline {@code layer} draws with outside order-independent transparency. */
    static RenderPipeline of(RenderType layer) {
        return layer.pipeline();
    }

    /** The end portal's pipeline, whose two textures feed a screen-space effect. */
    static boolean isEndPortal(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.END_PORTAL;
    }

    /** The end gateway's pipeline, the end portal's with one more layer. */
    static boolean isEndGateway(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.END_GATEWAY;
    }

    /** The beacon beam pipelines: the opaque core's and the translucent glow's. */
    static boolean isBeaconBeam(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.BEACON_BEAM_OPAQUE
                || pipeline == RenderPipelines.BEACON_BEAM_TRANSLUCENT;
    }

    /** The block-breaking crack's pipeline, which multiplies the surface under it. */
    static boolean isCrumbling(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.CRUMBLING;
    }

    /** The eyes and the translucent-emissive entity pipelines, which vanilla draws unlit at full brightness. */
    static boolean isEmissive(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.EYES
                || pipeline == RenderPipelines.ENTITY_TRANSLUCENT_EMISSIVE;
    }

    /**
     * The solid entity pipelines: the one every opaque model draws with, its forward
     * z-offset variant, and the glinted one, which draws the same solid surface with the
     * glint added in its shader; see {@link RenderLayerUtils#glint}.
     */
    static boolean isSolid(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.ENTITY_SOLID
                || pipeline == RenderPipelines.ENTITY_SOLID_Z_OFFSET_FORWARD
                || pipeline == RenderPipelines.ENTITY_SOLID_GLINT;
    }

    /**
     * The world-text pipelines, intensity (grayscale) pages included. The see-through
     * ones are text too, though {@link RenderLayerUtils#capturableTexture} declines them
     * before any verdict asks.
     */
    static boolean isText(RenderPipeline pipeline) {
        return pipeline == RenderPipelines.TEXT
                || pipeline == RenderPipelines.TEXT_GRAYSCALE
                || pipeline == RenderPipelines.TEXT_POLYGON_OFFSET
                || pipeline == RenderPipelines.TEXT_GRAYSCALE_POLYGON_OFFSET
                || pipeline == RenderPipelines.TEXT_SEE_THROUGH
                || pipeline == RenderPipelines.TEXT_GRAYSCALE_SEE_THROUGH;
    }
}
