/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.texture.DynamicTextureCapture;
import net.minecraft.client.renderer.texture.ExternalTextureProvider;
import net.minecraft.client.renderer.texture.TextureManager;
import net.minecraft.client.renderer.texture.TextureProvider;
import net.minecraft.client.renderer.texture.TextureResources;
import net.minecraft.resources.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Intercepts {@link TextureManager#registerProvider} to track dynamic textures
 * for pixel capture across every upload.
 *
 * <p>In 26.4 the texture manager is given a provider, never a texture. A texture some
 * feature owns arrives as an {@link ExternalTextureProvider} around the GPU resources that
 * feature created: maps, downloaded player skins, server and pack icons, and the missing
 * texture, but also every atlas and font glyph page. All of them are reported with the
 * identifier they are registered under; {@code DynamicTextureCapture} snapshots the ones
 * whose pixels it has seen. Every other provider builds the texture itself, and builds it
 * anew at each resource reload, so it has none to report.
 *
 * <p>This is the mixin for Minecraft 26.4. Minecraft 26.3 registers texture objects through
 * {@code TextureManager.register}, a method 26.4 no longer has, so it has a mixin of its own
 * under this name; there the mixin also registers glyph pages, which
 * {@code FontTextureRegistrationMixin} does in 26.4.
 */
@Mixin(TextureManager.class)
public class TextureManagerMixin {

    @Inject(
        method = "registerProvider(Lnet/minecraft/resources/Identifier;Lnet/minecraft/client/renderer/texture/TextureProvider;)V",
        at = @At("HEAD")
    )
    private void rtxremix$onRegisterProvider(Identifier id, TextureProvider<?, ?> provider, CallbackInfo ci) {
        if (provider instanceof ExternalTextureProvider
                && ((ExternalTextureProviderAccessor) provider).rtxremix$handle() instanceof TextureResources resources) {
            DynamicTextureCapture.onRegister(id, resources.texture());
        }
    }
}
