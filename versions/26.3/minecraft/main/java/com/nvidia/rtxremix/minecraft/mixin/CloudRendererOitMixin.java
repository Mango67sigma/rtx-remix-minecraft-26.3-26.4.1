/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.mojang.renderpearl.api.textures.GpuTextureView;
import com.nvidia.rtxremix.minecraft.cloud.VanillaCloudDrawAccess;
import net.minecraft.client.CloudStatus;
import net.minecraft.client.renderer.CloudRenderer;
import net.minecraft.client.renderer.oit.OitRenderPassProvider;
import net.minecraft.client.renderer.oit.OitStage;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Cancels vanilla's cloud draw under improved transparency in Minecraft 26.3, while the Remix
 * cloud renderer replaces it.
 *
 * <p>26.3 draws its clouds once per OIT stage through {@code CloudRenderer.renderOit}, a
 * method 26.4 no longer has: there both transparency modes draw through
 * {@code CloudRenderer.render}, which {@link CloudRendererMixin} cancels on either version.
 * This mixin is therefore 26.3's alone. It applies the decision that mixin latched in
 * {@code prepare}. Nothing has to be replayed: {@code renderOit} changes state only inside a
 * render pass it opens and closes itself.
 */
@Mixin(CloudRenderer.class)
public abstract class CloudRendererOitMixin {

    @Inject(method = "renderOit", at = @At("HEAD"), cancellable = true)
    private void rtxremix$skipVanillaCloudOitDraw(
            CloudStatus cloudStatus,
            OitStage stage,
            GpuTextureView mainDepthTextureView,
            OitRenderPassProvider.Parameters params,
            CallbackInfo ci) {
        if (((VanillaCloudDrawAccess) this).rtxremix$vanillaCloudsWithheld()) {
            ci.cancel();
        }
    }
}
