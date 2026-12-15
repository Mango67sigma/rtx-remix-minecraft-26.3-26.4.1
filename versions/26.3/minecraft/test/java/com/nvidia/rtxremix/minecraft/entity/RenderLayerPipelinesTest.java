/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.renderpearl.api.pipeline.BlendFunction;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import java.util.EnumSet;
import java.util.Optional;
import java.util.Set;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.Identifier;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Pins, on Minecraft 26.3, what {@link RenderLayerUtils} reads from the pipelines of vanilla's
 * own render types, and the verdicts it reaches for them.
 *
 * <p>{@link RenderLayerPipelines} tells the kinds of surface apart by comparing a layer's
 * pipeline with vanilla's pipeline objects, so a kind vanilla moves to another pipeline
 * loses its verdict without any error: eyes would stop glowing, world text would blend.
 * The first tests below hold each kind to the render types vanilla draws it with; the 26.4
 * copy of this class holds the same table against 26.4's pipelines.
 */
class RenderLayerPipelinesTest {

    private static final Identifier TEXTURE = Identifier.withDefaultNamespace("textures/entity/enderman/enderman.png");
    private static final Identifier BEAM = Identifier.withDefaultNamespace("textures/entity/beacon_beam.png");
    private static final Identifier FONT_PAGE = Identifier.withDefaultNamespace("font/ascii");
    private static final Identifier ARMOR_LAYER =
            Identifier.withDefaultNamespace("textures/entity/equipment/humanoid/diamond.png");
    private static final Identifier TRIDENT = Identifier.withDefaultNamespace("textures/entity/trident.png");

    /** The kinds of surface {@link RenderLayerPipelines} tells apart. */
    private enum Kind {
        END_PORTAL, END_GATEWAY, BEACON_BEAM, CRUMBLING, EMISSIVE, SOLID, TEXT
    }

    private static RenderPipeline pipelineOf(RenderType layer) {
        return RenderLayerPipelines.of(layer);
    }

    /** Every kind whose identity check answers for the layer's pipeline. */
    private static Set<Kind> kindsOf(RenderType layer) {
        RenderPipeline pipeline = pipelineOf(layer);
        EnumSet<Kind> kinds = EnumSet.noneOf(Kind.class);
        if (RenderLayerPipelines.isEndPortal(pipeline)) kinds.add(Kind.END_PORTAL);
        if (RenderLayerPipelines.isEndGateway(pipeline)) kinds.add(Kind.END_GATEWAY);
        if (RenderLayerPipelines.isBeaconBeam(pipeline)) kinds.add(Kind.BEACON_BEAM);
        if (RenderLayerPipelines.isCrumbling(pipeline)) kinds.add(Kind.CRUMBLING);
        if (RenderLayerPipelines.isEmissive(pipeline)) kinds.add(Kind.EMISSIVE);
        if (RenderLayerPipelines.isSolid(pipeline)) kinds.add(Kind.SOLID);
        if (RenderLayerPipelines.isText(pipeline)) kinds.add(Kind.TEXT);
        return kinds;
    }

    private static BlendFunction blendOf(RenderType layer) {
        return RenderLayerUtils.blendFunction(pipelineOf(layer).getColorTargetStates());
    }

    private static boolean depthTested(RenderType layer) {
        return RenderLayerUtils.depthTested(pipelineOf(layer).getDepthStencilState());
    }

    private static boolean isGlintPass(RenderType layer) {
        return RenderLayerUtils.isGlintPass(pipelineOf(layer).getColorTargetStates());
    }

    private static RenderType[] worldTextLayers() {
        return new RenderType[] {
                RenderTypes.text(FONT_PAGE),
                RenderTypes.textGrayscale(FONT_PAGE),
                RenderTypes.textPolygonOffset(FONT_PAGE),
                RenderTypes.textGrayscalePolygonOffset(FONT_PAGE)};
    }

    private static RenderType[] seeThroughTextLayers() {
        return new RenderType[] {
                RenderTypes.textSeeThrough(FONT_PAGE),
                RenderTypes.textGrayscaleSeeThrough(FONT_PAGE)};
    }

