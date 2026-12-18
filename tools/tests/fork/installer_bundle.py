# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""A release bundle and a player's computer for the fork's installer tests, both made of scratch folders.

`write_bundle` lays out an installer bundle as a release stages it, for one Minecraft version or for several: the
installer's own scripts, the catalog, one thin Fabric component for each version under components/fabric/, the x64
runtime once under runtime/, the Materials zip and the Showcase World zip. packaging/INSTALLER_REFERENCE.md describes
that layout, and the installer decides from it which versions it offers. A version is its catalog key, 26.3 or 26.4;
its component is named for the Minecraft release it installs, the catalog's minecraft.version (26.4.1 for 26.4), and
depends on the releases its JAR runs on, as the build writes them.

`Computer` is the player's side: %APPDATA%, %LOCALAPPDATA% and %TEMP% in a scratch folder, a Prism data folder, and the
Microsoft launcher's game folder once `add_microsoft_launcher` made its profile file. Nothing reaches the real folders
of the machine that runs the tests, which may hold a real install.

`run` runs the installer from the bundle under Windows PowerShell 5.1, as install.bat does: the functions of the
bundle's own installer.ps1 and then its entry point, with the parameters given. What a test cannot have is replaced,
and only that: the network (a download writes a file of zeros and prints its address), the console (each menu prints
its header, title, cursor and items and takes the next of `picks`, "<Enter>" for the item the cursor starts on, and Esc
once they run out; each yes/no question takes the next of `answers`), the check that refuses an elevated CI runner, a
launcher that would open, and the programs of this machine (no java or Prism on the PATH, and the Java that runs the
Fabric installer only where `Computer.add_fabric_installer` put a stand-in). With `code` the run executes that
PowerShell instead of the entry point, with the same functions loaded. `run_script` runs the bundle's installer.ps1
itself, untouched, for the modes that need none of that."""

from __future__ import annotations

import gzip
import io
import json
import os
import re
import shutil
import struct
import subprocess
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from rtx_tools.benchmark import util

from .target import CHECKOUT_PROJECT_STATE, catalog_building

PACKAGING = util.PROJECT_DIR / "packaging"
INSTALLER = PACKAGING / "installer.ps1"
SCRIPTS = ("installer.ps1", "install.bat", "migrate_resource_packs.ps1")
INSTANCE = "NVIDIA RTX Remix for Minecraft"
INSTALLED_JAR = "rtx-remix-renderer-fabric.jar"
PACK = "RTX-Remix-Materials-0.61.0.zip"
WORLD = "NVIDIA RTX Demo"
WORLD_ZIP = "RTX-Remix-Showcase-World-v0.11.1.zip"
# The data version of Minecraft 1.21.1, which saved the Showcase World.
WORLD_DATA_VERSION = 3955
# The build a scratch bundle carries, and one an earlier release installed: a mod version as the build writes it into
# fabric.mod.json, the release's version followed by the build time and the commit.
BUNDLE_STAMP = "202612200900-5d6e7f8"
EARLIER_BUILD = "0.1.3-202611011200-1234abc"
SHARED_RUNTIME = (
    "native/rtx.conf",
    "native/textures/overcast_thunderstorm_bc6u.dds",
    "native/rtx-remix/mods/minecraft-logic/confs/view_distance_lod.conf",
    "packaging/licenses/RTX-Remix-LICENSE.txt",
)
# The functions file the harness writes beside the bundle's installer.ps1, which is not part of the bundle.
LOADED = "installer.loaded.ps1"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

HARNESS = r"""
param([string]$Installer, [string]$Loaded, [string]$Arguments, [string]$Code)
$ProgressPreference = 'SilentlyContinue'
# The bundle's own project-state.json, beside its installer.ps1, as in a release.
Remove-Item Env:RTXREMIX_PROJECT_STATE -ErrorAction SilentlyContinue
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Installer, [ref]$null, [ref]$null)
$entryPoint = $ast.EndBlock.Statements[-1]
if ($entryPoint -isnot [System.Management.Automation.Language.TryStatementAst]) {
    throw 'installer.ps1 no longer ends with its entry point'
}
$start = $ast.ParamBlock.Extent.EndOffset
$body = $ast.Extent.Text.Substring($start, $entryPoint.Extent.StartOffset - $start)
[IO.File]::WriteAllText($Loaded, $body, [Text.UTF8Encoding]::new($true))
# The installer's parameters, which its functions and its entry point read from this scope.
$Mode = ''; $Launcher = ''; $ModLoader = ''; $MinecraftVersion = ''; $OutputPath = ''; $PrismVersion = 'latest'
$PrismDataDir = ''; $GitHubToken = ''; $DevServer = ''; $Mod = ''; $ArtPack = ''; $World = ''
$Unattended = [switch]$false; $AcknowledgeDataLoss = [switch]$false; $SkipHashCheck = [switch]$false
$given = [IO.File]::ReadAllText($Arguments) | ConvertFrom-Json
foreach ($property in $given.Parameters.PSObject.Properties) {
    $value = if ($property.Value -is [bool]) { [switch]$property.Value } else { [string]$property.Value }
    Set-Variable -Name $property.Name -Value $value
}
. $Loaded
$script:TestPicks = [System.Collections.Generic.Queue[string]]::new([string[]]@($given.Picks))
$script:TestAnswers = [System.Collections.Generic.Queue[string]]::new([string[]]@($given.Answers))
function Invoke-Menu {
    param([string]$Title, [array]$Items, [string]$Footer, [scriptblock]$Header, [string]$Selected)
    if ($Header) { & $Header }
    Write-Host "Menu: $Title"
    Write-Host "Cursor: $Selected"
    foreach ($item in $Items) {
        $disabled = [bool]($item.PSObject.Properties['Disabled'] -and $item.Disabled)
        Write-Host "Item: $($item.Label) | $($item.Hint) | disabled=$disabled"
    }
    if ($script:TestPicks.Count -eq 0) {
        Write-Host 'Picked: (Esc)'
        return $null
    }
    $enabled = @($Items | Where-Object { -not ($_.PSObject.Properties['Disabled'] -and $_.Disabled) })
    $pick = $script:TestPicks.Dequeue()
    if ($pick -eq '<Enter>') {
        # The item the cursor starts on: the -Selected one when it is enabled, else the first enabled one.
        $start = @($enabled | Where-Object { "$($_.Value)" -eq $Selected })
        $pick = if ($start.Count) { "$($start[0].Value)" } else { "$($enabled[0].Value)" }
    }
    if (@($enabled | Where-Object { "$($_.Value)" -eq $pick }).Count -eq 0) {
        throw "The test picked '$pick', which the menu '$Title' does not offer."
    }
    Write-Host "Picked: $pick"
    return $pick
}
function Confirm-YesNo {
    param([string]$Prompt, [switch]$DefaultNo)
    if ($script:TestAnswers.Count -eq 0) { throw "The test has no answer to: $Prompt" }
    $answer = $script:TestAnswers.Dequeue()
    Write-Host "Asked: $Prompt -> $answer"
    return $answer -eq 'yes'
}
function Read-KeyRaw { return [ConsoleKeyInfo]::new([char]13, [ConsoleKey]::Enter, $false, $false, $false) }
function Test-KeyAvailable { return $false }
function Test-InteractiveHost { return $true }
function Test-ElevationAllowed { return $true }
function Start-Sleep { }
function Get-Command { }
function Find-PrismExe { return $null }
function Install-PrismPortable { throw 'The test would have downloaded Prism Launcher.' }
function Install-ManagedJdk { throw 'The test would have downloaded a JDK.' }
function Start-InstalledLauncher {
    param([string]$Launcher, [string]$PrismDataDir)
    Write-Host "Called: Start-InstalledLauncher $Launcher"
}
function Wait-MinecraftLauncherClosed { Write-Host 'Called: Wait-MinecraftLauncherClosed' }
function Invoke-VerifiedDownload {
    param([string]$Url, [string]$Destination, [string]$ExpectedSha256, [string]$ChecksumUrl)
    Write-Host "Download: $Url"
    [IO.File]::WriteAllBytes($Destination, [byte[]]::new(4096))
}
if ($env:RTX_TEST_LOADER_INSTALLER_JAVA) {
    function Resolve-JavaForLoaderInstaller {
        param([string]$ModLoader)
        return $env:RTX_TEST_LOADER_INSTALLER_JAVA
    }
}
if ($Code) {
    . $Code
} else {
    . ([scriptblock]::Create($entryPoint.Extent.Text))
}
"""

# Stands in for the Java that runs the Fabric installer in the Microsoft launcher: java.cmd hands its arguments,
# "-jar <installer> client -mcversion <minecraft> -loader <loader>", to this script, which does what the Fabric
# installer does to %APPDATA%\.minecraft: it makes the version's folder and registers the profile fabric-loader-<mc>,
# under the name of its key, pointing at that version. Each call is appended to fabric-installer-calls.txt.
FABRIC_INSTALLER = r"""
$minecraft = $args[[array]::IndexOf($args, '-mcversion') + 1]
$loader = $args[[array]::IndexOf($args, '-loader') + 1]
Add-Content -LiteralPath (Join-Path $PSScriptRoot 'fabric-installer-calls.txt') -Value ($args -join ' ')
$root = Join-Path $env:APPDATA '.minecraft'
$versionId = "fabric-loader-$loader-$minecraft"
$null = New-Item -ItemType Directory -Force -Path (Join-Path $root "versions\$versionId")
$path = Join-Path $root 'launcher_profiles.json'
$json = [IO.File]::ReadAllText($path) | ConvertFrom-Json
$key = "fabric-loader-$minecraft"
$profile = [pscustomobject]@{ name = $key; type = 'custom'; lastVersionId = $versionId }
$json.profiles | Add-Member -NotePropertyName $key -NotePropertyValue $profile -Force
[IO.File]::WriteAllText($path, ($json | ConvertTo-Json -Depth 32), [Text.UTF8Encoding]::new($false))
"""


def checkout_state() -> dict[str, Any]:
    return json.loads(CHECKOUT_PROJECT_STATE.read_text(encoding="utf-8-sig"))


def mod_version() -> str:
    return checkout_state()["mod"]["version"]


def bundle_build() -> str:
    """The mod version the components of a scratch bundle declare."""
    return f"{mod_version()}-{BUNDLE_STAMP}"


def component_name(release: str, version: str | None = None) -> str:
    """The thin Fabric component's file name, as gradle/loader-module.gradle's installerThinJar names it: for the
    Minecraft release its version builds against."""
    return f"rtx-remix-renderer-{version or mod_version()}-mc{release}-fabric-thin.jar"


def mod_jar_entries(build: str, minecraft: str | list[str]) -> dict[str, bytes]:
    """What a mod JAR without a runtime holds: the manifest, the Fabric metadata the build expands, which names the
    build and the Minecraft it runs on, one release or a list of them, and the list the mod checks its shipped files
    against."""
    metadata = {
        "schemaVersion": 1,
        "id": "rtx-remix-renderer",
        "version": build,
        "depends": {"fabricloader": ">=0.20.1", "minecraft": minecraft, "java": ">=25"},
    }
    return {
        "META-INF/MANIFEST.MF": b"Manifest-Version: 1.0\r\n",
        "fabric.mod.json": json.dumps(metadata, indent=4).encode(),
        "rtx-remix-shipped-payload.sha256": b"",
    }


def write_mod_jar(path: Path, build: str, minecraft: str | list[str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in mod_jar_entries(build, minecraft).items():
            archive.writestr(name, data)
    return path


def read_mod_jar(path: Path) -> dict[str, Any]:
    """The Fabric metadata of an installed mod JAR."""
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read("fabric.mod.json"))


def level_dat(data_version: int) -> bytes:
    """A level.dat as Minecraft writes one, gzip-compressed NBT, as far as the data version of the game that saved it:
    the root compound holds Data, which holds the level's name and DataVersion."""

    def named(tag: int, name: str) -> bytes:
        return bytes([tag]) + struct.pack(">H", len(name)) + name.encode()

    name = named(8, "LevelName") + struct.pack(">H", 4) + b"Demo"
    version = named(3, "DataVersion") + struct.pack(">i", data_version)
    return gzip.compress(named(10, "") + named(10, "Data") + name + version + b"\x00\x00")


