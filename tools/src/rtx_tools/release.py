# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""One release for every Minecraft version the checkout builds, from one command.

Gradle configures one Minecraft version per invocation, and a release carries every version in builtVersions of
project-state.json. So the release is several Gradle invocations in order: releaseComponents for each built version
other than the default one, which builds, tests and records that version's self-contained JAR and installer component,
and then stageReleaseAssets in the default version, which builds its own pieces the same way, checks that every other
version's are there and were built from the same commit and tree, and stages the release in build/release-assets/.
gradle/release-versions.gradle has the Gradle side."""

from __future__ import annotations

import json
from pathlib import Path

from . import loader_registry
from .benchmark import runner, util

RELEASE_ASSETS = Path("build") / "release-assets"


def release_versions(project_dir: Path) -> tuple[list[str], str]:
    """The Minecraft versions a release carries, in the catalog's order, and the version that assembles it: every
    built version and the default one, or the default version alone for a catalog without builtVersions."""
    state = json.loads((project_dir / loader_registry.MANIFEST_NAME).read_text(encoding="utf-8-sig"))
    default = state["defaultMinecraftVersion"]
    built = state.get("builtVersions")
    if built is None:
        return [default], default
    return [version for version in state["versions"] if version in built], default


def gradle_invocations(project_dir: Path) -> list[list[str]]:
    """The Gradle arguments of each invocation the release runs, in order."""
    versions, default = release_versions(project_dir)
    invocations = [["releaseComponents", f"-PmcVersion={version}"] for version in versions if version != default]
    invocations.append(["stageReleaseAssets", f"-PmcVersion={default}"])
    return invocations


def shown(arguments: list[str]) -> str:
    """An invocation as it is typed in PowerShell, which splits an unquoted -PmcVersion=26.4 at its dot."""
    return " ".join([".\\gradlew.bat", *(f'"{argument}"' if "=" in argument else argument for argument in arguments)])


def build_release(*, dry_run: bool = False, project_dir: Path | None = None) -> int:
    """Run the release's Gradle invocations in order and say where its files are. A failing invocation stops the run
    with its error. With dry_run, print the invocations instead."""
    project = project_dir or util.PROJECT_DIR
    versions, default = release_versions(project)
    invocations = gradle_invocations(project)
    print(f"Release for Minecraft {', '.join(versions)}, assembled by a build of Minecraft {default}.")
    for arguments in invocations:
        command = [str(project / "gradlew.bat"), *arguments, "--console=plain"]
        print(f"> {shown(arguments)}")
        if not dry_run:
            util.run(command, cwd=project, env=runner.gradle_env())
    if not dry_run:
        assets = project / RELEASE_ASSETS
        print(f"The release files are in {assets}:")
        for asset in sorted(assets.iterdir()):
            print(f"  {asset.name}")
    return 0
