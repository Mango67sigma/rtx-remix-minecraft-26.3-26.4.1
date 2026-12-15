/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.nvidia.rtxremix.ErrorCode;
import com.nvidia.rtxremix.Transform;
import com.nvidia.rtxremix.minecraft.RenderOrigin;
import net.minecraft.world.phys.Vec3;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Method;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Pins where an owner's root is submitted. Entities, block entities, block damage and
 * transient blocks all build their root from a world position through the same method.
 */
class RemixEntitySubmitterOriginTest {

    @Test
    void anOwnersRootIsItsWorldPositionRelativeToTheRenderOrigin() throws Exception {
        RenderOrigin origin = new RenderOrigin((ox, oy, oz) -> ErrorCode.SUCCESS);
        // A million blocks out, where a float steps by 6 cm. The origin snaps to
        // (999,936, 0, -999,936).
        origin.update(new Object(), 1_000_000.3, 70.2, -1_000_000.3);
        RemixEntitySubmitter submitter = new RemixEntitySubmitter(null, null, origin);
        try {
            Method buildWorldTransform =
                    RemixEntitySubmitter.class.getDeclaredMethod("buildWorldTransform", Vec3.class);
            buildWorldTransform.setAccessible(true);

            Transform root = (Transform) buildWorldTransform.invoke(
                    submitter, new Vec3(1_000_003.0625, 64.5, -1_000_003.0625));

            assertEquals(67.0625f, root.get(0, 3));
            assertEquals(64.5f, root.get(1, 3));
            assertEquals(-67.0625f, root.get(2, 3));
        } finally {
            submitter.close();
        }
    }
}
