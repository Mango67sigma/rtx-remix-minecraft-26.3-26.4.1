/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.terrain.visibility.PropagationQueueAccess;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.util.ArrayDeque;
import net.minecraft.client.renderer.SectionOcclusionGraph;

/**
 * Hands vanilla's incremental visibility propagation the work queue of
 * {@link ChunkRenderingDataPreparerMixin} in place of the deque it would create: the one
 * hook of that mixin whose anchor differs between Minecraft versions, kept apart so the rest
 * is one source for both.
 *
 * <p>This is the Minecraft 26.3 mixin. 26.3's {@code runPartialUpdate} creates the deque with
 * Guava's {@code Queues.newArrayDeque()}, the call redirected here. Minecraft 26.4 writes
 * {@code new ArrayDeque<>()} instead, so its Minecraft module overrides this file with a mixin
 * of the same name that redirects the allocation. Redirecting the creation itself, on either
 * version, is what keeps the propagation from allocating a deque per update.
 */
@Mixin(SectionOcclusionGraph.class)
public abstract class SectionOcclusionGraphPropagationQueueMixin {

    @Redirect(
            method = "runPartialUpdate",
            at = @At(
                    value = "INVOKE",
                    target = "Lcom/google/common/collect/Queues;newArrayDeque()Ljava/util/ArrayDeque;"
            ))
    private ArrayDeque<Object> rtxremix$redirectPropagationWorkQueue() {
        return ((PropagationQueueAccess) this).rtxremix$propagationWorkQueue();
    }
}
