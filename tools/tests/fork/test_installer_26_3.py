# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What packaging/installer.ps1 and packaging/migrate_resource_packs.ps1 do for the fork's Minecraft 26.3 release,
through the checkout's own project-state.json, run under Windows PowerShell 5.1 as packaging/install.bat runs them.

A 26.3 release bundle stages the whole catalog, which also declares NVIDIA's 1.21.1 targets, beside the thin Fabric
component components/fabric/rtx-remix-renderer-<version>-mc26.3-fabric-thin.jar and the runtime of each architecture the
catalog declares, x64 alone, under runtime/; the installer offers 26.3 alone and assembles the component with this
host's runtime, and on an ARM64 host stops before it changes anything. The target's Java, data version,
loader pins and installed names all come from the catalog. 26.3 lists no Fabric pack in options.txt (Fabric API keeps
mod resources in a hidden pack above vanilla), so the catalog marks the pack unlisted, and the Materials pack goes just
above vanilla. NVIDIA's own installer tests cover the 1.21.1 behaviour of the same code."""

import json
import os
import re
import shutil
import subprocess
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from rtx_tools import loader_registry
from rtx_tools.benchmark import util

from .target import fork_registry

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

PACKAGING = util.PROJECT_DIR / "packaging"
INSTALLER = PACKAGING / "installer.ps1"
MIGRATE = PACKAGING / "migrate_resource_packs.ps1"
TARGET = fork_registry()
FABRIC = TARGET.get("fabric")
COMPONENT_JAR = f"{TARGET.mod_id}-{TARGET.mod_version}-mc{TARGET.minecraft_version}-fabric-thin.jar"
# What the thin component holds: the mod without a runtime.
COMPONENT_ENTRIES = {
    "META-INF/MANIFEST.MF": b"Manifest-Version: 1.0\r\n",
    "fabric.mod.json": b"{}",
    "rtx-remix-shipped-payload.sha256": b"",
}
# The runtime the installer chooses from, as Test-HostIsArm64 decides it.
WINDOWS_ARCH = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE", "")
HOST_ARCH = "arm64" if WINDOWS_ARCH.lower() == "arm64" else "win64"
OTHER_ARCH = "win64" if HOST_ARCH == "arm64" else "arm64"
SHARED_RUNTIME = [
    "native/rtx.conf",
    "native/textures/overcast_thunderstorm_bc6u.dds",
    "native/rtx-remix/mods/minecraft-logic/confs/view_distance_lod.conf",
    "packaging/licenses/RTX-Remix-LICENSE.txt",
]
# What earlier fork releases installed: the packaged name, versioned, with no loader or Minecraft version in it.
EARLIER_FORK_JARS = ["rtx-remix-renderer-0.1.3-202611011200-1234abc.jar", "rtx-remix-renderer-0.1.2-win64.jar"]
PACK = "RTX-Remix-Materials-0.61.0.zip"