    @Test
    void eachKindOfSurfaceIsKnownByThePipelinesVanillaDrawsItWith() {
        assertEquals(EnumSet.of(Kind.END_PORTAL), kindsOf(RenderTypes.endPortal()));
        assertEquals(EnumSet.of(Kind.END_GATEWAY), kindsOf(RenderTypes.endGateway()));
        assertEquals(EnumSet.of(Kind.BEACON_BEAM), kindsOf(RenderTypes.beaconBeam(BEAM, false)));
        assertEquals(EnumSet.of(Kind.BEACON_BEAM), kindsOf(RenderTypes.beaconBeam(BEAM, true)));
        assertEquals(EnumSet.of(Kind.CRUMBLING), kindsOf(RenderTypes.crumbling(TEXTURE)));
        assertEquals(EnumSet.of(Kind.EMISSIVE), kindsOf(RenderTypes.eyes(TEXTURE)));
        assertEquals(EnumSet.of(Kind.EMISSIVE), kindsOf(RenderTypes.entityTranslucentEmissive(TEXTURE)));
        assertEquals(EnumSet.of(Kind.EMISSIVE), kindsOf(RenderTypes.breezeEyes(TEXTURE)));
        assertEquals(EnumSet.of(Kind.SOLID), kindsOf(RenderTypes.entitySolid(TEXTURE)));
        assertEquals(EnumSet.of(Kind.SOLID), kindsOf(RenderTypes.entitySolidZOffsetForward(TEXTURE)));
        assertEquals(EnumSet.of(Kind.SOLID), kindsOf(RenderTypes.entitySolidGlint(TEXTURE)));
        for (RenderType text : worldTextLayers()) {
            assertEquals(EnumSet.of(Kind.TEXT), kindsOf(text), text.toString());
        }
        for (RenderType text : seeThroughTextLayers()) {
            assertEquals(EnumSet.of(Kind.TEXT), kindsOf(text), text.toString());
        }
    }

