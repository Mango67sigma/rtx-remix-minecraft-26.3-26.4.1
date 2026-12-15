/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import com.mojang.blaze3d.platform.NativeImage;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import net.minecraft.resources.Identifier;

/**
 * Pixel cache for dynamic textures (maps, player skins, etc.) that are not
 * accessible through the resource manager.
 *
 * <p>Every such texture is registered with the texture manager under an identifier and
 * filled from an image the game keeps to itself: maps, capes, player skins once the
 * download and the legacy-skin fix-up are done, server and pack icons. The mixins of each
 * Minecraft version report two events for it. {@link #onRegisterTexture} records the
 * texture-to-identifier mapping in {@link #TEXTURE_IDS}, and snapshots the image the
 * texture holds when it is handed one. {@link #captureFromUpload} snapshots an image
 * uploaded whole to a registered texture. A skin is uploaded with its final image and
 * never again, so its snapshot is the one taken as it is registered.
 *
 * <p>What stands for the texture differs between versions, so this class holds it as an
 * opaque object with identity semantics. In Minecraft 26.3 it is the texture object, a
 * {@code DynamicTexture}: {@code TextureManagerMixin} sees it in
 * {@code TextureManager.register} and {@code NativeImageBackedTextureMixin} at every
 * {@code DynamicTexture.upload}. Minecraft 26.4 has no texture objects, and there it is
 * the {@code GpuTexture} the texture's owner registers; {@code DynamicTextureCapture}
 * describes those hooks.
 *
 * <p>Font glyph pages are served here too but never snapshotted: Minecraft assembles a
 * page on the GPU one glyph at a time and {@link GlyphPageMirror} follows along, so
 * {@link #get} reads the page's mirror live. A page belongs to the font, not to a world,
 * so {@link #clear} leaves the pages alone.
 *
 * <p>A snapshot follows its texture rather than the world: {@link #clear} drops the
 * pixels of textures the game has itself released and keeps live registrations,
 * and the capacity bound evicts released textures only, oldest first, so it is a soft
 * bound while live textures alone exceed it. Vanilla memoises a downloaded skin for the
 * whole client session and uploads it exactly once, so a snapshot dropped for any reason
 * other than its texture's release would never be captured again and the player would
 * render with the default skin until the game restarts. {@link #TEXTURE_IDS} holds its
 * keys weakly, so a texture nothing refers to any more is released. A texture also counts
 * as released once it has given up its pixels while something still refers to it, which
 * {@link DynamicTextureRelease} reads from the version's texture; any other texture
 * registered with an image is judged by that image.
 *
 * <p>Versions are monotonic for the life of the process. Consumers keep the version they
 * last applied and compare it against the current one, so a counter reset would let a
 * snapshot that outlived a clear mask the upload that follows it.
 */
public final class DynamicTextureCache {

    public record Pixels(byte[] data, int width, int height, long version) {}

    private static final int DEFAULT_MAX_CACHE_ENTRIES = 256;
    private static final int MAX_CACHE_ENTRIES = Math.max(32,
            Integer.getInteger("rtxremix.dynamicTextureCache.maxEntries", DEFAULT_MAX_CACHE_ENTRIES));

    /** Completed pixel cache keyed by texture identifier, in access order so pruning is LRU. */
    private static final Map<Identifier, Pixels> CACHE =
            Collections.synchronizedMap(new LinkedHashMap<>(64, 0.75f, true));

    /** Glyph pages by texture id; see the class comment for why they sit apart from {@link #CACHE}. */
    private static final Map<Identifier, GlyphPageMirror> GLYPH_PAGES =
            Collections.synchronizedMap(new HashMap<>());

    /**
     * Maps a texture to its identifier so that an upload hook, which sees the texture
     * alone, can look up the id when an upload fires.  Uses identity semantics
     * since neither version's texture overrides {@code equals}/{@code hashCode}.
     */
    private static final Map<Object, Identifier> TEXTURE_IDS =
            Collections.synchronizedMap(new WeakHashMap<>());

    /**
     * The image a texture was registered with, for the release test of a texture
     * {@link DynamicTextureRelease} does not cover.
     */
    private static final Map<Object, NativeImage> REGISTERED_IMAGES =
            Collections.synchronizedMap(new WeakHashMap<>());
    private static long nextVersion = 1L;

    // ---- Called when a texture is registered ----

    /**
     * Records the identifier for a texture about to be registered.
     * If the image is already available, pixels are captured immediately.
     * The mapping stays live so later uploads from mutable textures can replace
     * the cached pixels.
     */
    public static void onRegisterTexture(Identifier id, Object texture, NativeImage imageOrNull) {
        TEXTURE_IDS.put(texture, id);
        if (imageOrNull != null) {
            REGISTERED_IMAGES.put(texture, imageOrNull);
            // Image available now (skins, capes, maps built before registration).
            store(id, extractPixels(imageOrNull));
        } else {
            REGISTERED_IMAGES.remove(texture);
        }
    }

