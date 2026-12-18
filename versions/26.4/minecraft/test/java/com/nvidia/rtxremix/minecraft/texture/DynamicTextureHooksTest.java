/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.mojang.blaze3d.font.GlyphBitmap;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.GpuFormat;
import com.mojang.renderpearl.api.device.GpuDebugOptions;
import com.mojang.renderpearl.api.textures.GpuTexture;
import com.mojang.renderpearl.api.textures.GpuTextureView;
import com.mojang.renderpearl.backend.api.CommandEncoderBackend;
import com.mojang.renderpearl.backend.api.GpuDeviceBackend;
import com.mojang.renderpearl.frontend.FrontendGpuDevice;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.concurrent.CompletableFuture;
import net.minecraft.SharedConstants;
import net.minecraft.client.gui.font.FontTexture;
import net.minecraft.client.gui.screens.FaviconTexture;
import net.minecraft.client.renderer.texture.ExternalTextureProvider;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.client.renderer.texture.SkinTextureDownloader;
import net.minecraft.client.renderer.texture.TextureHandle;
import net.minecraft.client.renderer.texture.TextureManager;
import net.minecraft.client.renderer.texture.TextureResources;
import net.minecraft.client.resources.MapTextureManager;
import net.minecraft.core.ClientAsset;
import net.minecraft.resources.Identifier;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.resources.PreparableReloadListener;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.saveddata.maps.MapId;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

/**
 * Runs Minecraft 26.4's own code for each kind of dynamic texture, and for a font glyph page,
 * with the mod's mixins applied, and checks what reaches {@link DynamicTextureCache}.
 *
 * <p>The hooks are injected into vanilla classes, so only vanilla's callers prove them: the
 * texture manager's constructor for the missing texture, {@code SkinTextureDownloader} for a
 * skin, {@code FaviconTexture} for a server icon, {@code MapTextureManager} for a map, and
 * {@code FontTexture} for a glyph page. They run here under Fabric Loader, which is what the
 * {@code fabric} tag selects, over the real frontend GPU device with a backend that owns no
 * GPU: it hands out texture objects and takes writes, so no window and no graphics context
 * is needed. Should a later Minecraft route one of these textures past a hook, the snapshot
 * goes missing here rather than in the game.
 */
@Tag("fabric")
class DynamicTextureHooksTest {

    private static Field deviceField;
    private static Object deviceBefore;
    private static TextureManager textures;
    private static int backendWrites;

    @BeforeAll
    static void installADeviceWithoutAGpu() throws Exception {
        // A map's data names the dimension registry, which wants the registries bootstrapped.
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();

        CommandEncoderBackend encoder = fake(CommandEncoderBackend.class, (proxy, method, arguments) -> {
            if (method.getName().equals("writeToTexture")) {
                backendWrites++;
                return null;
            }
            throw new UnsupportedOperationException(method.toString());
        });
        GpuDeviceBackend backend = fake(GpuDeviceBackend.class, (proxy, method, arguments) -> switch (method.getName()) {
            case "createCommandEncoder" -> encoder;
            case "isDebuggingEnabled" -> false;
            // createTexture(label, usage, format, width, height, depthOrLayers, mipLevels)
            case "createTexture" -> new FakeTexture((GpuFormat) arguments[2], (int) arguments[3], (int) arguments[4],
                    (int) arguments[6], (int) arguments[1]);
            // createTextureView(texture, baseMipLevel, mipLevels)
            case "createTextureView" -> new FakeView((GpuTexture) arguments[0], (int) arguments[2]);
            default -> throw new UnsupportedOperationException(method.toString());
        });
        deviceField = RenderSystem.class.getDeclaredField("DEVICE");
        deviceField.setAccessible(true);
        deviceBefore = deviceField.get(null);
        deviceField.set(null, new FrontendGpuDevice(backend, debugOptionsAllOff()));

        // The constructor builds and registers the missing texture; no test here reads a resource.
        textures = new TextureManager(null);
    }

    @AfterAll
    static void restoreTheDevice() throws Exception {
        deviceField.set(null, deviceBefore);
    }

    @Test
    void theMissingTextureIsSnapshottedByTheTextureManagersConstructor() {
        DynamicTextureCache.Pixels missing = DynamicTextureCache.get(MissingTextureAtlasSprite.getLocation());

        assertNotNull(missing);
        assertEquals(16, missing.width());
        assertEquals(16, missing.height());
    }

