# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What packaging/installer.ps1 and packaging/migrate_resource_packs.ps1 do for the fork's Minecraft 26.4 target, run
under Windows PowerShell 5.1 against a scratch bundle and a scratch computer.

Everything the installer does for 26.4 comes from that version's catalog entry. The version is the release line of
Minecraft 26.4, built against its hotfix 26.4.1, and the installer sets up 26.4.1: Fabric Loader 0.20.1 and Fabric API
0.169.5+26.4.1, Java 25, data version 5141 and resource pack format 104. Minecraft 26.4 and 26.4.1 need another LWJGL
than 26.3, 3.4.3-mojang, which Prism adds to an instance itself; the installer writes Minecraft and the loader and
leaves the LWJGL that Prism resolved alone. An install of the line still on 26.4 is the same install, and goes on to
26.4.1 without a warning or a question: 26.4.1 opens and upgrades every world 26.4 saved, and the install does not go
back. test_installer_versions.py holds what the two versions share and what happens between them, and this file pins
the values of 26.4."""

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from . import installer_bundle
from .installer_bundle import (
    INSTALLED_JAR,
    INSTALLER,
    PACK,
    PACKAGING,
    WORLD,
    Bundle,
    Computer,
    downloads,
    installer_written_pack,
    menu,
    menus,
    names,
    passed,
    prism_saved_pack,
    read_mod_jar,
    read_pack,
    resource_packs,
    run,
    tree,
    write_bundle,
    write_mod_jar,
    write_pack,
    write_world,
)
from .target import registry_for

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

TARGET = "26.4"
# The release the line installs, and the one before its hotfix, which an install of the line may still be on.
RELEASE = "26.4.1"
EARLIER_RELEASE = "26.4"
FABRIC = registry_for(TARGET).get("fabric")
# Fabric API's build for 26.4, which an install of the line on 26.4 has.
EARLIER_FABRIC_API = "fabric-api-0.169.4+26.4.jar"
FABRIC_API = "fabric-api-0.169.5+26.4.1.jar"
PROFILE_NAME = "NVIDIA RTX Remix for Minecraft"
VERSION_QUESTION = "Which Minecraft version should this installation use?"
CATALOG = r"""
$fabric = Get-LoaderProvider -ModLoader Fabric
$minecraft = $script:PROJECT_CATALOG[$script:MC_LINE].State.minecraft
Write-Host ('Catalog: ' + (ConvertTo-Json -Compress -InputObject ([ordered]@{
    line = $script:MC_LINE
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
        "line": "26.4",
        "minecraft": "26.4.1",
        "javaTarget": 25,
        "dataVersion": 5141,
        "resourcePackFormat": 104,
        "jdkFolder": "jdk-25",
        "loaders": ["fabric"],
        "versionId": "fabric-loader-0.20.1-26.4.1",
        "profileKey": "fabric-loader-26.4.1",
        "installedJar": "rtx-remix-renderer-fabric.jar",
        "builtInPack": "fabric",
        "builtInPackListed": False,
        "loaderVersion": "0.20.1",
        "apiVersion": "0.169.5+26.4.1",
        "prismUid": "net.fabricmc.fabric-loader",
    }
    assert (FABRIC.version, FABRIC.api_version) == ("0.20.1", "0.169.5+26.4.1")


@pytest.mark.parametrize("named", [TARGET, RELEASE])
def test_an_unattended_run_names_the_line_by_its_version_or_by_the_release_it_installs(
    bundle: Bundle, computer: Computer, named: str
):
    output = passed(run(bundle, computer, code=CATALOG, minecraft_version=named))

    [catalog] = [line.removeprefix("Catalog: ") for line in output.splitlines() if line.startswith("Catalog: ")]
    assert (json.loads(catalog)["line"], json.loads(catalog)["minecraft"]) == (TARGET, RELEASE)


def test_a_bundle_for_26_4_alone_does_not_ask_for_the_version(bundle: Bundle, computer: Computer):
    output = passed(run(bundle, computer, picks=["Quit"]))

    # The catalog declares 26.3 and NVIDIA's 1.21.1 as well, and neither has a component here.
    [main_menu] = menus(output)
    assert main_menu[0] == "Menu:   Choose an action:"
    assert "Minecraft:" not in output
    # The component runs on both releases of the line.
    assert f"Fabric package: {INSTALLED_JAR} ({bundle.build} for Minecraft 26.4 and 26.4.1)" in output
    assert "Fabric API:     0.169.5+26.4.1 (Fabric only)" in output


def test_a_new_26_4_instance_gets_26_4_1s_pins(bundle: Bundle, computer: Computer):
    output = install(bundle, computer, art_pack="Install")

    assert read_pack(computer) == {
        "components": [
            {"cachedName": "Minecraft", "important": True, "uid": "net.minecraft", "version": "26.4.1"},
            {"cachedName": "Fabric Loader", "uid": "net.fabricmc.fabric-loader", "version": "0.20.1"},
        ],
        "formatVersion": 1,
    }
    assert downloads(output) == [
        "https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/0.169.5+26.4.1/fabric-api-0.169.5+26.4.1.jar"
    ]
    assert names(computer.game() / "mods") == [FABRIC_API, INSTALLED_JAR]
    assert read_mod_jar(computer.game() / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == ["26.4", "26.4.1"]
    # 26.4.1 lists no Fabric pack either, so the Materials zip goes just above vanilla, at 26.4.1's data version.
    assert (computer.game() / "options.txt").read_bytes().decode() == (
        f"version:5141\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    )


def test_an_instance_prism_saved_for_26_4_1_keeps_the_lwjgl_it_needs(bundle: Bundle, computer: Computer):
    install(bundle, computer)
    saved = prism_saved_pack(RELEASE, "0.20.1", "3.4.3-mojang")
    write_pack(computer, saved)

    output = install(bundle, computer, mode="Upgrade")

    components = {component["uid"]: component for component in read_pack(computer)["components"]}
    expected = {component["uid"]: component for component in saved["components"]}
    assert components["org.lwjgl3"] == expected["org.lwjgl3"]
    assert components["net.fabricmc.intermediary"] == expected["net.fabricmc.intermediary"]
    assert {uid: component["version"] for uid, component in components.items()} == {
        "org.lwjgl3": "3.4.3-mojang",
        "net.minecraft": "26.4.1",
        "net.fabricmc.intermediary": "26.4.1",
        "net.fabricmc.fabric-loader": "0.20.1",
    }
    assert "Removed the Prism instance's" not in output
    assert "Updated the Prism instance's Minecraft" not in output


def test_the_microsoft_launcher_gets_26_4_1s_version_entry_and_profile(bundle: Bundle, computer: Computer):
    computer.add_microsoft_launcher()
    calls = computer.add_fabric_installer()

    output = install(bundle, computer, launcher="Microsoft")

    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(" client -mcversion 26.4.1 -loader 0.20.1")
    game = computer.game("Microsoft")
    assert (game / "versions" / "fabric-loader-0.20.1-26.4.1").is_dir()
    recommended = re.search(r"\$script:RECOMMENDED_JVM_ARGS\s*=\s*'([^']+)'", INSTALLER.read_text(encoding="utf-8"))
    assert recommended is not None
    assert computer.microsoft_profiles() == {
        "fabric-loader-26.4.1": {
            "name": PROFILE_NAME,
            "type": "custom",
            "lastVersionId": "fabric-loader-0.20.1-26.4.1",
            "javaArgs": recommended.group(1),
        }
    }
    assert names(game / "mods") == [FABRIC_API, INSTALLED_JAR]
    assert "Select the 'NVIDIA RTX Remix for Minecraft' profile and click Play." in output


# --- An install of the line still on 26.4 --------------------------------------------------------------------------

EARLIER_BUILD = "0.1.5-202612161200-1a2b3c4"


def play_the_line_on_26_4(computer: Computer, launcher: str = "Prism") -> dict[str, bytes]:
    """A game folder as an install of the line made before its hotfix leaves it: the mod of a build for 26.4 alone
    beside Fabric API's build for 26.4, the Materials pack turned on in options 26.4 wrote, and worlds 26.4 saved, the
    Showcase World among them. Returns what the installer must leave alone: the options and the worlds."""
    game = computer.game(launcher)
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, EARLIER_RELEASE)
    (game / "mods" / EARLIER_FABRIC_API).write_bytes(b"fabric api for 26.4")
    (game / "resourcepacks").mkdir(parents=True)
    (game / "resourcepacks" / PACK).write_bytes(installer_bundle.pack_bytes((97, 104)))
    options = f"version:5136\r\nfov:0.5\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    (game / "options.txt").write_bytes(options.encode())
    write_world(game / "saves", WORLD, 5136)
    write_world(game / "saves", "My World", 5136)
    return {"options.txt": (game / "options.txt").read_bytes()} | tree(game / "saves")


def test_the_line_installed_on_26_4_goes_on_to_26_4_1_without_a_warning_or_a_question(
    bundle: Bundle, computer: Computer
):
    kept = play_the_line_on_26_4(computer)
    # The instance as Prism saved it for 26.4, with the LWJGL and Intermediary Mappings of 26.4.
    write_pack(computer, prism_saved_pack(EARLIER_RELEASE, "0.20.1", "3.4.3-mojang"))

    # The main menu and the checklist, each at the item its cursor starts on: an upgrade, not a move.
    output = passed(run(bundle, computer, picks=["<Enter>", "<Enter>"]))

    main = menu(output, "Choose an action")
    assert main[2] == f"Item: Upgrade | update to {bundle.build} for Minecraft 26.4 and 26.4.1 | disabled=False"
    assert "An upgrade is available; installed version differs from package." in output
    assert f"Prism [Fabric] : {INSTALLED_JAR} ({EARLIER_BUILD} for Minecraft 26.4)  [differs]" in output
    # Nothing is said about a move or about worlds, nothing is asked, and nothing warns.
    for unsaid in ("Moving this install", "moves that install", "newer Minecraft", "cannot safely", "Asked:"):
        assert unsaid not in output, unsaid
    # The one instance now starts 26.4.1; Prism adds the LWJGL and Intermediary Mappings of 26.4.1 itself.
    assert "Updated the Prism instance's Minecraft from 26.4 to 26.4.1." in output
    assert read_pack(computer) == installer_written_pack(RELEASE, "0.20.1")
    # The line's mod and Fabric API take the place of the ones for 26.4.
    mods = computer.game() / "mods"
    assert names(mods) == [FABRIC_API, INSTALLED_JAR]
    assert f"Replacing stale Fabric API: {EARLIER_FABRIC_API}" in output
    assert read_mod_jar(mods / INSTALLED_JAR)["depends"]["minecraft"] == ["26.4", "26.4.1"]
    # The options and the worlds stay as 26.4 left them: 26.4.1 upgrades a world when it first opens it.
    assert {"options.txt": (computer.game() / "options.txt").read_bytes()} | tree(computer.game() / "saves") == kept


def test_the_version_question_offers_the_line_an_install_on_26_4_is_on(tmp_path: Path, computer: Computer):
    both = write_bundle(tmp_path / "both", "26.3", TARGET)
    play_the_line_on_26_4(computer)
    write_pack(computer, installer_written_pack(EARLIER_RELEASE, "0.20.1"))

    output = passed(run(both, computer, picks=["<Enter>", "Quit"]))

    # The cursor starts on the version whose line the install is on, which names the release it installs.
    assert menu(output, VERSION_QUESTION) == [
        f"Menu:   {VERSION_QUESTION}",
        f"Cursor: {TARGET}",
        "Item: Minecraft 26.3 | Fabric | disabled=False",
        "Item: Minecraft 26.4.1 | Fabric; installed in Prism | disabled=False",
        f"Picked: {TARGET}",
    ]
    assert "Minecraft:      26.4.1 (this download also carries 26.3)" in output
    assert "moves that install" not in output


def test_the_microsoft_launcher_profile_of_the_line_on_26_4_gives_way_to_26_4_1s(bundle: Bundle, computer: Computer):
    # The profile an install of the line on 26.4 registered, which the player gave more memory, and a Fabric profile
    # of the player's own for 26.4.
    earlier = {
        "name": PROFILE_NAME,
        "type": "custom",
        "lastVersionId": "fabric-loader-0.20.1-26.4",
        "javaArgs": "-Xmx6G -XX:+UseG1GC",
    }
    mine = {"name": "My Fabric", "type": "custom", "lastVersionId": "fabric-loader-0.20.1-26.4"}
    computer.add_microsoft_launcher({"fabric-loader-26.4": earlier, "mine": mine})
    calls = computer.add_fabric_installer()
    game = computer.game("Microsoft")
    (game / "versions" / "fabric-loader-0.20.1-26.4").mkdir(parents=True)
    kept = play_the_line_on_26_4(computer, "Microsoft")

    output = install(bundle, computer, mode="Upgrade", launcher="Microsoft")

    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(" client -mcversion 26.4.1 -loader 0.20.1")
    # One RTX Remix profile is left, for 26.4.1, with the memory the player gave the one for 26.4.
    assert computer.microsoft_profiles() == {
        "fabric-loader-26.4.1": {
            "name": PROFILE_NAME,
            "type": "custom",
            "lastVersionId": "fabric-loader-0.20.1-26.4.1",
            "javaArgs": "-Xmx6G -XX:+UseG1GC",
        },
        "mine": mine,
    }
    assert (
        "Moved the Microsoft launcher profile to Minecraft 26.4.1: 'fabric-loader-26.4.1' takes over from "
        "fabric-loader-26.4."
    ) in output
    for unsaid in ("Moving this install", "newer Minecraft", "cannot safely", "Asked:"):
        assert unsaid not in output, unsaid
    # The shared mods folder keeps Fabric API's build for 26.4, which the player's own profile may use and which
    # accepts 26.4.1 too: Fabric Loader starts the newer of the two.
    assert names(game / "mods") == sorted([EARLIER_FABRIC_API, FABRIC_API, INSTALLED_JAR])
    assert "Leaving 1 other fabric-api-*.jar file(s) untouched" in output
    assert read_mod_jar(game / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == ["26.4", "26.4.1"]
    assert {"options.txt": (game / "options.txt").read_bytes()} | tree(game / "saves") == kept


READ_INSTALLED = r"""
$game = Join-Path $env:APPDATA '.minecraft'
Write-Host "Installed: $(Get-GameFolderMinecraftVersion -McDir $game -Launcher Microsoft)"
"""


def managed(release: str, **fields: str) -> dict[str, str]:
    """The installer's Fabric profile for `release`, as the Fabric installer registers it and the installer names it."""
    return {"name": PROFILE_NAME, "type": "custom", "lastVersionId": f"fabric-loader-0.20.1-{release}"} | fields


LINE_JAR = ["26.4", "26.4.1"]


@pytest.mark.parametrize(
    ("profiles", "jar", "installed"),
    [
        ({"fabric-loader-26.4.1": managed(RELEASE)}, LINE_JAR, RELEASE),
        ({"fabric-loader-26.4": managed(EARLIER_RELEASE)}, LINE_JAR, EARLIER_RELEASE),
        ({"fabric-loader-26.4": managed(EARLIER_RELEASE), "fabric-loader-26.4.1": managed(RELEASE)}, LINE_JAR, RELEASE),
        ({"fabric-loader-26.4.1": {"name": PROFILE_NAME, "type": "custom"}}, LINE_JAR, RELEASE),
        ({"fabric-loader-26.4.1": managed(RELEASE, name="My RTX")}, LINE_JAR, RELEASE),
        ({"5e1f": managed(EARLIER_RELEASE, name="My Fabric"), "9c2d": managed(RELEASE, name="")}, LINE_JAR, RELEASE),
        (
            {"fabric-loader-26.4": managed(EARLIER_RELEASE), "5e1f": managed(RELEASE, name="My Fabric")},
            LINE_JAR,
            EARLIER_RELEASE,
        ),
        ({"5e1f": managed("26.3", name="My Fabric")}, LINE_JAR, EARLIER_RELEASE),
        ({"fabric-loader-26.4.1": managed(RELEASE, gameDir="%APPDATA%\\RTX")}, LINE_JAR, EARLIER_RELEASE),
        ({"fabric-loader-26.4.1": managed(RELEASE)}, "26.3", "26.3"),
        ({"fabric-loader-26.4.1": managed(RELEASE)}, None, ""),
        ({"5e1f": managed(RELEASE, name="My Fabric")}, None, ""),
        ({}, LINE_JAR, EARLIER_RELEASE),
    ],
    ids=[
        "profile-for-26.4.1",
        "profile-for-26.4",
        "the-newer-of-two",
        "key-alone",
        "renamed-by-the-player",
        "the-newer-of-the-players",
        "the-installers-before-the-players",
        "the-players-for-another-minecraft",
        "other-game-folder",
        "jar-for-another-line",
        "no-mod",
        "the-players-without-the-mod",
        "no-profile",
    ],
)
def test_a_microsoft_launcher_install_is_on_the_release_its_profile_starts(
    bundle: Bundle, computer: Computer, profiles: dict[str, Any], jar: str | list[str] | None, installed: str
):
    # The line's JAR runs on 26.4 and 26.4.1 alike, so the installer's profile in that game folder says which of them
    # the install starts. Without one, as when the player renamed or deleted it, a profile of any name that runs from
    # that folder and starts the line's Fabric Loader for a release the JAR runs on says it, the newest of them: Fabric
    # Loader loads the mod whichever profile starts it. A profile that runs from another folder, or that starts another
    # Minecraft, does not start the mod there, and without the mod only the installer's profile says anything: then the
    # JAR says, its first release.
    computer.add_microsoft_launcher(profiles)
    if jar is not None:
        write_mod_jar(computer.game("Microsoft") / "mods" / INSTALLED_JAR, EARLIER_BUILD, jar)

    output = passed(run(bundle, computer, code=READ_INSTALLED))

    assert f"Installed: {installed}".strip() in [line.strip() for line in output.splitlines()]


def test_a_move_from_the_line_on_26_4_back_to_26_3_names_the_worlds_and_asks(tmp_path: Path, computer: Computer):
    both = write_bundle(tmp_path / "both", "26.3", TARGET)
    play_the_line_on_26_4(computer)
    write_pack(computer, installer_written_pack(EARLIER_RELEASE, "0.20.1"))
    before = tree(computer.prism)

    output = passed(run(both, computer, picks=["26.3", "Upgrade", "Continue"], answers=["no"]))

    assert "The mod is installed for Minecraft 26.4. Upgrade moves that install to Minecraft 26.3." in output
    assert "Moving this install from Minecraft 26.4 back to Minecraft 26.3." in output
    assert f"Saved by a newer Minecraft, in {computer.game() / 'saves'}: 'My World', '{WORLD}'." in output
    assert "Asked: Move this install back to Minecraft 26.3? -> no" in output
    assert "Cancelled. Nothing was changed." in output
    assert tree(computer.prism) == before
    assert installer_bundle.level_dat(5136) == (computer.game() / "saves" / WORLD / "level.dat").read_bytes()


# The migration selects the version by its key or by the release it installs, which the installer passes.
@pytest.mark.parametrize("named", [TARGET, RELEASE])
def test_the_migration_lists_no_loader_pack_for_26_4(tmp_path: Path, named: str):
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
            named,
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
