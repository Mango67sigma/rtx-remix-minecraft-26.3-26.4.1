/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import com.nvidia.rtxremix.minecraft.block.CopperBeaconBlock;
import com.nvidia.rtxremix.minecraft.block.CopperBeaconBlockEntity;
import com.nvidia.rtxremix.minecraft.block.CopperBeaconScreenHandler;
import com.nvidia.rtxremix.minecraft.block.RegisteredBeaconContent;
import com.nvidia.rtxremix.minecraft.entity.CopperBeaconBlockEntityRenderer;
import com.nvidia.rtxremix.minecraft.entity.CopperBeaconRenderState;
import com.nvidia.rtxremix.minecraft.mixin.ParticleResourcesAccessor;
import com.nvidia.rtxremix.minecraft.particle.rapids.RapidFoamParticles;
import com.nvidia.rtxremix.minecraft.screen.CopperBeaconScreen;
import net.minecraft.client.ClientBootstrap;
import net.minecraft.client.core.registries.BuiltInClientRegistries;
import net.minecraft.client.core.registries.ClientRegistries;
import net.minecraft.client.gui.screens.MenuScreens;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleResources;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * What {@code RtxRemixMod.onInitializeClient} registers reaches the client: after
 * {@link ClientContentRegistration} the client registries hold the Copper Beacon's renderer
 * and screen under the ids of its block entity type and menu type, where the game looks them
 * up, and the rapids particles have their providers and sprite sets.
 *
 * <p>This is the Minecraft 26.4 test; it overrides the 26.3 one. 26.4 keeps both in client
 * registries, which vanilla fills and freezes in {@code ClientBootstrap}, before the game
 * exists. A mod can register only because Fabric API's registry sync has that bootstrap fill
 * them and leaves the freeze for later, so the test runs the bootstrap first, as the game's
 * main method does, and then registers as the client entry point does. Minecraft 26.3 keeps
 * maps that cannot be read back; its test of this name asks vanilla's menu screen check alone.
 *
 * <p>Runs under Fabric Loader's JUnit runner, which {@link RegisteredBeaconContent} needs, and
 * because only there is Fabric API's registry sync in effect.
 */
@Tag("fabric")
class ClientContentRegistrationTest {

    @BeforeAll
    static void bootstrapAsTheGameDoes() {
        RegisteredBeaconContent.ensure();
        ClientBootstrap.bootstrap();
    }

    @Test
    void theClientRegistriesHoldTheBeaconsRendererAndScreen() {
        BlockEntityRendererProvider<CopperBeaconBlockEntity, CopperBeaconRenderState> renderer =
                CopperBeaconBlockEntityRenderer::new;
        MenuScreens.ScreenConstructor<CopperBeaconScreenHandler, CopperBeaconScreen> screen =
                CopperBeaconScreen::new;
        Identifier id = Identifier.fromNamespaceAndPath(RtxRemixCommonMod.MOD_ID, CopperBeaconBlock.ID);
        assertTrue(MenuScreens.selfTest(), "before registration the beacon's menu should be missing its screen");

        ClientContentRegistration.blockEntityRenderer(CopperBeaconBlockEntity.TYPE, renderer);
        ClientContentRegistration.menuScreen(CopperBeaconScreenHandler.TYPE, screen);

        assertSame(renderer, BuiltInClientRegistries.BLOCK_ENTITY_RENDERER.getValue(
                ResourceKey.create(ClientRegistries.BLOCK_ENTITY_RENDERER, id)));
        assertSame(screen, BuiltInClientRegistries.MENU_SCREEN.getValue(
                ResourceKey.create(ClientRegistries.MENU_SCREEN, id)));
        assertFalse(MenuScreens.selfTest(), "every menu type, the beacon's included, should have its screen");
    }

    /**
     * The rapids particles register through Fabric API, which holds a provider back until
     * vanilla builds its provider lookup and only then puts it in the client registry and its
     * sprite set in vanilla's map, where {@code ParticleSpriteSets} reads the sets. Vanilla
     * builds the lookup when it creates its particle resources, which the game does once,
     * after the mods have initialized, and the lookup refuses a particle type that has no
     * provider.
     */
    @Test
    void theRapidsParticlesGetTheirProvidersAndSpriteSets() {
        RapidFoamParticles.register();

        new ParticleResources();

        for (String path : List.of("rapid_foam", "rapid_foam_dot", "rapid_mist")) {
            ResourceKey<ParticleProvider<?>> key = ResourceKey.create(
                    ClientRegistries.PARTICLE_PROVIDER, Identifier.fromNamespaceAndPath(RtxRemixCommonMod.MOD_ID, path));
            assertNotNull(BuiltInClientRegistries.PARTICLE_PROVIDER.getValue(key), path + " has no provider");
            assertInstanceOf(SpriteSet.class, ParticleResourcesAccessor.getSpriteSets().get(key),
                    path + " has no sprite set");
        }
    }
}
