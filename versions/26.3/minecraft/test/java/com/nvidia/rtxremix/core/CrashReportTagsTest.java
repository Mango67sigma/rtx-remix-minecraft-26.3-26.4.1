/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.core;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

// Fork: every expected value names this port, rtx-remix-minecraft-26.3, where NVIDIA's test
// names rtx-remix-minecraft.
class CrashReportTagsTest {
    @Test
    void reportsNameThisPortNotNvidiasMod() {
        // Fork: the game tag is what the runtime's crash reporting groups reports by.
        String tags = CrashReportTags.optionValue("0.1.5-202612151200-90a7d60", "26.4", "fabric");

        assertTrue(tags.startsWith("game=rtx-remix-minecraft-26.3;"), tags);
    }

    @Test
    void buildVersionSplitsIntoVersionAndCommit() {
        assertEquals(
                "game=rtx-remix-minecraft-26.3;version=0.1.1;commit=d3e8285;mc_version=1.21.1;loader=fabric",
                CrashReportTags.optionValue("0.1.1-202612111830-d3e8285", "1.21.1", "fabric"));
    }

    @Test
    void uncommittedChangesStayOnTheCommit() {
        assertEquals(
                "game=rtx-remix-minecraft-26.3;version=0.1.1;commit=d3e8285-dirty;mc_version=1.21.1;loader=neoforge",
                CrashReportTags.optionValue("0.1.1-202612111830-d3e8285-dirty", "1.21.1", "neoforge"));
    }

    @Test
    void preReleaseSuffixStaysOnTheVersion() {
        assertEquals(
                "game=rtx-remix-minecraft-26.3;version=0.2.0-rc.1;commit=0123abc;mc_version=1.21.1;loader=forge",
                CrashReportTags.optionValue("0.2.0-rc.1-202612111830-0123abc", "1.21.1", "forge"));
    }

    @Test
    void portBuildReportsItsMinecraftVersion() {
        // Fork: what the 26.3 Fabric build sends.
        assertEquals(
                "game=rtx-remix-minecraft-26.3;version=0.1.4;commit=90a7d60;mc_version=26.3;loader=fabric",
                CrashReportTags.optionValue("0.1.4-202612151200-90a7d60", "26.3", "fabric"));
    }

    @Test
    void versionOfAnotherShapeIsReportedWhole() {
        assertEquals(
                "game=rtx-remix-minecraft-26.3;version=0.1.1;mc_version=1.21.1;loader=fabric",
                CrashReportTags.optionValue("0.1.1", "1.21.1", "fabric"));
    }

    @Test
    void valueTheRuntimeWouldRejectIsLeftOut() {
        assertEquals(
                "game=rtx-remix-minecraft-26.3;loader=fabric",
                CrashReportTags.optionValue("${version}", "1.21.1 Pre-Release 2", "fabric"));
        assertEquals(
                "game=rtx-remix-minecraft-26.3;mc_version=1.21.1",
                CrashReportTags.optionValue(null, "1.21.1", ""));
        assertEquals(
                "game=rtx-remix-minecraft-26.3;mc_version=1.21.1;loader=fabric",
                CrashReportTags.optionValue("v".repeat(65), "1.21.1", "fabric"));
    }
}
