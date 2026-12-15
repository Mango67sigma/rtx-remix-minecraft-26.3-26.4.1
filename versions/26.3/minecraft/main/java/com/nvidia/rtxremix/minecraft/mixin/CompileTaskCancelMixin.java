/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.terrain.capture.CompileTaskCancelRelease;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Releases the region snapshot of a compile task that is cancelled before it ever ran: the
 * cancel half of {@link RebuildTaskMixin}, which holds the release and the rest of the task's
 * hooks.
 *
 * <p>Minecraft 26.3 only. 26.3 declares {@code cancel} in the compile task itself, and both of
 * its callers end there: {@code RenderSection.cancelTasks}, on every reset and recompile of a
 * section, and {@code SectionTaskDynamicQueue.clear}, for everything still queued when the
 * compile queue is cleared. Hooking the method rather than its call sites covers both and
 * whatever else cancels a task. Minecraft 26.4 declares {@code cancel} in the task base class
 * instead, so its compile task has no method of that name to inject into;
 * {@code SectionTaskCancelMixin} hooks it there for the 26.4 target, which does not compile
 * this mixin.
 */
@Mixin(targets = "net.minecraft.client.renderer.chunk.SectionRenderDispatcher$RenderSection$CompileTask")
public abstract class CompileTaskCancelMixin {

    /** RETURN, so {@code isCancelled} is already set when the region is taken. */
    @Inject(method = "cancel", at = @At("RETURN"))
    private void rtxremix$releaseRegionOnCancel(CallbackInfo ci) {
        ((CompileTaskCancelRelease) this).rtxremix$releaseCancelledRegion();
    }
}
