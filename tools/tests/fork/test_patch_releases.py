# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""A version of the catalog is a release line, and may build against a patch release of the Minecraft its key names.

NVIDIA's catalog rule is that a version's minecraft.version equals its key. The fork's is that it is the key or a patch
release of it, the key, a dot and a number, so the line 26.4 builds against the hotfix 26.4.1 and keeps its key, its
modules and its -PmcVersion. minecraft.acceptedVersions, a fork field, lists the releases the version's JAR runs on,
oldest first: each the key or a patch release of it, minecraft.version among them; the Fabric metadata depends on
exactly these, and absent means minecraft.version alone. The rules hold wherever the catalog is read: the tools'
loader_registry, .github/scripts/validate-project-state.ps1, packaging/installer.ps1 and settings.gradle, and the build
writes the dependency from the field (gradle/loader-module.gradle). test_catalog_26_4.py pins the values of the line
that uses them."""

import copy
import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from rtx_tools import loader_registry
from rtx_tools.loader_registry import ManifestError

from . import ci
from .installer_bundle import POWERSHELL, Computer, passed, resource_packs, run, write_bundle
from .target import CHECKOUT_PROJECT_STATE, FORK_TARGET, REPO_ROOT

LINE = "26.4"
CATALOG: dict[str, Any] = json.loads(CHECKOUT_PROJECT_STATE.read_text(encoding="utf-8-sig"))
windows = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the validator and the installer")


def with_releases(version: str, accepted: Any = None, *, line: str = LINE) -> dict[str, Any]:
    """The checkout's catalog with the line's minecraft.version and acceptedVersions as given; None drops the field."""
    state = copy.deepcopy(CATALOG)
    minecraft = state["versions"][line]["minecraft"]
    minecraft["version"] = version
    minecraft.pop("acceptedVersions", None)
    if accepted is not None:
        minecraft["acceptedVersions"] = accepted
    return state


def load(tmp_path: Path, state: dict[str, Any]) -> loader_registry.LoaderRegistry:
    (tmp_path / loader_registry.MANIFEST_NAME).write_text(json.dumps(state), encoding="utf-8")
    return loader_registry.load_registry(tmp_path, minecraft_version=LINE)


# --- The rule, as the tools read the catalog -------------------------------------------------------------------------


@pytest.mark.parametrize("version", ["26.4", "26.4.1", "26.4.12"])
def test_a_version_builds_against_its_key_or_a_patch_release_of_it(tmp_path: Path, version: str):
    selected = load(tmp_path, with_releases(version))

    assert (selected.version_id, selected.minecraft_version) == (LINE, version)
    # The key still selects the version for Gradle, and absent acceptedVersions the JAR runs on that release alone.
    assert selected.target_arguments == (f"-PmcVersion={LINE}", "-Ploader=fabric")
    assert selected.minecraft_accepted_versions == (version,)
    assert selected.built is True


@pytest.mark.parametrize("version", ["26.5", "26.3", "26.41", "26.4.1-rc.2", "26.4-pre1", "26.4.x", "26"])
def test_any_other_minecraft_is_refused(tmp_path: Path, version: str):
    with pytest.raises(ManifestError, match=r"must be version key '26\.4' or a patch release of it"):
        load(tmp_path, with_releases(version))


def test_the_release_a_version_runs_on_is_not_another_way_to_select_it(tmp_path: Path):
    state = with_releases("26.4.1", ["26.4", "26.4.1"])
    (tmp_path / loader_registry.MANIFEST_NAME).write_text(json.dumps(state), encoding="utf-8")

    with pytest.raises(ManifestError, match=r"Minecraft 26\.4\.1 is a release version 26\.4 runs on, so select 26\.4"):
        loader_registry.load_registry(tmp_path, minecraft_version="26.4.1")


def test_accepted_versions_list_the_releases_a_jar_runs_on(tmp_path: Path):
    selected = load(tmp_path, with_releases("26.4.2", ["26.4", "26.4.1", "26.4.2"]))

    assert selected.minecraft_accepted_versions == ("26.4", "26.4.1", "26.4.2")


@pytest.mark.parametrize(
    "accepted",
    [
        [],
        "26.4.1",
        ["26.4"],
        ["26.4.1", "26.4"],
        ["26.4", "26.4", "26.4.1"],
        ["26.3", "26.4.1"],
        ["26.4", "26.4.1-rc.2", "26.4.1"],
        ["26.4", "26.5"],
    ],
    ids=["empty", "not-a-list", "without-the-release", "newest-first", "twice", "other-line", "candidate", "next"],
)
def test_accepted_versions_are_validated(tmp_path: Path, accepted: Any):
    with pytest.raises(ManifestError, match=r"minecraft\.acceptedVersions|must be an array of strings"):
        load(tmp_path, with_releases("26.4.1", accepted))


def test_nvidias_entry_and_the_fork_target_build_against_their_keys():
    for version in ("1.21.1", FORK_TARGET):
        entry = CATALOG["versions"][version]["minecraft"]
        assert entry["version"] == version
        assert "acceptedVersions" not in entry


# --- The same rule in the CI validator -------------------------------------------------------------------------------

Change = Callable[[], dict[str, Any]]


@windows
def test_the_validator_accepts_a_line_built_against_its_hotfix(tmp_path: Path):
    validator = ci.scratch_checkout(tmp_path / "checkout", with_releases("26.4.12", ["26.4", "26.4.12"]))

    result, outputs = ci.validate(validator, tmp_path, "-MinecraftVersion", LINE)

    assert result.returncode == 0, result.stdout + result.stderr
    # CI selects the version by its key.
    assert outputs["mcVersionGradleProperty"] == "-PmcVersion=26.4"


@windows
@pytest.mark.parametrize(
    ("state", "message"),
    [
        (lambda: with_releases("26.5"), "versions.26.4.minecraft.version must be its version key or a patch release"),
        (lambda: with_releases("26.4.1-rc.2"), "minecraft.version must be its version key or a patch release"),
        (lambda: with_releases("26.4.1", ["26.4"]), "minecraft.acceptedVersions must list"),
        (lambda: with_releases("26.4.1", ["26.4.1", "26.4"]), "minecraft.acceptedVersions must list"),
        (lambda: with_releases("26.4.1", ["26.3", "26.4.1"]), "minecraft.acceptedVersions must list"),
        (lambda: with_releases("26.4.1", "26.4.1"), "minecraft.acceptedVersions must list"),
    ],
    ids=["other-minecraft", "candidate", "without-the-release", "newest-first", "other-line", "not-a-list"],
)
def test_the_validator_refuses_what_the_tools_refuse(tmp_path: Path, state: Change, message: str):
    validator = ci.scratch_checkout(tmp_path / "checkout", state())

    result, _ = ci.validate(validator, tmp_path)

    assert result.returncode != 0
    assert message in " ".join(result.stderr.split())


# --- The same rule in the installer ----------------------------------------------------------------------------------

LINES = r"""
foreach ($release in @('26.3', '26.4', '26.4.1', '26.4.12', '26.41', '26.5', '1.21.1', '')) {
    Write-Host "Line ${release}: $(Get-MinecraftLine -Version $release)"
}
"""


@windows
def test_the_installer_finds_the_line_a_minecraft_is_on(tmp_path: Path):
    bundle = write_bundle(tmp_path / "bundle", FORK_TARGET, LINE)

    output = passed(run(bundle, Computer(tmp_path / "computer"), code=LINES))

    lines = dict(line.removeprefix("Line ").split(": ", 1) for line in output.splitlines() if line.startswith("Line "))
    assert {release: line.strip() for release, line in lines.items()} == {
        "26.3": "26.3",
        "26.4": "26.4",
        "26.4.1": "26.4",
        "26.4.12": "26.4",
        "26.41": "",
        "26.5": "",
        "1.21.1": "1.21.1",
        "": "",
    }


@windows
def test_the_installer_refuses_a_version_that_builds_against_another_minecraft(tmp_path: Path):
    bundle = write_bundle(tmp_path / "bundle", FORK_TARGET, LINE)
    (bundle.path / "project-state.json").write_text(json.dumps(with_releases("26.5")), encoding="utf-8")

    result = run(bundle, Computer(tmp_path / "computer"), code="Write-Host 'loaded'")

    assert "loaded" not in result.stdout
    error = " ".join((result.stdout + result.stderr).split())
    assert "versions.26.4 must declare minecraft.version (its key or a patch release of it)" in error


@windows
def test_the_migration_selects_a_line_by_any_release_its_jar_runs_on(tmp_path: Path):
    # The installer passes the migration the release it installs, which may be an earlier one of the line that the
    # player's other mods keep the install on: 26.4.1 where the line builds against 26.4.2.
    checkout = tmp_path / "checkout"
    (checkout / "packaging").mkdir(parents=True)
    migration = shutil.copy2(REPO_ROOT / "packaging" / "migrate_resource_packs.ps1", checkout / "packaging")
    state = with_releases("26.4.2", ["26.4", "26.4.1", "26.4.2"])
    (checkout / "project-state.json").write_text(json.dumps(state), encoding="utf-8")
    game = tmp_path / "game"
    game.mkdir()

    def migrate(named: str) -> subprocess.CompletedProcess[str]:
        (game / "options.txt").write_bytes((resource_packs("fabric", "vanilla") + "\n").encode())
        command = [*POWERSHELL, "-File", str(migration), "-McDir", str(game), "-LegacyPackName", "RtxRemix-LabPBR"]
        command += ["-MinecraftVersion", named, "-ModLoader", "Fabric"]
        return subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", check=False)

    for named in (LINE, "26.4.1", "26.4.2"):
        result = migrate(named)
        assert result.returncode == 0, result.stdout + result.stderr
        # The line lists no Fabric pack, whichever of its releases names it.
        assert (game / "options.txt").read_bytes().decode() == resource_packs("vanilla") + "\n", named
    refused = migrate("26.4.3")
    assert refused.returncode != 0
    assert "Minecraft version '26.4.3' has no loader catalog" in " ".join(refused.stderr.split())


# --- The build writes the dependency from the catalog ------------------------------------------------------------


def test_gradle_validates_the_rule_and_writes_the_dependency_from_the_accepted_versions():
    settings = (REPO_ROOT / "settings.gradle").read_text(encoding="utf-8")
    convention = (REPO_ROOT / "gradle" / "loader-module.gradle").read_text(encoding="utf-8")
    template = REPO_ROOT / "versions" / FORK_TARGET / "fabric" / "src" / "main" / "resources" / "fabric.mod.json"

    assert "must be ${state.versionId} or a patch release of it" in settings
    assert "minecraft.acceptedVersions must list" in settings
    # NVIDIA's template names the one release, and the build puts the accepted ones in its place and checks them.
    assert json.loads(template.read_text(encoding="utf-8"))["depends"]["minecraft"] == "${minecraftVersion}"
    assert "def acceptedMinecraftVersions = state.minecraft.acceptedVersions ?: [state.minecraft.version]" in convention
    assert "line.replace(namedMinecraftDependency, acceptedMinecraftDependency)" in convention
    assert "if (written != acceptedMinecraftVersions) {" in convention


@pytest.mark.parametrize("version", CATALOG["builtVersions"])
def test_the_built_fabric_metadata_depends_on_exactly_the_accepted_releases(version: str):
    loader = CATALOG["versions"][version]["loaders"]["fabric"]
    built = REPO_ROOT / loader["module"] / "build" / "resources" / "main" / loader["metadataFile"]
    if not built.is_file():
        pytest.skip(f"Minecraft {version} has not been built in this checkout")
    resources = REPO_ROOT / CATALOG["versions"][FORK_TARGET]["loaders"]["fabric"]["module"] / "src" / "main"
    template = json.loads((resources / "resources" / loader["metadataFile"]).read_text(encoding="utf-8"))
    minecraft = CATALOG["versions"][version]["minecraft"]
    accepted = minecraft.get("acceptedVersions", [minecraft["version"]])

    depends = json.loads(built.read_text(encoding="utf-8"))["depends"]

    # One release is the string NVIDIA's template writes, byte for byte as before; several are an array of exact ones.
    expected = accepted[0] if len(accepted) == 1 else accepted
    assert depends["minecraft"] == expected
    assert set(depends) == set(template["depends"])
    if len(accepted) == 1:
        assert f'"minecraft": "{accepted[0]}",' in built.read_text(encoding="utf-8")