def write_world(saves: Path, name: str, data_version: int) -> Path:
    """A world in a saves folder, last saved by the Minecraft of `data_version`."""
    world = saves / name
    (world / "region").mkdir(parents=True)
    (world / "level.dat").write_bytes(level_dat(data_version))
    (world / "region" / "r.0.0.mca").write_bytes(b"region")
    return world


def pack_bytes(formats: tuple[int, int] | None) -> bytes:
    """A resource pack zip whose pack.mcmeta declares the formats it supports as a release's Materials zip does,
    min_format and max_format, or holds no pack.mcmeta for None."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        if formats is not None:
            pack = {"description": "RTX Remix Materials", "min_format": formats[0], "max_format": formats[1]}
            archive.writestr("pack.mcmeta", json.dumps({"pack": pack}, indent=2))
        archive.writestr("assets/minecraft/textures/block/stone.png", b"png")
    return buffer.getvalue()


@dataclass(frozen=True)
class Bundle:
    """A scratch installer bundle: where it is, the catalog it carries, and the Minecraft versions it carries a
    component for."""

    path: Path
    state: dict[str, Any]
    versions: tuple[str, ...]
    build: str

    def component(self, minecraft: str) -> Path:
        name = component_name(self.release(minecraft), self.state["mod"]["version"])
        return self.path / "components" / "fabric" / name

    def release(self, minecraft: str) -> str:
        """The Minecraft release the catalog's version `minecraft` installs, its minecraft.version."""
        return self.state["versions"][minecraft]["minecraft"]["version"]

    def dependency(self, minecraft: str) -> str | list[str]:
        """The Minecraft dependency the build writes into the fabric.mod.json of version `minecraft`: the one release
        its JAR runs on, or the list of them (minecraft.acceptedVersions)."""
        accepted = self.state["versions"][minecraft]["minecraft"].get("acceptedVersions") or [self.release(minecraft)]
        return accepted[0] if len(accepted) == 1 else list(accepted)

    def fabric(self, minecraft: str) -> dict[str, Any]:
        """The catalog's Fabric entry for `minecraft`."""
        return self.state["versions"][minecraft]["loaders"]["fabric"]

    def fabric_api(self, minecraft: str) -> str:
        """The Fabric API JAR the catalog pins for `minecraft`."""
        return f"fabric-api-{self.fabric(minecraft)['api']['version']}.jar"

    def data_version(self, minecraft: str) -> int:
        return self.state["versions"][minecraft]["minecraft"]["dataVersion"]

    def pack_format(self, minecraft: str) -> int:
        return self.state["versions"][minecraft]["minecraft"]["resourcePackFormat"]


