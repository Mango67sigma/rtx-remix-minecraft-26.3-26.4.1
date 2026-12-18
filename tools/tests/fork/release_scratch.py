# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""A checkout after a release build, made of scratch files: what each built version's Gradle invocation leaves in its
loader module's build directory, and what the assembling one stages in build/release-assets/.

Each version's releaseComponents (gradle/release-versions.gradle) leaves a self-contained JAR in build/distributions/,
a thin installer component in build/installer-components/, and build/release-components.json, which records the commit
and tracked-file state they were built from and the SHA-256 of each. A version is its catalog key; its pieces are named
for the Minecraft release it builds against, the catalog's minecraft.version, which is 26.4.1 for 26.4. The JARs here
hold a fabric.mod.json and the runtime payload, native/ and packaging/licenses/, as small stand-ins; the installer
bundle holds the layout packaging/INSTALLER_REFERENCE.md describes."""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rtx_tools.benchmark import util

COMMIT = "0123456789abcdef0123456789abcdef01234567"
TREE = "clean"
BUILD = "202612200900-0123456"
VERIFIER = util.PROJECT_DIR / "packaging" / "verify-release-components.ps1"
RUNTIME = {
    "native/remix-sdk-win64/d3d9.dll": b"x64 runtime",
    "native/remix-sdk-win64/remixbridge.dll": b"x64 bridge",
    "native/rtx.conf": b"rtx.conf",
    "native/textures/overcast_thunderstorm_bc6u.dds": b"texture",
    "packaging/licenses/RTX-Remix-LICENSE.txt": b"license",
}
MATERIALS = "RTX-Remix-Materials-0.61.0.zip"
WORLD = "RTX-Remix-Showcase-World-v0.11.1.zip"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_zip(path: Path, entries: dict[str, bytes]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


@dataclass(frozen=True)
class Piece:
    """One version's pieces of the release, for one loader."""

    root: Path
    state: dict[str, Any]
    version: str
    loader: str = "fabric"

    @property
    def module(self) -> str:
        return self.state["versions"][self.version]["loaders"][self.loader]["module"]

    @property
    def build_dir(self) -> Path:
        return self.root / self.module / "build"

    @property
    def mod(self) -> str:
        return f"{self.state['mod']['id']}-{self.state['mod']['version']}"

    @property
    def release(self) -> str:
        """The Minecraft release the version builds against, which names its pieces."""
        return release_of(self.state, self.version)

    @property
    def packaged_jar(self) -> Path:
        return self.build_dir / "distributions" / f"{self.mod}-mc{self.release}-{self.loader}.jar"

    @property
    def thin_jar(self) -> Path:
        return self.build_dir / "installer-components" / f"{self.mod}-mc{self.release}-{self.loader}-thin.jar"

    @property
    def record(self) -> Path:
        return self.build_dir / "release-components.json"

    def metadata(self) -> bytes:
        build = f"{self.state['mod']['version']}-{BUILD}"
        accepted = self.state["versions"][self.version]["minecraft"].get("acceptedVersions") or [self.release]
        minecraft = accepted[0] if len(accepted) == 1 else accepted
        metadata = {"id": self.state["mod"]["id"], "version": build, "depends": {"minecraft": minecraft}}
        return json.dumps(metadata).encode()

    def write(self, *, runtime: dict[str, bytes] | None = None, commit: str = COMMIT, tree: str = TREE) -> Piece:
        """Build this version's pieces as releaseComponents does, with `runtime` as the JAR's payload."""
        write_zip(self.packaged_jar, {"fabric.mod.json": self.metadata(), **(runtime or RUNTIME)})
        write_zip(self.thin_jar, {"fabric.mod.json": self.metadata()})
        return self.stamp(commit=commit, tree=tree)

    def stamp(self, *, commit: str = COMMIT, tree: str = TREE) -> Piece:
        """Record the pieces as they are now, from `commit` and `tree`."""
        record = {
            "minecraftVersion": self.release,
            "loader": self.loader,
            "modVersion": self.state["mod"]["version"],
            "buildVersion": f"{self.state['mod']['version']}-{BUILD}",
            "commit": commit,
            "tree": tree,
            "thinJar": {"name": self.thin_jar.name, "sha256": sha256(self.thin_jar)},
            "packagedJar": {"name": self.packaged_jar.name, "sha256": sha256(self.packaged_jar)},
        }
        self.record.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return self


def release_of(state: dict[str, Any], version: str) -> str:
    """The Minecraft release the catalog's `version` builds against, its minecraft.version."""
    return state["versions"][version]["minecraft"]["version"]


def write_runtime(root: Path, runtime: dict[str, bytes] | None = None) -> Path:
    """The runtime the assembling build stages for the installer bundle."""
    for name, data in (runtime or RUNTIME).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(data)
    return root


def pack_meta(min_format: int, max_format: int) -> bytes:
    return json.dumps({"pack": {"description": "LabPBR", "min_format": min_format, "max_format": max_format}}).encode()


def bundle_entries(state: dict[str, Any], pieces: list[Piece], *, materials: bytes) -> dict[str, bytes]:
    """The installer bundle as stageReleaseArchive lays it out."""
    entries: dict[str, bytes] = {
        "install.bat": b"@echo off",
        "installer.ps1": b"# installer",
        "migrate_resource_packs.ps1": b"# migration",
        "project-state.json": json.dumps(state).encode(),
        f"resourcepacks/{MATERIALS}": materials,
        f"saves/{WORLD}": b"world",
    }
    for piece in pieces:
        entries[f"components/{piece.loader}/{piece.thin_jar.name}"] = piece.thin_jar.read_bytes()
    for name, data in RUNTIME.items():
        entries[f"runtime/{name}"] = data
    return entries


def materials_zip(min_format: int, max_format: int) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("pack.mcmeta", pack_meta(min_format, max_format))
        archive.writestr("assets/minecraft/textures/block/stone_n.png", b"png")
    return buffer.getvalue()


def stage_release_assets(
    root: Path,
    state: dict[str, Any],
    pieces: list[Piece],
    *,
    bundle_versions: list[str] | None = None,
    formats: tuple[int, int] = (97, 104),
) -> Path:
    """build/release-assets/ as stageReleaseAssets leaves it: each piece's self-contained JAR, the Materials and
    Showcase World zips, and the installer bundle named for the releases of `bundle_versions`, by default the pieces'
    versions."""
    assets = root / "build" / "release-assets"
    assets.mkdir(parents=True)
    for piece in pieces:
        shutil.copy2(piece.packaged_jar, assets / piece.packaged_jar.name)
    materials = materials_zip(*formats)
    (assets / MATERIALS).write_bytes(materials)
    (assets / WORLD).write_bytes(b"world")
    versions = bundle_versions or list(dict.fromkeys(piece.version for piece in pieces))
    releases = "-".join(f"mc{release_of(state, version)}" for version in versions)
    name = f"{state['mod']['id']}-{releases}-{state['mod']['version']}-{BUILD}"
    write_zip(assets / f"{name}-installer.zip", bundle_entries(state, pieces, materials=materials))
    return assets