    /** Registers the mirror of a glyph page under the id {@code GlyphStitcher} gave it. */
    public static void onRegisterGlyphPage(Identifier id, GlyphPageMirror page) {
        GLYPH_PAGES.put(id, page);
    }

    // ---- Called when an image is uploaded to a texture ----

    /**
     * Captures pixel data at upload time, where {@code image} is guaranteed non-null.
     * Called from the version's upload hook.
     *
     * @return true if the texture was registered and pixels were stored
     */
    public static boolean captureFromUpload(Object texture, NativeImage image) {
        Identifier id = TEXTURE_IDS.get(texture);
        if (id == null) return false;
        store(id, extractPixels(image));
        return true;
    }

    /** The number of snapshots above which released textures are pruned. */
    static int capacity() {
        return MAX_CACHE_ENTRIES;
    }

    // ---- Public accessors ----

    /** The current pixels of a snapshotted texture or a glyph page, or null for anything else. */
    public static Pixels get(Identifier id) {
        Pixels snapshot = CACHE.get(id);
        if (snapshot != null) {
            return snapshot;
        }
        GlyphPageMirror page = GLYPH_PAGES.get(id);
        return page == null
                ? null
                : new Pixels(page.data(), GlyphPageMirror.PAGE_SIZE, GlyphPageMirror.PAGE_SIZE,
                        page.version());
    }

    public static boolean isGlyphPage(Identifier id) {
        return GLYPH_PAGES.containsKey(id);
    }

    /** Drops the snapshots of released textures; live registrations and glyph pages stay. */
    public static void clear() {
        Set<Identifier> liveIds = liveTextureIds();
        synchronized (CACHE) {
            CACHE.keySet().retainAll(liveIds);
        }
    }

    // ---- Internal helpers ----

    /**
     * Stores a snapshot and, above capacity, prunes the snapshots of released
     * textures oldest first. A live texture's snapshot is never pruned: its
     * pixels cannot be captured again.
     */
    private static void store(Identifier id, Pixels pixels) {
        CACHE.put(id, pixels);
        if (CACHE.size() <= MAX_CACHE_ENTRIES) {
            return;
        }
        Set<Identifier> liveIds = liveTextureIds();
        synchronized (CACHE) {
            Iterator<Identifier> snapshots = CACHE.keySet().iterator();
            while (CACHE.size() > MAX_CACHE_ENTRIES && snapshots.hasNext()) {
                if (!liveIds.contains(snapshots.next())) {
                    snapshots.remove();
                }
            }
        }
    }

    private static Set<Identifier> liveTextureIds() {
        Set<Identifier> liveIds = new HashSet<>();
        synchronized (TEXTURE_IDS) {
            for (var entry : TEXTURE_IDS.entrySet()) {
                if (!isReleased(entry.getKey())) {
                    liveIds.add(entry.getValue());
                }
            }
        }
        return liveIds;
    }

    /** Whether {@code image} still holds pixels; an image outlives them as a closed object its owner may keep. */
    public static boolean isOpen(NativeImage image) {
        return image != null && !image.isClosed();
    }

    /**
     * Whether a registered texture has given up its pixels. A texture of the kind the
     * version registers says so itself ({@link DynamicTextureRelease}). Any other texture
     * is judged by the image it was registered with, and one registered without an image
     * is only ever released by being collected.
     */
    private static boolean isReleased(Object texture) {
        if (DynamicTextureRelease.appliesTo(texture)) {
            return DynamicTextureRelease.hasReleased(texture);
        }
        NativeImage registered = REGISTERED_IMAGES.get(texture);
        return registered != null && !isOpen(registered);
    }

    private static Pixels extractPixels(NativeImage image) {
        int w = image.getWidth();
        int h = image.getHeight();
        byte[] out = new byte[w * h * 4];
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                int abgr = NativeImagePixels.abgr(image, x, y);
                int idx = (y * w + x) * 4;
                out[idx]     = (byte)  (abgr         & 0xFF);
                out[idx + 1] = (byte) ((abgr >>  8)  & 0xFF);
                out[idx + 2] = (byte) ((abgr >> 16)  & 0xFF);
                out[idx + 3] = (byte) ((abgr >> 24)  & 0xFF);
            }
        }
        return new Pixels(out, w, h, allocateVersion());
    }

    private static synchronized long allocateVersion() {
        return nextVersion++;
    }

    private DynamicTextureCache() {}
}
