/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.gl;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class TextureOverlayShaderTest {

    // Fork: Minecraft 26 composites through the mod's own remix_blit pipeline, not
    // vanilla's position_tex, so the discard is the mod's to keep.
    private static final String REMIX_BLIT =
            "/assets/rtx-remix-renderer/shaders/core/remix_blit.fsh";
    private static final String REMIX_DEPTH_SEED =
            "/assets/rtx-remix-renderer/shaders/core/remix_depth_seed.fsh";
    private static final Pattern DISCARDS_ZERO_ALPHA = Pattern.compile(
            "vec4\\s+(\\w+)\\s*=\\s*texture\\(\\s*InSampler\\s*,[^;]*\\)\\s*;"
                    + "\\s*if\\s*\\(\\s*\\1\\.a\\s*==\\s*0\\.0\\s*\\)\\s*\\{?\\s*discard\\s*;");
    private static final Pattern PASSES_TEX_COORD_AT_LOCATION_0 = Pattern.compile(
            "layout\\s*\\(\\s*location\\s*=\\s*0\\s*\\)\\s*out\\s+vec2\\s+texCoord\\s*;");
    private static final Pattern READS_TEX_COORD_AT_LOCATION_0 = Pattern.compile(
            "layout\\s*\\(\\s*location\\s*=\\s*0\\s*\\)\\s*in\\s+vec2\\s+texCoord\\s*;");

    /**
     * {@link TextureOverlay} draws the Remix output with the remix_blit shader
     * and relies on it to skip texels whose alpha is zero, which is how
     * {@link GlInterop} marks a frame Remix has not written.
     */
    @Test
    void remixBlitDiscardsTexelsWithZeroAlpha() throws IOException {
        try (InputStream in = TextureOverlayShaderTest.class.getResourceAsStream(REMIX_BLIT)) {
            assertNotNull(in, REMIX_BLIT + " is not on the classpath");
            String source = new String(in.readAllBytes(), StandardCharsets.UTF_8);
            assertTrue(DISCARDS_ZERO_ALPHA.matcher(source).find(),
                    "remix_blit no longer discards texels whose alpha is zero");
        }
    }

    /**
     * Fork: the composite and the weather depth seed draw their full-screen triangle
     * with a vertex stage of vanilla's, which {@link PassPipeline} names for the
     * Minecraft the build targets. Vanilla has replaced that shader between versions,
     * and a name the game does not ship fails only in the game, when the pipeline is
     * first compiled. The stage must also pass the {@code texCoord} the mod's fragment
     * stages read.
     */
    @Test
    void theFullScreenVertexStageIsOneThisMinecraftShips() throws IOException {
        String vertexStage = "/assets/minecraft/shaders/" + PassPipeline.FULL_SCREEN_VERTEX_SHADER + ".vsh";
        assertTrue(PASSES_TEX_COORD_AT_LOCATION_0.matcher(read(vertexStage)).find(),
                vertexStage + " does not pass texCoord at location 0");
        for (String fragmentStage : new String[] {REMIX_BLIT, REMIX_DEPTH_SEED}) {
            assertTrue(READS_TEX_COORD_AT_LOCATION_0.matcher(read(fragmentStage)).find(),
                    fragmentStage + " does not read texCoord at location 0");
        }
    }

    private static String read(String resource) throws IOException {
        try (InputStream in = TextureOverlayShaderTest.class.getResourceAsStream(resource)) {
            assertNotNull(in, resource + " is not on the classpath");
            return new String(in.readAllBytes(), StandardCharsets.UTF_8);
        }
    }
}
