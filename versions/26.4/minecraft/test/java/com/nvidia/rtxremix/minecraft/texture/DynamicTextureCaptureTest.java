/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.renderpearl.api.GpuFormat;
import com.mojang.renderpearl.api.textures.GpuTexture;
import net.minecraft.resources.Identifier;
import org.junit.jupiter.api.Test;

/**
 * Pins how a dynamic texture reaches the snapshot cache in Minecraft 26.4, where the game
 * registers a GPU texture and uploads from an image it closes at once: which of the two
 * events takes the snapshot, and that the snapshot lives as long as the GPU texture does.
 *
 * <p>The calls are the ones the 26.4 mixins make: {@code onWholeImageWrite} at the head of
 * {@code NativeImage.writeToGpuTexture(CommandEncoder, GpuTexture)} and {@code onRegister} at
 * the head of {@code TextureManager.registerProvider}.
 */
class DynamicTextureCaptureTest {

    private static final int RED = 0xFFFF0000;
    private static final int GREEN = 0xFF00FF00;

    @Test
    void aTextureBuiltFromAnImageIsSnapshottedAsItIsRegistered() {
        Identifier id = id("skins/built");
        FakeTexture texture = new FakeTexture();
        try (NativeImage image = filled(RED)) {
            // TextureResources.from2dImage uploads before its caller registers the result.
            DynamicTextureCapture.onWholeImageWrite(texture, image);
            assertNull(DynamicTextureCache.get(id), "nothing names the texture yet");

            DynamicTextureCapture.onRegister(id, texture);
        }

        DynamicTextureCache.Pixels snapshot = DynamicTextureCache.get(id);
        assertNotNull(snapshot);
        assertEquals(1, snapshot.width());
        assertEquals(1, snapshot.height());
        assertArrayEquals(new byte[] {(byte) 0xFF, 0, 0, (byte) 0xFF}, snapshot.data());
    }

    /** The caller closes the image when the upload returns, which says nothing about the texture. */
    @Test
    void theSnapshotOutlivesTheImageItWasTakenFrom() {
        Identifier id = id("skins/closed-image");
        FakeTexture texture = new FakeTexture();
        NativeImage image = filled(RED);
        DynamicTextureCapture.onWholeImageWrite(texture, image);
        DynamicTextureCapture.onRegister(id, texture);
        DynamicTextureCache.Pixels snapshot = DynamicTextureCache.get(id);

        image.close();
        DynamicTextureCache.clear();

        assertSame(snapshot, DynamicTextureCache.get(id),
                "a skin is uploaded once per session and cannot be re-captured");
    }

    @Test
    void closingTheTextureReleasesItsSnapshot() {
        Identifier id = id("map/closed");
        FakeTexture texture = new FakeTexture();
        DynamicTextureCapture.onRegister(id, texture);
        try (NativeImage image = filled(RED)) {
            DynamicTextureCapture.onWholeImageWrite(texture, image);
        }
        assertNotNull(DynamicTextureCache.get(id));

        texture.close();
        DynamicTextureCache.clear();

        assertNull(DynamicTextureCache.get(id));
    }

    /** A map registers its texture empty and writes into it at every change. */
    @Test
    void aRegisteredTextureIsSnapshottedAtEveryWholeWrite() {
        Identifier id = id("map/updated");
        FakeTexture texture = new FakeTexture();
        DynamicTextureCapture.onRegister(id, texture);
        assertNull(DynamicTextureCache.get(id), "a texture registered empty has no pixels to show");

        try (NativeImage first = filled(RED)) {
            DynamicTextureCapture.onWholeImageWrite(texture, first);
        }
        DynamicTextureCache.Pixels firstSnapshot = DynamicTextureCache.get(id);
        try (NativeImage second = filled(GREEN)) {
            DynamicTextureCapture.onWholeImageWrite(texture, second);
        }
        DynamicTextureCache.Pixels secondSnapshot = DynamicTextureCache.get(id);

        assertArrayEquals(new byte[] {(byte) 0xFF, 0, 0, (byte) 0xFF}, firstSnapshot.data());
        assertArrayEquals(new byte[] {0, (byte) 0xFF, 0, (byte) 0xFF}, secondSnapshot.data());
        assertTrue(secondSnapshot.version() > firstSnapshot.version());
    }

    @Test
    void anImageClosedBeforeItsTextureIsRegisteredIsNotRead() {
        Identifier id = id("skins/late");
        FakeTexture texture = new FakeTexture();
        NativeImage image = filled(RED);
        DynamicTextureCapture.onWholeImageWrite(texture, image);
        image.close();

        DynamicTextureCapture.onRegister(id, texture);

        assertNull(DynamicTextureCache.get(id));
    }

