# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The 26.4 target's data version, resource pack format and optional mods agree with what fixes them: the pinned
game's own client jar and the mods' builds for 26.4. The target builds against the hotfix 26.4.1, so its pinned game is
26.4.1's client jar."""

import json
import os
import re
import zipfile
from pathlib import Path

import pytest

from rtx_tools import loader_registry

from .target import FORK_TARGET, REPO_ROOT, cached_client_version_json

TARGET = "26.4"
REGISTRY = loader_registry.load_registry(REPO_ROOT, minecraft_version=TARGET)
SUPPORT_SOURCE = "com/nvidia/rtxremix/minecraft/lod/dh/DistantHorizonsSupport.java"


def optional_mods(version: str) -> dict[str, str]:
    """The compile-only Modrinth coordinates a version's Fabric module names, by project."""
    module = loader_registry.load_registry(REPO_ROOT, minecraft_version=version).get("fabric").module
    build = (REPO_ROOT / module / "build.gradle").read_text(encoding="utf-8")
    return dict(re.findall(r'(?m)^\s*compileOnly "maven\.modrinth:([a-z]+):([^"]+)"$', build))


def test_options_data_version_is_the_one_of_the_pinned_game():
    version = cached_client_version_json(REGISTRY.minecraft_version)
    if version is None:
        pytest.skip("Loom has not cached the Minecraft 26.4.1 client jar on this machine")

    assert (version["id"], version["world_version"]) == (REGISTRY.minecraft_version, REGISTRY.minecraft_data_version)


def test_resource_pack_format_is_the_one_of_the_pinned_game():
    version = cached_client_version_json(REGISTRY.minecraft_version)
    if version is None:
        pytest.skip("Loom has not cached the Minecraft 26.4.1 client jar on this machine")

    assert version["pack_version"]["resource_major"] == REGISTRY.resource_pack_format


def test_26_4_compiles_against_entity_cullings_build_for_it():
    # Modrinth version ids: X1g3VhTx is Entity Culling 1.11.3 for 26.3, kPeEL9g4 is 1.12.3 for 26.4.
    assert optional_mods(FORK_TARGET)["entityculling"] == "X1g3VhTx"
    assert optional_mods(TARGET)["entityculling"] == "kPeEL9g4"


def test_26_4_compiles_against_the_distant_horizons_the_mod_supports():
    # 26.3 supports exactly Distant Horizons 3.3.4, which has no build for 26.4; 26.4 supports exactly 3.4.1 and
    # compiles its own capture hooks against 3.4.1's build for 26.4 (Modrinth version id 6z84fgxm).
    assert optional_mods(FORK_TARGET)["distanthorizons"] == "3.3.4-26.3"
    assert optional_mods(TARGET)["distanthorizons"] == "3.4.1-26.4"


def test_each_version_supports_the_distant_horizons_it_compiles_against():
    # The gate admits the one version whose internals the hooks follow, and each version holds its own gate; the pin
    # is the supported version's build for that Minecraft version.
    for version in (FORK_TARGET, TARGET):
        module = loader_registry.load_registry(REPO_ROOT, minecraft_version=version).minecraft_module
        support = (REPO_ROOT / module / "main" / "java" / SUPPORT_SOURCE).read_text(encoding="utf-8")
        supported = re.search(r'SUPPORTED_VERSION = "([^"]+)"', support)
        assert supported is not None, version
        assert optional_mods(version)["distanthorizons"] == f"{supported.group(1)}-{version}"


def cached_modrinth_jar(project: str, version: str) -> Path | None:
    """The jar of a Modrinth project's version as Gradle caches it, or None before a build fetched it."""
    gradle_home = os.environ.get("GRADLE_USER_HOME")
    home = Path(gradle_home) if gradle_home else Path.home() / ".gradle"
    found = sorted((home / "caches" / "modules-2" / "files-2.1" / "maven.modrinth" / project / version).glob("*/*.jar"))
    return next((jar for jar in found if not jar.name.endswith("-sources.jar")), None)


def test_the_distant_horizons_build_runs_on_a_release_the_jar_accepts_and_not_on_the_pinned_one():
    # Distant Horizons 3.4.1-26.4 depends on Minecraft 26.4 alone and has no build for 26.4.1, so a player who wants it
    # stays on 26.4, which the line's JAR accepts, and fabricDistantHorizonsTest applies the capture mixins to it with
    # Fabric Loader told that the game is that release (gradle/fabric-module.gradle).
    jar = cached_modrinth_jar("distanthorizons", optional_mods(TARGET)["distanthorizons"])
    if jar is None:
        pytest.skip("Gradle has not cached Distant Horizons 3.4.1-26.4 on this machine")

    with zipfile.ZipFile(jar) as archive:
        named = json.loads(archive.read("fabric.mod.json"))["depends"]["minecraft"]

    assert named == ["26.4"]
    assert set(named) <= set(REGISTRY.minecraft_accepted_versions)
    assert REGISTRY.minecraft_version not in named
