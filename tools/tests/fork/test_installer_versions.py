# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""One installer bundle for both of the fork's Minecraft versions: what packaging/installer.ps1 does with a bundle that
carries the thin Fabric components of 26.3 and of 26.4 in components/fabric/, one runtime, one Materials zip and one
Showcase World, run under Windows PowerShell 5.1 against a scratch bundle and a scratch computer.

The bundle offers the versions it carries a component for, and the installer asks which, starting on the version an
install already has and on the catalog's default version otherwise. A version is a release line named by its catalog
key, and the question names the Minecraft release each installs: 26.3, and 26.4.1 for the line 26.4. Installing the
mod for another version than the one a game folder holds moves that install: the launcher starts the other Minecraft,
the other version's Fabric API replaces the one in mods/, and no world is touched. Minecraft upgrades a world when it
first opens it and the older game cannot safely open it afterwards, so a move back to the older version names the
worlds a newer Minecraft has saved and asks first. The catalog's builtVersions name the versions an install can move
between; this checkout may still build 26.3 alone, so every bundle here carries a catalog copy that builds both.

test_installer_26_3.py and test_installer_26_4.py hold what is particular to each version."""

import json
import os
import re
import zipfile
from pathlib import Path
from typing import Any

import pytest

from . import installer_bundle
from .installer_bundle import (
    INSTALLED_JAR,
    INSTALLER,
    INSTANCE,
    PACK,
    PACKAGING,
    WORLD,
    WORLD_DATA_VERSION,
    Bundle,
    Computer,
    downloads,
    fabric_api_url,
    installer_written_pack,
    menu,
    names,
    passed,
    prism_saved_pack,
    read_mod_jar,
    read_pack,
    resource_packs,
    run,
    run_script,
    tree,
    write_bundle,
    write_mod_jar,
    write_pack,
    write_world,
)

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the installer")

VERSIONS = ["26.3", "26.4"]
OTHER = {"26.3": "26.4", "26.4": "26.3"}
# The Minecraft release each version installs: 26.4 is the release line of Minecraft 26.4, built against its hotfix.
RELEASE = {"26.3": "26.3", "26.4": "26.4.1"}
MOVES = [("26.3", "26.4"), ("26.4", "26.3")]
VERSION_QUESTION = "Which Minecraft version should this installation use?"
PROFILE_NAME = "NVIDIA RTX Remix for Minecraft"
USER_COMPONENT = {"cachedName": "Example Library", "uid": "com.example.library", "version": "2.0"}


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    return Computer(tmp_path / "computer")


@pytest.fixture
def bundle(tmp_path: Path) -> Bundle:
    """The release's bundle: both versions' components in components/fabric/."""
    return write_bundle(tmp_path / "bundle", *VERSIONS)


def install(bundle: Bundle, computer: Computer, minecraft: str, *, mode: str = "Install", **parameters: str) -> str:
    """An unattended Install, or another mode, for `minecraft` that has to succeed. Returns its output."""
    given: dict[str, Any] = {"launcher": "Prism", "mod_loader": "Fabric"} | parameters
    return passed(run(bundle, computer, mode=mode, unattended=True, minecraft_version=minecraft, **given))


def loader_version(bundle: Bundle, minecraft: str) -> str:
    return bundle.fabric(minecraft)["loader"]["version"]


# --- Which versions a bundle offers, and which component is a version's -------------------------------------------

OFFERED = r"""
Write-Host "Selected: $script:MC_LINE"
Write-Host "Available: $($script:AVAILABLE_MINECRAFT_VERSIONS -join ',')"
foreach ($version in $script:AVAILABLE_MINECRAFT_VERSIONS) {
    Set-MinecraftVersion -VersionId $version
    try {
        Write-Host "Component ${version}: $(Split-Path -Leaf (Get-DistModJar -ModLoader Fabric))"
    } catch {
        Write-Host "Component ${version}: $($_.Exception.Message)"
    }
}
"""


def offered(bundle: Bundle, computer: Computer) -> dict[str, str]:
    output = passed(run(bundle, computer, code=OFFERED))
    return dict(line.split(": ", 1) for line in output.splitlines() if line.startswith(("Selected", "Avail", "Comp")))


def test_a_bundle_with_both_components_offers_both_versions_and_selects_neither(bundle: Bundle, computer: Computer):
    assert offered(bundle, computer) == {
        "Selected": "",
        # NVIDIA's 1.21.1, which the catalog also declares, has no component here.
        "Available": "26.3,26.4",
        "Component 26.3": bundle.component("26.3").name,
        "Component 26.4": bundle.component("26.4").name,
    }


@pytest.mark.parametrize("minecraft", VERSIONS)
def test_a_bundle_with_one_component_offers_that_version_alone(tmp_path: Path, computer: Computer, minecraft: str):
    # What a build of one version stages: the same catalog, one component.
    single = write_bundle(tmp_path / "single", minecraft)

    assert offered(single, computer) == {
        "Selected": minecraft,
        "Available": minecraft,
        f"Component {minecraft}": single.component(minecraft).name,
    }
    # It selects its version without asking, and has nothing for the other one.
    other = run_script(
        single, computer, mode="Install", unattended=True, launcher="Prism", minecraft_version=OTHER[minecraft]
    )
    assert other.returncode != 0
    # Windows PowerShell wraps an error it reports itself at the width of the console.
    error = "".join(other.stderr.split())
    refused = f"Minecraft {OTHER[minecraft]} is declared but this release has no staged components subtree for it."
    assert "".join(f"{refused} This download carries Minecraft {minecraft}.".split()) in error
    assert not computer.instance.exists()


def test_a_newer_bundle_extracted_over_an_older_one_is_told_apart_by_version(bundle: Bundle, computer: Computer):
    stale = bundle.component("26.3").with_name(installer_bundle.component_name("26.3", "0.1.3"))
    write_mod_jar(stale, installer_bundle.EARLIER_BUILD, "26.3")

    found = offered(bundle, computer)

    # Two components for 26.3 are one too many; 26.4 still has exactly its own.
    assert found["Component 26.4"] == bundle.component("26.4").name
    problem = found["Component 26.3"]
    assert stale.name in problem and bundle.component("26.3").name in problem
    assert bundle.component("26.4").name not in problem
    assert "A download carries one Fabric JAR for Minecraft 26.3." in problem
    assert "Extract the download into an empty folder and run the installer again." in problem


def test_components_in_a_folder_for_each_version_are_offered_too(bundle: Bundle, computer: Computer):
    # The layout NVIDIA's installer reserves for a bundle of several versions: components/<version>/<loader>/.
    for minecraft in VERSIONS:
        component = bundle.component(minecraft)
        target = bundle.path / "components" / minecraft / "fabric" / component.name
        target.parent.mkdir(parents=True)
        component.replace(target)
    (bundle.path / "components" / "fabric").rmdir()

    assert offered(bundle, computer) == {
        "Selected": "",
        "Available": "26.3,26.4",
        "Component 26.3": bundle.component("26.3").name,
        "Component 26.4": bundle.component("26.4").name,
    }


# --- The question --------------------------------------------------------------------------------------------------


def version_question(bundle: Bundle, computer: Computer, pick: str = "<Enter>") -> tuple[list[str], str]:
    """The version question an interactive run opens with, answered with `pick`, and the run's output up to its main
    menu, which it quits."""
    output = passed(run(bundle, computer, picks=[pick, "Quit"]))
    return menu(output, VERSION_QUESTION), output


def test_with_nothing_installed_the_question_starts_on_the_default_version(bundle: Bundle, computer: Computer):
    assert bundle.state["defaultMinecraftVersion"] == "26.3"

    question, output = version_question(bundle, computer)

    # Each item names the Minecraft release it installs; the line 26.4 installs 26.4.1.
    assert question == [
        f"Menu:   {VERSION_QUESTION}",
        "Cursor: 26.3",
        "Item: Minecraft 26.3 | Fabric | disabled=False",
        "Item: Minecraft 26.4.1 | Fabric | disabled=False",
        "Picked: 26.3",
    ]
    # The main menu that follows says which version it was read for.
    assert "Minecraft:      26.3 (this download also carries 26.4.1)" in output
    assert f"Fabric package: {INSTALLED_JAR} ({bundle.build} for Minecraft 26.3)" in output
    assert "Fabric API:     0.165.0+26.3 (Fabric only)" in output


@pytest.mark.parametrize("minecraft", VERSIONS)
def test_an_install_in_prism_is_proposed_at_its_own_version(bundle: Bundle, computer: Computer, minecraft: str):
    install(bundle, computer, minecraft)

    question, output = version_question(bundle, computer)

    assert question[1] == f"Cursor: {minecraft}"
    assert f"Item: Minecraft {RELEASE[minecraft]} | Fabric; installed in Prism | disabled=False" in question
    assert f"Item: Minecraft {RELEASE[OTHER[minecraft]]} | Fabric | disabled=False" in question
    # Accepting it leads to a repair of that version, not to a move.
    assert f"Minecraft:      {RELEASE[minecraft]} (this download also carries {RELEASE[OTHER[minecraft]]})" in output
    assert menu(output, "Choose an action")[2].startswith("Item: Repair | ")


@pytest.mark.parametrize("minecraft", VERSIONS)
def test_an_install_in_the_microsoft_launcher_is_proposed_at_its_own_version(
    bundle: Bundle, computer: Computer, minecraft: str
):
    computer.add_microsoft_launcher()
    write_mod_jar(computer.game("Microsoft") / "mods" / INSTALLED_JAR, bundle.build, bundle.dependency(minecraft))

    question, _ = version_question(bundle, computer)

    assert question[1] == f"Cursor: {minecraft}"
    assert (
        f"Item: Minecraft {RELEASE[minecraft]} | Fabric; installed in the Microsoft launcher | disabled=False"
    ) in question


def test_a_prism_instance_without_the_mod_still_proposes_the_minecraft_it_runs(bundle: Bundle, computer: Computer):
    # What Uninstall leaves when the instance is kept: its worlds are 26.4.1's.
    write_pack(computer, installer_written_pack(RELEASE["26.4"], "0.20.1"))

    question, _ = version_question(bundle, computer)

    assert question[1] == "Cursor: 26.4"
    assert "Item: Minecraft 26.4.1 | Fabric; the RTX Remix Prism instance runs it | disabled=False" in question


def test_installs_that_disagree_leave_the_cursor_on_the_default_version(bundle: Bundle, computer: Computer):
    install(bundle, computer, "26.4")
    computer.add_microsoft_launcher()
    write_mod_jar(computer.game("Microsoft") / "mods" / INSTALLED_JAR, bundle.build, "26.3")

    question, _ = version_question(bundle, computer)

    assert question[1:4] == [
        "Cursor: 26.3",
        "Item: Minecraft 26.3 | Fabric; installed in the Microsoft launcher | disabled=False",
        "Item: Minecraft 26.4.1 | Fabric; installed in Prism | disabled=False",
    ]


def test_an_install_for_a_version_the_bundle_does_not_carry_leaves_the_default(bundle: Bundle, computer: Computer):
    # An instance NVIDIA's Minecraft 1.21.1 installer made.
    write_pack(computer, installer_written_pack("1.21.1", "0.16.5"))
    write_mod_jar(computer.game() / "mods" / "rtx-remix-renderer-0.1.0.jar", "0.1.0", "1.21.1")

    question, _ = version_question(bundle, computer)

    assert question[1:4] == [
        "Cursor: 26.3",
        "Item: Minecraft 26.3 | Fabric | disabled=False",
        "Item: Minecraft 26.4.1 | Fabric | disabled=False",
    ]


def test_an_unattended_run_has_to_name_the_version(bundle: Bundle, computer: Computer):
    result = run_script(bundle, computer, mode="Install", unattended=True, launcher="Prism", mod_loader="Fabric")

    assert result.returncode == 2
    assert "-MinecraftVersion 26.3|26.4 is required with -Unattended." in result.stderr
    assert not computer.instance.exists()


def test_cancelling_the_question_changes_nothing(bundle: Bundle, computer: Computer):
    result = run(bundle, computer)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Picked: (Esc)" in result.stdout
    assert "Cancelled. Nothing was changed." in result.stdout
    assert not computer.instance.exists()


# --- A new install, for each version ----------------------------------------------------------------------------------


@pytest.mark.parametrize("minecraft", VERSIONS)
def test_a_new_prism_install_is_the_chosen_versions_from_the_one_bundle(
    bundle: Bundle, computer: Computer, minecraft: str
):
    output = install(bundle, computer, minecraft, art_pack="Install", world="Install")

    # The launcher side: the instance starts the release the chosen version installs with the pinned Fabric Loader on
    # Java 25. Prism adds LWJGL itself, at the version that Minecraft's metadata names.
    assert read_pack(computer) == installer_written_pack(RELEASE[minecraft], loader_version(bundle, minecraft))
    assert "JavaVersion=25" in (computer.instance / "instance.cfg").read_text(encoding="utf-8").splitlines()
    # The mod: the chosen version's component with the x64 runtime, under the one installed name, beside the Fabric
    # API pinned for that version.
    mods = computer.game() / "mods"
    assert names(mods) == sorted([bundle.fabric_api(minecraft), INSTALLED_JAR])
    assert downloads(output) == [fabric_api_url(bundle, minecraft)]
    metadata = read_mod_jar(mods / INSTALLED_JAR)
    assert (metadata["version"], metadata["depends"]["minecraft"]) == (bundle.build, bundle.dependency(minecraft))
    with zipfile.ZipFile(mods / INSTALLED_JAR) as archive:
        entries = set(archive.namelist())
    assert {"native/remix-sdk-win64/d3d9.dll", "native/remix-sdk-win64/remixbridge.dll", "native/rtx.conf"} <= entries
    # options.txt: the chosen version's data version, and the one Materials zip just above vanilla.
    assert (computer.game() / "options.txt").read_bytes().decode() == (
        f"version:{bundle.data_version(minecraft)}\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    )
    assert (computer.game() / "resourcepacks" / PACK).read_bytes() == (
        bundle.path / "resourcepacks" / PACK
    ).read_bytes()
    # The one Showcase World, as it was saved in 1.21.1: the chosen Minecraft upgrades it when it first opens it.
    world = computer.game() / "saves" / WORLD
    assert (world / "level.dat").read_bytes() == installer_bundle.level_dat(WORLD_DATA_VERSION)
    assert "The first time, Minecraft upgrades it from 1.21.1: answer its backup question, then join." in output
    assert "Moving this install" not in output


# --- An install of the release before this one, which was for 26.3 alone ------------------------------------------

PREVIOUS_BUILD = "0.1.4-202611221200-1a2b3c4"


def play_the_previous_release(bundle: Bundle, computer: Computer) -> dict[str, bytes]:
    """A Prism install as release 0.1.4 made it and its player left it: that release's mod and its Materials zip, which
    declares 26.3's format alone, the instance as Prism saved it, options the game wrote, and the Showcase World as
    26.3 upgraded it. Returns what an installer must leave alone: the options and the world."""
    install(bundle, computer, "26.3", art_pack="Install", world="Install")
    game = computer.game()
    write_mod_jar(game / "mods" / INSTALLED_JAR, PREVIOUS_BUILD, "26.3")
    (game / "resourcepacks" / PACK).write_bytes(installer_bundle.pack_bytes((97, 97)))
    write_pack(computer, prism_saved_pack("26.3", loader_version(bundle, "26.3"), "3.4.3"))
    (game / "saves" / WORLD / "level.dat").write_bytes(installer_bundle.level_dat(5023))
    options = f"version:5023\r\nfov:0.5\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    (game / "options.txt").write_bytes(options.encode())
    return {"options.txt": options.encode()} | tree(game / "saves")


def test_three_presses_of_enter_upgrade_the_previous_release_where_it_is(bundle: Bundle, computer: Computer):
    kept = play_the_previous_release(bundle, computer)

    # The version question, the main menu and the checklist, each at the item its cursor starts on.
    output = passed(run(bundle, computer, picks=["<Enter>", "<Enter>", "<Enter>"]))

    assert menu(output, VERSION_QUESTION)[1:3] == [
        "Cursor: 26.3",
        "Item: Minecraft 26.3 | Fabric; installed in Prism | disabled=False",
    ]
    main = menu(output, "Choose an action")
    assert main[2] == f"Item: Upgrade | update to {bundle.build} for Minecraft 26.3 | disabled=False"
    assert main[-1] == "Picked: Upgrade"
    assert "An upgrade is available; installed version differs from package." in output
    # The install stays on 26.3: nothing is said or asked about a move, and nothing is downloaded.
    assert "Moving this install" not in output and "Asked:" not in output
    assert downloads(output) == []
    assert names(computer.game() / "mods") == sorted([bundle.fabric_api("26.3"), INSTALLED_JAR])
    metadata = read_mod_jar(computer.game() / "mods" / INSTALLED_JAR)
    assert (metadata["version"], metadata["depends"]["minecraft"]) == (bundle.build, "26.3")
    assert {component["uid"]: component["version"] for component in read_pack(computer)["components"]} == {
        "net.minecraft": "26.3",
        "net.fabricmc.fabric-loader": loader_version(bundle, "26.3"),
        "org.lwjgl3": "3.4.3",
        "net.fabricmc.intermediary": "26.3",
    }
    # The pack is replaced by this release's, which is made for both versions; the options and the world stay.
    assert (computer.game() / "resourcepacks" / PACK).read_bytes() == (
        bundle.path / "resourcepacks" / PACK
    ).read_bytes()
    assert {"options.txt": (computer.game() / "options.txt").read_bytes()} | tree(computer.game() / "saves") == kept
    assert f"Open Singleplayer and choose {WORLD}." in output
    assert "upgrades it" not in output
    assert "Called: Start-InstalledLauncher Prism" in output


def test_choosing_26_4_moves_the_previous_release_without_a_question(bundle: Bundle, computer: Computer):
    kept = play_the_previous_release(bundle, computer)

    output = passed(run(bundle, computer, picks=["26.4", "<Enter>", "<Enter>"]))

    assert "The mod is installed for Minecraft 26.3. Upgrade moves that install to Minecraft 26.4.1." in output
    assert "Moving this install from Minecraft 26.3 to Minecraft 26.4.1." in output
    assert "Asked:" not in output
    # Prism adds the LWJGL and the Intermediary Mappings of 26.4.1 itself once those of 26.3 are gone.
    assert read_pack(computer) == installer_written_pack("26.4.1", loader_version(bundle, "26.4"))
    assert names(computer.game() / "mods") == sorted([bundle.fabric_api("26.4"), INSTALLED_JAR])
    assert downloads(output) == [fabric_api_url(bundle, "26.4")]
    assert read_mod_jar(computer.game() / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == ["26.4", "26.4.1"]
    # With the pack ticked, the one 26.4 would turn off gives way to the one made for both.
    assert (computer.game() / "resourcepacks" / PACK).read_bytes() == (
        bundle.path / "resourcepacks" / PACK
    ).read_bytes()
    assert "turns it off" not in output and "turn it off" not in output
    assert {"options.txt": (computer.game() / "options.txt").read_bytes()} | tree(computer.game() / "saves") == kept
    assert "The first time, Minecraft 26.4.1 upgrades it from the older Minecraft that saved it." in output


# --- Moving a Prism install between the versions ----------------------------------------------------------------------


@pytest.mark.parametrize(("origin", "target"), MOVES)
def test_installing_for_the_other_version_moves_the_prism_install(
    bundle: Bundle, computer: Computer, origin: str, target: str
):
    install(bundle, computer, origin, art_pack="Install", world="Install")
    kept = {name: (computer.game() / name).read_bytes() for name in ("options.txt", f"resourcepacks/{PACK}")} | tree(
        computer.game() / "saves"
    )
    settings = (computer.instance / "instance.cfg").read_bytes()

    output = install(bundle, computer, target, mode="Upgrade")

    saves = computer.game() / "saves"
    if target == "26.4":
        assert (
            "Moving this install from Minecraft 26.3 to Minecraft 26.4.1. Minecraft 26.4.1 upgrades each world when it "
            "first opens it, and Minecraft 26.3 cannot safely open a world after that. The installer changes no world."
        ) in output
    else:
        assert "Moving this install from Minecraft 26.4.1 back to Minecraft 26.3." in output
        # The world is still as 1.21.1 saved it, so nothing is lost and nothing is asked.
        assert f"No world in {saves} was saved by a newer Minecraft, so every world there opens in Minecraft 26.3." in (
            output
        )
    # The one instance now starts the other Minecraft, with the same settings.
    assert read_pack(computer) == installer_written_pack(RELEASE[target], loader_version(bundle, target))
    assert f"Updated the Prism instance's Minecraft from {RELEASE[origin]} to {RELEASE[target]}." in output
    assert (computer.instance / "instance.cfg").read_bytes() == settings
    assert names(computer.prism / "instances") == [INSTANCE]
    # mods holds the other version's mod and its Fabric API alone: the first version's would not load.
    assert names(computer.game() / "mods") == sorted([bundle.fabric_api(target), INSTALLED_JAR])
    assert downloads(output) == [fabric_api_url(bundle, target)]
    assert f"Replacing stale Fabric API: {bundle.fabric_api(origin)}" in output
    assert read_mod_jar(computer.game() / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == bundle.dependency(target)
    # Nothing else moved: the game restamps options.txt itself, and the pack and the world serve both versions.
    assert {name: (computer.game() / name).read_bytes() for name in ("options.txt", f"resourcepacks/{PACK}")} | tree(
        saves
    ) == kept


@pytest.mark.parametrize(("origin", "target", "lwjgl"), [("26.3", "26.4", "3.4.3"), ("26.4", "26.3", "3.4.3-mojang")])
def test_a_move_drops_what_prism_added_for_the_other_minecraft(
    bundle: Bundle, computer: Computer, origin: str, target: str, lwjgl: str
):
    install(bundle, computer, origin)
    # The instance as Prism saves it once it has started the game: with the LWJGL that Minecraft needs, which is
    # another for 26.4.1 than for 26.3, and the Intermediary Mappings that require that Minecraft.
    saved = prism_saved_pack(RELEASE[origin], loader_version(bundle, origin), lwjgl, extra=[USER_COMPONENT])
    write_pack(computer, saved)

    output = install(bundle, computer, target, mode="Upgrade")

    assert read_pack(computer)["components"] == [
        *installer_written_pack(RELEASE[target], loader_version(bundle, target))["components"],
        USER_COMPONENT,
    ]
    assert (
        f"Removed the Prism instance's LWJGL 3 {lwjgl}; Prism adds it again for Minecraft {RELEASE[target]}."
    ) in output
    assert (
        f"Removed the Prism instance's Intermediary Mappings {RELEASE[origin]}; Prism adds it again for Minecraft "
        f"{RELEASE[target]}."
    ) in output
    backup = json.loads((computer.instance / "mmc-pack.json.bak").read_text(encoding="utf-8"))
    assert backup == saved


def play_in_26_4(computer: Computer, launcher: str = "Prism") -> Path:
    """What playing in Minecraft 26.4.1, the release the version 26.4 installs, leaves in a game folder that holds the
    Showcase World: 26.4.1 has upgraded that world and saved a world of the player's, another world was last saved by
    26.3, and one folder is no world."""
    saves = computer.game(launcher) / "saves"
    (saves / WORLD / "level.dat").write_bytes(installer_bundle.level_dat(5141))
    write_world(saves, "My World", 5141)
    write_world(saves, "Old World", 5023)
    (saves / "notes").mkdir()
    (saves / "notes" / "readme.txt").write_bytes(b"not a world")
    return saves


def test_a_move_back_names_the_worlds_the_older_minecraft_cannot_open_and_asks_first(
    bundle: Bundle, computer: Computer
):
    install(bundle, computer, "26.4", art_pack="Install", world="Install")
    saves = play_in_26_4(computer)
    before = tree(computer.prism)

    # The player picks 26.3 where the cursor started on 26.4, takes the menu's Upgrade and every item, and says no.
    result = run(bundle, computer, picks=["26.3", "Upgrade", "Continue"], answers=["no"])

    output = passed(result)
    assert menu(output, VERSION_QUESTION)[1] == "Cursor: 26.4"
    # The JAR of the line runs on both of its releases, and the instance runs 26.4.1.
    assert "The mod is installed for Minecraft 26.4 and 26.4.1. Upgrade moves that install to Minecraft 26.3." in output
    assert menu(output, "Choose an action")[2] == "Item: Upgrade | move the install to Minecraft 26.3 | disabled=False"
    assert (
        "Moving this install from Minecraft 26.4.1 back to Minecraft 26.3. Minecraft 26.3 cannot safely open a world "
        "that a newer Minecraft has saved"
    ) in output
    assert f"Saved by a newer Minecraft, in {saves}: 'My World', '{WORLD}'." in output
    assert "Old World" not in output and "notes" not in output
    assert "Asked: Move this install back to Minecraft 26.3? -> no" in output
    # It asked before the first step that changes anything, and changed nothing.
    assert "Preparing launcher" not in output
    assert "Cancelled. Nothing was changed." in output
    assert tree(computer.prism) == before


def test_a_move_back_the_player_accepts_keeps_every_world_as_it_is(bundle: Bundle, computer: Computer):
    install(bundle, computer, "26.4", art_pack="Install", world="Install")
    saves = play_in_26_4(computer)
    worlds = tree(saves)

    output = passed(run(bundle, computer, picks=["26.3", "Upgrade", "Continue"], answers=["yes"]))

    assert output.index("Asked: Move this install back to Minecraft 26.3? -> yes") < output.index("Preparing launcher")
    assert read_pack(computer) == installer_written_pack("26.3", loader_version(bundle, "26.3"))
    assert names(computer.game() / "mods") == sorted([bundle.fabric_api("26.3"), INSTALLED_JAR])
    assert tree(saves) == worlds
    # The Showcase World is kept like any world, and the installer does not send the player into it.
    assert (
        f"Kept the {WORLD} world already in {saves}, which a newer Minecraft has saved: Minecraft 26.3 cannot safely "
        "open it. For a copy it can open, rename that folder and run the installer again with the world ticked."
    ) in output
    assert f"{WORLD} in Singleplayer was saved by a newer Minecraft: do not open it in Minecraft 26.3." in output
    assert "Open Singleplayer and choose" not in output
    assert "RTX Remix for Minecraft install complete" in output
    assert "Called: Start-InstalledLauncher Prism" in output


def test_an_unattended_move_back_warns_and_goes_on(bundle: Bundle, computer: Computer):
    install(bundle, computer, "26.4", world="Install")
    saves = play_in_26_4(computer)
    worlds = tree(saves)

    # No answer is given: a question would fail the run.
    output = install(bundle, computer, "26.3", mode="Upgrade")

    assert "Moving this install from Minecraft 26.4.1 back to Minecraft 26.3." in output
    assert f"Saved by a newer Minecraft, in {saves}: 'My World', '{WORLD}'." in output
    assert read_pack(computer)["components"][0]["version"] == "26.3"
    assert tree(saves) == worlds


def test_a_move_back_with_no_world_from_the_newer_minecraft_does_not_ask(bundle: Bundle, computer: Computer):
    install(bundle, computer, "26.4", world="Install")
    write_world(computer.game() / "saves", "Old World", 5023)

    output = passed(run(bundle, computer, picks=["26.3", "Upgrade", "Continue"]))

    assert "Asked:" not in output
    assert "Moving this install from Minecraft 26.4.1 back to Minecraft 26.3." in output
    assert "was saved by a newer Minecraft, so every world there opens in Minecraft 26.3." in output
    assert read_pack(computer)["components"][0]["version"] == "26.3"
    # The world 1.21.1 saved is the one to open, as after any install.
    assert f"Open Singleplayer and choose {WORLD}." in output


@pytest.mark.parametrize("minecraft", VERSIONS)
def test_staying_on_the_installed_version_says_nothing_about_a_move(bundle: Bundle, computer: Computer, minecraft: str):
    install(bundle, computer, minecraft, world="Install")
    # A world some newer Minecraft saved was there before this run and is no more out of reach after it.
    write_world(computer.game() / "saves", "My World", bundle.data_version(minecraft) + 1)

    output = passed(run(bundle, computer, picks=["<Enter>", "Repair", "Continue"]))

    assert menu(output, VERSION_QUESTION)[-1] == f"Picked: {minecraft}"
    assert "Moving this install" not in output and "newer Minecraft" not in output
    assert "Asked:" not in output
    assert read_pack(computer) == installer_written_pack(RELEASE[minecraft], loader_version(bundle, minecraft))
    # A repair puts back the same build for the same Minecraft beside the same Fabric API, and downloads nothing.
    mods = computer.game() / "mods"
    assert names(mods) == sorted([bundle.fabric_api(minecraft), INSTALLED_JAR])
    metadata = read_mod_jar(mods / INSTALLED_JAR)
    assert (metadata["version"], metadata["depends"]["minecraft"]) == (bundle.build, bundle.dependency(minecraft))
    assert downloads(output) == []


def test_without_the_mod_the_install_stays_on_its_version(bundle: Bundle, computer: Computer):
    install(bundle, computer, "26.4")
    mods = tree(computer.game() / "mods")

    # The pack and the world for 26.3, as a script written for it asks, into a game folder that runs 26.4.
    output = install(bundle, computer, "26.3", mod="Skip", art_pack="Install", world="Install")

    assert (
        "This game folder holds an install for Minecraft 26.4.1, which only RTX Remix Renderer's steps move, so the "
        "pack and the world are installed for Minecraft 26.4.1."
    ) in output
    assert read_pack(computer)["components"][0]["version"] == "26.4.1"
    assert tree(computer.game() / "mods") == mods
    # The new options.txt is stamped for the game that reads it.
    assert (computer.game() / "options.txt").read_bytes().decode() == (
        f"version:{bundle.data_version('26.4')}\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    )
    assert (computer.game() / "saves" / WORLD / "level.dat").is_file()


# --- The Microsoft launcher -------------------------------------------------------------------------------------------


@pytest.fixture
def microsoft(computer: Computer) -> Path:
    """The Microsoft launcher with the player's own profile, and the Fabric installer's stand-in. Returns the file
    the Fabric installer's calls are written to."""
    computer.add_microsoft_launcher({"latest": {"name": "", "type": "latest-release", "lastVersionId": "latest"}})
    return computer.add_fabric_installer()


