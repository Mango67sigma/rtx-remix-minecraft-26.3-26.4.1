/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.input;

import net.minecraft.client.InputType;
import net.minecraft.client.Minecraft;

/**
 * Makes the operating system's cursor visible when a Remix menu takes input. The menu is
 * drawn by the runtime, which draws no cursor of its own ({@code rtx.showUICursor} is off), so
 * the pointer over it is the game window's.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 hides the cursor
 * ({@code SDL_HideCursor}) whenever the last input to a screen was keyboard navigation, a Tab,
 * an arrow key or a selection, and shows it again on the next click, scroll or mouse movement
 * that reaches {@code MouseHandler}. None reaches it while a Remix menu holds input, so a menu
 * opened from the keyboard, with Left Alt+X or by activating the settings button, would have
 * no pointer. Telling Minecraft that the mouse is now in use is what vanilla does itself on a
 * click, and it shows the cursor. Minecraft 26.3 never hides the cursor of an unlocked mouse.
 */
public final class OverlayCursor {

    private OverlayCursor() {
    }

    /** Shows the cursor the game window may be hiding. Call it once the mouse lock is released. */
    public static void show(Minecraft client) {
        client.setLastInputType(InputType.MOUSE);
    }
}
