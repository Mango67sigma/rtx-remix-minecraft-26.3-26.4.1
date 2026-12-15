/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.renderpearl.api.commands.CommandEncoder;
import com.mojang.renderpearl.api.textures.GpuTexture;
import com.nvidia.rtxremix.minecraft.texture.DynamicTextureCapture;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Intercepts the upload of a whole image to a texture, to capture pixel data for dynamic
 * textures (maps, player skins, etc.), in Minecraft 26.4.
 *
 * <p>26.4 uploads an image through the image itself. The overload hooked here, the one
 * without a position, replaces a whole texture: a map writes its pixels with it at every
 * change, and {@code TextureResources.from2dImage} builds a skin, an icon or the missing
 * texture with it. The overload that takes a position, which glyphs and sprites go
 * through, is left alone. At its head the image is the one about to be written and is
 * still open; its caller closes it soon after.
 *
 * <p>26.3 uploads through the texture object instead, where
 * {@code NativeImageBackedTextureMixin} hooks {@code DynamicTexture.upload}.
 */
@Mixin(NativeImage.class)
public abstract class NativeImageTextureWriteMixin {

    @Inject(
        method = "writeToGpuTexture(Lcom/mojang/renderpearl/api/commands/CommandEncoder;Lcom/mojang/renderpearl/api/textures/GpuTexture;)V",
        at = @At("HEAD")
    )
    private void rtxremix$onWholeImageWrite(CommandEncoder encoder, GpuTexture destination, CallbackInfo ci) {
        DynamicTextureCapture.onWholeImageWrite(destination, (NativeImage) (Object) this);
    }
}
