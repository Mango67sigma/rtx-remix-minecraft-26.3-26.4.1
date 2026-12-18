# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""Which packaged JAR a release-runtime launch installs, for any Minecraft version of the fork.

`package -Parch=win64`, which a benchmark's own build runs, leaves <mod>-<version>-mc<minecraft>-fabric-win64.jar, and
a plain `package` leaves the universal <mod>-<version>-mc<minecraft>-fabric.jar beside it. Neither name carries a build
stamp, so the two can come from different commits. The install takes the one packaged last and prints the build it
holds, so a run with --no-build never measures an older package than the one the developer just made without saying
so."""

import datetime as dt
import json
import os
import subprocess
import zipfile
from pathlib import Path
from unittest.mock import Mock

import pytest

from rtx_tools import install
from rtx_tools.benchmark import util

from .target import FORK_TARGET, registry_for

ARCH = "win64"
VERSIONS = [FORK_TARGET, "26.4"]
# Build versions as the root build writes them into a JAR's metadata: mod.version, the build time, and the commit.
COMMIT_A = "0.1.4-202612141030-aaaaaaa"
COMMIT_B = "0.1.4-202612151100-bbbbbbb-dirty"


def write_packaged(project: Path, minecraft_version: str, variant: str, *, build: str | None, mtime: int) -> Path:
    """A packaged Fabric JAR of `variant` (an architecture, or "universal") whose metadata declares `build`, for the
    catalog's version `minecraft_version` and named, as the build names it, for the release that version builds
    against."""
    registry = registry_for(minecraft_version)
    fabric = registry.get("fabric")
    suffix = "" if variant == "universal" else f"-{variant}"
    name = f"rtx-remix-renderer-{registry.mod_version}-mc{registry.minecraft_version}-fabric{suffix}.jar"
    path = project / fabric.packaged_jar_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(f"native/remix-sdk-{ARCH}/d3d9.dll", b"runtime")
        archive.writestr("native/rtx.conf", b"config")
        if build is not None:
            archive.writestr("fabric.mod.json", json.dumps({"id": "rtx-remix-renderer", "version": build}))
    os.utime(path, (mtime, mtime))
    return path


def packaged_at(mtime: int) -> str:
    """A JAR's packaging time as the install prints it, in this machine's time zone."""
    return dt.datetime.fromtimestamp(mtime).astimezone().isoformat(timespec="seconds")


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    migration = Mock(return_value=subprocess.CompletedProcess(args=[], returncode=0))
    monkeypatch.setattr(util, "run", migration)
    return tmp_path / "checkout"


@pytest.mark.parametrize("minecraft_version", VERSIONS)
def test_a_universal_jar_packaged_later_is_installed_over_an_earlier_single_architecture_one(
    project, tmp_path, monkeypatch, capsys, minecraft_version
):
    # The finding: commit A's `package -Parch=win64`, then commit B's plain `package`, then `run --no-build`.
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", minecraft_version)
    stale = write_packaged(project, minecraft_version, ARCH, build=COMMIT_A, mtime=1_700_000_000)
    current = write_packaged(project, minecraft_version, "universal", build=COMMIT_B, mtime=1_700_000_600)
    game = tmp_path / "game"

    assert install.packaged_mod_jar(project, "fabric", ARCH) == current
    assert install.install_packaged_build(project, game_dir=game, arch=ARCH, mod_loader="fabric") == 0

    assert (game / "mods" / "rtx-remix-renderer-fabric.jar").read_bytes() == current.read_bytes()
    output = capsys.readouterr().out
    assert f"Packaged mod jar: {current}" in output
    assert f"  mod version {COMMIT_B}, packaged {packaged_at(1_700_000_600)}" in output
    assert str(stale) not in output and COMMIT_A not in output


@pytest.mark.parametrize("minecraft_version", VERSIONS)
def test_a_single_architecture_jar_packaged_later_is_installed_over_an_earlier_universal_one(
    project, monkeypatch, minecraft_version
):
    # What a benchmark's own build leaves: its -Parch package is the newest, whatever universal JAR came before.
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", minecraft_version)
    write_packaged(project, minecraft_version, "universal", build=COMMIT_A, mtime=1_700_000_000)
    current = write_packaged(project, minecraft_version, ARCH, build=COMMIT_B, mtime=1_700_000_600)

    assert install.packaged_mod_jar(project, "fabric", ARCH) == current


def test_two_jars_packaged_at_the_same_instant_resolve_to_the_single_architecture_one(project):
    arch = write_packaged(project, FORK_TARGET, ARCH, build=COMMIT_A, mtime=1_700_000_000)
    write_packaged(project, FORK_TARGET, "universal", build=COMMIT_B, mtime=1_700_000_000)

    assert install.packaged_mod_jar(project, "fabric", ARCH) == arch


@pytest.mark.parametrize("variant", [ARCH, "universal"])
def test_the_only_packaged_jar_is_the_one_installed(project, variant):
    only = write_packaged(project, FORK_TARGET, variant, build=COMMIT_A, mtime=1_700_000_000)

    assert install.packaged_mod_jar(project, "fabric", ARCH) == only


def test_no_packaged_jar_is_none_and_another_versions_jar_does_not_count(project, monkeypatch):
    write_packaged(project, "26.4", "universal", build=COMMIT_A, mtime=1_700_000_000)

    assert install.packaged_mod_jar(project, "fabric", ARCH) is None
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", "26.4")
    assert install.packaged_mod_jar(project, "fabric", ARCH) is not None


def test_a_jar_that_declares_no_version_is_installed_and_reported_as_such(project, tmp_path, capsys):
    write_packaged(project, FORK_TARGET, ARCH, build=None, mtime=1_700_000_000)

    assert install.install_packaged_build(project, game_dir=tmp_path / "game", arch=ARCH, mod_loader="fabric") == 0

    assert f"  mod version not declared, packaged {packaged_at(1_700_000_000)}" in capsys.readouterr().out


def test_the_version_is_read_from_each_loaders_metadata(tmp_path):
    def jar(name: str, entries: dict[str, str]) -> Path:
        path = tmp_path / name
        with zipfile.ZipFile(path, "w") as archive:
            for entry, text in entries.items():
                archive.writestr(entry, text)
        return path

    toml = 'loaderVersion="[1,)"\n[[mods]]\nmodId="rtx"\nversion="VERSION"\n[[dependencies.rtx]]\nversionRange="x"\n'
    fabric = jar("fabric.jar", {"fabric.mod.json": json.dumps({"version": f" {COMMIT_A} "})})
    neoforge = jar("neoforge.jar", {"META-INF/neoforge.mods.toml": toml.replace("VERSION", COMMIT_B)})
    # Forge fills this placeholder in from the JAR's manifest when the game starts.
    forge = jar("forge.jar", {"META-INF/mods.toml": toml.replace("VERSION", "${file.jarVersion}")})
    not_a_jar = tmp_path / "broken.jar"
    not_a_jar.write_bytes(b"not a zip")

    assert install.mod_jar_version(fabric, "fabric.mod.json") == COMMIT_A
    assert install.mod_jar_version(neoforge, "META-INF/neoforge.mods.toml") == COMMIT_B
    assert install.mod_jar_version(forge, "META-INF/mods.toml") is None
    assert install.mod_jar_version(fabric, "META-INF/mods.toml") is None
    assert install.mod_jar_version(jar("empty.jar", {"fabric.mod.json": "[]"}), "fabric.mod.json") is None
    assert install.mod_jar_version(jar("bad.jar", {"fabric.mod.json": "{nope"}), "fabric.mod.json") is None
    assert install.mod_jar_version(not_a_jar, "fabric.mod.json") is None
    assert install.mod_jar_version(tmp_path / "missing.jar", "fabric.mod.json") is None
