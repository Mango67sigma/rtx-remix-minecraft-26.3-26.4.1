/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/**
 * The source files the build compiles for the Minecraft target under test.
 *
 * <p>One checkout builds more than one Minecraft version, and a version can inherit another's
 * sources and override single files ({@code sourceBase} in {@code project-state.json}). A test
 * that reads a source file therefore never names a {@code versions/<version>/} directory. It
 * names the file by its path relative to a source root, and this class finds it in the roots
 * {@code gradle/loader-module.gradle} gives every test task as system properties: the target's
 * own roots before the inherited ones, so an override is found first, as paths relative to the
 * repository root, which is the tests' working directory.
 */
public final class TargetSources {

    private static final String VERSION_PROPERTY = "rtxremix.target.minecraftVersion";
    private static final String ROOTS_PROPERTY = "rtxremix.target.sourceRoots.";
    private static final String EXCLUDED_PROPERTY = "rtxremix.target.excludedSources";

    private TargetSources() {
    }

    /** The main Java source the target compiles at {@code relativePath}, such as {@code com/example/Foo.java}. */
    public static Path mainJava(String relativePath) {
        return find("mainJava", relativePath);
    }

    /** The main resource the target packages at {@code relativePath}. */
    public static Path mainResource(String relativePath) {
        return find("mainResources", relativePath);
    }

    private static Path find(String kind, String relativePath) {
        List<String> roots = list(ROOTS_PROPERTY + kind);
        if (list(EXCLUDED_PROPERTY).contains(relativePath)) {
            throw new IllegalArgumentException(target() + " excludes " + relativePath
                    + " from the sources it inherits (base-excludes.txt)");
        }
        for (String root : roots) {
            Path candidate = Path.of(root).resolve(relativePath);
            if (Files.isRegularFile(candidate)) {
                return candidate;
            }
        }
        throw new IllegalArgumentException("No " + kind + " root of " + target() + " holds " + relativePath
                + "; its roots are " + roots + ", relative to " + Path.of("").toAbsolutePath());
    }

    private static String target() {
        return "Minecraft " + System.getProperty(VERSION_PROPERTY, "(unknown version)");
    }

    private static List<String> list(String property) {
        String value = System.getProperty(property);
        if (value == null) {
            throw new IllegalStateException("System property " + property + " is not set. Run the tests through"
                    + " Gradle: gradle/loader-module.gradle names the selected target's source roots there.");
        }
        return value.isEmpty() ? List.of() : List.of(value.split(File.pathSeparator));
    }
}
