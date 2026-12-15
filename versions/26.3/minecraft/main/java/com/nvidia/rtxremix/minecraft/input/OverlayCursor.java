/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.input;

import net.minecraft.client.Minecraft;

/**
 * Makes the operating system's cursor visible when a Remix menu takes input. The menu is
 * drawn by the runtime, which draws no cursor of its own ({@code rtx.showUICursor} is off), so
 * the pointer over it is the game window's.
 *
 * <p>This is the Minecraft 26.3 copy. 26.3 hides the cursor only while it locks the mouse to
 * the window for gameplay, and the capture releases that lock, so there is nothing more to do.
 * Minecraft 26.4 also hides the cursor after keyboard navigation of a screen; its copy of this
 * class, in the 26.4 Minecraft module, undoes that.
 */
public final class OverlayCursor {

    private OverlayCursor() {
    }

    /** Shows the cursor the game window may be hiding. Call it once the mouse lock is released. */
    public static void show(Minecraft client) {
    }
}