def write_bundle(
    root: Path,
    *versions: str,
    built: tuple[str, ...] | None = None,
    pack_formats: tuple[int, int] | None | Literal["range"] = "range",
) -> Bundle:
    """An installer bundle at `root` that carries `versions`, laid out as a release's is. Its catalog is the checkout's
    with `built` as its builtVersions, by default the versions the checkout builds and the ones the bundle carries.
    The Materials zip declares the range of the carried versions' resource pack formats, or `pack_formats`."""
    current = checkout_state()
    if built is None:
        built = tuple(version for version in current["versions"] if version in {*current["builtVersions"], *versions})
    state = catalog_building(*built)
    build = f"{state['mod']['version']}-{BUNDLE_STAMP}"
    bundle = Bundle(path=root, state=state, versions=versions, build=build)
    root.mkdir(parents=True)
    for script in SCRIPTS:
        shutil.copy2(PACKAGING / script, root / script)
    (root / "project-state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    for minecraft in versions:
        write_mod_jar(bundle.component(minecraft), build, bundle.dependency(minecraft))
    runtime = root / "runtime"
    for arch in state["architectures"]:
        sdk = runtime / "native" / f"remix-sdk-{arch}"
        sdk.mkdir(parents=True)
        (sdk / "d3d9.dll").write_bytes(f"{arch} runtime".encode())
        (sdk / "remixbridge.dll").write_bytes(f"{arch} bridge".encode())
    for name in SHARED_RUNTIME:
        (runtime / name).parent.mkdir(parents=True, exist_ok=True)
        (runtime / name).write_bytes(name.encode())
    if pack_formats == "range":
        formats = [bundle.pack_format(minecraft) for minecraft in versions]
        pack_formats = (min(formats), max(formats))
    assert not isinstance(pack_formats, str)
    (root / "resourcepacks").mkdir()
    (root / "resourcepacks" / PACK).write_bytes(pack_bytes(pack_formats))
    (root / "saves").mkdir()
    with zipfile.ZipFile(root / "saves" / WORLD_ZIP, "w") as archive:
        archive.writestr(f"{WORLD}/level.dat", level_dat(WORLD_DATA_VERSION))
        archive.writestr(f"{WORLD}/region/r.0.0.mca", b"region")
    return bundle


@dataclass
class Computer:
    """A player's computer under one scratch folder."""

    root: Path
    environment: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for folder in (self.appdata, self.local_appdata, self.temp, self.prism):
            folder.mkdir(parents=True, exist_ok=True)

    @property
    def appdata(self) -> Path:
        return self.root / "Roaming"

    @property
    def local_appdata(self) -> Path:
        return self.root / "Local"

    @property
    def temp(self) -> Path:
        return self.root / "Temp"

    @property
    def prism(self) -> Path:
        """The data folder of the Prism the player already has, which a run names with -PrismDataDir."""
        return self.root / "PrismLauncher"

    @property
    def instance(self) -> Path:
        return self.prism / "instances" / INSTANCE

    def game(self, launcher: str = "Prism") -> Path:
        """The game folder of the RTX Remix Prism instance, or the Microsoft launcher's."""
        return self.instance / ".minecraft" if launcher == "Prism" else self.appdata / ".minecraft"

    def add_microsoft_launcher(self, profiles: dict[str, Any] | None = None) -> Path:
        """The Microsoft launcher as it is once it has been started: its profile file in its game folder."""
        path = self.appdata / ".minecraft" / "launcher_profiles.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"profiles": profiles or {}, "version": 3}), encoding="utf-8")
        return path

    def microsoft_profiles(self) -> dict[str, Any]:
        path = self.appdata / ".minecraft" / "launcher_profiles.json"
        return json.loads(path.read_text(encoding="utf-8-sig"))["profiles"]

    def add_fabric_installer(self) -> Path:
        """The Java that runs the Fabric installer for the Microsoft launcher, standing in as FABRIC_INSTALLER says.
        Returns the file its calls are written to."""
        folder = self.root / "java"
        folder.mkdir()
        (folder / "fabric-installer.ps1").write_text(FABRIC_INSTALLER, encoding="ascii")
        (folder / "java.cmd").write_text(
            "@echo off\r\n"
            'powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0fabric-installer.ps1" %*\r\n'
            "exit /b %ERRORLEVEL%\r\n",
            encoding="ascii",
        )
        self.environment["RTX_TEST_LOADER_INSTALLER_JAVA"] = str(folder / "java.cmd")
        return folder / "fabric-installer-calls.txt"

    def env(self) -> dict[str, str]:
        """The environment of a run: the scratch user folders, an x64 host whatever runs the test, Windows
        PowerShell's own module path, and no catalog or target of the test session."""
        dropped = {"PSMODULEPATH", "PROCESSOR_ARCHITEW6432", "RTXREMIX_PROJECT_STATE", "RTXREMIX_MINECRAFT_VERSION"}
        env = {key: value for key, value in os.environ.items() if key.upper() not in dropped}
        env |= {
            "APPDATA": str(self.appdata),
            "LOCALAPPDATA": str(self.local_appdata),
            "TEMP": str(self.temp),
            "TMP": str(self.temp),
            "PROCESSOR_ARCHITECTURE": "AMD64",
        }
        return env | self.environment


PARAMETERS = {
    "mode": "Mode",
    "launcher": "Launcher",
    "mod_loader": "ModLoader",
    "minecraft_version": "MinecraftVersion",
    "unattended": "Unattended",
    "acknowledge_data_loss": "AcknowledgeDataLoss",
    "output_path": "OutputPath",
    "prism_data_dir": "PrismDataDir",
    "dev_server": "DevServer",
    "mod": "Mod",
    "art_pack": "ArtPack",
    "world": "World",
}
POWERSHELL = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"]


def named_parameters(computer: Computer, parameters: dict[str, Any]) -> dict[str, Any]:
    """The installer's parameters for the keyword arguments of a run. A run names the scratch Prism unless it says
    prism_data_dir=None."""
    given = {"prism_data_dir": computer.prism} | parameters
    unknown = set(given) - set(PARAMETERS)
    assert not unknown, unknown
    return {
        PARAMETERS[name]: value if isinstance(value, bool) else str(value)
        for name, value in given.items()
        if value is not None and value is not False
    }


def run(
    bundle: Bundle,
    computer: Computer,
    *,
    code: str | None = None,
    picks: tuple[str, ...] | list[str] = (),
    answers: tuple[str, ...] | list[str] = (),
    **parameters: Any,
) -> subprocess.CompletedProcess[str]:
    """Run the bundle's installer on the computer, as the module docstring says, and return the process with the
    colour codes taken out of its output."""
    harness = computer.root / "harness.ps1"
    harness.write_text(HARNESS, encoding="ascii")
    arguments = computer.root / "harness-arguments.json"
    given = {"Parameters": named_parameters(computer, parameters), "Picks": list(picks), "Answers": list(answers)}
    arguments.write_text(json.dumps(given), encoding="utf-8")
    command = [*POWERSHELL, "-File", str(harness), "-Installer", str(bundle.path / "installer.ps1")]
    command += ["-Loaded", str(bundle.path / LOADED), "-Arguments", str(arguments)]
    if code is not None:
        snippet = computer.root / "harness-code.ps1"
        snippet.write_text(code, encoding="ascii")
        command += ["-Code", str(snippet)]
    return finished(command, computer)


def run_script(bundle: Bundle, computer: Computer, **parameters: Any) -> subprocess.CompletedProcess[str]:
    """Run the bundle's installer.ps1 itself with the parameters given, nothing replaced."""
    command = [*POWERSHELL, "-File", str(bundle.path / "installer.ps1")]
    for name, value in named_parameters(computer, parameters).items():
        command += [f"-{name}"] if value is True else [f"-{name}", value]
    return finished(command, computer)


def finished(command: list[str], computer: Computer) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command, capture_output=True, encoding="utf-8", errors="replace", check=False, env=computer.env()
    )
    result.stdout = ANSI.sub("", result.stdout)
    result.stderr = ANSI.sub("", result.stderr)
    return result


