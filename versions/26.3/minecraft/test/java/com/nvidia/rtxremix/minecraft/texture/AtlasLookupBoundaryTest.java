/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.texture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.AbstractInsnNode;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.MethodInsnNode;
import org.objectweb.asm.tree.MethodNode;
import org.objectweb.asm.tree.TypeInsnNode;

/**
 * Keeps atlas lookups on the atlas manager.
 *
 * <p>The atlas manager owns every {@code TextureAtlas}. Minecraft 26.3 also registers each
 * with the texture manager under its texture id, so {@code TextureManager.getTexture} used to
 * hand one back. In 26.4 an atlas registers only its GPU texture there, and the same lookup
 * still compiles while its {@code instanceof TextureAtlas} test is always false: the terrain,
 * item, particle and entity atlas materials would then never be built, without an error.
 * The mod's classes are therefore checked for a method that both asks the texture manager for
 * a texture and tests or casts something to an atlas.
 */
class AtlasLookupBoundaryTest {

    private static final String TEXTURE_MANAGER = "net/minecraft/client/renderer/texture/TextureManager";
    private static final String TEXTURE_ATLAS = "net/minecraft/client/renderer/texture/TextureAtlas";

    @Test
    void noAtlasIsLookedUpThroughTheTextureManager() throws Exception {
        Path classes = Path.of(
                DynamicTextureCache.class.getProtectionDomain().getCodeSource().getLocation().toURI());
        List<Path> classFiles;
        try (Stream<Path> files = Files.walk(classes)) {
            classFiles = files.filter(file -> file.toString().endsWith(".class")).toList();
        }
        assertFalse(classFiles.isEmpty(), "no compiled classes under " + classes);

        Set<String> offenders = new TreeSet<>();
        for (Path file : classFiles) {
            ClassNode type = new ClassNode();
            new ClassReader(Files.readAllBytes(file)).accept(type, ClassReader.SKIP_DEBUG | ClassReader.SKIP_FRAMES);
            for (MethodNode method : type.methods) {
                if (asksTheTextureManagerForATexture(method) && narrowsToAnAtlas(method)) {
                    offenders.add(type.name.replace('/', '.') + "." + method.name);
                }
            }
        }

        assertEquals(Set.of(), offenders,
                "look an atlas up with AtlasManager.getAtlasOrThrow or AtlasManager.forEach:"
                        + " TextureManager.getTexture returns no TextureAtlas since Minecraft 26.4");
    }

    private static boolean asksTheTextureManagerForATexture(MethodNode method) {
        for (AbstractInsnNode instruction : method.instructions) {
            if (instruction instanceof MethodInsnNode call
                    && call.owner.equals(TEXTURE_MANAGER) && call.name.equals("getTexture")) {
                return true;
            }
        }
        return false;
    }

    private static boolean narrowsToAnAtlas(MethodNode method) {
        for (AbstractInsnNode instruction : method.instructions) {
            if (instruction instanceof TypeInsnNode narrowing
                    && (narrowing.getOpcode() == Opcodes.INSTANCEOF || narrowing.getOpcode() == Opcodes.CHECKCAST)
                    && narrowing.desc.equals(TEXTURE_ATLAS)) {
                return true;
            }
        }
        return false;
    }
}
