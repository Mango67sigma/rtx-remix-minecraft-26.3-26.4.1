# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The release workflow's check of build/release-assets/: .github/scripts/validate-project-state.ps1
-ReleaseAssetsDirectory, run under Windows PowerShell 5.1 on scratch checkouts.

A release carries every built version, and exactly these files: each built version's self-contained JAR, the same file
its module packaged; one installer bundle named for the built versions, which holds each one's thin component, the
same file its module built, and one runtime for each declared architecture; one Materials zip whose pack declares the
range of the built versions' resource pack formats; and one Showcase World zip. A catalog without builtVersions, as
NVIDIA's, releases the selected version alone."""

import json
import os
import zipfile
from pathlib import Path
from typing import Any

import pytest

from . import ci
from .release_scratch import MATERIALS, Piece, stage_release_assets, write_zip
from .target import FORK_TARGET, catalog_building, fork_registry

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the validator")

BOTH = (FORK_TARGET, "26.4")
# The release's files are named for the checkout's mod.version, which every release raises.
VERSION = fork_registry().mod_version


def release(tmp_path: Path, *built: str, **staging: Any) -> tuple[Path, Path, dict[str, Any], list[Piece]]:
    """A scratch checkout building `built` after a release build: its validator, its release assets, its catalog and
    each version's pieces."""
    state = catalog_building(*built)
    root = tmp_path / "checkout"
    validator = ci.scratch_checkout(root, state)
    pieces = [Piece(root, state, version).write() for version in built]
    assets = stage_release_assets(root, state, pieces, **staging)
    return validator, assets, state, pieces


def check(validator: Path, tmp_path: Path, assets: Path, *arguments: str) -> tuple[int, str]:
    result, _ = ci.validate(validator, tmp_path, "-ReleaseAssetsDirectory", str(assets), *arguments)
    return result.returncode, " ".join((result.stdout + result.stderr).split())


def bundle(assets: Path) -> Path:
    (found,) = assets.glob("*-installer.zip")
    return found


def rewrite_bundle(path: Path, change: dict[str, bytes | None]) -> None:
    """Replace, add or, with None, drop entries of a zip."""
    with zipfile.ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}
    for name, data in change.items():
        if data is None:
            entries.pop(name)
        else:
            entries[name] = data
    path.unlink()
    write_zip(path, entries)


def test_the_release_of_both_built_versions_passes(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, *BOTH)

    code, output = check(validator, tmp_path, assets)

    assert code == 0, output
    assert sorted(path.name for path in assets.iterdir()) == [
        MATERIALS,
        "RTX-Remix-Showcase-World-v0.11.1.zip",
        f"rtx-remix-renderer-{VERSION}-mc26.3-fabric.jar",
        # 26.4's pieces are named for the release it builds against, 26.4.1.
        f"rtx-remix-renderer-{VERSION}-mc26.4.1-fabric.jar",
        f"rtx-remix-renderer-mc26.3-mc26.4.1-{VERSION}-202612200900-0123456-installer.zip",
    ]


def test_the_check_is_the_same_whichever_built_version_the_workflow_selects(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, *BOTH)

    for selected in BOTH:
        code, output = check(validator, tmp_path, assets, "-MinecraftVersion", selected)

        assert code == 0, output


@pytest.mark.parametrize("missing", BOTH)
def test_a_built_versions_jar_missing_from_the_assets_is_refused(tmp_path: Path, missing: str):
    validator, assets, _, pieces = release(tmp_path, *BOTH)
    jar = next(piece for piece in pieces if piece.version == missing).packaged_jar.name
    (assets / jar).unlink()

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert f"The staged release assets do not contain '{jar}'." in output


def test_a_jar_that_is_not_its_modules_package_is_refused(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, *BOTH)
    write_zip(assets / f"rtx-remix-renderer-{VERSION}-mc26.4.1-fabric.jar", {"fabric.mod.json": b"{}"})

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert (
        f"The staged 'rtx-remix-renderer-{VERSION}-mc26.4.1-fabric.jar' does not match its packaged module artifact."
        in output
    )