def passed(result: subprocess.CompletedProcess[str]) -> str:
    """The output of a run that has to have succeeded without writing an error."""
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    return result.stdout


def menus(output: str) -> list[list[str]]:
    """What each menu of a run printed: its title, its cursor, its items, and the pick."""
    shown: list[list[str]] = []
    for line in output.splitlines():
        if line.startswith("Menu: "):
            shown.append([])
        if shown and line.startswith(("Menu: ", "Cursor: ", "Item: ", "Picked: ")):
            shown[-1].append(line)
    return shown


def menu(output: str, title: str) -> list[str]:
    """The one menu of a run whose title holds `title`."""
    [found] = [shown for shown in menus(output) if title in shown[0]]
    return found


def tree(root: Path) -> dict[str, bytes]:
    """Every file under a folder, apart from the functions file the harness writes into a bundle."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and path.name != LOADED
    }


def names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []


def resource_packs(*packs: str) -> str:
    """The resourcePacks line of an options.txt."""
    return "resourcePacks:" + json.dumps(list(packs), separators=(",", ":"))


def downloads(output: str) -> list[str]:
    """The addresses a run downloaded from, in order."""
    return [line.removeprefix("Download: ") for line in output.splitlines() if line.startswith("Download: ")]


def fabric_api_url(bundle: Bundle, minecraft: str) -> str:
    """Where the installer downloads the Fabric API the catalog pins for `minecraft` from."""
    version = bundle.fabric(minecraft)["api"]["version"]
    return f"https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/{version}/fabric-api-{version}.jar"


def installer_written_pack(minecraft: str, loader: str) -> dict[str, Any]:
    """mmc-pack.json as the installer writes it, before Prism has loaded the instance: Minecraft and Fabric Loader,
    and no LWJGL, which Prism adds itself at the version that Minecraft's metadata names."""
    return {
        "components": [
            {"cachedName": "Minecraft", "important": True, "uid": "net.minecraft", "version": minecraft},
            {"cachedName": "Fabric Loader", "uid": "net.fabricmc.fabric-loader", "version": loader},
        ],
        "formatVersion": 1,
    }


