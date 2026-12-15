/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.profiling.TextureTickScope;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Brackets the texture animation tick in {@code Minecraft.runTick} with the
 * {@link TextureTickScope} profiling scope.
 *
 * <p>This is the Minecraft 26.3 mixin: the tick is {@code TextureManager.tick}. Minecraft 26.4
 * runs {@code AtlasManager.tick} in its place, and the 26.4 Minecraft module has its own mixin
 * of this name for it.
 */
@Mixin(Minecraft.class)
public abstract class MinecraftTextureTickMixin {

    @Inject(
        method = "runTick",
        at = @At(
            value = "INVOKE",
            target = "Lnet/minecraft/client/renderer/texture/TextureManager;tick()V"
        )
    )
    private void rtxremix$beforeTextureTick(boolean tick, CallbackInfo ci) {
        TextureTickScope.open();
    }

    @Inject(
        method = "runTick",
        at = @At(
            value = "INVOKE",
            target = "Lnet/minecraft/client/renderer/texture/TextureManager;tick()V",
            shift = At.Shift.AFTER
        )
    )
    private void rtxremix$afterTextureTick(boolean tick, CallbackInfo ci) {
        TextureTickScope.close();
    }
}
