/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.lod.dh;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The Distant Horizons gate of Minecraft 26.4: the capture and its hooks apply with
 * Distant Horizons 3.4.1 installed and the kill switch on, and with anything else the mod
 * behaves as if Distant Horizons were absent. These plain JVM tests run without Fabric
 * Loader having loaded any mod; {@code DistantHorizonsMixinApplicationTest} covers the
 * installed case.
 */
class DistantHorizonsSupportTest {
    private static final String CONFIG = "rtx-remix-renderer.distanthorizons.mixins.json";
    private static final String KILL_SWITCH = "rtxremix.lod.distantHorizons";

    @Test
    void theSupportedVersionIsDistantHorizonsForMinecraft26_4() {
        assertEquals("3.4.1", DistantHorizonsSupport.SUPPORTED_VERSION);
        assertTrue(DistantHorizonsSupport.ENABLED, "the kill switch is on by default");
        assertTrue(DistantHorizonsSupport.supports("3.4.1"));
    }

    @ParameterizedTest
    @NullSource
    @ValueSource(strings = {"3.3.4", "3.4.0", "3.4.2", "3.4.1-26.4", "3.4.1+26.4", " 3.4.1", ""})
    void anyOtherVersionOrNoneIsLeftAlone(String installed) {
        assertFalse(DistantHorizonsSupport.supports(installed));
    }

    @Test
    void withoutDistantHorizonsNothingApplies() {
        assertNull(DistantHorizonsSupport.installedVersion());
        assertFalse(DistantHorizonsSupport.applies());
        assertNull(DistantHorizonsLod.createSource());

        DistantHorizonsMixinPlugin plugin = new DistantHorizonsMixinPlugin();
        plugin.onLoad("com.nvidia.rtxremix.minecraft.mixin.distanthorizons");
        assertFalse(plugin.shouldApplyMixin(
                "com.seibel.distanthorizons.common.render.blaze.BlazeDhRenderApiDefinition",
                "com.nvidia.rtxremix.minecraft.mixin.distanthorizons.BlazeDhRenderApiDefinitionMixin"));
    }

    @Test
    void theKillSwitchTurnsTheSupportedVersionAway() throws Exception {
        // ENABLED is read once, when the class initializes, so a fresh loader reads the switch.
        String previous = System.getProperty(KILL_SWITCH);
        URL classes = DistantHorizonsSupport.class.getProtectionDomain().getCodeSource().getLocation();
        // Fabric Loader's API, which the class's signatures name, from its own jar; named, not
        // imported, as this module imports no loader API of its own.
        URL loader = Class.forName("net.fabricmc.loader.api.FabricLoader")
                .getProtectionDomain().getCodeSource().getLocation();
        System.setProperty(KILL_SWITCH, "false");
        try (URLClassLoader fresh = new URLClassLoader(new URL[] {classes, loader},
                ClassLoader.getPlatformClassLoader())) {
            Class<?> support = Class.forName(DistantHorizonsSupport.class.getName(), true, fresh);
            assertFalse(support.getField("ENABLED").getBoolean(null));
            Method supports = support.getDeclaredMethod("supports", String.class);
            supports.setAccessible(true);
            assertFalse((Boolean) supports.invoke(null, "3.4.1"));
        } finally {
            if (previous == null) {
                System.clearProperty(KILL_SWITCH);
            } else {
                System.setProperty(KILL_SWITCH, previous);
            }
        }
    }

    @Test
    void theConfigListsTheFiveCaptureMixinsBehindTheGate() throws Exception {
        JsonObject config;
        try (InputStream stream = DistantHorizonsSupportTest.class.getClassLoader().getResourceAsStream(CONFIG)) {
            assertNotNull(stream, "missing " + CONFIG);
            config = JsonParser.parseReader(new InputStreamReader(stream, StandardCharsets.UTF_8)).getAsJsonObject();
        }
        assertEquals(DistantHorizonsMixinPlugin.class.getName(), config.get("plugin").getAsString());
        assertEquals(1, config.getAsJsonObject("injectors").get("defaultRequire").getAsInt());
        List<String> client = new ArrayList<>();
        for (JsonElement name : config.getAsJsonArray("client")) {
            client.add(name.getAsString());
        }
        assertEquals(List.of("BlazeDhRenderApiDefinitionMixin", "ClientApiMixin", "LodBufferContainerMixin",
                "LodRenderSectionMixin", "MinecraftClientWrapperMixin"), client);
    }
}
