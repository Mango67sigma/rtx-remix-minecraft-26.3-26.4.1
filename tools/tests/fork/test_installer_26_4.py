# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What packaging/installer.ps1 and packaging/migrate_resource_packs.ps1 do for the fork's Minecraft 26.4 target, run
under Windows PowerShell 5.1 against a scratch bundle and a scratch computer.

Everything the installer does for 26.4 comes from that version's catalog entry: Fabric Loader 0.20.1 and Fabric API
0.169.4+26.4, Java 25, data version 5136 and resource pack format 104. Minecraft 26.4 needs another LWJGL than 26.3,
3.4.3-mojang, which Prism adds to an instance itself; the installer writes Minecraft and the loader and leaves the
LWJGL that Prism resolved alone. test_installer_versions.py holds what the two versions share and what happens
between them, and this file pins the values of 26.4."""

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from .installer_bundle import (
    INSTALLED_JAR,
    INSTALLER,
    PACK,
    PACKAGING,
    Bundle,
    Computer,
    downloads,
    menus,
    names,
    passed,
    prism_saved_pack,
    read_mod_jar,
    read_pack,
    resource_packs,
    run,
    write_bundle,
    write_pack,
)
from .target import registry_for

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

TARGET = "26.4"
FABRIC = registry_for(TARGET).get("fabric")
CATALOG = r"""
$fabric = Get-LoaderProvider -ModLoader Fabric
$minecraft = $script:PROJECT_CATALOG[$script:MC_VERSION].State.minecraft
Write-Host ('Catalog: ' + (ConvertTo-Json -Compress -InputObject ([ordered]@{
    minecraft = $script:MC_VERSION
    javaTarget = $script:JAVA_TARGET
    dataVersion = $script:MC_DATA_VERSION
    resourcePackFormat = $minecraft.resourcePackFormat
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
})))
"""


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    return Computer(tmp_path / "computer")


@pytest.fixture
def bundle(tmp_path: Path) -> Bundle:
    """A bundle that carries 26.4 alone, as a build of that version stages one."""
    return write_bundle(tmp_path / "bundle", TARGET)


def install(bundle: Bundle, computer: Computer, *, mode: str = "Install", **parameters: str) -> str:
    given: dict[str, Any] = {"launcher": "Prism", "mod_loader": "Fabric"} | parameters
    return passed(run(bundle, computer, mode=mode, unattended=True, minecraft_version=TARGET, **given))


def test_the_26_4_target_comes_from_the_catalog(bundle: Bundle, computer: Computer):
    output = passed(run(bundle, computer, code=CATALOG, minecraft_version=TARGET))

    [catalog] = [line.removeprefix("Catalog: ") for line in output.splitlines() if line.startswith("Catalog: ")]
    assert json.loads(catalog) == {
        "minecraft": "26.4",
        "javaTarget": 25,
        "dataVersion": 5136,
        "resourcePackFormat": 104,
        "jdkFolder": "jdk-25",
        "loaders": ["fabric"],
        "versionId": "fabric-loader-0.20.1-26.4",
        "profileKey": "fabric-loader-26.4",
        "installedJar": "rtx-remix-renderer-fabric.jar",
        "builtInPack": "fabric",
        "builtInPackListed": False,
        "loaderVersion": "0.20.1",
        "apiVersion": "0.169.4+26.4",
        "prismUid": "net.fabricmc.fabric-loader",
    }
    assert (FABRIC.version, FABRIC.api_version) == ("0.20.1", "0.169.4+26.4")


def test_a_bundle_for_26_4_alone_does_not_ask_for_the_version(bundle: Bundle, computer: Computer):
    output = passed(run(bundle, computer, picks=["Quit"]))

    # The catalog declares 26.3 and NVIDIA's 1.21.1 as well, and neither has a component here.
    [main_menu] = menus(output)
    assert main_menu[0] == "Menu:   Choose an action:"
    assert "Minecraft:" not in output
    assert f"Fabric package: {INSTALLED_JAR} ({bundle.build} for Minecraft 26.4)" in output
    assert "Fabric API:     0.169.4+26.4 (Fabric only)" in output


def test_a_new_26_4_instance_gets_26_4s_pins(bundle: Bundle, computer: Computer):
    output = install(bundle, computer, art_pack="Install")

    assert read_pack(computer) == {
        "components": [
            {"cachedName": "Minecraft", "important": True, "uid": "net.minecraft", "version": "26.4"},
            {"cachedName": "Fabric Loader", "uid": "net.fabricmc.fabric-loader", "version": "0.20.1"},
        ],
        "formatVersion": 1,
    }
    assert downloads(output) == [
        "https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/0.169.4+26.4/fabric-api-0.169.4+26.4.jar"
    ]
    assert names(computer.game() / "mods") == ["fabric-api-0.169.4+26.4.jar", INSTALLED_JAR]
    assert read_mod_jar(computer.game() / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == "26.4"
    # 26.4 lists no Fabric pack either, so the Materials zip goes just above vanilla, at 26.4's data version.
    assert (computer.game() / "options.txt").read_bytes().decode() == (
        f"version:5136\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    )


def test_an_instance_prism_saved_for_26_4_keeps_the_lwjgl_26_4_needs(bundle: Bundle, computer: Computer):
    install(bundle, computer)
    saved = prism_saved_pack("26.4", "0.20.1", "3.4.3-mojang")
    write_pack(computer, saved)

    output = install(bundle, computer, mode="Upgrade")

    components = {component["uid"]: component for component in read_pack(computer)["components"]}
    expected = {component["uid"]: component for component in saved["components"]}
    assert components["org.lwjgl3"] == expected["org.lwjgl3"]
    assert components["net.fabricmc.intermediary"] == expected["net.fabricmc.intermediary"]
    assert {uid: component["version"] for uid, component in components.items()} == {
        "org.lwjgl3": "3.4.3-mojang",
        "net.minecraft": "26.4",
        "net.fabricmc.intermediary": "26.4",
        "net.fabricmc.fabric-loader": "0.20.1",
    }
    assert "Removed the Prism instance's" not in output
    assert "Updated the Prism instance's Minecraft" not in output


def test_the_microsoft_launcher_gets_26_4s_version_entry_and_profile(bundle: Bundle, computer: Computer):
    computer.add_microsoft_launcher()
    calls = computer.add_fabric_installer()

    output = install(bundle, computer, launcher="Microsoft")

    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(" client -mcversion 26.4 -loader 0.20.1")
    game = computer.game("Microsoft")
    assert (game / "versions" / "fabric-loader-0.20.1-26.4").is_dir()
    recommended = re.search(r"\$script:RECOMMENDED_JVM_ARGS\s*=\s*'([^']+)'", INSTALLER.read_text(encoding="utf-8"))
    assert recommended is not None
    assert computer.microsoft_profiles() == {
        "fabric-loader-26.4": {
            "name": "NVIDIA RTX Remix for Minecraft",
            "type": "custom",
            "lastVersionId": "fabric-loader-0.20.1-26.4",
            "javaArgs": recommended.group(1),
        }
    }
    assert names(game / "mods") == ["fabric-api-0.169.4+26.4.jar", INSTALLED_JAR]
    assert "Select the 'NVIDIA RTX Remix for Minecraft' profile and click Play." in output


def test_the_migration_lists_no_loader_pack_for_26_4(tmp_path: Path):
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
            str(PACKAGING / "migrate_resource_packs.ps1"),
            "-McDir",
            str(game),
            "-LegacyPackName",
            "RtxRemix-LabPBR",
            "-MinecraftVersion",
            TARGET,
            "-ModLoader",
            "Fabric",
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert (game / "options.txt").read_bytes().decode() == resource_packs("vanilla", "file/Faithful.zip") + "\n"
