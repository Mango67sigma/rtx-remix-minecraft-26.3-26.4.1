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
 * <p>This is the Minecraft 26.3 copy: the names of Entity Culling 1.11.3, the build the 26.3
 * target compiles against. The build for Minecraft 26.4 keeps the culling test in another
 * package; the 26.4 Minecraft module has its own copy of this class.
 */
final class EntityCullingReadTypes {

    private static final String MOD_PACKAGE = "dev.tr7zw.entityculling";

    static final Set<String> NAMES = Set.of(
            MOD_PACKAGE + ".access.Cullable",
            MOD_PACKAGE + ".EntityCullingModBase",
            MOD_PACKAGE + ".NMSCullingHelper",
            MOD_PACKAGE + ".versionless.Config");

    private EntityCullingReadTypes() {
    }
}
