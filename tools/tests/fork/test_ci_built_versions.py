# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""CI for a checkout that builds more than one Minecraft version, whichever versions its catalog builds today.

The build workflow takes its matrix from builtVersions through validate-project-state.ps1, so a catalog that builds
26.3 and 26.4 gets a build-and-test job and a package job for each, and each job passes its own version to Gradle as
one quoted argument. Nothing in the workflows is keyed to a single version: they name none, keep no state between jobs,
and upload nothing from a matrix job. The release workflow builds one release of every built version: each built
version other than the default one in a Gradle invocation of its own, then the default one, which assembles the
release (test_release_assembly.py)."""

import json
import os
import re
from pathlib import Path
from typing import Any

import pytest

from rtx_tools import release

from . import ci
from .target import FORK_TARGET, catalog_building, registry_for

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the CI scripts")

BUILD = ci.WORKFLOWS / "build.yml"
RELEASE = ci.WORKFLOWS / "release.yml"
SECOND = "26.4"
BOTH = (FORK_TARGET, SECOND)


def expected_row(version: str) -> dict[str, Any]:
    registry = registry_for(version)
    return {
        "minecraftVersion": version,
        "loader": "fabric",
        "javaTarget": registry.java_target,
        "supportTier": registry.support_tier,
        "loaderSupportTier": "active",
        "buildTask": f":versions:{version}:fabric:build",
        "testTask": f":versions:{version}:fabric:test",
        "packageTask": f":versions:{version}:fabric:package",
    }


@pytest.fixture
def both_built(tmp_path: Path) -> Path:
    """The validator of a checkout whose catalog builds 26.3 and 26.4."""
    return ci.scratch_checkout(tmp_path / "checkout", catalog_building(*BOTH))


def matrices(validator: Path, tmp_path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    result, outputs = ci.validate(validator, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(outputs["matrix"])["include"], json.loads(outputs["packageMatrix"])["include"]


def test_the_matrix_has_a_build_job_and_a_package_job_for_each_built_version(both_built: Path, tmp_path: Path):
    result, outputs = ci.validate(both_built, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(outputs["matrix"]) == {"include": [expected_row(version) for version in BOTH]}
    assert json.loads(outputs["packageMatrix"]) == {
        "include": [
            {
                **expected_row(version),
                "architecture": "universal",
                "packageVerifyTask": f":versions:{version}:fabric:verifyPackageJarUniversal",
            }
            for version in BOTH
        ]
    }
    assert outputs["builtVersions"] == "26.3,26.4"
    assert "Built versions: 26.3, 26.4." in result.stdout
    # The version another one inherits is built in a job of its own, not as part of its inheritor's.
    assert "Minecraft 26.4 inherits the sources of Minecraft 26.3." in result.stdout


def test_the_matrix_follows_whatever_the_catalog_builds(tmp_path: Path):
    for index, built in enumerate([(FORK_TARGET,), BOTH, (SECOND, FORK_TARGET)]):
        validator = ci.scratch_checkout(tmp_path / f"checkout-{index}", catalog_building(*built))

        rows, package_rows = matrices(validator, tmp_path)

        # In the catalog's own order, whichever order builtVersions lists them in.
        expected = [version for version in BOTH if version in built]
        assert [row["minecraftVersion"] for row in rows] == expected
        assert [row["minecraftVersion"] for row in package_rows] == expected


def test_each_matrix_job_validates_and_selects_its_own_version(both_built: Path, tmp_path: Path):
    rows, _ = matrices(both_built, tmp_path)
    for row in rows:
        environment = tmp_path / f"github-env-{row['minecraftVersion']}.txt"

        result, outputs = ci.validate(
            both_built,
            tmp_path,
            "-MinecraftVersion",
            row["minecraftVersion"],
            "-ModLoader",
            row["loader"],
            "-GitHubEnvironment",
            str(environment),
        )

        assert result.returncode == 0, result.stdout + result.stderr
        assert outputs["minecraftVersion"] == row["minecraftVersion"]
        assert outputs["javaTarget"] == str(row["javaTarget"])
        assert outputs["mcVersionGradleProperty"] == f"-PmcVersion={row['minecraftVersion']}"
        assert outputs["loaderGradleProperty"] == "-Ploader=fabric"
        values = ci.written_values(environment)
        assert values["PROJECT_MINECRAFT_VERSION"] == row["minecraftVersion"]
        assert values["PROJECT_GRADLE_TASKS"] == " ".join((row["buildTask"], row["testTask"], row["packageTask"]))
        assert values["PROJECT_BUILT_VERSIONS"] == "26.3,26.4"


def matrix_context(row: dict[str, Any]) -> dict[str, str]:
    return {f"matrix.{key}": str(value) for key, value in row.items()}


def test_each_build_job_runs_its_own_tasks_with_its_own_quoted_version(both_built: Path, tmp_path: Path):
    rows, _ = matrices(both_built, tmp_path)
    build_step = ci.step(BUILD, "targets", "Build and test target")
    for row in rows:
        workspace = ci.stub_gradle(tmp_path / f"build-{row['minecraftVersion']}")

        result = ci.run_step(build_step, workspace, ci.step_environment(build_step, matrix_context(row)))

        assert result.returncode == 0, result.stdout + result.stderr
        # One call, and the dotted version reaches Gradle whole: PowerShell splits an unquoted -PmcVersion=26.4.
        assert ci.gradle_calls(workspace) == [
            [
                f":versions:{row['minecraftVersion']}:fabric:build",
                f":versions:{row['minecraftVersion']}:fabric:test",
                f"-PmcVersion={row['minecraftVersion']}",
                "-Ploader=fabric",
            ]
        ]


def test_each_package_job_packages_its_own_version(both_built: Path, tmp_path: Path):
    _, package_rows = matrices(both_built, tmp_path)
    package_step = ci.step(BUILD, "packages", "Package universal target")
    for row in package_rows:
        workspace = ci.stub_gradle(tmp_path / f"package-{row['minecraftVersion']}")

        result = ci.run_step(package_step, workspace, ci.step_environment(package_step, matrix_context(row)))

        assert result.returncode == 0, result.stdout + result.stderr
        assert ci.gradle_calls(workspace) == [
            [
                f":versions:{row['minecraftVersion']}:fabric:verifyPackageJarUniversal",
                f"-PmcVersion={row['minecraftVersion']}",
                "-Ploader=fabric",
            ]
        ]


def test_a_matrix_job_whose_gradle_fails_fails(both_built: Path, tmp_path: Path):
    rows, _ = matrices(both_built, tmp_path)
    build_step = ci.step(BUILD, "targets", "Build and test target")
    workspace = tmp_path / "failing"
    workspace.mkdir()
    (workspace / "gradlew.bat").write_text("@echo off\r\nexit /b 7\r\n", encoding="ascii")

    result = ci.run_step(build_step, workspace, ci.step_environment(build_step, matrix_context(rows[-1])))

    assert result.returncode == 7


def test_both_matrix_jobs_take_every_row_and_one_versions_failure_leaves_the_other_running():
    for name, matrix in (("targets", "matrix"), ("packages", "packageMatrix")):
        lines = ci.job(BUILD, name)
        assert f"      matrix: ${{{{ fromJSON(needs.catalog.outputs.{matrix}) }}}}" in lines
        assert "      fail-fast: false" in lines
        # The job is named for its version, so two versions' jobs are told apart in a run.
        assert any(line.startswith("    name: ") and "${{ matrix.minecraftVersion }}" in line for line in lines)
        # Each job sets up the Java its own version targets.
        assert "          java-version: ${{ matrix.javaTarget }}" in lines
    # Both gates need every matrix job: a matrix job's result is success only when all of its rows pass.
    assert "    needs: [catalog, targets, packages]" in ci.job(BUILD, "build")
    assert "    needs: [catalog, targets, tooling]" in ci.job(BUILD, "check")


def test_no_workflow_or_ci_script_names_a_minecraft_version():
    declared = registry_for(FORK_TARGET).available_versions
    for path in (*sorted(ci.WORKFLOWS.glob("*.yml")), *sorted((ci.GITHUB / "scripts").glob("*.ps1"))):
        text = path.read_text(encoding="utf-8")
        named = [version for version in declared if re.search(rf"(?<![\w.]){re.escape(version)}(?![\w.])", text)]
        assert not named, f"{path.name} names Minecraft {named}"


def test_matrix_jobs_share_no_state_that_a_version_could_be_missing_from():
    build = BUILD.read_text(encoding="utf-8")

    # Every job checks out and builds afresh: nothing is saved by one job for another, so nothing is keyed by, or
    # wrongly shared between, versions.
    assert "actions/cache" not in build
    assert not re.search(r"(?m)^\s+cache(?:-[\w-]+)?:", build)
    assert "enable-cache: false" in build
    assert "upload-artifact" not in build and "download-artifact" not in build
    # The bridge symbol check reads the bridge its own job built, and the bridge is the same for every version.
    assert "      - name: Verify bridge symbol pairs" in ci.job(BUILD, "packages")
    assert "minecraft" not in (ci.GITHUB / "scripts" / "verify-bridge-symbols.ps1").read_text(encoding="utf-8").lower()


def test_the_python_check_runs_once_for_every_version():
    tooling = ci.job(BUILD, "tooling")

    assert not any("matrix" in line for line in tooling)
    assert sum("check --tests" in line for line in BUILD.read_text(encoding="utf-8").splitlines()) == 1
    # It needs no catalog output: the suite selects each version it asserts about itself.
    assert not any(line.strip().startswith("needs:") for line in tooling)


def built_versions_from(validator: Path, tmp_path: Path, name: str) -> str:
    environment = tmp_path / f"{name}-env.txt"
    result, _ = ci.validate(validator, tmp_path, "-GitHubEnvironment", str(environment))
    assert result.returncode == 0, result.stdout + result.stderr
    return ci.written_values(environment)["PROJECT_BUILT_VERSIONS"]


OTHERS = "Build the other built versions"
STAGE = "Stage the release files"


def release_values(validator: Path, tmp_path: Path, name: str) -> dict[str, str]:
    """What the release job's validation step gives the later steps: it selects no version, so the default one."""
    validate_step = ci.step(RELEASE, "build", "Validate the selected project target")
    assert not any("-MinecraftVersion" in line for line in validate_step)
    assert "        env:" not in validate_step
    environment = tmp_path / f"{name}-env.txt"
    result, _ = ci.validate(validator, tmp_path, "-GitHubEnvironment", str(environment))
    assert result.returncode == 0, result.stdout + result.stderr
    return ci.written_values(environment)