    @Test
    void aWriteToAnotherTextureIsNotTakenForTheOneRegistered() {
        Identifier id = id("atlas/unwritten");
        FakeTexture written = new FakeTexture();
        FakeTexture registered = new FakeTexture();
        try (NativeImage image = filled(RED)) {
            DynamicTextureCapture.onWholeImageWrite(written, image);

            DynamicTextureCapture.onRegister(id, registered);
        }

        assertNull(DynamicTextureCache.get(id));
    }

    @Test
    void aRememberedWriteIsSnapshottedOnce() {
        Identifier first = id("skins/first-name");
        Identifier second = id("skins/second-name");
        FakeTexture texture = new FakeTexture();
        try (NativeImage image = filled(RED)) {
            DynamicTextureCapture.onWholeImageWrite(texture, image);
            DynamicTextureCapture.onRegister(first, texture);

            DynamicTextureCapture.onRegister(second, texture);
        }

        assertNotNull(DynamicTextureCache.get(first));
        assertNull(DynamicTextureCache.get(second), "the write was this texture's first registration's");
    }

    /** A favicon and a re-downloaded skin close the old texture and register a new one under the id. */
    @Test
    void aTextureReplacedUnderItsIdLeavesTheIdToItsSuccessor() {
        Identifier id = id("servers/replaced");
        FakeTexture replaced = new FakeTexture();
        FakeTexture successor = new FakeTexture();
        try (NativeImage old = filled(RED); NativeImage fresh = filled(GREEN)) {
            DynamicTextureCapture.onWholeImageWrite(replaced, old);
            DynamicTextureCapture.onRegister(id, replaced);
            replaced.close();
            DynamicTextureCapture.onWholeImageWrite(successor, fresh);
            DynamicTextureCapture.onRegister(id, successor);
        }

        DynamicTextureCache.clear();

        DynamicTextureCache.Pixels snapshot = DynamicTextureCache.get(id);
        assertNotNull(snapshot, "the id is live through the texture that replaced the closed one");
        assertArrayEquals(new byte[] {0, (byte) 0xFF, 0, (byte) 0xFF}, snapshot.data());
    }

    /** {@code NativeImage.getPixel} reads RGBA alone, and no dynamic texture is filled from anything else. */
    @Test
    void anImageThatIsNotRgbaIsNeitherReadNorRemembered() {
        Identifier registeredId = id("font/grey-registered");
        Identifier laterId = id("font/grey-later");
        FakeTexture registered = new FakeTexture();
        FakeTexture later = new FakeTexture();
        DynamicTextureCapture.onRegister(registeredId, registered);
        try (NativeImage grey = new NativeImage(NativeImage.Format.LUMINANCE, 1, 1, true)) {
            DynamicTextureCapture.onWholeImageWrite(registered, grey);
            DynamicTextureCapture.onWholeImageWrite(later, grey);

            DynamicTextureCapture.onRegister(laterId, later);
        }

        assertNull(DynamicTextureCache.get(registeredId));
        assertNull(DynamicTextureCache.get(laterId));
    }

    @Test
    void aGpuTextureTellsItsOwnRelease() {
        FakeTexture texture = new FakeTexture();

        assertTrue(DynamicTextureRelease.appliesTo(texture));
        assertFalse(DynamicTextureRelease.hasReleased(texture));
        texture.close();
        assertTrue(DynamicTextureRelease.hasReleased(texture));
        assertFalse(DynamicTextureRelease.appliesTo(new Object()));
    }

    private static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath("rtxremix-capture-test", path);
    }

    private static NativeImage filled(int argb) {
        NativeImage image = new NativeImage(1, 1, true);
        image.setPixel(0, 0, argb);
        return image;
    }

    /** A 1x1 RGBA8 texture with no GPU behind it, which is all the capture reads of one. */
    private static final class FakeTexture implements GpuTexture {
        private boolean closed;

        @Override
        public int getWidth(int mipLevel) {
            return 1;
        }

        @Override
        public int getHeight(int mipLevel) {
            return 1;
        }

        @Override
        public int getDepthOrLayers() {
            return 1;
        }

        @Override
        public int getMipLevels() {
            return 1;
        }

        @Override
        public GpuFormat getFormat() {
            return GpuFormat.RGBA8_UNORM;
        }

        @Override
        public int usage() {
            return USAGE_COPY_DST | USAGE_TEXTURE_BINDING;
        }

        @Override
        public String getLabel() {
            return "fake";
        }

        @Override
        public boolean isClosed() {
            return closed;
        }

        @Override
        public void close() {
            closed = true;
        }
    }
}
