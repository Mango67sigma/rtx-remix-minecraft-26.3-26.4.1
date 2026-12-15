/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.mojang.renderpearl.api.buffers.GpuBuffer;
import com.nvidia.rtxremix.minecraft.RtxRemixMod;
import com.nvidia.rtxremix.minecraft.weather.RemixWeatherRenderer;
import net.minecraft.client.renderer.WeatherEffectRenderer;
import net.minecraft.client.renderer.state.level.WeatherRenderState;
import net.minecraft.client.renderer.texture.TextureHandle;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Hands vanilla's weather geometry to the Remix weather pass and keeps vanilla
 * from drawing it.
 *
 * <p>In 26.4 the weather columns are extracted into {@code WeatherRenderState},
 * built into one GPU vertex buffer by {@code prepare} inside the main frame-graph
 * pass, and drawn by the one public {@code render}: with no stage in the main
 * pass under classic transparency, and once per stage in the OIT pass under
 * improved transparency. The capture takes the prepared buffer and the two
 * textures at the end of {@code prepare}, with the column counts the render
 * state carries. {@code render} is cancelled at its head while Remix renders the
 * world, so neither transparency mode draws vanilla weather;
 * {@link RemixWeatherRenderer} draws the same buffer later, over the composited
 * Remix image. The cancelled draw leaves its caller's pass as it was: it only
 * sets its own pipeline, uniforms and buffers, and every draw that follows it in
 * either pass sets its own.
 *
 * <p>This is the mixin for Minecraft 26.4. Minecraft 26.3 keeps its weather
 * textures as texture objects and draws through a private method both
 * transparency modes share, so it has a mixin of its own under this name.
 */
@Mixin(WeatherEffectRenderer.class)
public abstract class WeatherEffectRendererMixin {

    @Shadow
    private @Nullable GpuBuffer vertexBuffer;

    @Shadow
    private @Nullable TextureHandle rainTexture;

    @Shadow
    private @Nullable TextureHandle snowTexture;

    @Inject(method = "prepare", at = @At("RETURN"))
    private void rtxremix$captureWeather(Vec3 cameraPos, WeatherRenderState renderState, CallbackInfo ci) {
        RemixWeatherRenderer weather = rtxremix$remixWeather();
        if (weather == null) {
            return;
        }
        int rainColumns = renderState.rainColumns.size();
        int snowColumns = renderState.snowColumns.size();
        weather.capture(vertexBuffer, rainColumns, snowColumns);
        // The weather pass binds a texture only for columns it draws, so only then
        // is its view taken.
        if (rainColumns > 0 && rainTexture != null) {
            weather.captureRainTexture(rainTexture.textureView(), rainTexture.sampler());
        }
        if (snowColumns > 0 && snowTexture != null) {
            weather.captureSnowTexture(snowTexture.textureView(), snowTexture.sampler());
        }
    }

    @Inject(
            method = "render(Lnet/minecraft/client/renderer/state/level/WeatherRenderState;Lcom/mojang/renderpearl/api/commands/RenderPass;Lnet/minecraft/client/renderer/oit/OitStage;)V",
            at = @At("HEAD"),
            cancellable = true)
    private void rtxremix$skipVanillaWeatherDraw(CallbackInfo ci) {
        if (rtxremix$remixWeather() != null) {
            ci.cancel();
        }
    }

    private static RemixWeatherRenderer rtxremix$remixWeather() {
        if (!RtxRemixMod.isRemixWorldRendering()) {
            return null;
        }
        return RtxRemixMod.getInstance().getRenderer().getWeatherRenderer();
    }
}
