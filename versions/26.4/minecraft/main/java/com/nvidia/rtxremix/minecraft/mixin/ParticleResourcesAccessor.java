/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleResources;
import net.minecraft.resources.ResourceKey;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

import java.util.Map;

/**
 * Sprite sets keyed by particle provider key, which is the particle type's id in the client
 * registry of particle providers. The value class is private in vanilla, so callers read it
 * through the public {@code SpriteSet} interface it implements.
 *
 * <p>This is the Minecraft 26.4 variant; it overrides the 26.3 mixin of the same name. 26.4
 * keeps one map for the whole client, in the static field {@code SPRITE_SETS}, filled while
 * the particle providers are registered, so the accessor is static. Minecraft 26.3 keeps a map
 * per {@code ParticleResources} instance, in the field {@code spriteSets}, keyed by the
 * particle type's id itself.
 */
@Mixin(ParticleResources.class)
public interface ParticleResourcesAccessor {
    @Accessor("SPRITE_SETS")
    static Map<ResourceKey<ParticleProvider<?>>, ?> getSpriteSets() {
        throw new AssertionError("replaced by Mixin");
    }
}
