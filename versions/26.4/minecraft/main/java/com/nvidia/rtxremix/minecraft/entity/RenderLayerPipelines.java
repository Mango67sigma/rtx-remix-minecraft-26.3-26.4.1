/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.nvidia.rtxremix.minecraft.mixin.RenderTypePipelineAccessor;
import net.minecraft.client.renderer.pipeline.RenderPipelines;
import net.minecraft.client.renderer.pipeline.variant.EntityRenderPipelineVariant;
import net.minecraft.client.renderer.pipeline.variant.TextRenderPipelineVariant;
import net.minecraft.client.renderer.rendertype.RenderType;

/**
 * Which of vanilla's render pipelines a layer draws with, in Minecraft 26.4.
 *
 * <p>{@link RenderLayerUtils} classifies a layer by its pipeline. What it reads from the
 * pipeline's state is the same on every Minecraft the mod supports; which pipeline object
 * stands for the eyes, the beacon beam or world text, and how a layer hands over its
 * pipeline, is not. Those identity checks are here, and each Minecraft version has its own
 * copy of this class with the same methods.
 *
 * <p>In 26.4 a layer keeps the pipeline it draws with outside order-independent
 * transparency in a private field, read through {@link RenderTypePipelineAccessor}, and
 * {@code net.minecraft.client.renderer.pipeline.RenderPipelines} builds a pipeline from a
 * parameter record instead of holding a constant for it. It builds each parameter set once
 * and caches the result for the life of the process, and a layer takes its pipeline from
 * the same factory, so the instances held here are the ones layers carry and a reference
 * comparison still identifies them. They are fetched once: every call of a factory
 * allocates its cache key. The order-independent-transparency stage is null throughout,
 * as it is for the pipeline a layer keeps.
 */
final class RenderLayerPipelines {

    private static final RenderPipeline END_PORTAL =
            RenderPipelines.endPortal(new RenderPipelines.EndPortalParameters(false, false));
    private static final RenderPipeline END_GATEWAY =
            RenderPipelines.endPortal(new RenderPipelines.EndPortalParameters(true, false));
    private static final RenderPipeline BEACON_BEAM_OPAQUE =
            RenderPipelines.beaconBeam(new RenderPipelines.BeaconBeamParameters(false, null));
    private static final RenderPipeline BEACON_BEAM_TRANSLUCENT =
            RenderPipelines.beaconBeam(new RenderPipelines.BeaconBeamParameters(true, null));
    private static final RenderPipeline CRUMBLING = RenderPipelines.crumbling(null);
    private static final RenderPipeline EYES = entity(EntityRenderPipelineVariant.EYES);
    private static final RenderPipeline ENTITY_TRANSLUCENT_EMISSIVE =
            entity(EntityRenderPipelineVariant.TRANSLUCENT_EMISSIVE);
    private static final RenderPipeline ENTITY_SOLID = entity(EntityRenderPipelineVariant.SOLID);
    private static final RenderPipeline ENTITY_SOLID_GLINT = entity(EntityRenderPipelineVariant.SOLID_GLINT);
    private static final RenderPipeline TEXT = text(TextRenderPipelineVariant.WORLD);
    private static final RenderPipeline TEXT_GRAYSCALE = text(TextRenderPipelineVariant.WORLD_GRAYSCALE);
    private static final RenderPipeline TEXT_POLYGON_OFFSET = text(TextRenderPipelineVariant.WORLD_POLYGON_OFFSET);
    private static final RenderPipeline TEXT_GRAYSCALE_POLYGON_OFFSET =
            text(TextRenderPipelineVariant.WORLD_GRAYSCALE_POLYGON_OFFSET);
    private static final RenderPipeline TEXT_SEE_THROUGH = text(TextRenderPipelineVariant.WORLD_SEE_THROUGH);
    private static final RenderPipeline TEXT_GRAYSCALE_SEE_THROUGH =
            text(TextRenderPipelineVariant.WORLD_GRAYSCALE_SEE_THROUGH);

    private RenderLayerPipelines() {
    }

    private static RenderPipeline entity(EntityRenderPipelineVariant variant) {
        return RenderPipelines.entity(new RenderPipelines.EntityParameters(variant, null));
    }

    private static RenderPipeline text(TextRenderPipelineVariant variant) {
        return RenderPipelines.text(new RenderPipelines.TextParameters(variant, null));
    }

    /** The pipeline {@code layer} draws with outside order-independent transparency. */
    static RenderPipeline of(RenderType layer) {
        return ((RenderTypePipelineAccessor) layer).rtxremix$nonOitPipeline();
    }

    /** The end portal's pipeline, whose two textures feed a screen-space effect. */
    static boolean isEndPortal(RenderPipeline pipeline) {
        return pipeline == END_PORTAL;
    }

    /** The end gateway's pipeline, the end portal's with one more layer. */
    static boolean isEndGateway(RenderPipeline pipeline) {
        return pipeline == END_GATEWAY;
    }

    /** The beacon beam pipelines: the opaque core's and the translucent glow's. */
    static boolean isBeaconBeam(RenderPipeline pipeline) {
        return pipeline == BEACON_BEAM_OPAQUE || pipeline == BEACON_BEAM_TRANSLUCENT;
    }

    /** The block-breaking crack's pipeline, which multiplies the surface under it. */
    static boolean isCrumbling(RenderPipeline pipeline) {
        return pipeline == CRUMBLING;
    }

    /** The eyes and the translucent-emissive entity pipelines, which vanilla draws unlit at full brightness. */
    static boolean isEmissive(RenderPipeline pipeline) {
        return pipeline == EYES || pipeline == ENTITY_TRANSLUCENT_EMISSIVE;
    }

    /**
     * The solid entity pipelines: the one every opaque model draws with, and the glinted
     * one, which draws the same solid surface with the glint added in its shader; see
     * {@link RenderLayerUtils#glint}. The forward z-offset layer has no pipeline of its own
     * in 26.4: it draws with the plain solid one under a layering transform.
     */
    static boolean isSolid(RenderPipeline pipeline) {
        return pipeline == ENTITY_SOLID || pipeline == ENTITY_SOLID_GLINT;
    }

    /**
     * The world-text pipelines, intensity (grayscale) pages included. The see-through
     * ones are text too, though {@link RenderLayerUtils#capturableTexture} declines them
     * before any verdict asks.
     */
    static boolean isText(RenderPipeline pipeline) {
        return pipeline == TEXT
                || pipeline == TEXT_GRAYSCALE
                || pipeline == TEXT_POLYGON_OFFSET
                || pipeline == TEXT_GRAYSCALE_POLYGON_OFFSET
                || pipeline == TEXT_SEE_THROUGH
                || pipeline == TEXT_GRAYSCALE_SEE_THROUGH;
    }
}
