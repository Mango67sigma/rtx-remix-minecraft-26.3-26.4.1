/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.cloud;

/**
 * Whether vanilla's clouds are withheld this frame, implemented on {@code CloudRenderer} by
 * {@code CloudRendererMixin}.
 *
 * <p>That mixin decides once per frame, where vanilla prepares its clouds, and cancels the
 * cloud draw every supported Minecraft has. A mixin that cancels a cloud draw only one
 * Minecraft version has reads the decision here, so that a frame draws vanilla clouds in
 * every pass or in none.
 */
public interface VanillaCloudDrawAccess {

    /** The decision the frame's last {@code CloudRenderer.prepare} latched. */
    boolean rtxremix$vanillaCloudsWithheld();
}
