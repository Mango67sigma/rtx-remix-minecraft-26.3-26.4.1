/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.terrain.capture.CompileTaskCancelRelease;
import net.minecraft.client.renderer.chunk.SectionRenderDispatcher;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Releases the region snapshot of a compile task that is cancelled before it ever ran: the
 * cancel half of {@link RebuildTaskMixin}, which holds the release and the rest of the task's
 * hooks.
 *
 * <p>Minecraft 26.4 only. 26.4 declares {@code cancel} once, in the base class the compile
 * task and the transparency resort task share, and neither overrides it, so a mixin on the
 * compile task has no method of that name to inject into; 26.3 declares it in each task, where
 * {@code CompileTaskCancelMixin} hooks it for the 26.3 target. Both callers of {@code cancel}
 * end here: {@code RenderSection.cancelTasks}, on every reset and recompile of a section that
 * still has a task, and {@code SectionTaskDynamicQueue.clear}, for everything still queued
 * when the compile queue is cleared. A resort task passes through untouched: only the compile
 * task carries {@link CompileTaskCancelRelease}.
 */
@Mixin(SectionRenderDispatcher.RenderSection.SectionTask.class)
public abstract class SectionTaskCancelMixin {

    /** RETURN, so {@code isCancelled} is already set when the region is taken. */
    @Inject(method = "cancel", at = @At("RETURN"))
    private void rtxremix$releaseRegionOnCancel(CallbackInfo ci) {
        if ((Object) this instanceof CompileTaskCancelRelease task) {
            task.rtxremix$releaseCancelledRegion();
        }
    }
}