# Loads the installer's constants and functions without its entry point and runs one step. -Dist is the folder the
# bundle was extracted to; a step that reads a bundle points the installer at it as a release does. A menu fails the
# step, and a thrown step prints "Thrown: <message>".
HARNESS = r"""
param([string]$Installer, [string]$Loaded, [string]$Action, [string]$Dist, [string]$McDir)
$ProgressPreference = 'SilentlyContinue'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Installer, [ref]$null, [ref]$null)
$entryPoint = $ast.EndBlock.Statements[-1]
$start = $ast.ParamBlock.Extent.EndOffset
$body = $ast.Extent.Text.Substring($start, $entryPoint.Extent.StartOffset - $start)
[IO.File]::WriteAllText($Loaded, $body, [Text.UTF8Encoding]::new($true))
. $Loaded
function Invoke-Menu { param([string]$Title) throw "Asked: $Title" }
function Confirm-YesNo { param([string]$Prompt) throw "Asked: $Prompt" }
function Start-Sleep { }
function Use-Bundle {
    $script:SCRIPT_DIR = $Dist
    $env:RTXREMIX_PROJECT_STATE = Join-Path $Dist 'project-state.json'
    Initialize-LoaderCatalog
}
try {
    switch ($Action) {
        'Catalog' {
            Set-MinecraftVersion -VersionId '26.3'
            $fabric = Get-LoaderProvider -ModLoader Fabric
            ConvertTo-Json -Compress -InputObject ([ordered]@{
                appVersion = $script:APP_VERSION
                minecraft = $script:MC_VERSION
                javaTarget = $script:JAVA_TARGET
                dataVersion = $script:MC_DATA_VERSION
                jdkFolder = Split-Path -Leaf $script:MANAGED_JDK_DIR
                loaders = @($script:LOADER_CATALOG.Keys)
                versionId = $fabric.VersionId
                profileKey = $fabric.MicrosoftProfileKey
                installedJar = $fabric.InstalledJar
                builtInPack = $fabric.BuiltInResourcePack
                builtInPackListed = $fabric.BuiltInResourcePackListed
                loaderVersion = $fabric.LoaderVersion
                apiVersion = $fabric.Companion.Version
                prismUid = $fabric.PrismUid
            })
        }
        'Bundle' {
            Use-Bundle
            ConvertTo-Json -Compress -InputObject ([ordered]@{
                selected = $script:MC_VERSION
                available = @($script:AVAILABLE_MINECRAFT_VERSIONS)
                jar = Split-Path -Leaf (Get-DistModJar -ModLoader Fabric)
            })
        }
        'LoaderChoice' {
            Set-MinecraftVersion -VersionId '26.3'
            Write-Host "Loader: $(Select-ModLoader -Mode Install -Launcher Prism)"
        }
        'ArtPack' {
            Use-Bundle
            $pack = (Get-LoaderProvider -ModLoader Fabric).BuiltInResourcePack
            Write-Host "Returned: $(Install-ArtPack -McDir $McDir -BuiltInResourcePack $pack)"
        }
        'InstallMod' {
            Use-Bundle
            # The JAR is assembled in the session's temp folder, kept beside the bundle here.
            $script:SessionTempDir = Join-Path (Split-Path -Parent $Dist) 'session'
            New-Item -ItemType Directory -Path $script:SessionTempDir -Force | Out-Null
            Install-ModFiles -McDir $McDir -ModLoader Fabric
        }
        'Final' {
            Set-MinecraftVersion -VersionId '26.3'
            Write-FinalInstructions -Launcher Prism -PrismDataDir 'C:\Prism' -ModLoader Fabric -Unattended -World
        }
        { $_ -in 'InstallOnArm64', 'InstallOnX64' } {
            # As Get-HostArch reads them: the host is ARM64 or x64 whatever runs the test.
            Remove-Item Env:PROCESSOR_ARCHITEW6432 -ErrorAction SilentlyContinue
            $env:PROCESSOR_ARCHITECTURE = if ($Action -eq 'InstallOnArm64') { 'ARM64' } else { 'AMD64' }
            Use-Bundle
            # Stand-ins for the first steps, which only report that they ran.
            function Start-StepCounter { Write-Host 'Reached: steps' }
            function Test-ElevationAllowed { Write-Host 'Reached: prerequisites'; return $false }
            $Mod = 'Install'
            $code = Invoke-InstallOrUpgrade -PreferredLauncher Prism -PreferredModLoader Fabric `
                -Unattended -Mode Install
            Write-Host "Returned: $code"
        }
        default { throw "Unknown action: $Action" }
    }
} catch {
    Write-Host "Thrown: $($_.Exception.Message)"
}
"""

