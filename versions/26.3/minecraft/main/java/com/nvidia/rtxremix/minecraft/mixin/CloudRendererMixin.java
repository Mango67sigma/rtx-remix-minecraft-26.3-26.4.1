/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.mojang.renderpearl.api.commands.RenderPass;
import com.nvidia.rtxremix.minecraft.RtxRemixMod;
import com.nvidia.rtxremix.minecraft.RemixRenderer;
import com.nvidia.rtxremix.minecraft.cloud.VanillaCloudDrawAccess;
import net.minecraft.client.CloudStatus;
import net.minecraft.client.renderer.CloudRenderer;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Cancels vanilla's cloud draw while the Remix cloud renderer replaces it.
 *
 * <p>1.21.1 drew clouds in one {@code LevelRenderer.renderClouds} call, which the mod cancelled at
 * its head. Minecraft 26 splits the work across the frame: {@link CloudRenderer#prepare} rebuilds
 * the cell buffer and writes the cloud UBO, then {@link CloudRenderer#render} draws inside a
 * render pass its caller owns. In classic transparency that pass is the main one, prepared for
 * by {@code LevelRenderer.prepareTranslucents}. In improved transparency 26.4 prepares and draws
 * in a pass of its own, into a cloud target it blends into each OIT stage afterwards, while
 * 26.3 draws through {@code CloudRenderer.renderOit} once per OIT stage instead, which
 * {@code CloudRendererOitMixin} cancels. The decision is latched in {@code prepare} so that one
 * frame either draws vanilla clouds in every pass or in none, even if the Remix cloud renderer
 * fails over between the passes.
 *
 * <p>Nothing has to be replayed for the cancelled calls: {@code prepare} touches only the cloud
 * renderer's own buffers and asks the shared quad index buffer to grow, and {@code render}
 * changes state only inside the render pass its caller owns. Skipping {@code prepare} leaves
 * the cell buffer as it was, so when vanilla clouds return {@code prepare} rebuilds whatever
 * changed meanwhile. 26.4's cloud pass clears its target as it opens, so a cancelled draw
 * leaves the target as vanilla itself leaves it with clouds off, and blending it into the OIT
 * stages draws nothing.
 */
@Mixin(CloudRenderer.class)
public abstract class CloudRendererMixin implements VanillaCloudDrawAccess {

    @Unique
    private boolean rtxremix$suppressed;

    @Inject(
            method = "prepare(ILnet/minecraft/client/CloudStatus;FILnet/minecraft/world/phys/Vec3;JF)V",
            at = @At("HEAD"),
            cancellable = true)
    private void rtxremix$skipVanillaCloudPrepare(
            int color,
            CloudStatus cloudStatus,
            float bottomY,
            int range,
            Vec3 cameraPosition,
            long gameTime,
            float partialTicks,
            CallbackInfo ci) {
        rtxremix$suppressed = rtxremix$remixReplacesClouds();
        if (rtxremix$suppressed) {
            ci.cancel();
        }
    }

    @Inject(
            method = "render(Lnet/minecraft/client/CloudStatus;Lcom/mojang/renderpearl/api/commands/RenderPass;)V",
            at = @At("HEAD"),
            cancellable = true)
    private void rtxremix$skipVanillaCloudDraw(CloudStatus cloudStatus, RenderPass renderPass, CallbackInfo ci) {
        if (rtxremix$suppressed) {
            ci.cancel();
        }
    }

    @Override
    public boolean rtxremix$vanillaCloudsWithheld() {
        return rtxremix$suppressed;
    }

    @Unique
    private static boolean rtxremix$remixReplacesClouds() {
        if (!RtxRemixMod.isRemixWorldRendering()) {
            return false;
        }
        RemixRenderer renderer = RtxRemixMod.getInstance().getRenderer();
        return renderer != null
                && renderer.getCloudRenderer() != null
                && renderer.getCloudRenderer().shouldSuppressVanillaClouds();
    }
}
