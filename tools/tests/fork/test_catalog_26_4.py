# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What the catalog declares about the fork's Minecraft 26.4 Fabric target, as the tools read it. The target inherits
the sources of 26.3; test_source_inheritance.py holds the rules of that for any pair of versions. It is the release line
of Minecraft 26.4: it builds against the hotfix 26.4.1, and its JAR runs on 26.4 and 26.4.1 alone;
test_patch_releases.py holds the rules of that for any version."""

import json

from rtx_tools import loader_registry

from .target import FORK_TARGET, REPO_ROOT

TARGET = "26.4"


def registry() -> loader_registry.LoaderRegistry:
    return loader_registry.load_registry(REPO_ROOT, minecraft_version=TARGET)


def test_the_catalog_declares_26_4_as_an_active_fabric_target_that_inherits_26_3():
    selected = registry()

    # The version keeps its key, its modules and its -PmcVersion; the release it builds against is the hotfix.
    assert selected.version_id == TARGET
    assert selected.minecraft_version == "26.4.1"
    assert selected.target_arguments == ("-PmcVersion=26.4", "-Ploader=fabric")
    assert selected.support_tier == "active"
    assert selected.source_base == FORK_TARGET
    assert selected.ids == ("fabric",)
    assert selected.default_id == "fabric"
    assert selected.minecraft_module == "versions/26.4/minecraft"
    # 26.3 stays the default target and the primary version.
    assert selected.default_version == FORK_TARGET
    assert loader_registry.load_registry(REPO_ROOT, minecraft_version=FORK_TARGET).support_tier == "primary"


def test_the_26_4_target_pins_the_game_as_released():
    selected = registry()

    # Minecraft 26.4.1's own: its data version is not 26.4's 5136, and its resource pack format is 26.4's.
    assert selected.java_target == 25
    assert selected.minecraft_data_version == 5141
    assert selected.resource_pack_format == 104
    assert selected.host_graphics_backend == "opengl"


def test_the_26_4_jar_runs_on_26_4_and_26_4_1_alone():
    selected = registry()

    # The two releases were checked against each other at the bytecode level, and the JAR depends on exactly them, so
    # no later hotfix, prerelease or release candidate starts with it. NVIDIA's versionRange spans the same two.
    assert selected.minecraft_accepted_versions == ("26.4", "26.4.1")
    assert selected.minecraft_version_range == "[26.4,26.4.1]"
    # 26.3 keeps the one release its JAR depends on.
    assert loader_registry.load_registry(REPO_ROOT, minecraft_version=FORK_TARGET).minecraft_accepted_versions == (
        "26.3",
    )


def test_the_26_4_target_pins_fabric():
    fabric = registry().get("fabric")

    assert fabric.version == "0.20.1"
    assert fabric.version_range == ">=0.20.1"
    assert fabric.prism.version == "0.20.1"
    # Fabric API's newest build for the line runs on 26.4 and 26.4.1; a player on 26.4 may keep the build for 26.4.
    assert fabric.api_version == "0.169.5+26.4.1"
    assert fabric.api_version_range == ">=0.169.4+26.4"
    # Loom 1.19 fails on the LWJGL "3.4.3-mojang" libraries 26.4 names, so both versions use 1.20.2.
    assert fabric.gradle_plugin_id == "net.fabricmc.fabric-loom"
    assert fabric.gradle_plugin_version == "1.20.2"
    assert fabric.package_source_task == "jar"
    assert fabric.builtin_resource_pack_listed is False
    assert fabric.installed_jar == "rtx-remix-renderer-fabric.jar"


def test_the_26_4_fabric_entry_is_the_26_3_one_under_its_own_paths_with_its_own_fabric_api():
    versions = json.loads((REPO_ROOT / loader_registry.MANIFEST_NAME).read_text(encoding="utf-8-sig"))["versions"]
    expected = json.loads(
        json.dumps(versions[FORK_TARGET]["loaders"]["fabric"])
        .replace(f"versions/{FORK_TARGET}/", f"versions/{TARGET}/")
        .replace(f":versions:{FORK_TARGET}:", f":versions:{TARGET}:")
    )
    expected["api"] |= {"version": "0.169.5+26.4.1", "versionRange": ">=0.169.4+26.4"}

    assert versions[TARGET]["loaders"]["fabric"] == expected
    # 26.3 keeps the Fabric API it was released with.
    assert versions[FORK_TARGET]["loaders"]["fabric"]["api"]["version"] == "0.165.0+26.3"
