# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The 26.3 target's Java major, data version and resource pack format agree with what fixes them: the catalog, the
mod's metadata and mixin configs, the shared loader convention, and the pinned game's own client jar."""

import json
import re

import pytest

from rtx_tools import prism

from .target import REPO_ROOT, cached_client_version_json, fork_registry

REGISTRY = fork_registry()
FABRIC = REGISTRY.get("fabric")
MINECRAFT_RESOURCES = REPO_ROOT / REGISTRY.minecraft_module / "main" / "resources"
FABRIC_METADATA = REPO_ROOT / FABRIC.module / "src" / "main" / "resources" / FABRIC.metadata_file
# The Fabric build every Minecraft version of the fork shares; versions/26.3/fabric/build.gradle applies it.
FABRIC_MODULE_SCRIPT = REPO_ROOT / "gradle" / "fabric-module.gradle"


def test_the_catalog_targets_java_25():
    # Minecraft 26.3 runs on Java 25 and Prism refuses any other major for it (compatibleJavaMajors).
    assert REGISTRY.java_target == 25


def test_the_build_runs_on_gradle_9_9_4_with_loom_1_20_2():
    # Minecraft 26.4 needs Loom 1.20, which needs Gradle 9.9; one wrapper serves the checkout, so 26.3 moves with it.
    wrapper = (REPO_ROOT / "gradle" / "wrapper" / "gradle-wrapper.properties").read_text(encoding="utf-8")
    properties = dict(line.split("=", 1) for line in wrapper.splitlines() if "=" in line and not line.startswith("#"))

    assert properties["distributionUrl"] == r"https\://services.gradle.org/distributions/gradle-9.9.4-bin.zip"
    assert properties["distributionSha256Sum"] == "b2e9488498a2495d12f499d55c9a16fc48b1961ef051d384e13276e333de9f9b"
    assert properties["validateDistributionUrl"] == "true"
    assert properties["networkTimeout"] == "10000"
    assert FABRIC.gradle_plugin_id == "net.fabricmc.fabric-loom"
    assert FABRIC.gradle_plugin_version == "1.20.2"


def test_every_mixin_config_has_the_targets_compatibility_level():
    configs = sorted(MINECRAFT_RESOURCES.glob("*.mixins.json"))
    assert [path.name for path in configs] == [
        "rtx-remix-renderer.distanthorizons.mixins.json",
        "rtx-remix-renderer.entityculling.mixins.json",
        "rtx-remix-renderer.mixins.json",
        "rtx-remix-renderer.version.mixins.json",
    ]
    for path in configs:
        level = json.loads(path.read_text(encoding="utf-8"))["compatibilityLevel"]
        assert level == f"JAVA_{REGISTRY.java_target}", path.name


def test_fabric_metadata_takes_its_pins_from_the_catalog():
    metadata = json.loads(FABRIC_METADATA.read_text(encoding="utf-8"))

    assert metadata["id"] == REGISTRY.mod_id
    assert metadata["depends"]["minecraft"] == "${minecraftVersion}"
    assert metadata["depends"]["fabricloader"] == "${loaderVersionRange}"
    assert metadata["depends"]["fabric-api"] == "${apiVersionRange}"
    assert metadata["depends"]["java"] in ("${javaTarget}", ">=${javaTarget}", f">={REGISTRY.java_target}")
    for mixin_config in metadata["mixins"]:
        assert (MINECRAFT_RESOURCES / mixin_config).is_file(), mixin_config


def test_the_loader_convention_compiles_for_the_catalogs_java_target():
    convention = (REPO_ROOT / "gradle" / "loader-module.gradle").read_text(encoding="utf-8")

    assert re.search(r"JavaLanguageVersion\.of\(javaTarget\)", convention)
    assert re.search(r"options\.release\s*=\s*javaTarget", convention)


def test_options_data_version_is_the_one_of_the_pinned_game():
    version = cached_client_version_json(REGISTRY.minecraft_version)
    if version is None:
        pytest.skip("Loom has not cached the pinned Minecraft client jar on this machine")

    # The tools stamp options.txt with the catalog's dataVersion, as the installer does.
    assert version["world_version"] == REGISTRY.minecraft_data_version


def test_resource_pack_format_is_the_one_of_the_pinned_game():
    version = cached_client_version_json(REGISTRY.minecraft_version)
    if version is None:
        pytest.skip("Loom has not cached the pinned Minecraft client jar on this machine")

    # The format the tools declare in the staged art pack and the build declares in the Materials zip.
    assert version["pack_version"]["resource_major"] == REGISTRY.resource_pack_format


def test_the_materials_zip_declares_the_targets_resource_pack_format():
    # The release's Materials zip and the art pack the tools stage are the same pack, so both declare the catalog's
    # format; build.gradle reads it from the selected target and leaves a target without one as the pack's authors set.
    build = (REPO_ROOT / "build.gradle").read_text(encoding="utf-8")

    assert "minecraft.resourcePackFormat" in build
    for statement in (
        "meta.pack.remove('pack_format')",
        "meta.pack.remove('supported_formats')",
        "meta.pack.min_format = materialsPackFormat",
        "meta.pack.max_format = materialsPackFormat",
    ):
        assert statement in build, statement

    # The format is a task input, so a catalog bump rewrites the pack.mcmeta the Materials zip carries.
    meta = re.search(r"(?ms)^def materialsPackMetaTask = tasks\.register\('materialsPackMeta'\) \{(.+?)^\}", build)
    assert meta is not None, "build.gradle registers no materialsPackMeta task"
    assert "inputs.property('resourcePackFormat', materialsPackFormat)" in meta.group(1)
    assert "declareMaterialsPackFormat(meta)" in meta.group(1)


def test_the_fabric_package_is_named_by_the_catalogs_pattern():
    # The shared loader convention names every distributable from packagedArtifact, as for NVIDIA's targets: one
    # universal JAR by default, one architecture with -Parch, and no build timestamp in either name.
    state = json.loads((REPO_ROOT / "project-state.json").read_text(encoding="utf-8"))
    fabric = state["versions"][REGISTRY.minecraft_version]["loaders"]["fabric"]
    assert state["architectures"] == ["win64"]
    assert fabric["packagedArtifact"] == {
        "directory": f"{FABRIC.module}/build/distributions",
        "pattern": "rtx-remix-renderer-{modVersion}-mc{minecraftVersion}-fabric-{architecture}.jar",
    }

    convention = (REPO_ROOT / "gradle" / "loader-module.gradle").read_text(encoding="utf-8")
    assert "loader.packagedArtifact.pattern" in convention
    assert "? [universal: supportedRuntimeArches]" in convention


def test_the_fabric_build_reports_its_package_architectures_as_nvidias_does():
    # gradle/fabric-module.gradle, which versions/26.3/fabric/build.gradle applies, is the counterpart of NVIDIA's
    # 1.21.1 Fabric build; the architecture report follows the universal and single-architecture package names.
    assert "apply from: rootProject.file('gradle/fabric-module.gradle')" in (
        REPO_ROOT / FABRIC.module / "build.gradle"
    ).read_text(encoding="utf-8")
    ours = FABRIC_MODULE_SCRIPT.read_text(encoding="utf-8")
    nvidias = (REPO_ROOT / "versions" / "1.21.1" / "fabric" / "build.gradle").read_text(encoding="utf-8")
    report = re.compile(r"(?ms)^def isNarrowedArchBuild = .+?\)\)$")

    ours_report = report.search(ours)
    assert ours_report is not None, "gradle/fabric-module.gradle does not report its package architectures"
    nvidias_report = report.search(nvidias)
    if nvidias_report is not None:
        assert ours_report.group(0).splitlines() == nvidias_report.group(0).splitlines()
    assert "fat JAR" not in ours


def test_the_dev_client_runs_with_the_installers_recommended_jvm_arguments():
    # AGENTS.md: the unconditional vmArgs of the Fabric run, in the script the fork's Fabric modules share, and
    # RECOMMENDED_JVM_ARGS stay identical.
    build = FABRIC_MODULE_SCRIPT.read_text(encoding="utf-8")
    statement = re.search(r'^\s*vmArgs\s+((?:"[^"]*"\s*,\s*)*"[^"]*")', build, re.MULTILINE)
    assert statement is not None, "gradle/fabric-module.gradle has no vmArgs statement"

    assert re.findall(r'"([^"]*)"', statement.group(1)) == prism.recommended_jvm_args()
    # The arguments live once: the module's own build.gradle sets none.
    assert "vmArgs" not in (REPO_ROOT / FABRIC.module / "build.gradle").read_text(encoding="utf-8")
