# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""Whether the menu of packaging/installer.ps1 offers Upgrade or Repair for the mod it finds installed, for either
Minecraft version of the fork.

Every release installs the mod as mods/rtx-remix-renderer-fabric.jar, so the file name cannot tell an older install
from the build a download carries. The installer reads the build from inside both JARs instead, the installed one and
the bundle's component: the version in fabric.mod.json, which holds the release's version, the build time and the
commit, and the Minecraft version it depends on. Another build, or the same one for another Minecraft version, is an
upgrade; the same build is a repair. A JAR that does not say is compared by file name, as before."""

import json
import os
import zipfile
from pathlib import Path

import pytest

from . import installer_bundle
from .installer_bundle import EARLIER_BUILD, INSTALLED_JAR, Bundle, Computer, menu, passed, run, write_bundle

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

UPGRADE_HEADLINE = "An upgrade is available; installed version differs from package."
REPAIR_HEADLINE = "Package version matches installed version; pick Repair to reinstall packaged files."


def runs_on(bundle: Bundle, minecraft: str) -> str:
    """The Minecraft the component of version `minecraft` says it runs on, as the detected state shows it: its one
    release, or every release of its line that its JAR accepts, such as "26.4 and 26.4.1"."""
    releases = bundle.dependency(minecraft)
    if isinstance(releases, str):
        return releases
    return f"{', '.join(releases[:-1])} and {releases[-1]}"


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    return Computer(tmp_path / "computer")


@pytest.fixture(params=["26.3", "26.4"])
def bundle(tmp_path: Path, request: pytest.FixtureRequest) -> Bundle:
    """A bundle that carries one Minecraft version, so the installer selects it without asking."""
    return write_bundle(tmp_path / "bundle", request.param)


@pytest.fixture
def bundle_26_3(tmp_path: Path) -> Bundle:
    return write_bundle(tmp_path / "bundle", "26.3")


def main_menu(bundle: Bundle, computer: Computer) -> tuple[list[str], str]:
    """The main menu's items, and everything the run printed, its detected-state block and headline included."""
    output = passed(run(bundle, computer, picks=["Quit"]))
    items = [line for line in menu(output, "Choose an action") if line.startswith("Item: ")]
    return items, output


def test_an_older_install_under_the_fixed_name_is_an_upgrade(bundle: Bundle, computer: Computer):
    [minecraft] = bundle.versions
    installer_bundle.write_mod_jar(computer.game() / "mods" / INSTALLED_JAR, EARLIER_BUILD, minecraft)

    items, output = main_menu(bundle, computer)

    assert (
        items[0]
        == f"Item: Upgrade | update to {bundle.build} for Minecraft {runs_on(bundle, minecraft)} | disabled=False"
    )
    assert items[1].startswith("Item: Install | ")
    assert UPGRADE_HEADLINE in output
    assert REPAIR_HEADLINE not in output
    # The detected state shows what each JAR says it is beside the name both share.
    assert f"{INSTALLED_JAR} ({bundle.build} for Minecraft {runs_on(bundle, minecraft)})" in output
    assert f"Prism [Fabric] : {INSTALLED_JAR} ({EARLIER_BUILD} for Minecraft {minecraft})  [differs]" in output


def test_the_packaged_build_already_installed_is_a_repair(bundle: Bundle, computer: Computer):
    [minecraft] = bundle.versions
    installer_bundle.write_mod_jar(computer.game() / "mods" / INSTALLED_JAR, bundle.build, bundle.dependency(minecraft))

    items, output = main_menu(bundle, computer)

    assert items[0] == "Item: Repair | reinstall the matching version | disabled=False"
    assert REPAIR_HEADLINE in output
    assert UPGRADE_HEADLINE not in output
    assert (
        f"Prism [Fabric] : {INSTALLED_JAR} ({bundle.build} for Minecraft {runs_on(bundle, minecraft)})  [match]"
        in output
    )


def test_the_same_build_for_another_minecraft_version_is_not_a_repair(bundle_26_3: Bundle, computer: Computer):
    # The two versions' JARs of one release are built from one commit and can carry one mod version.
    installer_bundle.write_mod_jar(computer.game() / "mods" / INSTALLED_JAR, bundle_26_3.build, "26.4")

    items, output = main_menu(bundle_26_3, computer)

    assert items[0].startswith("Item: Upgrade | ")
    assert f"({bundle_26_3.build} for Minecraft 26.4)  [differs]" in output


def test_the_build_decides_whatever_the_installed_file_is_called(bundle_26_3: Bundle, computer: Computer):
    # The release's standalone JAR put into mods by hand keeps the release's name.
    name = f"rtx-remix-renderer-{installer_bundle.mod_version()}-mc26.3-fabric.jar"
    installer_bundle.write_mod_jar(computer.game() / "mods" / name, bundle_26_3.build, "26.3")

    items, output = main_menu(bundle_26_3, computer)

    assert items[0].startswith("Item: Repair | ")
    assert f"Prism [Fabric] : {name} ({bundle_26_3.build} for Minecraft 26.3)  [match]" in output


