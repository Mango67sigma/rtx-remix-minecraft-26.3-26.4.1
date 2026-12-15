/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.input;

/** Mouse state the Remix overlay's input capture needs beyond vanilla's public surface. */
public interface RemixMouseAccess {
    /**
     * The coordinate a cursor position getter answers with while the overlay holds input: far
     * outside any screen, so no widget of the screen under the overlay is hovered.
     */
    double HIDDEN_CURSOR_COORDINATE = -Double.MAX_VALUE;

    /** Finishes Minecraft's current pointer interaction when Remix takes input ownership. */
    void rtxremix$releaseActiveButton();

    /**
     * Whether the cursor position is hidden from Minecraft: the overlay holds input, and the
     * read is not part of the synthetic release of {@link #rtxremix$releaseActiveButton}, which
     * keeps the real position, as its press had it. {@code MouseMixin} decides it for every
     * position getter the mod hooks, in whichever mixin the getter's hook sits.
     */
    boolean rtxremix$isCursorHidden();
}
