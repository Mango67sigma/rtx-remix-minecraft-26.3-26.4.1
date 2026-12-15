# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The Java packaging/installer.ps1 finds in the Microsoft launcher for the fork's Minecraft versions.

Minecraft 26.3 and 26.4 both run on Mojang's Java 25 runtime, the component java-runtime-epsilon, which the launcher
keeps beside the older java-runtime-delta (Java 21) and its predecessors. NVIDIA's installer names its own list of
components in two places, starting at delta, for Minecraft 1.21.1. The fork's installer keeps one list that starts at
epsilon, so on a computer whose launcher has the 26.x runtime it reports that Java and runs the Fabric installer with
it instead of downloading a JDK. A merge that took NVIDIA's lists back would pass every other test."""

import os
import re
from pathlib import Path

import pytest

from .installer_bundle import INSTALLER, Bundle, Computer, passed, run, write_bundle

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

# Where the Microsoft Store launcher keeps Mojang's runtimes, under %LOCALAPPDATA%.
RUNTIMES = Path("Packages") / "Microsoft.4297127D64EC6_8wekyb3d8bbwe" / "LocalCache" / "Local" / "runtime"
# The stand-in runtimes cannot run, so each one's version comes from its release file, as a JDK states it. Then the
# installer's own search for the Java that runs the Fabric installer, and what the detected state reports.
PROBE = r"""
function Get-JavaMajor {
    param([string]$JavaExe)
    $release = Join-Path (Split-Path -Parent (Split-Path -Parent $JavaExe)) 'release'
    if ((Test-Path -LiteralPath $release) -and ([IO.File]::ReadAllText($release) -match '(?m)^JAVA_VERSION="(\d+)')) {
        return [int]$Matches[1]
    }
    return 0
}
Write-Host "Installer Java: $(Resolve-JavaForLoaderInstaller -ModLoader Fabric)"
$state = Get-DetectedState
Write-Host "Launcher Java: $($state.JavaMsLauncher)"
Write-Host "Launcher Java major: $($state.JavaMsLauncherMajor)"
"""


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    computer = Computer(tmp_path / "computer")
    computer.add_microsoft_launcher()
    return computer


@pytest.fixture(params=["26.3", "26.4"])
def bundle(tmp_path: Path, request: pytest.FixtureRequest) -> Bundle:
    return write_bundle(tmp_path / "bundle", request.param)


def write_runtime(computer: Computer, component: str, version: str) -> Path:
    """One of Mojang's runtimes as the launcher unpacks it. Returns its java.exe."""
    home = computer.local_appdata / RUNTIMES / component / "windows-x64" / component
    (home / "bin").mkdir(parents=True)
    (home / "release").write_text(f'JAVA_VERSION="{version}"\n', encoding="ascii")
    (home / "bin" / "java.exe").write_bytes(b"")
    return home / "bin" / "java.exe"


def probe(bundle: Bundle, computer: Computer) -> dict[str, str]:
    [minecraft] = bundle.versions
    output = passed(run(bundle, computer, code=PROBE, minecraft_version=minecraft))
    return dict(line.split(": ", 1) for line in output.splitlines() if line.startswith(("Installer", "Launcher")))


def test_the_launchers_java_25_runtime_is_found_before_the_older_ones(bundle: Bundle, computer: Computer):
    write_runtime(computer, "java-runtime-delta", "21.0.7")
    write_runtime(computer, "java-runtime-gamma", "17.0.15")
    epsilon = write_runtime(computer, "java-runtime-epsilon", "25.0.1")

    found = probe(bundle, computer)

    assert found == {"Installer Java": str(epsilon), "Launcher Java": str(epsilon), "Launcher Java major": "25"}


def test_an_older_runtime_still_runs_the_fabric_installer_when_it_is_all_the_launcher_has(
    bundle: Bundle, computer: Computer
):
    # The Fabric installer needs Java 8 or newer; the game itself gets its Java 25 from the launcher.
    delta = write_runtime(computer, "java-runtime-delta", "21.0.7")

    found = probe(bundle, computer)

    assert found == {"Installer Java": str(delta), "Launcher Java": str(delta), "Launcher Java major": "21"}


def test_one_list_names_the_runtimes_and_starts_at_java_25():
    text = INSTALLER.read_text(encoding="utf-8")

    naming = [line.strip() for line in text.splitlines() if "'java-runtime-" in line]
    assert len(naming) == 1, naming
    assert naming[0].startswith("$script:MOJANG_RUNTIME_COMPONENTS = @('java-runtime-epsilon', 'java-runtime-delta',")
    # Both searches read that list: the Java for the loader's installer, and the one the detected state shows.
    for function in ("Resolve-JavaForLoaderInstaller", "Get-DetectedState"):
        body = re.search(rf"(?ms)^function {function} \{{.*?^\}}", text)
        assert body is not None, function
        assert "$components = $script:MOJANG_RUNTIME_COMPONENTS" in body.group(0), function