Run = Callable[..., str]


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    """A 26.3 release bundle as stageReleaseArchive lays it out: the whole catalog, the installer's scripts, the one
    thin Fabric component under components/fabric/, the runtime of each declared architecture, x64 alone, under
    runtime/, and the Materials pack."""
    path = tmp_path / "dist"
    (path / "components" / "fabric").mkdir(parents=True)
    with zipfile.ZipFile(path / "components" / "fabric" / COMPONENT_JAR, "w") as archive:
        for name, data in COMPONENT_ENTRIES.items():
            archive.writestr(name, data)
    runtime = path / "runtime"
    for arch in TARGET.architectures:
        sdk = runtime / "native" / f"remix-sdk-{arch}"
        sdk.mkdir(parents=True)
        (sdk / "d3d9.dll").write_bytes(f"{arch} runtime".encode())
        (sdk / "remixbridge.dll").write_bytes(f"{arch} bridge".encode())
    for name in SHARED_RUNTIME:
        (runtime / name).parent.mkdir(parents=True, exist_ok=True)
        (runtime / name).write_bytes(name.encode())
    (path / "resourcepacks").mkdir()
    (path / "resourcepacks" / PACK).write_bytes(b"PK\x05\x06" + bytes(18))
    shutil.copy2(util.PROJECT_DIR / "project-state.json", path / "project-state.json")
    shutil.copy2(MIGRATE, path / MIGRATE.name)
    return path


@pytest.fixture
def mc_dir(tmp_path: Path) -> Path:
    path = tmp_path / ".minecraft"
    (path / "mods").mkdir(parents=True)
    return path


