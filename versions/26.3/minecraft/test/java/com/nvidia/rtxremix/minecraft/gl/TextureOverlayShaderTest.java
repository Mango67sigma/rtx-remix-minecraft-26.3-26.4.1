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

    // Fork: 26.3 composites through the mod's own remix_blit pipeline, not
    // vanilla's position_tex, so the discard is the mod's to keep.
    private static final String REMIX_BLIT =
            "/assets/rtx-remix-renderer/shaders/core/remix_blit.fsh";
    private static final Pattern DISCARDS_ZERO_ALPHA = Pattern.compile(
            "vec4\\s+(\\w+)\\s*=\\s*texture\\(\\s*InSampler\\s*,[^;]*\\)\\s*;"
                    + "\\s*if\\s*\\(\\s*\\1\\.a\\s*==\\s*0\\.0\\s*\\)\\s*\\{?\\s*discard\\s*;");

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
}
