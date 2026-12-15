/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import net.minecraft.client.renderer.texture.ExternalTextureProvider;
import net.minecraft.client.renderer.texture.TextureHandle;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/**
 * The texture an {@code ExternalTextureProvider} hands the texture manager, for
 * {@code TextureManagerMixin}, in Minecraft 26.4.
 *
 * <p>Since 26.4 a feature that owns a texture registers it wrapped in this provider, which
 * keeps the handle in a private field and returns it only to the texture manager's own
 * entry. 26.3 has no providers: the texture object itself is registered there.
 */
@Mixin(ExternalTextureProvider.class)
public interface ExternalTextureProviderAccessor {
    @Accessor("handle")
    TextureHandle rtxremix$handle();
}
