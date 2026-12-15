/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
package com.nvidia.rtxremix.minecraft.terrain.capture;

/**
 * The cancel side of a compile task's region release, as {@code RebuildTaskMixin} puts it on
 * the task for the hook on vanilla's {@code cancel}.
 *
 * <p>That hook is a mixin of its own per Minecraft version, because the method it hooks is
 * declared in a different class in each: by the compile task itself in 26.3
 * ({@code CompileTaskCancelMixin}) and by the task base class the compile task and the
 * transparency resort share in 26.4 ({@code SectionTaskCancelMixin}).
 */
public interface CompileTaskCancelRelease {

    /**
     * Releases the task's region if the task has not started to run. Call it once
     * {@code cancel} has set the task's cancelled flag; {@link CompileTaskRegionOwner} relies on
     * that order.
     */
    void rtxremix$releaseCancelledRegion();
}
