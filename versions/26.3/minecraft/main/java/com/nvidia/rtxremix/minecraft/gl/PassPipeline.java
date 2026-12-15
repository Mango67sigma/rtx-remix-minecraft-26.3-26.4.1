/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.gl;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.commands.RenderPass;
import com.mojang.renderpearl.api.commands.RenderPassDescriptor;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import com.mojang.renderpearl.api.textures.GpuTextureView;
import java.util.Optional;
import java.util.OptionalDouble;
import java.util.function.Supplier;
import net.minecraft.client.renderer.RenderPipelines;

/**
 * A render pipeline of the mod's own with the kind of render pass it draws in, and those
 * passes, in Minecraft 26.3's render API.
 *
 * <p>The mod draws into Minecraft's targets through three kinds of pass: colour only (the
 * Remix composite), depth only (the weather depth seed) and colour with depth (the weather).
 * What its pipelines and passes are is the same on every Minecraft the mod supports; how
 * vanilla names and creates them is not. Those expressions are here, and each Minecraft
 * version has its own copy of this class with the same methods.
 *
 * <p>In 26.3 {@code RenderPipeline} is {@code com.mojang.renderpearl.api.pipeline.RenderPipeline}
 * and vanilla's pipelines are the constants of {@code net.minecraft.client.renderer.RenderPipelines}.
 * A render pass is described by its attachments alone and a pipeline is compiled once for
 * every pass, so the kind of pass a pipeline is declared for changes nothing here. The
 * full-screen vertex stage is {@code core/screenquad}.
 */
public final class PassPipeline {

    /**
     * Vanilla's vertex stage for a full-screen triangle, drawn from three vertices without a
     * vertex buffer. It passes {@code texCoord} to the fragment stage at location 0.
     */
    public static final String FULL_SCREEN_VERTEX_SHADER = "core/screenquad";

    private final RenderPipeline pipeline;

    private PassPipeline(RenderPipeline pipeline) {
        this.pipeline = pipeline;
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
        return new PassPipeline(pipeline);
    }

    /** Declares {@code pipeline} for the passes {@link #openDepthPass} opens. */
    public static PassPipeline forDepthPass(RenderPipeline pipeline) {
        return new PassPipeline(pipeline);
    }

    /** Declares {@code pipeline} for the passes {@link #openColorDepthPass} opens. */
    public static PassPipeline forColorDepthPass(RenderPipeline pipeline) {
        return new PassPipeline(pipeline);
    }

    /**
     * The pipeline vanilla draws rain and snow with outside order-independent transparency,
     * for the passes {@link #openColorDepthPass} opens: the particle shader over
     * {@code DefaultVertexFormat.PARTICLE} quads, translucent blend, a depth test that does not
     * write, no culling.
     */
    public static PassPipeline vanillaWeather() {
        return forColorDepthPass(RenderPipelines.WEATHER);
    }

    /**
     * Opens a pass that draws on {@code color} and keeps what it holds.
     *
     * @param color a view of an {@code RGBA8_UNORM} texture, such as the main render target's
     */
    public static RenderPass openColorPass(Supplier<String> label, GpuTextureView color) {
        return RenderSystem.getDevice().createCommandEncoder().createRenderPass(label, color, Optional.empty());
    }

    /**
     * Opens a pass that writes {@code depth} alone and keeps what it holds.
     *
     * @param depth a view of a {@code D32_FLOAT} texture
     */
    public static RenderPass openDepthPass(Supplier<String> label, GpuTextureView depth) {
        RenderPassDescriptor descriptor = RenderPassDescriptor.builder(label)
                .withDepthAttachment(depth)
                .build();
        return RenderSystem.getDevice().createCommandEncoder().createRenderPass(descriptor);
    }

    /**
     * Opens a pass that draws on {@code color} against {@code depth} and keeps what both hold.
     *
     * @param color a view of an {@code RGBA8_UNORM} texture, such as the main render target's
     * @param depth a view of a {@code D32_FLOAT} texture of the same size
     */
    public static RenderPass openColorDepthPass(Supplier<String> label, GpuTextureView color, GpuTextureView depth) {
        return RenderSystem.getDevice()
                .createCommandEncoder()
                .createRenderPass(label, color, Optional.empty(), depth, OptionalDouble.empty());
    }

    /**
     * Compiles {@code pipeline} now, for the kind of pass it is declared for.
     *
     * @throws IllegalStateException when the pipeline fails to compile
     */
    public static void precompile(PassPipeline pipeline) {
        RenderSystem.getCompiledPipeline(pipeline.pipeline);
    }

    /**
     * Makes {@code pipeline} the pipeline of {@code pass}, compiling it on first use.
     *
     * @throws IllegalStateException when the pipeline fails to compile
     */
    public static void bind(RenderPass pass, PassPipeline pipeline) {
        pass.setPipeline(RenderSystem.getCompiledPipeline(pipeline.pipeline));
    }
}
