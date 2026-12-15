/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.screen;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.GuiPipeline;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;

/**
 * A container screen that draws its own panel instead of a background texture and may place
 * that panel where it likes. It holds what such a screen asks of the running Minecraft's
 * {@link AbstractContainerScreen}, so the screen itself is the same source for every version:
 * the two draw hooks, the pipeline a sprite is drawn with, and where the slots live.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. In 26.4 the draw hooks take
 * the graphics alone, which carries the mouse position, and a sprite is drawn with a
 * {@code GuiPipeline}. A slot is a widget: {@code AbstractContainerScreen.init} builds one per
 * slot at the position the screen has then, groups them by section and adds the groups to the
 * screen's widgets, so a screen that moves its panel afterwards, or clears its widgets, has to
 * build them again. In Minecraft 26.3 the hooks are handed the mouse position, a sprite takes a
 * render pipeline, and slots are drawn from the screen's position every frame.
 */
abstract class PanelContainerScreen<T extends AbstractContainerMenu> extends AbstractContainerScreen<T> {

    PanelContainerScreen(T menu, Inventory inventory, Component title, int imageWidth, int imageHeight) {
        super(menu, inventory, title, imageWidth, imageHeight);
    }

    /** Draws the panel over vanilla's screen background, in screen coordinates. */
    protected abstract void extractPanel(GuiGraphicsExtractor graphics);

    /** Draws the panel's labels, in coordinates relative to the panel's top left corner. */
    protected abstract void extractPanelLabels(GuiGraphicsExtractor graphics);

    @Override
    public final void extractBackground(GuiGraphicsExtractor graphics) {
        super.extractBackground(graphics);
        extractPanel(graphics);
    }

    @Override
    protected final void extractLabels(GuiGraphicsExtractor graphics) {
        extractPanelLabels(graphics);
    }

    /** Draws a GUI sprite with the pipeline vanilla draws its own container sprites with. */
    protected static void blitSprite(GuiGraphicsExtractor graphics, Identifier sprite,
                                     int x, int y, int width, int height) {
        graphics.blitSprite(GuiPipeline.TEXTURED, sprite, x, y, width, height);
    }

    /**
     * Puts the slots where {@code leftPos} and {@code topPos} now say and among the screen's
     * widgets. A screen calls it after it moved its panel and after it cleared its widgets.
     * Vanilla's {@code updateSlotWidgets} does both: it drops the slot groups it built before
     * and builds new ones at the screen's current position.
     */
    protected final void placeSlots() {
        updateSlotWidgets();
    }
}
