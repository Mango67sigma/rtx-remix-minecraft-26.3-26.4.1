/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity.ec;

import java.util.Set;

/**
 * The Entity Culling types {@code EntityCullingFlags} links against, for
 * {@link EntityCullingBoundaryTest}: the culling flags, the mod and its setting, and its test
 * of whether culling applies to an entity.
 *
 * <p>This is the Minecraft 26.4 copy; it overrides the 26.3 one. These are the names of
 * Entity Culling 1.12.3, the build the 26.4 target compiles against, which keeps the culling
 * test in its {@code util} package; 1.11.3, for Minecraft 26.3, keeps it beside the mod's
 * main class.
 */
final class EntityCullingReadTypes {

    private static final String MOD_PACKAGE = "dev.tr7zw.entityculling";

    static final Set<String> NAMES = Set.of(
            MOD_PACKAGE + ".access.Cullable",
            MOD_PACKAGE + ".EntityCullingModBase",
            MOD_PACKAGE + ".util.NMSCullingHelper",
            MOD_PACKAGE + ".versionless.Config");

    private EntityCullingReadTypes() {
    }
}