def test_any_other_file_in_the_assets_is_refused(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, *BOTH)
    (assets / f"rtx-remix-renderer-{VERSION}-mc26.4.1-fabric-win64.jar").write_bytes(b"jar")
    (assets / "notes.txt").write_text("notes", encoding="utf-8")

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert f"Expected the universal release JARs rtx-remix-renderer-{VERSION}-mc26.3-fabric.jar," in output
    (assets / f"rtx-remix-renderer-{VERSION}-mc26.4.1-fabric-win64.jar").unlink()
    code, output = check(validator, tmp_path, assets)
    assert code != 0
    assert "The staged release assets also hold notes.txt." in output


def test_a_bundle_named_for_one_version_is_refused(tmp_path: Path):
    # What a build of one version alone names its bundle.
    validator, assets, _, _ = release(tmp_path, *BOTH, bundle_versions=[FORK_TARGET])

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert (
        "Expected one staged installer archive named rtx-remix-renderer-mc26.3-mc26.4.1-*-installer.zip; found 0."
        in output
    )


@pytest.mark.parametrize("missing", BOTH)
def test_a_bundle_without_a_built_versions_component_is_refused(tmp_path: Path, missing: str):
    validator, assets, _, pieces = release(tmp_path, *BOTH)
    thin = next(piece for piece in pieces if piece.version == missing).thin_jar.name
    component = f"components/fabric/{thin}"
    rewrite_bundle(bundle(assets), {component: None})

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert f"The installer archive does not contain {component}." in output


def test_a_bundle_component_that_is_not_its_modules_is_refused(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, *BOTH)
    component = f"components/fabric/rtx-remix-renderer-{VERSION}-mc26.4.1-fabric-thin.jar"
    rewrite_bundle(bundle(assets), {component: b"another build"})

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert f"The installer archive's {component} does not match its module's installer component." in output


def test_a_bundle_with_a_component_of_another_build_is_refused(tmp_path: Path):
    # A stale component left beside the release's: the installer would refuse to choose between them.
    validator, assets, _, _ = release(tmp_path, *BOTH)
    stale = "components/fabric/rtx-remix-renderer-0.1.3-mc26.4.1-fabric-thin.jar"
    rewrite_bundle(bundle(assets), {stale: b"0.1.3"})

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert f"The installer archive also carries the components {stale}." in output


def test_a_bundle_without_the_runtime_is_refused(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, *BOTH)
    rewrite_bundle(bundle(assets), {"runtime/native/remix-sdk-win64/d3d9.dll": None})

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert "The installer archive carries no runtime for win64." in output


def test_a_materials_pack_that_leaves_a_built_version_out_is_refused(tmp_path: Path):
    # 97 alone, as each earlier release's pack declared: Minecraft 26.4 turns it off.
    validator, assets, _, _ = release(tmp_path, *BOTH, formats=(97, 97))

    code, output = check(validator, tmp_path, assets)

    assert code != 0
    assert (
        "The materials archive declares resource pack formats 97 to 97; Minecraft 26.3, 26.4 need 97 to 104." in output
    )


def test_the_release_of_a_single_built_version_carries_it_alone(tmp_path: Path):
    validator, assets, _, _ = release(tmp_path, FORK_TARGET, formats=(97, 97))

    code, output = check(validator, tmp_path, assets)

    assert code == 0, output
    assert bundle(assets).name.startswith(f"rtx-remix-renderer-mc26.3-{VERSION}-")


def test_a_catalog_without_built_versions_releases_the_selected_version(tmp_path: Path):
    # NVIDIA's catalog: the release of the version the workflow selects, as NVIDIA's release workflow makes it.
    state = catalog_building(FORK_TARGET)
    del state["builtVersions"]
    root = tmp_path / "checkout"
    validator = ci.scratch_checkout(root, state)
    piece = Piece(root, state, "26.4").write()
    assets = stage_release_assets(root, state, [piece], formats=(104, 104))

    code, output = check(validator, tmp_path, assets, "-MinecraftVersion", "26.4")

    assert code == 0, output
    assert json.loads((root / "project-state.json").read_text(encoding="utf-8")).get("builtVersions") is None