def run_release_build(values: dict[str, str], workspace: Path) -> list[list[str]]:
    """The release job's Gradle invocations, from its two build steps run in order against a stub gradlew.bat."""
    ci.stub_gradle(workspace)
    for name in (OTHERS, STAGE):
        result = ci.run_step(ci.step(RELEASE, "build", name), workspace, values)
        assert result.returncode == 0, result.stdout + result.stderr
    return ci.gradle_calls(workspace)


def test_the_release_job_builds_every_other_version_and_then_assembles_in_the_default_one(
    both_built: Path, tmp_path: Path
):
    values = release_values(both_built, tmp_path, "both")
    assert (values["PROJECT_BUILT_VERSIONS"], values["PROJECT_MINECRAFT_VERSION"]) == ("26.3,26.4", FORK_TARGET)

    calls = run_release_build(values, tmp_path / "release")

    # Each version passed whole, as one quoted argument, and the same invocations the release command runs.
    assert calls == [["releaseComponents", "-PmcVersion=26.4"], ["stageReleaseAssets", f"-PmcVersion={FORK_TARGET}"]]
    state = catalog_building(*BOTH)
    root = tmp_path / "catalog"
    root.mkdir()
    (root / "project-state.json").write_text(json.dumps(state), encoding="utf-8")
    assert calls == release.gradle_invocations(root)


