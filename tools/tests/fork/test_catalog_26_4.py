# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What the catalog declares about the fork's Minecraft 26.4 Fabric target, as the tools read it. The target inherits
the sources of 26.3; test_source_inheritance.py holds the rules of that for any pair of versions."""

import json

from rtx_tools import loader_registry

from .target import FORK_TARGET, REPO_ROOT

TARGET = "26.4"


def registry() -> loader_registry.LoaderRegistry:
    return loader_registry.load_registry(REPO_ROOT, minecraft_version=TARGET)


def test_the_catalog_declares_26_4_as_an_active_fabric_target_that_inherits_26_3():
    selected = registry()

    assert selected.minecraft_version == TARGET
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

    assert selected.java_target == 25
    assert selected.minecraft_data_version == 5136
    assert selected.resource_pack_format == 104
    assert selected.host_graphics_backend == "opengl"
    # Minecraft 26.4 alone: 26.4.1 changes the data version, and is another release to verify.
    assert selected.minecraft_version_range == "[26.4,26.4.1)"


def test_the_26_4_target_pins_fabric():
    fabric = registry().get("fabric")

    assert fabric.version == "0.20.1"
    assert fabric.version_range == ">=0.20.1"
    assert fabric.prism.version == "0.20.1"
    assert fabric.api_version == "0.169.4+26.4"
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
    expected["api"] |= {"version": "0.169.4+26.4", "versionRange": ">=0.169.4+26.4"}

    assert versions[TARGET]["loaders"]["fabric"] == expected
    # 26.3 keeps the Fabric API it was released with.
    assert versions[FORK_TARGET]["loaders"]["fabric"]["api"]["version"] == "0.165.0+26.3"
