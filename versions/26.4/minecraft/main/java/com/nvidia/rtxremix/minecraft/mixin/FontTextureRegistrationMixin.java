/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import com.nvidia.rtxremix.minecraft.texture.DynamicTextureCache;
import com.nvidia.rtxremix.minecraft.texture.GlyphPageMirror;
import net.minecraft.client.gui.font.FontTexture;
import net.minecraft.client.gui.font.GlyphRenderTypes;
import net.minecraft.client.renderer.texture.TextureManager;
import net.minecraft.resources.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Registers the mirror of a font glyph page under the page's texture id, in Minecraft 26.4.
 *
 * <p>The submitter reads a glyph page like any other dynamic texture, by the id text layers
 * name. In 26.4 a page is not a texture object: its constructor creates the GPU resources
 * and registers them under the id {@code GlyphStitcher} passes in, so the constructor is
 * where the page and its id meet. {@code GlyphStitcher} constructs a page before it uploads
 * the first glyph into it. The mirror is the one {@code GlyphAtlasTextureMixin} gives the
 * page on either version.
 *
 * <p>26.3 hands the page itself to {@code TextureManager.register}, where
 * {@code TextureManagerMixin} finds its mirror, and its constructor takes no id.
 */
@Mixin(FontTexture.class)
public abstract class FontTextureRegistrationMixin {

    @Inject(
        method = "<init>(Lnet/minecraft/client/renderer/texture/TextureManager;Lnet/minecraft/resources/Identifier;Lnet/minecraft/client/gui/font/GlyphRenderTypes;Z)V",
        at = @At("RETURN")
    )
    private void rtxremix$registerGlyphPage(TextureManager textureManager, Identifier textureId,
                                            GlyphRenderTypes renderTypes, boolean colored, CallbackInfo ci) {
        DynamicTextureCache.onRegisterGlyphPage(textureId,
                ((GlyphPageMirror.Owner) this).rtxremix$glyphPageMirror());
    }
}