    @Test
    void aDownloadedSkinIsSnapshottedAsItIsRegisteredAndGoesWithItsTexture() throws Exception {
        SkinTextureDownloader skins = new SkinTextureDownloader(java.net.Proxy.NO_PROXY, textures, Runnable::run);
        Identifier id = Identifier.withDefaultNamespace("skins/hooks-test");
        NativeImage skin = image(64, 3, 5, 0xFF336699);

        registerSkin(skins, id, skin);

        assertTrue(skin.isClosed(), "vanilla closes the image once the skin is registered");
        DynamicTextureCache.Pixels snapshot = DynamicTextureCache.get(id);
        assertNotNull(snapshot, "the image was open only until the registration returned");
        assertEquals(64, snapshot.width());
        assertEquals(0x336699FF, rgba(snapshot, 3, 5));
        DynamicTextureCache.clear();
        assertSame(snapshot, DynamicTextureCache.get(id), "a live skin keeps the only snapshot it will ever get");

        registerSkin(skins, id, image(64, 3, 5, 0xFF112233));
        DynamicTextureCache.clear();
        assertEquals(0x112233FF, rgba(DynamicTextureCache.get(id), 3, 5), "the id follows the texture that replaced it");

        skins.close();
        DynamicTextureCache.clear();
        assertNull(DynamicTextureCache.get(id));
    }

    /** The texture manager hands a provided texture back from a reload; it builds every other one anew. */
    @Test
    void aResourceReloadKeepsAProvidedTextureItsRegistrationAndItsSnapshot() throws Exception {
        SkinTextureDownloader skins = new SkinTextureDownloader(java.net.Proxy.NO_PROXY, textures, Runnable::run);
        Identifier id = Identifier.withDefaultNamespace("skins/hooks-test-reloaded");
        registerSkin(skins, id, image(64, 0, 0, 0xFF445566));
        DynamicTextureCache.Pixels snapshot = DynamicTextureCache.get(id);
        assertNotNull(snapshot);
        TextureHandle before = textures.getTexture(id);

        textures.reload(new PreparableReloadListener.SharedState(null), Runnable::run,
                new PreparableReloadListener.PreparationBarrier() {
                    @Override
                    public <T> CompletableFuture<T> wait(T value) {
                        return CompletableFuture.completedFuture(value);
                    }
                }, Runnable::run).join();
        DynamicTextureCache.clear();

        assertSame(before, textures.getTexture(id));
        assertFalse(((TextureResources) before).texture().isClosed());
        assertSame(snapshot, DynamicTextureCache.get(id));
        skins.close();
    }

    @Test
    void aServerIconFollowsItsReplacementAndItsRelease() {
        FaviconTexture favicon = FaviconTexture.forServer(textures, "hooks-test.invalid");

        favicon.upload(image(64, 0, 0, 0xFFAA0000));
        Identifier id = favicon.textureLocation();
        assertEquals(0xAA0000FF, rgba(DynamicTextureCache.get(id), 0, 0));

        favicon.upload(image(64, 0, 0, 0xFF00BB00));
        DynamicTextureCache.clear();
        assertEquals(0x00BB00FF, rgba(DynamicTextureCache.get(id), 0, 0));

        favicon.close();
        DynamicTextureCache.clear();
        assertNull(DynamicTextureCache.get(id));
    }

    @Test
    void aMapIsSnapshottedAtEveryUploadAndGoesWithTheMap() {
        MapTextureManager maps = new MapTextureManager(textures);
        MapItemSavedData data = MapItemSavedData.createForClient((byte) 0, false, Level.OVERWORLD);
        byte grass = MapColor.GRASS.getPackedId(MapColor.Brightness.NORMAL);
        byte water = MapColor.WATER.getPackedId(MapColor.Brightness.HIGH);
        MapId map = new MapId(7);
        data.colors[5 + 9 * 128] = grass;

        Identifier id = maps.prepareMapTexture(map, data);
        DynamicTextureCache.Pixels first = DynamicTextureCache.get(id);
        assertNotNull(first, "the map registered its texture empty and then uploaded into it");
        assertEquals(128, first.width());
        assertEquals(argbAsRgba(MapColor.getColorFromPackedId(grass)), rgba(first, 5, 9));

        maps.prepareMapTexture(map, data);
        assertSame(first, DynamicTextureCache.get(id), "an unchanged map uploads nothing");

        data.colors[5 + 9 * 128] = water;
        maps.update(map, data);
        maps.prepareMapTexture(map, data);
        DynamicTextureCache.Pixels second = DynamicTextureCache.get(id);
        assertTrue(second.version() > first.version());
        assertEquals(argbAsRgba(MapColor.getColorFromPackedId(water)), rgba(second, 5, 9));
        DynamicTextureCache.clear();
        assertSame(second, DynamicTextureCache.get(id));

        maps.resetData();
        DynamicTextureCache.clear();
        assertNull(DynamicTextureCache.get(id));
    }