@pytest.fixture
def run(tmp_path: Path, dist: Path, mc_dir: Path) -> Run:
    harness = tmp_path / "harness.ps1"
    harness.write_text(HARNESS, encoding="ascii")

    def invoke(action: str, *, thrown: bool = False) -> str:
        command = [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(harness),
            "-Installer",
            str(INSTALLER),
            "-Loaded",
            str(tmp_path / "installer-functions.ps1"),
            "-Action",
            action,
            "-Dist",
            str(dist),
            "-McDir",
            str(mc_dir),
        ]
        environment = {key: value for key, value in os.environ.items() if key.upper() != "PSMODULEPATH"}
        result = subprocess.run(
            command, capture_output=True, encoding="utf-8", errors="replace", check=False, env=environment
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert not result.stderr, result.stderr
        assert ("Thrown:" in result.stdout) == thrown, result.stdout
        return result.stdout

    return invoke


def last_json(output: str) -> Any:
    return json.loads(output.strip().splitlines()[-1])


def resource_packs(*names: str) -> str:
    return "resourcePacks:" + json.dumps(list(names), separators=(",", ":"))


def test_the_26_3_target_comes_from_the_catalog(run: Run):
    catalog = last_json(run("Catalog"))

    assert catalog == {
        "appVersion": TARGET.mod_version,
        "minecraft": "26.3",
        "javaTarget": 25,
        "dataVersion": TARGET.minecraft_data_version,
        "jdkFolder": "jdk-25",
        "loaders": ["fabric"],
        "versionId": f"fabric-loader-{FABRIC.version}-26.3",
        "profileKey": "fabric-loader-26.3",
        "installedJar": "rtx-remix-renderer-fabric.jar",
        "builtInPack": "fabric",
        "builtInPackListed": False,
        "loaderVersion": FABRIC.version,
        "apiVersion": FABRIC.api_version,
        "prismUid": "net.fabricmc.fabric-loader",
    }
    assert TARGET.minecraft_data_version == 5023
    assert TARGET.mod_version == "0.1.4"


def test_a_26_3_bundle_offers_26_3_alone_although_the_catalog_declares_1_21_1(run: Run):
    assert "1.21.1" in loader_registry.load_registry(minecraft_version="26.3").available_versions

    bundle = last_json(run("Bundle"))

    assert bundle == {"selected": "26.3", "available": ["26.3"], "jar": COMPONENT_JAR}


def test_a_target_with_one_loader_does_not_ask_for_it(run: Run):
    assert "Loader: Fabric" in run("LoaderChoice")


def test_the_mod_replaces_what_earlier_fork_releases_installed(run: Run, mc_dir: Path):
    mods = mc_dir / "mods"
    for name in EARLIER_FORK_JARS:
        (mods / name).write_bytes(b"old")
    (mods / "fabric-api-0.165.0+26.3.jar").write_bytes(b"api")
    (mods / "another-mod-1.0.jar").write_bytes(b"mine")
    (mc_dir / "options.txt").write_bytes(
        (
            "ao:true\r\n" + resource_packs("vanilla", "fabric", "file/RtxRemix-LabPBR", "file/Faithful.zip") + "\r\n"
        ).encode()
    )

    output = run("InstallMod")

    assert sorted(path.name for path in mods.iterdir()) == sorted(
        ["rtx-remix-renderer-fabric.jar", "fabric-api-0.165.0+26.3.jar", "another-mod-1.0.jar"]
    )
    # The installed JAR is the component with this host's runtime and nothing of the other architecture's.
    with zipfile.ZipFile(mods / "rtx-remix-renderer-fabric.jar") as archive:
        installed = {name: archive.read(name) for name in archive.namelist()}
    assert installed == {
        **COMPONENT_ENTRIES,
        f"native/remix-sdk-{HOST_ARCH}/d3d9.dll": f"{HOST_ARCH} runtime".encode(),
        f"native/remix-sdk-{HOST_ARCH}/remixbridge.dll": f"{HOST_ARCH} bridge".encode(),
        **{name: name.encode() for name in SHARED_RUNTIME},
    }
    assert not any(name.startswith(f"native/remix-sdk-{OTHER_ARCH}/") for name in installed)
    for name in EARLIER_FORK_JARS:
        assert f"Replacing old mod JAR: {name}" in output
    # 26.3 lists no Fabric pack: the migration drops the 1.21.1 entry and the retired baseline's, and lists nothing
    # between vanilla and the player's packs.
    assert (mc_dir / "options.txt").read_bytes().decode() == (
        "ao:true\r\n" + resource_packs("vanilla", "file/Faithful.zip") + "\r\n"
    )


def test_a_new_26_3_instance_gets_the_pack_just_above_vanilla_at_the_data_version(run: Run, mc_dir: Path):
    output = run("ArtPack")

    assert "Returned: Installed" in output
    assert (mc_dir / "options.txt").read_bytes().decode() == (
        f"version:{TARGET.minecraft_data_version}\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    )


def test_the_pack_goes_below_the_players_packs_and_a_stale_fabric_entry_goes(run: Run, mc_dir: Path):
    (mc_dir / "options.txt").write_bytes(
        ("version:5023\nao:true\n" + resource_packs("vanilla", "fabric", "file/Faithful.zip") + "\n").encode()
    )

    assert "Returned: Installed" in run("ArtPack")

    assert (mc_dir / "options.txt").read_bytes().decode() == (
        "version:5023\nao:true\n" + resource_packs("vanilla", f"file/{PACK}", "file/Faithful.zip") + "\n"
    )


def test_an_upgraded_pack_keeps_its_place_and_drops_a_stale_fabric_entry(run: Run, mc_dir: Path):
    (mc_dir / "resourcepacks").mkdir()
    (mc_dir / "resourcepacks" / "RTX-Remix-Materials-0.58.0.zip").write_bytes(b"old")
    (mc_dir / "options.txt").write_bytes(
        (
            resource_packs("vanilla", "fabric", "file/RTX-Remix-Materials-0.58.0.zip", "file/Faithful.zip") + "\r\n"
        ).encode()
    )

    assert "Returned: Updated" in run("ArtPack")

    assert (mc_dir / "options.txt").read_bytes().decode() == (
        resource_packs("vanilla", f"file/{PACK}", "file/Faithful.zip") + "\r\n"
    )


def tree(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_the_bundle_carries_the_x64_runtime_alone(dist: Path):
    assert TARGET.architectures == ("win64",)
    assert sorted(path.name for path in (dist / "runtime" / "native").glob("remix-sdk-*")) == ["remix-sdk-win64"]


def test_an_arm64_host_stops_before_anything_changes(run: Run, dist: Path, mc_dir: Path, tmp_path: Path):
    (mc_dir / "options.txt").write_bytes(b"version:5023\n")
    before = {"dist": tree(dist), "game": tree(mc_dir)}

    output = run("InstallOnArm64", thrown=True)

    assert (
        "Thrown: This release supports Windows x64 only. It carries no RTX Remix runtime for this ARM64 computer, "
        "so nothing was installed or changed." in output
    )
    # It stops before the first step: no step counter, no prerequisite check, nothing downloaded or written.
    assert "Reached:" not in output
    assert {"dist": tree(dist), "game": tree(mc_dir)} == before
    assert not (tmp_path / "session").exists()


def test_an_x64_host_goes_on_to_the_first_step(run: Run):
    output = run("InstallOnX64")

    assert "Reached: steps" in output
    assert "Reached: prerequisites" in output
    assert "supports Windows" not in output


def test_an_arm64_host_goes_on_with_a_bundle_that_declares_arm64(run: Run, dist: Path):
    # NVIDIA's dual-architecture bundles declare and carry arm64; the same check lets them through.
    state = json.loads((dist / "project-state.json").read_text(encoding="utf-8"))
    state["architectures"] = ["win64", "arm64"]
    (dist / "project-state.json").write_text(json.dumps(state), encoding="utf-8")

    output = run("InstallOnArm64")

    assert "Reached: steps" in output
    assert "supports Windows" not in output


def test_the_closing_steps_say_26_3_upgrades_the_1_21_1_world(run: Run):
    output = run("Final")

    assert "Open Singleplayer and choose NVIDIA RTX Demo." in output
    assert "The first time, Minecraft upgrades it from 1.21.1: answer its backup question, then join." in output


@pytest.mark.parametrize(
    ("version", "expected"),
    [("26.3", ["vanilla", "file/Faithful.zip"]), ("1.21.1", ["vanilla", "fabric", "file/Faithful.zip"])],
)
def test_the_migration_lists_the_loader_pack_only_where_the_target_does(
    tmp_path: Path, version: str, expected: list[str]
):
    game = tmp_path / "game"
    game.mkdir()
    (game / "options.txt").write_bytes((resource_packs("file/Faithful.zip", "fabric", "vanilla") + "\n").encode())

    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(MIGRATE),
            "-McDir",
            str(game),
            "-LegacyPackName",
            "RtxRemix-LabPBR",
            "-MinecraftVersion",
            version,
            "-ModLoader",
            "Fabric",
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert (game / "options.txt").read_bytes().decode() == resource_packs(*expected) + "\n"


# An unattended command as install.bat's header, installer.ps1's help and INSTALLER_REFERENCE.md write it, after
# PowerShell's backtick line continuations are joined.
UNATTENDED_COMMAND = re.compile(r"(?:install\.bat|installer\.ps1)\s+-Mode\s+\w+[^\r\n]*?-Unattended[^\r\n]*")


def documented_unattended_commands() -> list[str]:
    commands = []
    for document in (PACKAGING / "install.bat", INSTALLER, PACKAGING / "INSTALLER_REFERENCE.md"):
        text = re.sub(r"`\r?\n\s*", " ", document.read_text(encoding="utf-8"))
        commands += [match.group(0) for match in UNATTENDED_COMMAND.finditer(text)]
    return commands


def test_every_documented_unattended_command_names_26_3_and_fabric_and_real_flags():
    commands = documented_unattended_commands()
    parameters = set(re.findall(r"\[(?:string|switch)\]\$(\w+)", INSTALLER.read_text(encoding="utf-8")[:20000]))
    parameters.add("Verbose")

    # install.bat's header, installer.ps1's .EXAMPLE help, and INSTALLER_REFERENCE.md's headless section.
    assert len(commands) >= 4 + 4 + 8, commands
    for command in commands:
        flags = re.findall(r"(?<![\w-])-([A-Z]\w*)", command)
        assert set(flags) <= parameters, command
        # An unattended run needs both, and this release carries 26.3 with Fabric alone.
        assert "-MinecraftVersion 26.3" in command, command
        assert "-ModLoader Fabric" in command, command
        if "-Mode Uninstall" in command:
            assert "-AcknowledgeDataLoss" in command, command
