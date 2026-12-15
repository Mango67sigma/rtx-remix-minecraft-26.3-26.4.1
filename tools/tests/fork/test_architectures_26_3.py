# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The fork releases for Windows x64 only, through the catalog: project-state.json declares the win64 architecture
alone, and everything that follows `architectures` covers it alone. The universal JAR and the installer bundle's
runtime/ carry x64, the release tasks fetch and compile only the declared architectures, Gradle refuses -Parch=arm64,
and CI's package job and bridge symbol check need no ARM64 build. NVIDIA's dual-architecture catalog keeps working
through the same code: none of it names an architecture the catalog does not declare."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from .target import REPO_ROOT, fork_registry

REGISTRY = fork_registry()
CATALOG = json.loads((REPO_ROOT / "project-state.json").read_text(encoding="utf-8"))
ROOT_BUILD = REPO_ROOT / "build.gradle"
RUNTIME_POLICY = REPO_ROOT / "packaging" / "runtime-payload.gradle"
GITHUB = REPO_ROOT / ".github"
VALIDATOR = GITHUB / "scripts" / "validate-project-state.ps1"
BRIDGE_SYMBOLS = GITHUB / "scripts" / "verify-bridge-symbols.ps1"

windows_only = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the CI scripts")


def powershell(script: Path, *arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script), *arguments],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        cwd=cwd,
    )


def test_the_catalog_declares_x64_alone():
    assert CATALOG["architectures"] == ["win64"]
    assert REGISTRY.architectures == ("win64",)


def test_the_release_tasks_fetch_and_compile_only_the_declared_architectures():
    build = ROOT_BUILD.read_text(encoding="utf-8")
    stage = re.search(
        r"(?ms)^def stageReleaseArchiveTask = tasks\.register\('stageReleaseArchive', Sync\) \{(.+?)^\}", build
    )
    assert stage is not None, "build.gradle registers no stageReleaseArchive task"

    assert "supportedRuntimeArches.collect { fetchRuntimeSdkTasks[it] }" in stage.group(1)
    assert "supportedRuntimeArches.collect { compileNativeTasks[it] }" in stage.group(1)
    assert "fetchRuntimeSdkTasks.values()" not in build
    assert "compileNativeTasks.values()" not in build


def test_the_runtime_policy_takes_its_architectures_and_arch_values_from_the_catalog():
    policy = RUNTIME_POLICY.read_text(encoding="utf-8")

    assert "ext.supportedRuntimeArches = gradle.ext.targetState.architectures" in policy
    resolve = re.search(r"(?ms)^ext\.resolveRuntimeArches = \{(.+?)^\}", policy)
    assert resolve is not None
    assert "supportedRuntimeArches.join(', ')" in resolve.group(1)
    assert "win64 or arm64" not in resolve.group(1)
    assert "dual-architecture" not in policy


def test_no_workflow_names_an_architecture_or_narrows_one():
    # The package job packages the universal JAR, and the bridges it builds and checks are the catalog's.
    workflows = sorted((GITHUB / "workflows").glob("*.yml"))
    assert [path.name for path in workflows] == ["build.yml", "release.yml"]
    for path in workflows:
        text = path.read_text(encoding="utf-8")
        assert "-Parch" not in text, path.name
        assert "arm64" not in text.lower(), path.name
        assert "win64" not in text.lower(), path.name
    # The validator only checks that every declared architecture is one the build knows.
    validator = VALIDATOR.read_text(encoding="utf-8")
    assert validator.lower().count("arm64") == 2, "only the known-values check names arm64"


def test_the_bridge_symbol_check_follows_the_catalog():
    script = BRIDGE_SYMBOLS.read_text(encoding="utf-8")

    assert "project-state.json" in script
    assert ").architectures)" in script
    assert "'win64', 'arm64'" not in script


@windows_only
@pytest.mark.parametrize("architectures", [["win64"], ["arm64"]])
def test_the_bridge_symbol_check_reads_only_the_declared_bridges(tmp_path: Path, architectures: list[str]):
    scripts = tmp_path / ".github" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy2(BRIDGE_SYMBOLS, scripts / BRIDGE_SYMBOLS.name)
    (tmp_path / "project-state.json").write_text(json.dumps({"architectures": architectures}), encoding="utf-8")

    # No bridge was built, so the check stops at the first declared one and never looks for another.
    result = powershell(scripts / BRIDGE_SYMBOLS.name, cwd=tmp_path)

    assert result.returncode != 0
    output = result.stdout + result.stderr
    (declared,) = architectures
    other = "arm64" if declared == "win64" else "win64"
    assert f"build\\native\\{declared}\\remixbridge.dll" in output or f"build/native/{declared}" in output, output
    assert other not in output, output


@windows_only
def test_the_validator_reports_the_declared_architectures_and_one_universal_package(tmp_path: Path):
    environment = tmp_path / "github-env.txt"
    output = tmp_path / "github-output.txt"

    result = powershell(VALIDATOR, "-GitHubEnvironment", str(environment), "-GitHubOutput", str(output))

    assert result.returncode == 0, result.stdout + result.stderr
    values = dict(
        line.split("=", 1) for line in environment.read_text(encoding="utf-8-sig").splitlines() if "=" in line
    )
    assert values["PROJECT_ARCHITECTURES"] == "win64"
    outputs = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8-sig").splitlines() if "=" in line)
    # One universal package for each built version, and no package narrowed to an architecture.
    packages = json.loads(outputs["packageMatrix"])["include"]
    built = [version for version in CATALOG["versions"] if version in CATALOG["builtVersions"]]
    assert REGISTRY.minecraft_version in built
    assert [(row["architecture"], row["packageVerifyTask"]) for row in packages] == [
        ("universal", f":versions:{version}:fabric:verifyPackageJarUniversal") for version in built
    ]
