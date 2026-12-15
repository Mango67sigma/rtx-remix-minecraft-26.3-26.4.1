# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

""".github/scripts/validate-project-state.ps1 on the fork's catalog, run under Windows PowerShell 5.1 as the build,
check and release workflows run it.

The catalog's builtVersions names what this checkout builds, tests and releases: 26.3. NVIDIA's 1.21.1 targets and the
fork's 26.4, whose port is not finished, stay declared and validated, but the CI matrix and the release target come
only from built versions."""

import copy
import json
import os
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from rtx_tools.benchmark import util

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the validator")

VALIDATOR = util.PROJECT_DIR / ".github" / "scripts" / "validate-project-state.ps1"
CATALOG = json.loads((util.PROJECT_DIR / "project-state.json").read_text(encoding="utf-8"))


def validate(
    validator: Path, tmp_path: Path, *arguments: str
) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
    output = tmp_path / "github-output.txt"
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(validator),
            "-GitHubOutput",
            str(output),
            *arguments,
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    values = {}
    if output.exists():
        for line in output.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.partition("=")
            values[key] = value
    return result, values


def test_the_ci_matrix_is_the_26_3_fabric_target_alone(tmp_path: Path):
    result, outputs = validate(VALIDATOR, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(outputs["matrix"]) == {
        "include": [
            {
                "minecraftVersion": "26.3",
                "loader": "fabric",
                "javaTarget": 25,
                "supportTier": "primary",
                "loaderSupportTier": "active",
                "buildTask": ":versions:26.3:fabric:build",
                "testTask": ":versions:26.3:fabric:test",
                "packageTask": ":versions:26.3:fabric:package",
            }
        ]
    }
    # The package matrix is the same target, packaged once as the universal JAR.
    assert json.loads(outputs["packageMatrix"]) == {
        "include": [
            {
                **json.loads(outputs["matrix"])["include"][0],
                "architecture": "universal",
                "packageVerifyTask": ":versions:26.3:fabric:verifyPackageJarUniversal",
            }
        ]
    }
    # The release workflow's empty minecraft_version input selects the default, and its Java comes from the target.
    assert outputs["minecraftVersion"] == "26.3"
    assert outputs["defaultMinecraftVersion"] == "26.3"
    assert outputs["javaTarget"] == "25"
    assert outputs["modVersion"] == CATALOG["mod"]["version"]
    # The carried 1.21.1 targets and the declared 26.4 target are still validated.
    assert outputs["versionMatrix"] == "1.21.1:fabric,forge,neoforge;26.3:fabric;26.4:fabric"
    # The summary line says what is built and which version compiles another's sources.
    assert "Built versions: 26.3. Minecraft 26.4 inherits the sources of Minecraft 26.3." in result.stdout


@pytest.mark.parametrize("version", ["1.21.1", "26.4"])
def test_a_version_that_is_not_built_is_never_a_release_target(tmp_path: Path, version: str):
    result, _ = validate(VALIDATOR, tmp_path, "-MinecraftVersion", version)

    assert result.returncode != 0
    assert f"Minecraft {version} is declared in project-state.json but not built in this checkout" in result.stderr


Checkout = Callable[[dict[str, Any]], Path]


@pytest.fixture
def checkout(tmp_path: Path) -> Checkout:
    """A checkout holding the validator, `state` as its project-state.json, and the directories the state names."""

    def make(state: dict[str, Any]) -> Path:
        root = tmp_path / "checkout"
        scripts = root / ".github" / "scripts"
        scripts.mkdir(parents=True)
        shutil.copy2(VALIDATOR, scripts / VALIDATOR.name)
        (root / "project-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        for version in state["versions"].values():
            (root / version["minecraft"]["module"]).mkdir(parents=True, exist_ok=True)
            core = root / version.get("rendererCore", "renderer-core")
            core.mkdir(parents=True, exist_ok=True)
            for loader in version["loaders"].values():
                module = root / loader["module"]
                module.mkdir(parents=True, exist_ok=True)
                (module / "build.gradle").write_text("", encoding="utf-8")
        return scripts / VALIDATOR.name

    return make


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
