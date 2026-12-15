/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.terrain.visibility;

import java.util.ArrayDeque;

/**
 * The work queue {@code ChunkRenderingDataPreparerMixin} gives vanilla's incremental visibility
 * propagation, as that mixin puts it on the section occlusion graph for the redirect that
 * hands it to vanilla.
 *
 * <p>The redirect replaces the instruction that creates vanilla's own deque, and that
 * instruction differs between Minecraft versions: a call to Guava's {@code Queues} in 26.3, a
 * plain {@code new ArrayDeque} in 26.4. It is therefore a mixin of its own that each version
 * has under the same name, {@code SectionOcclusionGraphPropagationQueueMixin}, and holds
 * nothing but the anchor.
 */
public interface PropagationQueueAccess {

    /**
     * The deque a partial update drains its seeds into and walks. While RTX is on it is the
     * graph's persistent {@link TimeSlicedWorkQueue} with a new slice begun, so nothing is
     * allocated; otherwise that queue is emptied and the deque is a fresh one, as vanilla's is.
     */
    ArrayDeque<Object> rtxremix$propagationWorkQueue();
}
