/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.particle;

import com.nvidia.rtxremix.minecraft.mixin.ParticleResourcesAccessor;
import net.minecraft.client.Minecraft;
import net.minecraft.client.core.registries.ClientRegistries;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleResources;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import org.jspecify.annotations.Nullable;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Vanilla's loaded sprite set for a particle type, for code that draws a
 * particle's sprites without spawning the particle (held-item flame and smoke).
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. 26.4 keeps the
 * sprite sets in one static map on {@link ParticleResources}, filled while the
 * particle providers are registered and keyed by the provider's key in the
 * client registry, which carries the particle type's id. Minecraft 26.3 keeps
 * them in a map on the {@code ParticleResources} instance, keyed by that id.
 * The returned set is vanilla's live one, rebound in place on every resource
 * reload, so a caller may keep it.
 */
public final class ParticleSpriteSets {

    /**
     * The provider key of every particle type asked for so far. The held-item
     * effects ask every frame, and {@code ResourceKey.create} allocates its
     * interning key on every call, so each key is made once.
     */
    private static final Map<ParticleType<?>, ResourceKey<ParticleProvider<?>>> PROVIDER_KEYS =
            new ConcurrentHashMap<>();

    private ParticleSpriteSets() {}

    /**
     * The sprite set registered for {@code type}, or null when it has none, and
     * until {@code client} has its particle engine, as in 26.3.
     */
    public static @Nullable SpriteSet get(Minecraft client, ParticleType<?> type) {
        if (client.particleEngine == null) {
            return null;
        }
        ResourceKey<ParticleProvider<?>> key = PROVIDER_KEYS.get(type);
        if (key == null) {
            Identifier id = BuiltInRegistries.PARTICLE_TYPE.getKey(type);
            if (id == null) {
                return null;
            }
            key = ResourceKey.create(ClientRegistries.PARTICLE_PROVIDER, id);
            PROVIDER_KEYS.put(type, key);
        }
        Object set = ParticleResourcesAccessor.getSpriteSets().get(key);
        return set instanceof SpriteSet spriteSet ? spriteSet : null;
    }
}