    @Test
    void aColourGlyphPageIsRegisteredByItsConstructorAndMirrorsItsGlyphs() {
        Identifier id = Identifier.withDefaultNamespace("hooks-test-font/0");
        FontTexture page = new FontTexture(textures, id, null, true);
        assertTrue(DynamicTextureCache.isGlyphPage(id));
        assertEquals(0L, DynamicTextureCache.get(id).version());

        NativeImage pixels = new NativeImage(2, 2, true);
        pixels.setPixel(0, 0, 0xFF010203);
        pixels.setPixel(1, 1, 0x80040506);
        UploadedGlyph glyph = new UploadedGlyph(pixels, true);
        int writes = backendWrites;
        assertNotNull(page.add(null, glyph));
        pixels.close();

        DynamicTextureCache.Pixels mirrored = DynamicTextureCache.get(id);
        assertEquals(writes + 1, backendWrites, "the glyph reached the backend through the frontend encoder");
        assertTrue(mirrored.version() > 0L);
        assertEquals(0x010203FF, rgba(mirrored, glyph.x, glyph.y));
        assertEquals(0x04050680, rgba(mirrored, glyph.x + 1, glyph.y + 1));

        // A font reload closes the page and builds a new one under the same id.
        page.close();
        FontTexture reloaded = new FontTexture(textures, id, null, true);
        assertEquals(0L, DynamicTextureCache.get(id).version());
        assertEquals(0, rgba(DynamicTextureCache.get(id), glyph.x, glyph.y));
        reloaded.close();
    }

    @Test
    void aGrayscaleGlyphPageMirrorsCoverageIntoEveryChannel() {
        Identifier id = Identifier.withDefaultNamespace("hooks-test-font-grey/0");
        FontTexture page = new FontTexture(textures, id, null, false);
        NativeImage coverage = new NativeImage(NativeImage.Format.LUMINANCE, 2, 1, true);
        coverage.getPixelBytes().put(0, (byte) 0x7F).put(1, (byte) 0xFF);
        UploadedGlyph glyph = new UploadedGlyph(coverage, false);

        assertNotNull(page.add(null, glyph));
        coverage.close();

        DynamicTextureCache.Pixels mirrored = DynamicTextureCache.get(id);
        assertEquals(0x7F7F7F7F, rgba(mirrored, glyph.x, glyph.y));
        assertEquals(0xFFFFFFFF, rgba(mirrored, glyph.x + 1, glyph.y));
        page.close();
    }

    /** An atlas registers its texture this way and fills it by drawing, never from one image. */
    @Test
    void aProvidedTextureNoImageIsWrittenToHasNoSnapshot() {
        Identifier id = Identifier.withDefaultNamespace("textures/atlas/hooks-test.png");
        FakeTexture texture = new FakeTexture(GpuFormat.RGBA8_UNORM, 64, 64, 1, GpuTexture.USAGE_COPY_DST);
        try (NativeImage elsewhere = image(4, 0, 0, 0xFFFFFFFF)) {
            // Built the way the texture manager builds a resource texture: uploaded, never provided.
            TextureResources built = TextureResources.from2dImage(() -> "hooks-test", elsewhere);

            textures.registerProvider(id, new ExternalTextureProvider(
                    new TextureResources(texture, new FakeView(texture, 1), null)));

            built.close();
        }

        assertNull(DynamicTextureCache.get(id));
    }

    private static void registerSkin(SkinTextureDownloader skins, Identifier id, NativeImage skin) throws Exception {
        Method register = SkinTextureDownloader.class.getDeclaredMethod(
                "registerTextureInManager", ClientAsset.Texture.class, NativeImage.class);
        register.setAccessible(true);
        ((CompletableFuture<?>) register.invoke(skins, new ClientAsset.DownloadedTexture(id, "http://hooks-test.invalid/"), skin))
                .join();
    }

