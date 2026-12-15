/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.lod;

import com.nvidia.rtxremix.ErrorCode;
import com.nvidia.rtxremix.InstanceCategoryBit;
import com.nvidia.rtxremix.RemixAPI;
import com.nvidia.rtxremix.Transform;
import com.nvidia.rtxremix.minecraft.RenderOrigin;
import com.nvidia.rtxremix.minecraft.asset.RemixInstance;
import com.nvidia.rtxremix.minecraft.asset.RemixMesh;
import com.nvidia.rtxremix.minecraft.asset.RemixMeshSurface;
import com.nvidia.rtxremix.minecraft.profiling.PerformanceTimer;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** How an installed section's instance reaches the scene when the render origin moves. */
class LodTerrainOriginTest {

    private static final Object LEVEL = new Object();

    @Test
    void aSectionIsSubmittedRelativeToTheRenderOriginOfEachSubmitAndOnlyWhenItChanges() throws Exception {
        RenderOrigin origin = new RenderOrigin((ox, oy, oz) -> ErrorCode.SUCCESS);
        // The origin snaps to (30,000,128, 512, -30,000,128).
        origin.update(LEVEL, 30_000_000.0, 300.0, -30_000_000.0);
        LodCapture capture = new LodCapture();
        LodTerrain terrain = new LodTerrain(new PerformanceTimer(), capture, new IdleSource(), origin);
        TrackingInstance instance = new TrackingInstance();
        try {
            LodSwapTracker.Display display = display(terrain);
            LodSection section = new LodSection(capture, LEVEL, 30_000_640, -64, -30_001_152, 512);
            section.instance = instance;

            display.setShown(section, false);
            assertEquals(1, instance.submits, "a new instance enters the scene held hidden");
            assertEquals(InstanceCategoryBit.HIDDEN, instance.categoryFlags);
            assertArrayEquals(new float[]{512f, -576f, -1024f}, instance.submittedTranslation);
            assertFalse(section.shown);

            display.setShown(section, false);
            assertEquals(1, instance.submits, "an unchanged section makes no native call");

            // The runtime moves the instance with the origin, so nothing is resubmitted for it.
            origin.update(LEVEL, 30_000_700.0, 300.0, -30_000_000.0);
            display.setShown(section, false);
            assertEquals(1, instance.submits, "an origin move alone resubmits nothing");

            display.setShown(section, true);
            assertEquals(2, instance.submits);
            assertEquals(0, instance.categoryFlags);
            assertArrayEquals(new float[]{0f, -576f, -1024f}, instance.submittedTranslation,
                    "A resubmitted section must follow the origin current at the submit");
            assertTrue(section.shown);
        } finally {
            instance.destroy();
            terrain.destroy();
        }
    }

    private static LodSwapTracker.Display display(LodTerrain terrain) throws Exception {
        Field swaps = LodTerrain.class.getDeclaredField("swaps");
        swaps.setAccessible(true);
        Field display = LodSwapTracker.class.getDeclaredField("display");
        display.setAccessible(true);
        return (LodSwapTracker.Display) display.get(swaps.get(terrain));
    }

    /** Records what a submit would send instead of calling the runtime. */
    private static final class TrackingInstance extends RemixInstance {
        int categoryFlags;
        int submits;
        Transform transform;
        float[] submittedTranslation;

        TrackingInstance() {
            super(new RemixMesh(new RemixMeshSurface[0]));
        }

        @Override
        public TrackingInstance setCategoryFlags(int flags) {
            categoryFlags = flags;
            return this;
        }

        @Override
        public TrackingInstance setTransform(Transform transform) {
            this.transform = transform;
            return this;
        }

        @Override
        public void drawFast(RemixAPI api) {
            submits++;
            submittedTranslation = new float[]{
                    transform.matrix[3], transform.matrix[7], transform.matrix[11]};
        }
    }

    /** An LOD mod that never starts, so the renderer exists without capturing anything. */
    private static final class IdleSource implements LodSource {
        @Override
        public void startCapture() {}

        @Override
        public void update() {}

        @Override
        public void stopCapture() {}

        @Override
        public int radiusChunks() {
            return 0;
        }

        @Override
        public String describe() {
            return "an idle LOD mod";
        }
    }
}
