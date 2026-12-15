/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.lod.dh;

import com.nvidia.rtxremix.minecraft.lod.LodCapture;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.lang.reflect.Method;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Distant Horizons' Blaze3D render definition, with {@code BlazeDhRenderApiDefinitionMixin}
 * applied, names the 16-byte terrain vertex format exactly while the LOD capture runs and its
 * own 24-byte format otherwise.
 *
 * <p>Runs in {@code fabricDistantHorizonsTest}, with the Distant Horizons 3.4.1 jar installed.
 * The tests compile without Distant Horizons, so they reach its classes by name. The
 * definition's constructor reads Minecraft's render system, which a test does not start, so
 * the instance is allocated without it; the method under test reads no field.
 */
@Tag("distanthorizons")
class CapturedVertexFormatTest {
    private static final String DEFINITION = "com.seibel.distanthorizons.common.render.blaze.BlazeDhRenderApiDefinition";

    @Test
    void theDefinitionNamesTheCapturedFormatOnlyWhileCapturing() throws Exception {
        Object definition = allocate(Class.forName(DEFINITION, true, CapturedVertexFormatTest.class.getClassLoader()));
        Method format = definition.getClass().getMethod("getTerrainVertexFormat");
        LodCapture capture = LodCapture.shared();
        assertFalse(capture.isCapturing());

        assertEquals("POS_META_COLOR_MATERIAL_NORMAL_TEXTURE_OFFSET", format.invoke(definition).toString(),
                "outside capture Distant Horizons keeps the format its Blaze3D pipeline draws");
        session(capture, "start");
        try {
            assertTrue(capture.isCapturing());
            Object captured = format.invoke(definition);
            assertEquals("POS_META_COLOR_MATERIAL_NORMAL_TEXTURE", captured.toString());
            assertEquals(16, captured.getClass().getField("bytesPerVertex").getInt(captured));
        } finally {
            session(capture, "stop");
        }
        assertEquals("POS_META_COLOR_MATERIAL_NORMAL_TEXTURE_OFFSET", format.invoke(definition).toString(),
                "a stopped capture hands the format back");
    }

    /** Starts or stops a capture session, which only the renderer does outside a test. */
    private static void session(LodCapture capture, String method) throws Exception {
        Method call = LodCapture.class.getDeclaredMethod(method);
        call.setAccessible(true);
        call.invoke(capture);
    }

    private static Object allocate(Class<?> type) throws Exception {
        Field field = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe");
        field.setAccessible(true);
        Object unsafe = field.get(null);
        return unsafe.getClass().getMethod("allocateInstance", Class.class).invoke(unsafe, type);
    }
}