    /** A square image, zeroed but for one pixel given as ARGB. */
    private static NativeImage image(int size, int x, int y, int argb) {
        NativeImage image = new NativeImage(size, size, true);
        image.setPixel(x, y, argb);
        return image;
    }

    /** The texel at ({@code x}, {@code y}) of a snapshot or a mirror as 0xRRGGBBAA. */
    private static int rgba(DynamicTextureCache.Pixels pixels, int x, int y) {
        int i = (y * pixels.width() + x) * 4;
        byte[] data = pixels.data();
        return (data[i] & 0xFF) << 24 | (data[i + 1] & 0xFF) << 16 | (data[i + 2] & 0xFF) << 8 | data[i + 3] & 0xFF;
    }

    private static int argbAsRgba(int argb) {
        return argb << 8 | argb >>> 24;
    }

    private static <T> T fake(Class<T> type, InvocationHandler handler) {
        return type.cast(Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] {type}, handler));
    }

    /**
     * Debug options with every option off, for the device the test installs. The frontend
     * device reads only strict validation from them, which only its render passes consult, and
     * no test here opens one. The record is allocated rather than constructed because its
     * constructor differs between the releases this version's JAR runs on: Minecraft 26.4.1
     * dropped the debug-label option that 26.4 takes.
     */
    private static GpuDebugOptions debugOptionsAllOff() throws Exception {
        Field field = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe");
        field.setAccessible(true);
        Object unsafe = field.get(null);
        return (GpuDebugOptions) unsafe.getClass().getMethod("allocateInstance", Class.class)
                .invoke(unsafe, GpuDebugOptions.class);
    }

    /** A glyph that uploads the way a TrueType glyph does: its image, written at the slot it is given. */
    private static final class UploadedGlyph implements GlyphBitmap {
        private final NativeImage image;
        private final boolean colored;
        private int x;
        private int y;

        UploadedGlyph(NativeImage image, boolean colored) {
            this.image = image;
            this.colored = colored;
        }

        @Override
        public int getPixelWidth() {
            return image.getWidth();
        }

        @Override
        public int getPixelHeight() {
            return image.getHeight();
        }

        @Override
        public void upload(int x, int y, GpuTexture texture) {
            this.x = x;
            this.y = y;
            image.writeToGpuTexture(RenderSystem.getDevice().createCommandEncoder(), texture, 0, 0, x, y);
        }

        @Override
        public boolean isColored() {
            return colored;
        }

        @Override
        public float getOversample() {
            return 1.0f;
        }
    }

    private static final class FakeTexture implements GpuTexture {
        private final GpuFormat format;
        private final int width;
        private final int height;
        private final int mipLevels;
        private final int usage;
        private boolean closed;

        FakeTexture(GpuFormat format, int width, int height, int mipLevels, int usage) {
            this.format = format;
            this.width = width;
            this.height = height;
            this.mipLevels = mipLevels;
            this.usage = usage;
        }

        @Override
        public int getWidth(int mipLevel) {
            return width >> mipLevel;
        }

        @Override
        public int getHeight(int mipLevel) {
            return height >> mipLevel;
        }

        @Override
        public int getDepthOrLayers() {
            return 1;
        }

        @Override
        public int getMipLevels() {
            return mipLevels;
        }

        @Override
        public GpuFormat getFormat() {
            return format;
        }

        @Override
        public int usage() {
            return usage;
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

    private static final class FakeView implements GpuTextureView {
        private final GpuTexture texture;
        private final int mipLevels;
        private boolean closed;

        FakeView(GpuTexture texture, int mipLevels) {
            this.texture = texture;
            this.mipLevels = mipLevels;
        }

        @Override
        public boolean isClosed() {
            return closed;
        }

        @Override
        public GpuTexture texture() {
            return texture;
        }

        @Override
        public int baseMipLevel() {
            return 0;
        }

        @Override
        public int mipLevels() {
            return mipLevels;
        }

        @Override
        public int getWidth(int mipLevel) {
            return texture.getWidth(mipLevel);
        }

        @Override
        public int getHeight(int mipLevel) {
            return texture.getHeight(mipLevel);
        }

        @Override
        public void close() {
            closed = true;
        }
    }
}
