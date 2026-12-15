/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.Type;
import org.objectweb.asm.tree.AnnotationNode;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.transformer.ClassInfo;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;

/**
 * Applies every mixin of the reserved package to its target class, as a launch does, for the
 * Minecraft version under test.
 *
 * <p>The plain JVM tests never apply a mixin. This one runs under Fabric Loader's JUnit runner
 * ({@code fabricTest}), where the game's classes load through Knot with the access widener,
 * Fabric API's mixins and the mod's own mixin configs in effect. Loading a target class there,
 * without initialising it, makes Mixin apply every mixin registered for the class, and the
 * configs' {@code defaultRequire} of 1 turns an injector whose anchor matches nothing, and a
 * shadow or an accessor whose member is gone, into a failed class load that names the mixin:
 * the failure a launch would stop on, without starting the game. Linking the class then has
 * the JVM verify what Mixin merged into it, and Mixin is asked whether it applied the mixin
 * at all, which also catches a config that was never loaded.
 *
 * <p>It proves that the hooks bind, not that they sit in the right place or do the right
 * thing: an ordinal or a captured local that binds to another instruction of the same shape
 * passes, and so does an injector that is allowed to match nothing ({@code require = 0}). The
 * mixins for other mods, Distant Horizons' and Entity Culling's, are not covered, because
 * those mods are not on the test classpath and their plugins leave the mixins out.
 */
@Tag("fabric")
class MixinApplicationTest {
    private static final String MIXIN_PACKAGE = "com.nvidia.rtxremix.minecraft.mixin";
    /** The two configs of the reserved package: the mixins every version has, and this version's own. */
    private static final List<String> MIXIN_CONFIGS =
            List.of("rtx-remix-renderer.mixins.json", "rtx-remix-renderer.version.mixins.json");
    private static final String MIXIN_ANNOTATION = "Lorg/spongepowered/asm/mixin/Mixin;";

    @ParameterizedTest(name = "{0} applies to {1}")
    @MethodSource("mixinsAndTargets")
    void theMixinAppliesToItsTarget(String mixin, String target) throws Exception {
        // The loader that defined this class is Knot's; the thread's context loader is not.
        Class<?> transformed = Class.forName(target, false, MixinApplicationTest.class.getClassLoader());
        // Listing the methods links the class, so the JVM verifies the bytecode Mixin merged.
        transformed.getDeclaredMethods();

        // Mixin records a finished application on the mixin's own class info. That says the
        // mixin was applied, not to which of its targets: the load above answers for this one.
        ClassInfo info = ClassInfo.fromCache(MIXIN_PACKAGE + "." + mixin);
        assertNotNull(info, "Mixin never read " + mixin + ": is its config registered?");
        assertFalse(info.getAppliedMixins().isEmpty(), target + " loaded, and Mixin never applied " + mixin);
    }

    /** Every mixin the two configs list for this side, once per class it targets. */
    static List<Arguments> mixinsAndTargets() throws Exception {
        List<Arguments> cases = new ArrayList<>();
        for (String configName : MIXIN_CONFIGS) {
            JsonObject config = readConfig(configName);
            for (String key : List.of("mixins", "client")) {
                JsonArray names = config.getAsJsonArray(key);
                if (names == null) {
                    continue;
                }
                for (JsonElement name : names) {
                    String mixin = name.getAsString();
                    List<String> targets = targetsOf(mixin);
                    assertFalse(targets.isEmpty(), mixin + " names no target class");
                    for (String target : targets) {
                        cases.add(Arguments.of(mixin, target));
                    }
                }
            }
        }
        return cases;
    }

    /**
     * The classes a mixin's {@code @Mixin} annotation names, as class literals or as strings.
     * Read from the class file: Mixin forbids loading a mixin class in a transformed runtime.
     */
    private static List<String> targetsOf(String mixin) throws Exception {
        String resource = (MIXIN_PACKAGE + "." + mixin).replace('.', '/') + ".class";
        ClassNode node = new ClassNode();
        try (InputStream stream = MixinApplicationTest.class.getClassLoader().getResourceAsStream(resource)) {
            assertNotNull(stream, "a mixin config lists " + mixin + ", and no such class is compiled");
            new ClassReader(stream).accept(node, ClassReader.SKIP_CODE);
        }
        List<String> targets = new ArrayList<>();
        List<AnnotationNode> annotations = new ArrayList<>();
        if (node.invisibleAnnotations != null) annotations.addAll(node.invisibleAnnotations);
        if (node.visibleAnnotations != null) annotations.addAll(node.visibleAnnotations);
        for (AnnotationNode annotation : annotations) {
            if (!MIXIN_ANNOTATION.equals(annotation.desc) || annotation.values == null) {
                continue;
            }
            for (int i = 0; i + 1 < annotation.values.size(); i += 2) {
                String element = (String) annotation.values.get(i);
                if (!"value".equals(element) && !"targets".equals(element)) {
                    continue;
                }
                for (Object target : (List<?>) annotation.values.get(i + 1)) {
                    targets.add(target instanceof Type type
                            ? type.getClassName()
                            : ((String) target).replace('/', '.'));
                }
            }
        }
        return targets;
    }

    private static JsonObject readConfig(String name) throws Exception {
        try (InputStream stream = MixinApplicationTest.class.getClassLoader().getResourceAsStream(name)) {
            assertNotNull(stream, "missing " + name);
            return JsonParser.parseReader(new InputStreamReader(stream, StandardCharsets.UTF_8)).getAsJsonObject();
        }
    }
}