def version_id(bundle: Bundle, minecraft: str) -> str:
    """The launcher's version entry for the release the version `minecraft` installs."""
    return f"fabric-loader-{loader_version(bundle, minecraft)}-{RELEASE[minecraft]}"


@pytest.mark.parametrize(("origin", "target"), MOVES)
def test_a_move_in_the_microsoft_launcher_keeps_one_profile_and_one_fabric_api(
    bundle: Bundle, computer: Computer, microsoft: Path, origin: str, target: str
):
    install(bundle, computer, origin, launcher="Microsoft")
    game = computer.game("Microsoft")
    profiles_path = game / "launcher_profiles.json"
    document = json.loads(profiles_path.read_text(encoding="utf-8"))
    # The player gave the RTX Remix profile more memory, keeps a Fabric profile of their own for the first version,
    # and has another mod and an older Fabric API in the shared mods folder.
    document["profiles"][f"fabric-loader-{RELEASE[origin]}"]["javaArgs"] = "-Xmx6G -XX:+UseG1GC"
    document["profiles"]["mine"] = {"name": "My Fabric", "type": "custom", "lastVersionId": version_id(bundle, origin)}
    profiles_path.write_text(json.dumps(document), encoding="utf-8")
    (game / "mods" / "another-mod-1.0.jar").write_bytes(b"mine")
    (game / "mods" / "fabric-api-0.150.0+26.2.jar").write_bytes(b"older")

    output = install(bundle, computer, target, mode="Upgrade", launcher="Microsoft")

    # The launcher side: the Fabric installer made the other Minecraft's version entry and profile.
    calls = microsoft.read_text(encoding="utf-8-sig").splitlines()
    assert [call.split(" client ")[1] for call in calls] == [
        f"-mcversion {RELEASE[origin]} -loader {loader_version(bundle, origin)}",
        f"-mcversion {RELEASE[target]} -loader {loader_version(bundle, target)}",
    ]
    assert (game / "versions" / version_id(bundle, target)).is_dir()
    # One RTX Remix profile is left, for the other Minecraft, with the memory the player gave the first one.
    profiles = computer.microsoft_profiles()
    assert sorted(profiles) == sorted(["latest", "mine", f"fabric-loader-{RELEASE[target]}"])
    assert profiles[f"fabric-loader-{RELEASE[target]}"] == {
        "name": PROFILE_NAME,
        "type": "custom",
        "lastVersionId": version_id(bundle, target),
        "javaArgs": "-Xmx6G -XX:+UseG1GC",
    }
    assert profiles["mine"] == document["profiles"]["mine"]
    assert profiles["latest"] == document["profiles"]["latest"]
    assert (
        f"Moved the Microsoft launcher profile to Minecraft {RELEASE[target]}: 'fabric-loader-{RELEASE[target]}' takes "
        f"over from fabric-loader-{RELEASE[origin]}."
    ) in output
    # The shared mods folder: the first version's pinned Fabric API goes, and nothing else of the player's.
    assert names(game / "mods") == sorted(
        [bundle.fabric_api(target), INSTALLED_JAR, "another-mod-1.0.jar", "fabric-api-0.150.0+26.2.jar"]
    )
    assert f"Replacing stale Fabric API: {bundle.fabric_api(origin)}" in output
    assert "Leaving 1 other fabric-api-*.jar file(s) untouched" in output
    assert read_mod_jar(game / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == bundle.dependency(target)
    # The installer's profile in the game folder says which release the install starts: 26.4.1 for the line 26.4,
    # whose JAR runs on 26.4 as well.
    direction = "to" if origin == "26.3" else "back to"
    assert f"Moving this install from Minecraft {RELEASE[origin]} {direction} Minecraft {RELEASE[target]}." in output


MOVE_PROFILES = r"""
Set-MinecraftVersion -VersionId '26.4'
Move-MsProfilesOfOtherVersions -SelectedModLoader Fabric
"""


def test_a_profile_in_another_game_folder_than_the_install_or_with_a_name_of_the_players_stays(
    bundle: Bundle, computer: Computer, tmp_path: Path
):
    # None of the other game folders holds an install, and the run found none there: a profile in one is not the one a
    # move takes over (test_a_move_keeps_the_game_folder_the_player_gave_the_profile).
    separate = {"name": PROFILE_NAME, "lastVersionId": version_id(bundle, "26.3"), "gameDir": str(tmp_path / "own")}
    renamed = {"name": "RTX on 26.3", "lastVersionId": version_id(bundle, "26.3")}
    # The same for a profile of the line's release before its hotfix, 26.4.
    separate_earlier = {
        "name": PROFILE_NAME,
        "lastVersionId": "fabric-loader-0.20.1-26.4",
        "gameDir": str(tmp_path / "own-26.4"),
    }
    renamed_earlier = {"name": "RTX on 26.4", "lastVersionId": "fabric-loader-0.20.1-26.4"}
    current = {"name": PROFILE_NAME, "lastVersionId": version_id(bundle, "26.4")}
    profiles = {
        "fabric-loader-26.3": separate,
        "renamed": renamed,
        "fabric-loader-26.4": separate_earlier,
        "renamed-26.4": renamed_earlier,
        "fabric-loader-26.4.1": current,
    }
    path = computer.add_microsoft_launcher(profiles)
    before = path.read_bytes()

    output = passed(run(bundle, computer, code=MOVE_PROFILES))

    assert "Moved the Microsoft launcher profile" not in output
    assert path.read_bytes() == before


def install_in_a_folder_of_its_own(bundle: Bundle, computer: Computer, folder: Path, minecraft: str) -> dict[str, Any]:
    """An install for `minecraft` in the Microsoft launcher whose profile the player gave the game folder `folder`, as
    a run of the installer for that version leaves it: the mod, its Fabric API and a world there, and the version entry
    in the launcher's own folder beside the profiles. Returns the profile."""
    profile = {
        "name": PROFILE_NAME,
        "type": "custom",
        "lastVersionId": version_id(bundle, minecraft),
        "gameDir": str(folder),
        "javaArgs": "-Xmx6G -XX:+UseG1GC",
    }
    computer.add_microsoft_launcher({f"fabric-loader-{RELEASE[minecraft]}": profile})
    (computer.game("Microsoft") / "versions" / version_id(bundle, minecraft)).mkdir(parents=True)
    write_mod_jar(folder / "mods" / INSTALLED_JAR, bundle.build, bundle.dependency(minecraft))
    (folder / "mods" / bundle.fabric_api(minecraft)).write_bytes(b"pinned")
    write_world(folder / "saves", "My World", bundle.data_version(minecraft))
    return profile


@pytest.mark.parametrize(("origin", "target"), MOVES)
def test_a_move_keeps_the_game_folder_the_player_gave_the_profile(
    bundle: Bundle, computer: Computer, microsoft: Path, tmp_path: Path, origin: str, target: str
):
    folder = tmp_path / "RTX"
    profile = install_in_a_folder_of_its_own(bundle, computer, folder, origin)

    output = install(bundle, computer, target, mode="Upgrade", launcher="Microsoft")

    # The move is said, and done, for the install in that folder.
    direction = "to" if origin == "26.3" else "back to"
    assert f"Moving this install from Minecraft {RELEASE[origin]} {direction} Minecraft {RELEASE[target]}." in output
    assert (
        f"Moved the Microsoft launcher profile to Minecraft {RELEASE[target]}: 'fabric-loader-{RELEASE[target]}' takes "
        f"over from fabric-loader-{RELEASE[origin]} and runs from its game folder, {folder}."
    ) in output
    # One profile is left, running from that folder, with what the player gave the first one.
    assert computer.microsoft_profiles() == {
        f"fabric-loader-{RELEASE[target]}": profile | {"lastVersionId": version_id(bundle, target)}
    }
    assert names(folder / "mods") == sorted([bundle.fabric_api(target), INSTALLED_JAR])
    assert f"Replacing stale Fabric API: {bundle.fabric_api(origin)}" in output
    assert read_mod_jar(folder / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == bundle.dependency(target)
    # The launcher's own game folder, the player's everyday one, gets nothing but the version entry and the profiles.
    game = computer.game("Microsoft")
    assert names(game) == ["launcher_profiles.json", "launcher_profiles.json.bak", "versions"]
    assert names(game / "versions") == sorted([version_id(bundle, origin), version_id(bundle, target)])


def test_the_version_question_and_uninstall_find_an_install_in_a_folder_of_its_own(
    bundle: Bundle, computer: Computer, microsoft: Path, tmp_path: Path
):
    folder = tmp_path / "RTX"
    install_in_a_folder_of_its_own(bundle, computer, folder, "26.3")

    question, _ = version_question(bundle, computer)

    assert question[1] == "Cursor: 26.3"
    assert "Item: Minecraft 26.3 | Fabric; installed in the Microsoft launcher | disabled=False" in question

    # Named for the other version, which has no profile yet, Uninstall finds the install where its profile runs it.
    result = run_script(
        bundle,
        computer,
        mode="Uninstall",
        unattended=True,
        acknowledge_data_loss=True,
        launcher="Microsoft",
        minecraft_version="26.4",
        mod_loader="Fabric",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert f"({folder})" in result.stdout
    assert "Uninstall complete." in result.stdout
    assert names(folder / "mods") == []


WHERE_TO_MOVE = r"""
Set-MinecraftVersion -VersionId '26.4'
foreach ($try in 1, 2) { Write-Host "Folder: $(Get-McDirForLauncher -Launcher Microsoft -ModLoader Fabric)" }
"""


def test_installs_in_several_folders_of_other_versions_are_named_and_none_is_guessed(
    bundle: Bundle, computer: Computer, tmp_path: Path
):
    first, second = tmp_path / "RTX 26.3", tmp_path / "RTX 26.4"
    profiles = {
        "fabric-loader-26.3": {
            "name": PROFILE_NAME,
            "lastVersionId": version_id(bundle, "26.3"),
            "gameDir": str(first),
        },
        "fabric-loader-26.4": {
            "name": PROFILE_NAME,
            "lastVersionId": "fabric-loader-0.20.1-26.4",
            "gameDir": str(second),
        },
    }
    computer.add_microsoft_launcher(profiles)
    write_mod_jar(first / "mods" / INSTALLED_JAR, bundle.build, "26.3")
    write_mod_jar(second / "mods" / INSTALLED_JAR, bundle.build, bundle.dependency("26.4"))

    output = passed(run(bundle, computer, code=WHERE_TO_MOVE))

    folders = [line.removeprefix("Folder: ") for line in output.splitlines() if line.startswith("Folder: ")]
    assert folders == [str(computer.game("Microsoft"))] * 2
    warning = " ".join(output.split())
    assert f"run installs in {first} and {second}, so the installer cannot tell which one to move" in warning
    assert warning.count("cannot tell which one to move") == 1


@pytest.mark.parametrize("minecraft", VERSIONS)
def test_what_an_install_for_a_version_the_release_does_not_build_left_is_kept(
    bundle: Bundle, computer: Computer, minecraft: str
):
    # NVIDIA's Minecraft 1.21.1 installer left its profile and its Fabric API. The catalog declares 1.21.1 and does not
    # build it, so this release could not put either back, and it takes neither away.
    nvidia = bundle.fabric("1.21.1")
    old_profile = {"name": PROFILE_NAME, "type": "custom", "lastVersionId": "fabric-loader-0.16.5-1.21.1"}
    assert (nvidia["loader"]["version"], "1.21.1" in bundle.state["builtVersions"]) == ("0.16.5", False)
    computer.add_microsoft_launcher({"fabric-loader-1.21.1": old_profile})
    computer.add_fabric_installer()
    mods = computer.game("Microsoft") / "mods"
    mods.mkdir()
    old_api = f"fabric-api-{nvidia['api']['version']}.jar"
    (mods / old_api).write_bytes(b"1.21.1")

    output = install(bundle, computer, minecraft, launcher="Microsoft")

    profiles = computer.microsoft_profiles()
    assert sorted(profiles) == sorted(["fabric-loader-1.21.1", f"fabric-loader-{RELEASE[minecraft]}"])
    assert profiles["fabric-loader-1.21.1"] == old_profile
    assert "Moved the Microsoft launcher profile" not in output
    assert names(mods) == sorted([old_api, bundle.fabric_api(minecraft), INSTALLED_JAR])


def test_the_menu_offers_to_move_a_microsoft_launcher_install_made_for_the_other_version(
    bundle: Bundle, computer: Computer, microsoft: Path
):
    install(bundle, computer, "26.3", launcher="Microsoft")

    # 26.4 has no profile yet, and the install is still what the menu acts on.
    question, output = version_question(bundle, computer, pick="26.4")

    assert question[1] == "Cursor: 26.3"
    items = menu(output, "Choose an action")
    assert items[2] == "Item: Upgrade | move the install to Minecraft 26.4.1 | disabled=False"
    assert "Item: Uninstall | remove installed mod files | disabled=False" in items
    assert f"Microsoft [Fabric] : {INSTALLED_JAR} ({bundle.build} for Minecraft 26.3)  [differs]" in output
    assert "The mod is installed for Minecraft 26.3. Upgrade moves that install to Minecraft 26.4.1." in output


def everyday_computer(root: Path) -> tuple[Computer, Path]:
    """A computer whose Microsoft launcher the player uses for Minecraft 26.4.1: its game folder, which an RTX Remix
    install shares, holds two worlds 26.4.1 has saved and one that 26.3 saved last. Returns it with its saves folder."""
    computer = Computer(root)
    computer.add_microsoft_launcher()
    computer.add_fabric_installer()
    saves = computer.game("Microsoft") / "saves"
    write_world(saves, "Survival", 5141)
    write_world(saves, "Creative", 5141)
    write_world(saves, "Old World", 5023)
    return computer, saves


def test_a_new_install_beside_worlds_from_a_newer_minecraft_names_them_and_the_version_that_opens_them(
    bundle: Bundle, tmp_path: Path
):
    computer, saves = everyday_computer(tmp_path / "everyday")
    worlds = tree(saves)

    output = install(bundle, computer, "26.3", launcher="Microsoft")

    assert (
        f"Minecraft 26.3 cannot safely open a world that a newer Minecraft has saved, and {saves} holds 2: "
        "'Creative', 'Survival'. They stay as they are, for the Minecraft that saved them."
    ) in output
    assert (
        "This download also carries Minecraft 26.4.1, which opens them: to play them with RTX Remix, run the installer "
        "again and choose it."
    ) in output
    assert tree(saves) == worlds


def test_a_new_install_for_the_minecraft_that_saved_the_worlds_has_nothing_to_say(bundle: Bundle, tmp_path: Path):
    computer, _ = everyday_computer(tmp_path / "everyday")

    assert "newer Minecraft" not in install(bundle, computer, "26.4", launcher="Microsoft")


def test_a_bundle_for_one_version_names_the_worlds_and_no_other_version(tmp_path: Path):
    computer, _ = everyday_computer(tmp_path / "everyday")
    single = write_bundle(tmp_path / "single", "26.3")

    output = install(single, computer, "26.3", launcher="Microsoft")

    assert "holds 2: 'Creative', 'Survival'." in output
    assert "This download also carries" not in output


# --- One Materials zip for both versions ------------------------------------------------------------------------------


def test_the_bundles_pack_has_to_accept_the_chosen_minecraft(tmp_path: Path, computer: Computer):
    # A zip made for 26.3 alone, as each release was until this one: 26.4 turns such a pack off at its next start.
    made_for_26_3 = write_bundle(tmp_path / "bundle", *VERSIONS, pack_formats=(97, 97))

    result = run(
        made_for_26_3,
        computer,
        mode="Install",
        unattended=True,
        launcher="Prism",
        minecraft_version="26.4",
        mod_loader="Fabric",
        art_pack="Install",
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert (
        f"{PACK} in this download declares resource pack format 97, and Minecraft 26.4.1 has 104, so the game would "
        "turn it off. It was not installed: this download's pack is not made for Minecraft 26.4.1."
    ) in result.stdout
    assert "RTX Remix Materials was not installed. See the messages above." in result.stdout
    assert names(computer.game() / "resourcepacks") == []
    assert not (computer.game() / "options.txt").exists()
    # The mod itself is in, and the same zip is right for 26.3.
    assert INSTALLED_JAR in names(computer.game() / "mods")
    assert f"Installed and turned on {PACK}" in install(
        made_for_26_3, computer, "26.3", mode="Upgrade", art_pack="Install"
    )


def test_a_pack_left_from_a_release_for_one_version_is_reported_and_replaced_on_request(
    tmp_path: Path, bundle: Bundle, computer: Computer
):
    earlier = write_bundle(tmp_path / "earlier", "26.3", pack_formats=(97, 97))
    install(earlier, computer, "26.3", art_pack="Install")
    installed = computer.game() / "resourcepacks" / PACK
    old = installed.read_bytes()
    options = (computer.game() / "options.txt").read_bytes()

    # An unattended upgrade leaves the pack alone unless it is asked for.
    output = install(bundle, computer, "26.4", mode="Upgrade")

    assert (
        f"The installed {PACK} declares resource pack format 97, and Minecraft 26.4.1 has 104, so the game turns it "
        "off. Run the installer again with -ArtPack Install to replace it."
    ) in output
    assert installed.read_bytes() == old

    output = install(bundle, computer, "26.4", mode="Upgrade", art_pack="Install")

    # The release's zip declares both versions' formats, and takes the old one's place and entry.
    assert "so the game turns it off" not in output
    assert installed.read_bytes() == (bundle.path / "resourcepacks" / PACK).read_bytes() != old
    assert (computer.game() / "options.txt").read_bytes() == options


def test_a_pack_that_declares_no_formats_is_installed_as_before(tmp_path: Path, computer: Computer):
    silent = write_bundle(tmp_path / "bundle", *VERSIONS, pack_formats=None)

    assert f"Installed and turned on {PACK}" in install(silent, computer, "26.4", art_pack="Install")


def turn_the_pack_off(computer: Computer, data_version: int) -> bytes:
    """options.txt as the Minecraft of `data_version` leaves it once the installed Materials pack is off: its entry
    gone from resourcePacks, and that game's data version on the first line. Returns it."""
    options = f"version:{data_version}\r\nfov:0.5\r\n{resource_packs('vanilla')}\r\n".encode()
    (computer.game() / "options.txt").write_bytes(options)
    return options


@pytest.mark.parametrize(
    ("minecraft", "data_version", "saved_by"),
    [("26.3", 5141, "Minecraft 26.4.1"), ("26.4", 5141, "Minecraft 26.4.1"), ("26.4", 5136, "a newer Minecraft")],
    ids=["staying-on-26.3", "moving-to-26.4.1", "options-of-26.4"],
)
def test_a_pack_a_newer_minecraft_turned_off_for_its_format_is_turned_on_again(
    tmp_path: Path, bundle: Bundle, computer: Computer, minecraft: str, data_version: int, saved_by: str
):
    # The pack an earlier release installed, made for 26.3 alone, which 26.4.1, or 26.4, whose data version the catalog
    # does not declare, then dropped from options.txt when it started: as in a game folder shared with a vanilla
    # 26.4.1, or after a move to 26.4.1 with the pack unticked. The game leaves no trace of that in the file, so the
    # installer says only what it knows.
    earlier = write_bundle(tmp_path / "earlier", "26.3", pack_formats=(97, 97))
    install(earlier, computer, "26.3", art_pack="Install")
    turn_the_pack_off(computer, data_version)

    output = install(bundle, computer, minecraft, mode="Upgrade", art_pack="Install")

    assert (
        f"Installed and turned on {PACK}: the earlier pack was made for Minecraft 26.3 alone, and options.txt was last "
        f"saved by {saved_by}, which turns off a pack made for older resource pack formats."
    ) in output
    assert "stays off" not in output
    assert (computer.game() / "options.txt").read_bytes().decode() == (
        f"version:{data_version}\r\nfov:0.5\r\n{resource_packs('vanilla', f'file/{PACK}')}\r\n"
    )


@pytest.mark.parametrize(
    ("formats", "data_version"),
    [((97, 97), 5023), ((97, 104), 5141)],
    ids=["made-for-26.3-turned-off-in-26.3", "made-for-both-turned-off-in-26.4.1"],
)
def test_a_pack_turned_off_in_a_minecraft_that_accepts_it_stays_off(
    tmp_path: Path, bundle: Bundle, computer: Computer, formats: tuple[int, int], data_version: int
):
    earlier = write_bundle(tmp_path / "earlier", "26.3", pack_formats=formats)
    install(earlier, computer, "26.3", art_pack="Install")
    options = turn_the_pack_off(computer, data_version)

    # Ticked, as the checklist starts, on a move to 26.4.1: the player turned the pack off, not the game.
    output = install(bundle, computer, "26.4", mode="Upgrade", art_pack="Install")

    assert f"Installed {PACK}" in output
    assert "RTX Remix Materials stays off, as you left it. Turn it on in Options, Resource Packs." in output
    assert "Installed and turned on" not in output
    assert (computer.game() / "options.txt").read_bytes() == options


@pytest.mark.parametrize(
    ("data_version", "turned_on"), [(3955, False), (5023, True)], ids=["options-of-1.21.1", "options-of-26.3"]
)
def test_a_pack_no_built_version_accepts_is_turned_on_again_only_after_one_saved_the_options(
    bundle: Bundle, computer: Computer, data_version: int, turned_on: bool
):
    # NVIDIA's 1.21.1 install in Prism with its own RTX Remix Materials, which declares 1.21.1's resource pack format,
    # 34, alone: no version this release builds accepts it. The player turned it off in 1.21.1, which accepts it and
    # saved the options at its data version, 3955. Options 26.3 saved, 5023, may be its doing.
    game = computer.game()
    write_pack(computer, prism_saved_pack("1.21.1", "0.16.5", "3.3.3"))
    write_mod_jar(game / "mods" / "rtx-remix-renderer-0.1.0-mc1.21.1-fabric.jar", "0.1.0", "1.21.1")
    (game / "resourcepacks").mkdir(parents=True)
    (game / "resourcepacks" / PACK).write_bytes(installer_bundle.pack_bytes((34, 34)))
    options = turn_the_pack_off(computer, data_version)

    output = install(bundle, computer, "26.3", mode="Upgrade", art_pack="Install")

    if turned_on:
        assert (
            f"Installed and turned on {PACK}: the earlier pack was made for another Minecraft version, and options.txt "
            "was last saved by Minecraft 26.3, which turns off a pack made for older resource pack formats."
        ) in output
        assert f"file/{PACK}" in (game / "options.txt").read_text(encoding="utf-8")
    else:
        assert f"Installed {PACK}" in output
        assert "RTX Remix Materials stays off, as you left it. Turn it on in Options, Resource Packs." in output
        assert "Installed and turned on" not in output
        assert (game / "options.txt").read_bytes() == options


def test_a_pack_the_player_kept_on_in_a_newer_minecraft_is_replaced_and_stays_on(
    tmp_path: Path, bundle: Bundle, computer: Computer
):
    # The pack an earlier release installed, made for 26.3 alone, which the player kept on in 26.4.1 when it said the
    # pack was made for another version: 26.4.1 lists it beside vanilla, and as incompatible.
    earlier = write_bundle(tmp_path / "earlier", "26.3", pack_formats=(97, 97))
    install(earlier, computer, "26.3", art_pack="Install")
    listed = resource_packs("vanilla", f"file/{PACK}")
    incompatible = f'incompatibleResourcePacks:["file/{PACK}"]'
    options = f"version:5141\r\nfov:0.5\r\n{listed}\r\n{incompatible}\r\n".encode()
    (computer.game() / "options.txt").write_bytes(options)

    output = install(bundle, computer, "26.4", mode="Upgrade", art_pack="Install")

    # The game never turned it off, so the run says nothing about turning it on again.
    assert f"Installed {PACK}" in output
    assert "Installed and turned on" not in output and "stays off" not in output
    assert (computer.game() / "options.txt").read_bytes() == options


# --- Uninstall and Export, for an install of either version -----------------------------------------------------------


@pytest.mark.parametrize("installed", VERSIONS)
@pytest.mark.parametrize("named", VERSIONS)
def test_uninstall_removes_a_prism_install_of_either_version(
    bundle: Bundle, computer: Computer, installed: str, named: str
):
    install(bundle, computer, installed, art_pack="Install", world="Install")
    world = tree(computer.game() / "saves")

    # The installer's own script, with nothing replaced: an uninstall downloads nothing and asks nothing.
    result = run_script(
        bundle,
        computer,
        mode="Uninstall",
        unattended=True,
        acknowledge_data_loss=True,
        launcher="Prism",
        minecraft_version=named,
        mod_loader="Fabric",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Uninstall complete." in result.stdout
    assert names(computer.game() / "mods") == []
    assert names(computer.game() / "resourcepacks") == []
    assert (computer.game() / "options.txt").read_bytes().decode() == (
        f"version:{bundle.data_version(installed)}\r\n{resource_packs('vanilla')}\r\n"
    )
    # The instance and its worlds stay, on the Minecraft they were on.
    assert read_pack(computer)["components"][0]["version"] == RELEASE[installed]
    assert tree(computer.game() / "saves") == world


# Naming the other version than the installed one is the harder case; it covers both installed versions.
@pytest.mark.parametrize(("installed", "named"), MOVES)
def test_uninstall_takes_the_fabric_api_of_either_version_out_of_the_shared_mods_folder(
    bundle: Bundle, computer: Computer, microsoft: Path, installed: str, named: str
):
    install(bundle, computer, installed, launcher="Microsoft")
    mods = computer.game("Microsoft") / "mods"
    (mods / "fabric-api-0.150.0+26.2.jar").write_bytes(b"older")
    (mods / "another-mod-1.0.jar").write_bytes(b"mine")

    result = run_script(
        bundle,
        computer,
        mode="Uninstall",
        unattended=True,
        acknowledge_data_loss=True,
        launcher="Microsoft",
        minecraft_version=named,
        mod_loader="Fabric",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert f"Removing {bundle.fabric_api(installed)}" in result.stdout
    # Only what the installer put there goes.
    assert names(mods) == ["another-mod-1.0.jar", "fabric-api-0.150.0+26.2.jar"]


# Naming the other version than the installed one is the harder case; it covers both installed versions.
@pytest.mark.parametrize(("installed", "named"), MOVES)
def test_export_takes_the_instance_as_it_is_whichever_version_is_named(
    bundle: Bundle, computer: Computer, tmp_path: Path, installed: str, named: str
):
    install(bundle, computer, installed)
    archive = tmp_path / "export" / "rtx-remix.zip"

    result = run_script(
        bundle,
        computer,
        mode="Export",
        unattended=True,
        launcher="Prism",
        minecraft_version=named,
        mod_loader="Fabric",
        output_path=archive,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    with zipfile.ZipFile(archive) as exported:
        pack = json.loads(exported.read(f"{INSTANCE}/mmc-pack.json").decode("utf-8-sig"))
        readme = exported.read("README.txt").decode()
        entries = set(exported.namelist())
    assert pack == installer_written_pack(RELEASE[installed], loader_version(bundle, installed))
    assert f"Minecraft: {RELEASE[installed]}" in readme.splitlines()
    assert {
        f"{INSTANCE}/.minecraft/mods/{INSTALLED_JAR}",
        f"{INSTANCE}/.minecraft/mods/{bundle.fabric_api(installed)}",
    } <= {entry.replace("\\", "/") for entry in entries}


# --- The guides -------------------------------------------------------------------------------------------------------

# An unattended command as install.bat's header, installer.ps1's help and INSTALLER_REFERENCE.md write it, after
# PowerShell's backtick line continuations are joined.
UNATTENDED_COMMAND = re.compile(r"(?:install\.bat|installer\.ps1)\s+-Mode\s+\w+[^\r\n]*?-Unattended[^\r\n]*")
DOCUMENTS = (PACKAGING / "install.bat", INSTALLER, PACKAGING / "INSTALLER_REFERENCE.md")


def documented_unattended_commands(document: Path) -> list[str]:
    text = re.sub(r"`\r?\n\s*", " ", document.read_text(encoding="utf-8"))
    return [match.group(0) for match in UNATTENDED_COMMAND.finditer(text)]


def test_every_documented_unattended_command_names_a_version_of_the_release_and_fabric_and_real_flags():
    parameters = set(re.findall(r"\[(?:string|switch)\]\$(\w+)", INSTALLER.read_text(encoding="utf-8")[:20000]))
    parameters.add("Verbose")
    commands = {document.name: documented_unattended_commands(document) for document in DOCUMENTS}

    # install.bat's header, installer.ps1's .EXAMPLE help, and INSTALLER_REFERENCE.md's headless section.
    assert [len(commands[document.name]) >= count for document, count in zip(DOCUMENTS, (4, 5, 10), strict=True)] == [
        True,
        True,
        True,
    ], commands
    for command in sum(commands.values(), []):
        flags = re.findall(r"(?<![\w-])-([A-Z]\w*)", command)
        assert set(flags) <= parameters, command
        # An unattended run needs both: one of the versions the release carries, and Fabric, its only loader.
        assert re.search(r"-MinecraftVersion 26\.[34](?!\S)", command), command
        assert "-ModLoader Fabric" in command, command
        if "-Mode Uninstall" in command:
            assert "-AcknowledgeDataLoss" in command, command
    # The help and the reference show how to name each version.
    for name in ("installer.ps1", "INSTALLER_REFERENCE.md"):
        for minecraft in VERSIONS:
            assert any(f"-MinecraftVersion {minecraft}" in command for command in commands[name]), (name, minecraft)
