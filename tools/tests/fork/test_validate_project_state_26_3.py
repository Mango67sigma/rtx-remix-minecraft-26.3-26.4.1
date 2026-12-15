# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

""".github/scripts/validate-project-state.ps1 on the fork's catalog, run under Windows PowerShell 5.1 as the build,
check and release workflows run it.

The catalog's builtVersions names what this checkout builds, tests and releases: 26.3, and 26.4 once its port is
finished. NVIDIA's 1.21.1 targets stay declared and validated, as does a version of the fork that is not built yet, but
the CI matrix and the release target come only from built versions. test_ci_built_versions.py holds what CI makes of
more than one built version."""

import copy
import json
import os
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from rtx_tools.benchmark import util

from .ci import VALIDATOR, scratch_checkout, validate
from .target import FORK_TARGET, catalog_building

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the validator")

CATALOG = json.loads((util.PROJECT_DIR / "project-state.json").read_text(encoding="utf-8"))
BUILT = CATALOG["builtVersions"]


def test_the_ci_matrix_holds_the_26_3_fabric_target_and_only_built_versions(tmp_path: Path):
    result, outputs = validate(VALIDATOR, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    rows = json.loads(outputs["matrix"])["include"]
    fabric_26_3 = {
        "minecraftVersion": "26.3",
        "loader": "fabric",
        "javaTarget": 25,
        "supportTier": "primary",
        "loaderSupportTier": "active",
        "buildTask": ":versions:26.3:fabric:build",
        "testTask": ":versions:26.3:fabric:test",
        "packageTask": ":versions:26.3:fabric:package",
    }
    assert fabric_26_3 in rows
    # One Fabric target for each version the checkout builds, and none for a version it only declares.
    assert FORK_TARGET in BUILT and "1.21.1" not in BUILT
    assert sorted((row["minecraftVersion"], row["loader"]) for row in rows) == sorted(
        (version, "fabric") for version in BUILT
    )
    # The package matrix is the same targets, each packaged once as the universal JAR.
    assert json.loads(outputs["packageMatrix"])["include"] == [
        {
            **row,
            "architecture": "universal",
            "packageVerifyTask": f":versions:{row['minecraftVersion']}:fabric:verifyPackageJarUniversal",
        }
        for row in rows
    ]
    # The release workflow's empty minecraft_version input selects the default, and its Java comes from the target.
    assert outputs["minecraftVersion"] == "26.3"
    assert outputs["defaultMinecraftVersion"] == "26.3"
    assert outputs["javaTarget"] == "25"
    assert outputs["modVersion"] == CATALOG["mod"]["version"]
    assert outputs["builtVersions"] == ",".join(BUILT)
    # The carried 1.21.1 targets and every declared target of the fork are validated, built or not.
    assert outputs["versionMatrix"] == "1.21.1:fabric,forge,neoforge;26.3:fabric;26.4:fabric"
    # The summary line says what is built and which version compiles another's sources.
    assert (
        f"Built versions: {', '.join(BUILT)}. Minecraft 26.4 inherits the sources of Minecraft 26.3." in result.stdout
    )


def test_a_version_carried_from_upstream_is_never_a_release_target(tmp_path: Path):
    result, _ = validate(VALIDATOR, tmp_path, "-MinecraftVersion", "1.21.1")

    assert result.returncode != 0
    assert "Minecraft 1.21.1 is declared in project-state.json but not built in this checkout" in result.stderr


@pytest.mark.parametrize("version", ["1.21.1", "26.4"])
def test_a_version_that_is_not_built_is_never_a_release_target(tmp_path: Path, version: str):
    # A catalog that builds 26.3 alone, whatever the checkout's own builds today.
    validator = scratch_checkout(tmp_path / "checkout", catalog_building(FORK_TARGET))

    result, _ = validate(validator, tmp_path, "-MinecraftVersion", version)

    assert result.returncode != 0
    assert f"Minecraft {version} is declared in project-state.json but not built in this checkout" in result.stderr
    assert "Built versions: 26.3." in result.stderr


Checkout = Callable[[dict[str, Any]], Path]


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    """A checkout holding the validator, `state` as its project-state.json, and the directories the state names."""
    return lambda state: scratch_checkout(tmp_path / "checkout", state)


def test_without_built_versions_every_declared_target_is_in_the_matrix(checkout: Checkout, tmp_path: Path):
    state = copy.deepcopy(CATALOG)
    del state["builtVersions"]

    result, outputs = validate(checkout(state), tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    rows = [(row["minecraftVersion"], row["loader"]) for row in json.loads(outputs["matrix"])["include"]]
    assert rows == [
        ("1.21.1", "fabric"),
        ("1.21.1", "forge"),
        ("1.21.1", "neoforge"),
        ("26.3", "fabric"),
        ("26.4", "fabric"),
    ]
    package_rows = [(row["minecraftVersion"], row["loader"]) for row in json.loads(outputs["packageMatrix"])["include"]]
    assert package_rows == rows


def broken(change: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    state = copy.deepcopy(CATALOG)
    change(state)
    return state


def unset_default(state: dict[str, Any]) -> None:
    state["builtVersions"] = ["1.21.1"]


def undeclared(state: dict[str, Any]) -> None:
    state["builtVersions"] = ["26.3", "9.9"]


def listed_twice(state: dict[str, Any]) -> None:
    state["builtVersions"] = ["26.3", "26.3"]


def not_a_flag(state: dict[str, Any]) -> None:
    state["versions"]["26.3"]["loaders"]["fabric"]["builtinResourcePackListed"] = "no"


def bad_pack_format(state: dict[str, Any]) -> None:
    state["versions"]["26.3"]["minecraft"]["resourcePackFormat"] = 0


def escaping_core(state: dict[str, Any]) -> None:
    state["versions"]["26.3"]["rendererCore"] = "../renderer-core"


def base_is_itself(state: dict[str, Any]) -> None:
    state["versions"]["26.4"]["sourceBase"] = "26.4"


def base_is_undeclared(state: dict[str, Any]) -> None:
    state["versions"]["26.4"]["sourceBase"] = "9.9"


def base_is_not_a_string(state: dict[str, Any]) -> None:
    state["versions"]["26.4"]["sourceBase"] = 26.3


def base_inherits_too(state: dict[str, Any]) -> None:
    state["versions"]["26.3"]["sourceBase"] = "1.21.1"


def base_lacks_loaders(state: dict[str, Any]) -> None:
    state["versions"]["1.21.1"]["sourceBase"] = "26.3"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (unset_default, "defaultMinecraftVersion '26.3' must be listed in builtVersions"),
        (undeclared, "builtVersions entry '9.9' is not a declared version"),
        (listed_twice, "builtVersions lists '26.3' twice"),
        (not_a_flag, "builtinResourcePackListed must be a boolean"),
        (bad_pack_format, "resourcePackFormat must be a positive integer"),
        (escaping_core, "rendererCore must be a repository-relative path"),
        (base_is_itself, "versions.26.4.sourceBase must name another declared version"),
        (base_is_undeclared, "versions.26.4.sourceBase must name another declared version"),
        (base_is_not_a_string, "versions.26.4.sourceBase must be a non-empty string"),
        (base_inherits_too, "versions.26.4.sourceBase '26.3' has a sourceBase of its own"),
        (base_lacks_loaders, "versions.1.21.1.sourceBase '26.3' does not declare the loaders forge, neoforge"),
    ],
    ids=[
        "default-not-built",
        "undeclared",
        "twice",
        "listed-flag",
        "pack-format",
        "renderer-core",
        "base-itself",
        "base-undeclared",
        "base-not-a-string",
        "base-inherits",
        "base-lacks-loaders",
    ],
)
def test_the_fork_fields_are_validated(
    checkout: Checkout, tmp_path: Path, change: Callable[[dict[str, Any]], None], message: str
):
    result, _ = validate(checkout(broken(change)), tmp_path)

    assert result.returncode != 0
    assert message in result.stderr


def test_a_missing_renderer_core_is_refused(checkout: Checkout, tmp_path: Path):
    validator = checkout(CATALOG)
    shutil.rmtree(validator.parents[2] / CATALOG["versions"]["26.3"]["rendererCore"])

    result, _ = validate(validator, tmp_path)

    assert result.returncode != 0
    assert "Renderer core 'versions/26.3/renderer-core' of Minecraft 26.3 does not exist" in result.stderr


def test_a_version_with_a_source_base_compiles_its_bases_renderer_core(checkout: Checkout, tmp_path: Path):
    # 26.4 names no rendererCore, so it is its base's, not the shared renderer-core/. Declared first, it is the
    # version the validator reaches first.
    state = copy.deepcopy(CATALOG)
    assert "rendererCore" not in state["versions"]["26.4"]
    state["versions"] = {version: state["versions"][version] for version in ("26.4", "26.3", "1.21.1")}
    validator = checkout(state)
    shutil.rmtree(validator.parents[2] / CATALOG["versions"]["26.3"]["rendererCore"])

    result, _ = validate(validator, tmp_path)

    assert result.returncode != 0
    assert "Renderer core 'versions/26.3/renderer-core' of Minecraft 26.4 does not exist" in result.stderr


def test_a_version_with_a_source_base_may_name_its_own_renderer_core(checkout: Checkout, tmp_path: Path):
    state = copy.deepcopy(CATALOG)
    state["versions"]["26.4"]["rendererCore"] = "versions/26.4/renderer-core"
    validator = checkout(state)

    result, _ = validate(validator, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr

    shutil.rmtree(validator.parents[2] / "versions" / "26.4" / "renderer-core")
    result, _ = validate(validator, tmp_path)

    assert result.returncode != 0
    assert "Renderer core 'versions/26.4/renderer-core' of Minecraft 26.4 does not exist" in result.stderr
