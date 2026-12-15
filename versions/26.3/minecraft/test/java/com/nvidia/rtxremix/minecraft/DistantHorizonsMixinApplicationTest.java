/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import com.nvidia.rtxremix.minecraft.lod.dh.DistantHorizonsSupport;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Applies every Distant Horizons capture mixin to its target in the Distant Horizons jar the
 * version compiles against, as a launch with that Distant Horizons installed does.
 *
 * <p>Runs in {@code fabricDistantHorizonsTest}, under Fabric Loader's JUnit runner with the
 * jar on the classpath, so Fabric Loader loads Distant Horizons as a mod, the support gate
 * finds the version it supports, and the mixin plugin lets the config apply. Loading each
 * target then fails, naming the mixin, where an injector's anchor or a shadowed member is
 * gone, as in {@link MixinApplicationTest}, which says what this proves and what it does not.
 */
@Tag("distanthorizons")
class DistantHorizonsMixinApplicationTest {
    private static final String CONFIG = "rtx-remix-renderer.distanthorizons.mixins.json";

    @Test
    void theInstalledDistantHorizonsIsTheSupportedOne() {
        assertEquals(DistantHorizonsSupport.SUPPORTED_VERSION, DistantHorizonsSupport.installedVersion(),
                "the jar the version compiles against is the one its gate admits");
        assertTrue(DistantHorizonsSupport.applies(), "the capture applies with the supported version installed");
    }

    @ParameterizedTest(name = "{0} applies to {1}")
    @MethodSource("mixinsAndTargets")
    void theMixinAppliesToItsTarget(String mixin, String target) throws Exception {
        MixinApplicationTest.assertApplied(mixin, target);
    }

    static List<Arguments> mixinsAndTargets() throws Exception {
        return MixinApplicationTest.mixinsAndTargets(List.of(CONFIG));
    }
}
