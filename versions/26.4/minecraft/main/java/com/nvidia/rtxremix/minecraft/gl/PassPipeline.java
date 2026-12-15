/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.gl;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.commands.RenderPass;
import com.mojang.renderpearl.api.pipeline.RenderPassLayout;
import com.mojang.renderpearl.api.textures.GpuTextureView;
import java.util.Optional;
import java.util.OptionalDouble;
import java.util.function.Supplier;
import net.minecraft.client.renderer.RenderPassLayouts;
import net.minecraft.client.renderer.pipeline.RenderPipelines;
import net.minecraft.client.renderer.pipeline.variant.ParticleRenderPipelineVariant;

/**
 * A render pipeline of the mod's own with the kind of render pass it draws in, and those
 * passes, in Minecraft 26.4's render API.
 *
 * <p>The mod draws into Minecraft's targets through three kinds of pass: colour only (the
 * Remix composite), depth only (the weather depth seed) and colour with depth (the weather).
 * What its pipelines and passes are is the same on every Minecraft the mod supports; how
 * vanilla names and creates them is not. Those expressions are here, and each Minecraft
 * version has its own copy of this class with the same methods.
 *
 * <p>In 26.4 {@code RenderPipeline} is {@code com.mojang.blaze3d.pipeline.RenderPipeline} and
 * vanilla's pipelines come from the factories of
 * {@code net.minecraft.client.renderer.pipeline.RenderPipelines}. A render pass is created for
 * a {@code RenderPassLayout}, whose attachment formats its targets must have, and a pipeline
 * is compiled for one subpass of a layout: a pass refuses a pipeline compiled for another. Each
 * kind of pass therefore has the vanilla layout of its shape ({@code COLOR_ONLY},
 * {@code DEPTH_ONLY}, {@code COLOR_DEPTH}), and a pipeline is compiled, ahead of time or at its
 * first draw, for the layout of the kind it is declared for. The full-screen vertex stage is
 * {@code core/screentriangle}.
 */
public final class PassPipeline {

    /**
     * Vanilla's vertex stage for a full-screen triangle, drawn from three vertices without a
     * vertex buffer. It passes {@code texCoord} to the fragment stage at location 0.
     */
    public static final String FULL_SCREEN_VERTEX_SHADER = "core/screentriangle";

    private final RenderPipeline pipeline;
    /** The one subpass of the layout the pipeline's kind of pass is created with. */
    private final RenderPassLayout.Subpass subpass;

    private PassPipeline(RenderPipeline pipeline, RenderPassLayout layout) {
        this.pipeline = pipeline;
        this.subpass = layout.subpass(0);
    }

    /** Starts a pipeline with no bind groups of vanilla's. */
    public static RenderPipeline.Builder builder() {
        return RenderPipeline.builder();
    }

    /**
     * Starts a pipeline from vanilla's {@code MATRICES_FOG_SNIPPET}: the globals, projection,
     * dynamic-transforms and fog bind groups.
     */
    public static RenderPipeline.Builder matricesFogBuilder() {
        return RenderPipeline.builder(RenderPipelines.MATRICES_FOG_SNIPPET);
    }

    /** Declares {@code pipeline} for the passes {@link #openColorPass} opens. */
    public static PassPipeline forColorPass(RenderPipeline pipeline) {
        return new PassPipeline(pipeline, RenderPassLayouts.COLOR_ONLY);
    }

    /** Declares {@code pipeline} for the passes {@link #openDepthPass} opens. */
    public static PassPipeline forDepthPass(RenderPipeline pipeline) {
        return new PassPipeline(pipeline, RenderPassLayouts.DEPTH_ONLY);
    }

    /** Declares {@code pipeline} for the passes {@link #openColorDepthPass} opens. */
    public static PassPipeline forColorDepthPass(RenderPipeline pipeline) {
        return new PassPipeline(pipeline, RenderPassLayouts.COLOR_DEPTH);
    }

    /**
     * The pipeline vanilla draws rain and snow with outside order-independent transparency,
     * for the passes {@link #openColorDepthPass} opens: the particle shader over
     * {@code DefaultVertexFormat.PARTICLE} quads, translucent blend, a depth test that does not
     * write, no culling. Vanilla caches the pipeline of each parameter set for the life of the
     * process, so this is the instance its own weather draw binds.
     */
    public static PassPipeline vanillaWeather() {
        return forColorDepthPass(RenderPipelines.particle(
                new RenderPipelines.ParticleParameters(ParticleRenderPipelineVariant.WEATHER, null)));
    }

    /**
     * Opens a pass that draws on {@code color} and keeps what it holds.
     *
     * @param color a view of an {@code RGBA8_UNORM} texture, such as the main render target's
     * @throws IllegalArgumentException when {@code color} has another format
     */
    public static RenderPass openColorPass(Supplier<String> label, GpuTextureView color) {
        return RenderSystem.getDevice()
                .createCommandEncoder()
                .createRenderPass(label, RenderPassLayouts.COLOR_ONLY, color, Optional.empty());
    }

    /**
     * Opens a pass that writes {@code depth} alone and keeps what it holds.
     *
     * @param depth a view of a {@code D32_FLOAT} texture
     * @throws IllegalArgumentException when {@code depth} has another format
     */
    public static RenderPass openDepthPass(Supplier<String> label, GpuTextureView depth) {
        return RenderSystem.getDevice()
                .createCommandEncoder()
                .createRenderPass(label, RenderPassLayouts.DEPTH_ONLY, depth);
    }

    /**
     * Opens a pass that draws on {@code color} against {@code depth} and keeps what both hold.
     *
     * @param color a view of an {@code RGBA8_UNORM} texture, such as the main render target's
     * @param depth a view of a {@code D32_FLOAT} texture of the same size
     * @throws IllegalArgumentException when a view has another format, or the sizes differ
     */
    public static RenderPass openColorDepthPass(Supplier<String> label, GpuTextureView color, GpuTextureView depth) {
        return RenderSystem.getDevice()
                .createCommandEncoder()
                .createRenderPass(
                        label, RenderPassLayouts.COLOR_DEPTH, color, Optional.empty(), depth, OptionalDouble.empty());
    }

    /**
     * Compiles {@code pipeline} now, for the kind of pass it is declared for.
     *
     * @throws IllegalStateException when the pipeline fails to compile
     */
    public static void precompile(PassPipeline pipeline) {
        RenderSystem.getCompiledPipeline(pipeline.pipeline, pipeline.subpass);
    }

    /**
     * Makes {@code pipeline} the pipeline of {@code pass}, compiling it on first use.
     *
     * @throws IllegalStateException when the pipeline fails to compile
     * @throws IllegalArgumentException when {@code pass} is not of the kind the pipeline is
     *     declared for
     */
    public static void bind(RenderPass pass, PassPipeline pipeline) {
        pass.setPipeline(RenderSystem.getCompiledPipeline(pipeline.pipeline, pipeline.subpass));
    }
}