@pytest.mark.parametrize(
    ("name", "first", "badge"),
    [
        (INSTALLED_JAR, "Repair", "[match]"),
        ("rtx-remix-renderer-0.1.2-win64.jar", "Upgrade", "[differs]"),
    ],
)
def test_a_jar_that_does_not_say_what_it_is_is_compared_by_name(
    bundle_26_3: Bundle, computer: Computer, name: str, first: str, badge: str
):
    mods = computer.game() / "mods"
    mods.mkdir(parents=True)
    (mods / name).write_bytes(b"not a JAR")

    items, output = main_menu(bundle_26_3, computer)

    assert items[0].startswith(f"Item: {first} | ")
    assert f"Prism [Fabric] : {name}  {badge}" in output


@pytest.mark.parametrize(("installed", "first"), [(EARLIER_BUILD, "Upgrade"), (None, "Repair")])
def test_the_microsoft_launcher_install_is_told_apart_the_same_way(
    bundle: Bundle, computer: Computer, installed: str | None, first: str
):
    [minecraft] = bundle.versions
    # The profile the installer registers names the release the version installs.
    release = bundle.release(minecraft)
    version_id = f"fabric-loader-{bundle.fabric(minecraft)['loader']['version']}-{release}"
    computer.add_microsoft_launcher({f"fabric-loader-{release}": {"name": "RTX", "lastVersionId": version_id}})
    build = installed or bundle.build
    dependency = minecraft if installed else bundle.dependency(minecraft)
    installer_bundle.write_mod_jar(computer.game("Microsoft") / "mods" / INSTALLED_JAR, build, dependency)

    items, output = main_menu(bundle, computer)

    assert items[0].startswith(f"Item: {first} | ")
    badge = "[match]" if first == "Repair" else "[differs]"
    shown = minecraft if installed else runs_on(bundle, minecraft)
    assert f"Microsoft [Fabric] : {INSTALLED_JAR} ({build} for Minecraft {shown})  {badge}" in output


def test_nothing_installed_is_still_an_install(bundle: Bundle, computer: Computer):
    items, output = main_menu(bundle, computer)

    assert items[0] == "Item: Install | fresh install | disabled=False"
    assert "Mod installed:  (none)" in output


READ_BUILDS = r"""
function Show-Build {
    param([string]$Name, $Build)
    $json = if ($null -eq $Build) { 'null' } else { ConvertTo-Json -InputObject $Build -Compress }
    Write-Host "Build: $Name = $json"
}
foreach ($jar in Get-ChildItem -LiteralPath $env:RTX_TEST_JARS -Filter '*.jar' | Sort-Object Name) {
    Show-Build -Name $jar.BaseName -Build (Get-ModJarBuild -Path $jar.FullName)
}
Show-Build -Name 'missing' -Build (Get-ModJarBuild -Path (Join-Path $env:RTX_TEST_JARS 'none.jar'))
"""


def test_a_build_is_read_from_the_fabric_metadata_alone(bundle_26_3: Bundle, computer: Computer, tmp_path: Path):
    jars = tmp_path / "jars"
    jars.mkdir()

    def write(name: str, metadata: object | None) -> None:
        with zipfile.ZipFile(jars / f"{name}.jar", "w") as archive:
            archive.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\n")
            if metadata is not None:
                text = metadata if isinstance(metadata, str) else json.dumps(metadata)
                archive.writestr("fabric.mod.json", text)

    write("exact", {"version": "0.1.4-202611221200-1a2b3c4", "depends": {"minecraft": "26.3"}})
    # A build may write a range, or several: the first version is the lowest game it runs on, and each one names a
    # release, as the line 26.4's build writes the two it runs on.
    write("range", {"version": "0.2.0", "depends": {"minecraft": ">=26.4 <26.5"}})
    write("list", {"version": "0.2.0", "depends": {"minecraft": ["26.4", "26.4.1"]}})
    write("no-game", {"version": "0.2.0", "depends": {"fabricloader": ">=0.20.1"}})
    # Forge's metadata holds a placeholder the loader fills in when the game starts.
    write("placeholder", {"version": "${file.jarVersion}", "depends": {"minecraft": "26.3"}})
    write("no-version", {"depends": {"minecraft": "26.3"}})
    write("broken", "{ not json")
    write("other-loader", None)
    (jars / "not-a-zip.jar").write_bytes(b"not a JAR")
    computer.environment["RTX_TEST_JARS"] = str(jars)

    output = passed(run(bundle_26_3, computer, code=READ_BUILDS))

    builds = dict(line.removeprefix("Build: ").split(" = ", 1) for line in output.splitlines() if "Build: " in line)
    assert {name: json.loads(build) for name, build in builds.items()} == {
        "exact": {"Version": "0.1.4-202611221200-1a2b3c4", "Minecraft": "26.3", "Releases": ["26.3"]},
        "range": {"Version": "0.2.0", "Minecraft": "26.4", "Releases": ["26.4"]},
        "list": {"Version": "0.2.0", "Minecraft": "26.4", "Releases": ["26.4", "26.4.1"]},
        "no-game": {"Version": "0.2.0", "Minecraft": None, "Releases": []},
        "placeholder": None,
        "no-version": None,
        "broken": None,
        "other-loader": None,
        "not-a-zip": None,
        "missing": None,
    }
