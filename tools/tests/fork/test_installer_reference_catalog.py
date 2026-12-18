# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What the checks of the Materials pack that the fork added to Install-ArtPack, in packaging/installer.ps1, do under
NVIDIA's own catalog, which declares 1.21.1 alone and names no resource pack format for it, run under Windows
PowerShell 5.1 as packaging/install.bat runs the installer.

NVIDIA's installer tests run against that catalog, this checkout's cut down to 1.21.1 (installer_reference.py), and
cover little of what the fork added: their RTX Remix Materials pack is an empty zip that declares no formats. The test
gives the installer what a player's 1.21.1 install holds and checks that a pack the player turned off in 1.21.1 stays
off, as NVIDIA's installer leaves it. It also pins when the fork's check turns the pack on again, which NVIDIA's
installer never does: once a newer Minecraft has saved the options."""

import os
import subprocess
from pathlib import Path

import pytest

from .installer_bundle import ANSI, INSTALLER, PACK, POWERSHELL, names, pack_bytes, resource_packs
from .installer_reference import write_reference_catalog

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

REFERENCE = "1.21.1"
# The data version of Minecraft 1.21.1, which begins the options.txt it saves, and that of a newer Minecraft, 1.21.4.
DATA_VERSION_1_21_1 = 3955
DATA_VERSION_NEWER = 4189
# What NVIDIA's RTX Remix Materials for 1.21.1 declares: 1.21.1's resource pack format alone.
FORMATS_1_21_1 = (34, 34)
OLD_PACK = "RTX-Remix-Materials-0.58.0.zip"
STAYS_OFF = "RTX Remix Materials stays off, as you left it. Turn it on in Options, Resource Packs."

# Loads the installer's constants and functions without its entry point, which reads the catalog
# RTXREMIX_PROJECT_STATE names, points it at -Dist as the folder it was extracted to, and runs Install-ArtPack as
# Install, Upgrade, and Repair run it once the player ticks the pack. A ticked pack is never asked about, so any yes/no
# prompt fails the run.
HARNESS = r"""
param([string]$Installer, [string]$Loaded, [string]$Dist, [string]$McDir)
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Installer, [ref]$null, [ref]$null)
$entryPoint = $ast.EndBlock.Statements[-1]
if ($entryPoint -isnot [System.Management.Automation.Language.TryStatementAst]) {
    throw 'installer.ps1 no longer ends with its entry point'
}
$start = $ast.ParamBlock.Extent.EndOffset
$body = $ast.Extent.Text.Substring($start, $entryPoint.Extent.StartOffset - $start)
[IO.File]::WriteAllText($Loaded, $body, [Text.UTF8Encoding]::new($true))
. $Loaded
$script:SCRIPT_DIR = $Dist
function Confirm-YesNo {
    param([string]$Prompt, [switch]$DefaultNo)
    throw "Asked: $Prompt"
}
Write-Host "Built: $($script:BUILT_MINECRAFT_VERSIONS -join ', ')"
Write-Host "Returned: $(Install-ArtPack -McDir $McDir)"
"""


def install_art_pack(tmp_path: Path, catalog: Path, dist: Path, mc_dir: Path) -> str:
    """Run Install-ArtPack under the catalog at `catalog` for the game folder `mc_dir`, with the pack in `dist`."""
    harness = tmp_path / "harness.ps1"
    harness.write_text(HARNESS, encoding="ascii")
    command = [*POWERSHELL, "-File", str(harness), "-Installer", str(INSTALLER)]
    command += ["-Loaded", str(tmp_path / "installer-functions.ps1"), "-Dist", str(dist), "-McDir", str(mc_dir)]
    # Windows PowerShell builds its own module path, and the installer reads the catalog the variable names.
    env = {key: value for key, value in os.environ.items() if key.upper() != "PSMODULEPATH"}
    env["RTXREMIX_PROJECT_STATE"] = str(catalog)
    result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", check=False, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    return ANSI.sub("", result.stdout)


def test_a_pack_turned_off_in_1_21_1_stays_off_until_a_newer_minecraft_saves_the_options(tmp_path: Path):
    # A player's 1.21.1 install with NVIDIA's RTX Remix Materials, which the player turned off in 1.21.1: that game
    # accepts the pack, and saved the options without it at its own data version. The catalog names no format for
    # 1.21.1, so the installer cannot tell that 1.21.1 accepts the pack, and takes it for one that may.
    catalog = write_reference_catalog(tmp_path / "catalog" / "project-state.json", REFERENCE)
    dist = tmp_path / "dist"
    (dist / "resourcepacks").mkdir(parents=True)
    (dist / "resourcepacks" / PACK).write_bytes(pack_bytes(FORMATS_1_21_1))
    mc_dir = tmp_path / ".minecraft"
    (mc_dir / "resourcepacks").mkdir(parents=True)
    (mc_dir / "resourcepacks" / OLD_PACK).write_bytes(pack_bytes(FORMATS_1_21_1))
    options = f"version:{DATA_VERSION_1_21_1}\r\n{resource_packs('vanilla', 'fabric')}\r\n".encode()
    (mc_dir / "options.txt").write_bytes(options)

    output = install_art_pack(tmp_path, catalog, dist, mc_dir)

    # The pack is replaced and stays off, as NVIDIA's installer leaves it.
    assert f"Built: {REFERENCE}" in output
    assert "Returned: Updated" in output
    assert f"Installed {PACK}" in output
    assert STAYS_OFF in output
    assert "Installed and turned on" not in output
    assert names(mc_dir / "resourcepacks") == [PACK]
    assert (mc_dir / "options.txt").read_bytes() == options

    # Options a newer Minecraft saved, as one sharing the game folder does, may be that game's doing: it turns off a
    # pack made for an older format alone.
    newer = f"version:{DATA_VERSION_NEWER}\r\n{resource_packs('vanilla', 'fabric')}\r\n"
    (mc_dir / "options.txt").write_bytes(newer.encode())

    output = install_art_pack(tmp_path, catalog, dist, mc_dir)

    assert (
        f"Installed and turned on {PACK}: the earlier pack was made for another Minecraft version, and options.txt was "
        "last saved by a newer Minecraft, which turns off a pack made for older resource pack formats."
    ) in output
    assert STAYS_OFF not in output
    assert (mc_dir / "options.txt").read_bytes().decode() == (
        f"version:{DATA_VERSION_NEWER}\r\n{resource_packs('vanilla', 'fabric', f'file/{PACK}')}\r\n"
    )
