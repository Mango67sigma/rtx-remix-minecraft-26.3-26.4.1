/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.mixin;

import net.minecraft.client.particle.ParticleResources;
import net.minecraft.resources.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

import java.util.Map;

/**
 * Sprite sets keyed by particle type id. The value class is private in
 * vanilla, so callers read it through the public {@code SpriteSet} interface it
 * implements.
 *
 * <p>This is the Minecraft 26.3 mixin: the map is the instance field
 * {@code spriteSets}. Minecraft 26.4 has no such field and keeps one static
 * map, keyed by particle provider key; the 26.4 Minecraft module has its own
 * mixin of this name for it.
 */
@Mixin(ParticleResources.class)
public interface ParticleResourcesAccessor {
    @Accessor("spriteSets")
    Map<Identifier, ?> getSpriteSets();
}
