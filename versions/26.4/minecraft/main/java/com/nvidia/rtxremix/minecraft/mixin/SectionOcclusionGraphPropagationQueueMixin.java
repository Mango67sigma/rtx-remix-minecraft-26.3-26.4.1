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
 * <p>This is the Minecraft 26.4 mixin; it overrides the 26.3 one of the same name. 26.4's
 * {@code runPartialUpdate} creates the deque with {@code new ArrayDeque<>()}, the one
 * allocation of that type in the method and the one redirected here. Minecraft 26.3 calls
 * Guava's {@code Queues.newArrayDeque()} there instead. Redirecting the creation itself, on
 * either version, is what keeps the propagation from allocating a deque per update.
 */
@Mixin(SectionOcclusionGraph.class)
public abstract class SectionOcclusionGraphPropagationQueueMixin {

    @Redirect(method = "runPartialUpdate", at = @At(value = "NEW", target = "()Ljava/util/ArrayDeque;"))
    private ArrayDeque<Object> rtxremix$redirectPropagationWorkQueue() {
        return ((PropagationQueueAccess) this).rtxremix$propagationWorkQueue();
    }
}
