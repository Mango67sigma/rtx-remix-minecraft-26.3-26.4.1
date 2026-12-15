/*
 * SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.entity;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.renderpearl.api.pipeline.BlendFunction;
import java.lang.reflect.Field;
import java.util.EnumSet;
import java.util.Set;
import net.minecraft.client.renderer.pipeline.RenderPipelines;
import net.minecraft.client.renderer.pipeline.variant.EntityRenderPipelineVariant;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.Identifier;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Pins, on Minecraft 26.4, what {@link RenderLayerUtils} reads from the pipelines of vanilla's
 * own render types.
 *
 * <p>{@link RenderLayerPipelines} tells the kinds of surface apart by comparing a layer's
 * pipeline with the pipelines vanilla's factories cache, so a kind vanilla builds from other
 * parameters loses its verdict without any error: eyes would stop glowing, world text would
 * blend. The tests below hold each kind to the render types vanilla draws it with, and hold
 * the blend functions and depth tests the verdicts combine with the kind; the 26.3 copy of
 * this class holds the same table against 26.3's pipeline constants.
 *
 * <p>At runtime a layer's pipeline is read through {@code RenderTypePipelineAccessor}. No
 * JVM test applies a mixin, so this test reads the same private field itself and stops at
 * what the verdicts read: the verdicts of whole layers, which the 26.3 copy also pins, are
 * the same code over these inputs, and their precedence is {@code RenderLayerUtilsTest}'s.
 */
class RenderLayerPipelinesTest {

    private static final Identifier TEXTURE = Identifier.withDefaultNamespace("textures/entity/enderman/enderman.png");
    private static final Identifier BEAM = Identifier.withDefaultNamespace("textures/entity/beacon_beam.png");
    private static final Identifier FONT_PAGE = Identifier.withDefaultNamespace("font/ascii");
    private static final Identifier ARMOR_LAYER =
            Identifier.withDefaultNamespace("textures/entity/equipment/humanoid/diamond.png");
    private static final Identifier TRIDENT = Identifier.withDefaultNamespace("textures/entity/trident.png");

    /** {@code RenderType.nonOitPipeline}, the field {@code RenderTypePipelineAccessor} reads. */
    private static final Field NON_OIT_PIPELINE = nonOitPipelineField();

    /** The kinds of surface {@link RenderLayerPipelines} tells apart. */
    private enum Kind {
        END_PORTAL, END_GATEWAY, BEACON_BEAM, CRUMBLING, EMISSIVE, SOLID, TEXT
    }

    private static Field nonOitPipelineField() {
        try {
            Field field = RenderType.class.getDeclaredField("nonOitPipeline");
            field.setAccessible(true);
            return field;
        } catch (NoSuchFieldException e) {
            throw new AssertionError("RenderType no longer keeps its pipeline in nonOitPipeline", e);
        }
    }

    private static RenderPipeline pipelineOf(RenderType layer) {
        try {
            return (RenderPipeline) NON_OIT_PIPELINE.get(layer);
        } catch (IllegalAccessException e) {
            throw new AssertionError(e);
        }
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

    /**
     * The identity checks hold pipelines fetched once from vanilla's factories. That is sound
     * because a factory hands out one instance per parameter set, and a layer carries the
     * instance of its parameters with no order-independent-transparency stage.
     */
    @Test
    void aFactoryHandsOutOnePipelinePerParameterSet() {
        RenderPipeline eyes = RenderPipelines.entity(
                new RenderPipelines.EntityParameters(EntityRenderPipelineVariant.EYES, null));
        assertSame(eyes, RenderPipelines.entity(
                new RenderPipelines.EntityParameters(EntityRenderPipelineVariant.EYES, null)));
        assertSame(eyes, pipelineOf(RenderTypes.eyes(TEXTURE)));
        assertNotSame(eyes, RenderPipelines.entity(
                new RenderPipelines.EntityParameters(EntityRenderPipelineVariant.TRANSLUCENT_EMISSIVE, null)));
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
     * A glinted surface draws with a pipeline that reads as its plain counterpart's does, so
     * it keeps the material mode it has without its glint.
     */
    @Test
    void aGlintedSurfaceReadsLikeItsPlainType() {
        assertReadsAlike(RenderTypes.itemCutout(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemCutoutGlint(TextureAtlas.LOCATION_ITEMS));
        assertReadsAlike(RenderTypes.itemCutout(TextureAtlas.LOCATION_ITEMS),
                RenderTypes.itemCutoutGlintSpecial(TextureAtlas.LOCATION_ITEMS));
        assertReadsAlike(RenderTypes.itemTranslucent(TextureAtlas.LOCATION_BLOCKS),
                RenderTypes.itemTranslucentGlint(TextureAtlas.LOCATION_BLOCKS));
        assertReadsAlike(RenderTypes.entitySolid(TRIDENT), RenderTypes.entitySolidGlint(TRIDENT));
        assertReadsAlike(RenderTypes.armorCutoutNoCull(ARMOR_LAYER), RenderTypes.armorCutoutNoCullGlint(ARMOR_LAYER));
    }

    private static void assertReadsAlike(RenderType plain, RenderType glinted) {
        assertEquals(kindsOf(plain), kindsOf(glinted));
        assertEquals(blendOf(plain), blendOf(glinted));
        assertEquals(depthTested(plain), depthTested(glinted));
        assertEquals(RenderLayerUtils.topology(plain), RenderLayerUtils.topology(glinted));
    }
}
