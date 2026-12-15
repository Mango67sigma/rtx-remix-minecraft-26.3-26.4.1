/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.screen;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.renderer.RenderPipelines;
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
 * <p>This is the Minecraft 26.3 copy. In 26.3 the draw hooks are handed the mouse position, a
 * sprite is drawn with a render pipeline, and a slot is drawn and hit from the screen's
 * {@code leftPos} and {@code topPos} afresh every frame, so the slots follow the panel on
 * their own. Minecraft 26.4 differs in all three; its copy of this class is in the 26.4
 * Minecraft module.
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
    public final void extractBackground(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float delta) {
        super.extractBackground(graphics, mouseX, mouseY, delta);
        extractPanel(graphics);
    }

    @Override
    protected final void extractLabels(GuiGraphicsExtractor graphics, int mouseX, int mouseY) {
        extractPanelLabels(graphics);
    }

    /** Draws a GUI sprite with the pipeline vanilla draws its own container sprites with. */
    protected static void blitSprite(GuiGraphicsExtractor graphics, Identifier sprite,
                                     int x, int y, int width, int height) {
        graphics.blitSprite(RenderPipelines.GUI_TEXTURED, sprite, x, y, width, height);
    }

    /**
     * Puts the slots where {@code leftPos} and {@code topPos} now say and among the screen's
     * widgets. A screen calls it after it moved its panel and after it cleared its widgets.
     * Nothing to do in 26.3, where a slot is not a widget and has no position of its own.
     */
    protected final void placeSlots() {
    }
}