def prism_saved_pack(
    minecraft: str, loader: str, lwjgl: str, extra: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    """mmc-pack.json as Prism writes it back after loading the instance: the components it resolved, with what it
    cached about each, and the two it adds as dependencies and marks volatile, LWJGL and Intermediary Mappings, whose
    versions follow Minecraft's. `extra` are components the player added."""
    return {
        "components": [
            {
                "cachedName": "LWJGL 3",
                "cachedVersion": lwjgl,
                "cachedVolatile": True,
                "dependencyOnly": True,
                "uid": "org.lwjgl3",
                "version": lwjgl,
            },
            {
                "cachedName": "Minecraft",
                "cachedRequires": [{"suggests": lwjgl, "uid": "org.lwjgl3"}],
                "cachedVersion": minecraft,
                "important": True,
                "uid": "net.minecraft",
                "version": minecraft,
            },
            {
                "cachedName": "Intermediary Mappings",
                "cachedRequires": [{"equals": minecraft, "uid": "net.minecraft"}],
                "cachedVersion": minecraft,
                "cachedVolatile": True,
                "dependencyOnly": True,
                "uid": "net.fabricmc.intermediary",
                "version": minecraft,
            },
            *(extra or []),
            {
                "cachedConflicts": [{"uid": "net.fabricmc.intermediary"}],
                "cachedName": "Fabric Loader",
                "cachedRequires": [{"uid": "net.fabricmc.intermediary"}],
                "cachedVersion": loader,
                "uid": "net.fabricmc.fabric-loader",
                "version": loader,
            },
        ],
        "formatVersion": 1,
    }


def read_pack(computer: Computer) -> dict[str, Any]:
    """The mmc-pack.json of the RTX Remix Prism instance."""
    return json.loads((computer.instance / "mmc-pack.json").read_text(encoding="utf-8-sig"))


def write_pack(computer: Computer, pack: dict[str, Any]) -> None:
    computer.instance.mkdir(parents=True, exist_ok=True)
    (computer.instance / "mmc-pack.json").write_text(json.dumps(pack, indent=4) + "\n", encoding="utf-8")