    /** The layers every verdict leaves to the pipeline's blend function and depth test alone. */
    @Test
    void theOtherLayersAreNoneOfTheKinds() {
        for (RenderType layer : new RenderType[] {
                RenderTypes.entityCutout(TEXTURE),
                RenderTypes.entityCutoutCull(TEXTURE),
                RenderTypes.entityCutoutZOffset(TEXTURE),
                RenderTypes.entityTranslucent(TEXTURE),
                RenderTypes.entityTranslucentCull(TEXTURE),
                RenderTypes.armorCutoutNoCull(ARMOR_LAYER),
                RenderTypes.armorCutoutNoCullGlint(ARMOR_LAYER),
                RenderTypes.itemCutout(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemCutoutGlint(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemTranslucent(TextureAtlas.LOCATION_BLOCKS),
                RenderTypes.itemTranslucentGlint(TextureAtlas.LOCATION_BLOCKS),
                RenderTypes.bannerPattern(TEXTURE),
                RenderTypes.endCrystalBeam(TEXTURE),
                RenderTypes.entityShadow(TEXTURE),
                RenderTypes.energySwirl(TEXTURE, 0.0f, 0.0f),
                RenderTypes.breezeWind(TEXTURE, 0.0f, 0.0f),
                RenderTypes.leash(),
                RenderTypes.lightning(),
                RenderTypes.patternedShieldGlint(),
                RenderTypes.trimmedArmorGlint()}) {
            assertEquals(EnumSet.noneOf(Kind.class), kindsOf(layer), layer.toString());
        }
    }

    /**
     * The beam's two layers differ in their blend function alone, which is what turns the
     * glow into a blended emitter and leaves the core an alpha-tested one.
     */
    @Test
    void theBeaconBeamsGlowBlendsAndItsCoreDoesNot() {
        assertEquals(BlendFunction.TRANSLUCENT, blendOf(RenderTypes.beaconBeam(BEAM, true)));
        assertNull(blendOf(RenderTypes.beaconBeam(BEAM, false)));
    }

    /**
     * The crack multiplies what is under it, so its blend function is not the translucent
     * one: only its identity makes it a translucent surface.
     */
    @Test
    void theBlockBreakingCrackBlendsUnlikeATranslucentSurface() {
        BlendFunction blend = blendOf(RenderTypes.crumbling(TEXTURE));
        assertNotEquals(BlendFunction.TRANSLUCENT, blend);
        assertNotEquals(BlendFunction.ADDITIVE, blend);
    }

    /** The blend functions the verdicts of the layers without a kind rest on. */
    @Test
    void theBlendFunctionTellsTheRemainingLayersApart() {
        assertNull(blendOf(RenderTypes.entityCutout(TEXTURE)));
        assertNull(blendOf(RenderTypes.itemCutout(TextureAtlas.LOCATION_ITEMS)));
        assertEquals(BlendFunction.TRANSLUCENT, blendOf(RenderTypes.entityTranslucent(TEXTURE)));
        assertEquals(BlendFunction.TRANSLUCENT, blendOf(RenderTypes.itemTranslucent(TextureAtlas.LOCATION_BLOCKS)));
        assertEquals(BlendFunction.ADDITIVE, blendOf(RenderTypes.energySwirl(TEXTURE, 0.0f, 0.0f)));
    }

    /** World text is depth-tested; the copy of a name tag drawn over the whole scene is not. */
    @Test
    void onlySeeThroughTextPassesTheDepthTestUnconditionally() {
        for (RenderType text : worldTextLayers()) {
            assertTrue(depthTested(text), text.toString());
        }
        for (RenderType text : seeThroughTextLayers()) {
            assertFalse(depthTested(text), text.toString());
        }
    }

    /**
     * Vanilla's separate glint passes are the ones blended with the glint function; a
     * single-pass glinted surface blends like its plain counterpart.
     */
    @Test
    void onlyVanillasSeparateGlintPassesBlendAsGlint() {
        assertTrue(RenderLayerUtils.isGlintPass(RenderPipelines.GLINT.getColorTargetStates()));
        assertTrue(isGlintPass(RenderTypes.patternedShieldGlint()));
        assertTrue(isGlintPass(RenderTypes.trimmedArmorGlint()));
        for (RenderType glinted : new RenderType[] {
                RenderTypes.itemCutoutGlint(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemTranslucentGlint(TextureAtlas.LOCATION_BLOCKS),
                RenderTypes.entitySolidGlint(TRIDENT),
                RenderTypes.armorCutoutNoCullGlint(ARMOR_LAYER)}) {
            assertFalse(isGlintPass(glinted), glinted.toString());
        }
    }

    /**
     * Vanilla's separate glint passes, the patterned shield's and the trimmed armour's, are
     * not captured: they have no surface to carry the glint, and as a layer of their own they
     * would hide the surface they cover.
     */
    @Test
    void vanillasSeparateGlintPassesAreNotCaptured() {
        assertEquals(Optional.empty(), RenderLayerUtils.capturableTexture(RenderTypes.patternedShieldGlint()));
        assertEquals(Optional.empty(), RenderLayerUtils.capturableTexture(RenderTypes.trimmedArmorGlint()));
        assertFalse(RenderLayerUtils.isCapturableUntexturedLayer(RenderTypes.patternedShieldGlint()));
        assertFalse(RenderLayerUtils.isCapturableUntexturedLayer(RenderTypes.trimmedArmorGlint()));
    }

    /** A glinted surface keeps the texture and the material mode it has without its glint. */
    @Test
    void aGlintedSurfaceKeepsTheTextureAndModeOfItsPlainType() {
        assertSurfaceMatches(RenderTypes.itemCutout(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemCutoutGlint(TextureAtlas.LOCATION_ITEMS));
        assertSurfaceMatches(RenderTypes.itemCutout(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemCutoutGlintSpecial(TextureAtlas.LOCATION_ITEMS));
        assertSurfaceMatches(RenderTypes.itemTranslucent(TextureAtlas.LOCATION_BLOCKS),
                RenderTypes.itemTranslucentGlint(TextureAtlas.LOCATION_BLOCKS));
        assertSurfaceMatches(RenderTypes.entitySolid(TRIDENT), RenderTypes.entitySolidGlint(TRIDENT));
        assertSurfaceMatches(RenderTypes.armorCutoutNoCull(ARMOR_LAYER), RenderTypes.armorCutoutNoCullGlint(ARMOR_LAYER));
    }

    private static void assertSurfaceMatches(RenderType plain, RenderType glinted) {
        assertEquals(RenderLayerUtils.capturableTexture(plain), RenderLayerUtils.capturableTexture(glinted));
        assertEquals(RenderLayerUtils.surfaceMode(plain), RenderLayerUtils.surfaceMode(glinted));
        assertEquals(RenderLayerUtils.topology(plain), RenderLayerUtils.topology(glinted));
        assertEquals(RenderLayerUtils.isStreamedPerFrame(plain), RenderLayerUtils.isStreamedPerFrame(glinted));
    }

    /** Fork: the beam's glow is a blended emitter and its core an alpha-tested one. */
    @Test
    void vanillasBeaconBeamLayersGlow() {
        assertEquals(RenderLayerUtils.SurfaceMode.EMISSIVE,
                RenderLayerUtils.surfaceMode(RenderTypes.beaconBeam(BEAM, true)));
        assertEquals(RenderLayerUtils.SurfaceMode.EMISSIVE_CUTOUT,
                RenderLayerUtils.surfaceMode(RenderTypes.beaconBeam(BEAM, false)));
    }

    @Test
    void vanillasLayersGetTheSurfaceModeOfTheirKind() {
        assertEquals(RenderLayerUtils.SurfaceMode.OPAQUE, RenderLayerUtils.surfaceMode(RenderTypes.endPortal()));
        assertEquals(RenderLayerUtils.SurfaceMode.OPAQUE, RenderLayerUtils.surfaceMode(RenderTypes.endGateway()));
        assertEquals(RenderLayerUtils.SurfaceMode.EMISSIVE, RenderLayerUtils.surfaceMode(RenderTypes.eyes(TEXTURE)));
        assertEquals(RenderLayerUtils.SurfaceMode.EMISSIVE,
                RenderLayerUtils.surfaceMode(RenderTypes.entityTranslucentEmissive(TEXTURE)));
        assertEquals(RenderLayerUtils.SurfaceMode.EMISSIVE,
                RenderLayerUtils.surfaceMode(RenderTypes.energySwirl(TEXTURE, 0.0f, 0.0f)));
        assertEquals(RenderLayerUtils.SurfaceMode.TRANSLUCENT,
                RenderLayerUtils.surfaceMode(RenderTypes.crumbling(TEXTURE)));
        assertEquals(RenderLayerUtils.SurfaceMode.TRANSLUCENT,
                RenderLayerUtils.surfaceMode(RenderTypes.entityTranslucent(TEXTURE)));
        assertEquals(RenderLayerUtils.SurfaceMode.OPAQUE, RenderLayerUtils.surfaceMode(RenderTypes.entitySolid(TEXTURE)));
        assertEquals(RenderLayerUtils.SurfaceMode.OPAQUE,
                RenderLayerUtils.surfaceMode(RenderTypes.entitySolidZOffsetForward(TEXTURE)));
        assertEquals(RenderLayerUtils.SurfaceMode.CUTOUT, RenderLayerUtils.surfaceMode(RenderTypes.entityCutout(TEXTURE)));
        for (RenderType text : worldTextLayers()) {
            assertEquals(RenderLayerUtils.SurfaceMode.CUTOUT, RenderLayerUtils.surfaceMode(text), text.toString());
        }
    }

    /** The portal and the gateway draw with the textures baked for them, and see-through text with none. */
    @Test
    void theTextureALayerIsCapturedUnderFollowsItsPipeline() {
        assertEquals(EndPortalSurface.PORTAL_TEXTURE, RenderLayerUtils.capturableTexture(RenderTypes.endPortal()));
        assertEquals(EndPortalSurface.GATEWAY_TEXTURE, RenderLayerUtils.capturableTexture(RenderTypes.endGateway()));
        for (RenderType text : worldTextLayers()) {
            assertEquals(Optional.of(FONT_PAGE), RenderLayerUtils.capturableTexture(text), text.toString());
        }
        for (RenderType text : seeThroughTextLayers()) {
            assertEquals(Optional.empty(), RenderLayerUtils.capturableTexture(text), text.toString());
        }
    }

    /** The beam's scrolling texture and the lead's live strip are rebuilt every frame; a model is not. */
    @Test
    void theBeaconBeamAndTheLeadAreStreamedPerFrame() {
        assertTrue(RenderLayerUtils.isStreamedPerFrame(RenderTypes.beaconBeam(BEAM, true)));
        assertTrue(RenderLayerUtils.isStreamedPerFrame(RenderTypes.beaconBeam(BEAM, false)));
        assertTrue(RenderLayerUtils.isStreamedPerFrame(RenderTypes.leash()));
        assertTrue(RenderLayerUtils.isCapturableUntexturedLayer(RenderTypes.leash()));
        assertFalse(RenderLayerUtils.isStreamedPerFrame(RenderTypes.entitySolid(TEXTURE)));
        assertFalse(RenderLayerUtils.isCapturableUntexturedLayer(RenderTypes.lightning()));
    }
}
