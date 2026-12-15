/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.input.RemixMouseAccess;
import net.minecraft.client.MouseHandler;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Hides the unscaled cursor position while the Remix overlay holds input: the part of
 * {@link MouseMixin}'s cursor hiding that covers {@code MouseHandler.xpos()} and
 * {@code ypos()}. {@code MouseMixin} decides when the cursor is hidden and hides the scaled
 * position, which is what vanilla's own screens read.
 *
 * <p>Minecraft 26.3 only. 26.3 has the two public getters, which nothing in vanilla calls but
 * another mod may, and a screen behind the overlay must not learn the pointer's place through
 * them either. Minecraft 26.4 removed both and left the scaled getters as the only readers, so
 * the 26.4 target does not compile this mixin and needs no counterpart.
 */
@Mixin(MouseHandler.class)
public abstract class MouseHandlerRawPositionMixin {

    @Inject(method = "xpos", at = @At("HEAD"), cancellable = true)
    private void rtxremix$hideXWhileMenuOpen(CallbackInfoReturnable<Double> cir) {
        if (((RemixMouseAccess) this).rtxremix$isCursorHidden()) {
            cir.setReturnValue(RemixMouseAccess.HIDDEN_CURSOR_COORDINATE);
        }
    }

    @Inject(method = "ypos", at = @At("HEAD"), cancellable = true)
    private void rtxremix$hideYWhileMenuOpen(CallbackInfoReturnable<Double> cir) {
        if (((RemixMouseAccess) this).rtxremix$isCursorHidden()) {
            cir.setReturnValue(RemixMouseAccess.HIDDEN_CURSOR_COORDINATE);
        }
    }
}