def test_the_release_job_of_a_single_built_version_builds_it_alone(tmp_path: Path):
    validator = ci.scratch_checkout(tmp_path / "checkout", catalog_building(FORK_TARGET))
    values = release_values(validator, tmp_path, "one")

    assert run_release_build(values, tmp_path / "release") == [["stageReleaseAssets", f"-PmcVersion={FORK_TARGET}"]]


def test_a_failing_build_of_another_version_stops_the_release_job(both_built: Path, tmp_path: Path):
    values = release_values(both_built, tmp_path, "failing")
    workspace = tmp_path / "failing"
    workspace.mkdir()
    (workspace / "gradlew.bat").write_text("@echo off\r\nexit /b 7\r\n", encoding="ascii")

    result = ci.run_step(ci.step(RELEASE, "build", OTHERS), workspace, values)

    assert result.returncode == 7


def test_the_release_job_selects_no_version_and_checks_every_built_one():
    build_job = "\n".join(ci.job(RELEASE, "build"))
    release_text = RELEASE.read_text(encoding="utf-8")

    # A release is every built version's, so the workflow has no input that picks one, and nothing refuses a draft.
    assert "minecraft_version" not in release_text
    assert "Refuse to draft" not in release_text
    # The other versions are built after Java is set up and before the default version assembles the release, and the
    # staged files are checked against every built version.
    assert build_job.index("actions/setup-java@") < build_job.index(f"- name: {OTHERS}")
    assert build_job.index(f"- name: {OTHERS}") < build_job.index(f"- name: {STAGE}")
    verify = ci.step(RELEASE, "build", "Verify every built version is staged")
    assert any("-ReleaseAssetsDirectory" in line for line in verify)
    # The draft job still runs only with create_draft, after the build job, and from main.
    draft = ci.job(RELEASE, "draft")
    assert "    needs: build" in draft
    assert "inputs.create_draft" in next(line for line in draft if line.startswith("    if:"))
    # One build job, no matrix: a run builds every version itself, so no artifacts of two runs are mixed.
    assert "matrix" not in release_text and "strategy" not in release_text


def test_the_release_build_passes_the_selected_version_as_one_quoted_argument(tmp_path: Path):
    stage = ci.step(RELEASE, "build", STAGE)
    for selected in BOTH:
        workspace = ci.stub_gradle(tmp_path / f"release-{selected}")

        result = ci.run_step(stage, workspace, {"PROJECT_MINECRAFT_VERSION": selected})

        assert result.returncode == 0, result.stdout + result.stderr
        assert ci.gradle_calls(workspace) == [["stageReleaseAssets", f"-PmcVersion={selected}"]]
