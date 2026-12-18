# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""An install goes to the Minecraft release its other mods need, run under Windows PowerShell 5.1 against a scratch
bundle and a scratch computer.

The line 26.4 installs Minecraft 26.4.1, and its JAR runs on 26.4 and 26.4.1 alike. Fabric Loader refuses to start a
Minecraft that a mod in mods/ leaves out of its depends.minecraft, and a mod pins Minecraft when that names exact
releases only, as Distant Horizons 3.4.1 does with "minecraft": ["26.4"]. Before it changes anything, the installer
reads every JAR directly in the game folder's mods/. Where a pinning mod leaves out the release the run would install,
the run installs the newest release of the line's minecraft.acceptedVersions that every pinning mod names instead and
says so in one line: the Prism instance, the Fabric installer, the Microsoft launcher profile and the messages follow
it, and Fabric API stays the catalog's pin. Where none fits, it warns once, naming the mods, and goes on. A range, such
as Fabric API's "~26.4-", does not pin. A release kept that way is earlier than the one the line installs, and cannot
safely open the worlds 26.4.1 or a newer Minecraft saved, which the catalog's data version for the line, 5141, tells
apart from 26.4's own: the run names them, and what lets the install move up to 26.4.1, which opens them.

An install already on 26.4.1 moves back to 26.4 the way a move back to 26.3 does: with no world a newer Minecraft than
26.4 saved, it moves without a question; with some, an interactive run names them and asks once, and No keeps it on
26.4.1 with the warning and goes on, while an unattended run keeps it there and says that those worlds are why.

The Microsoft launcher's install is on the release that a profile starting it in its game folder names, the
installer's before any other, which test_installer_26_4.py covers; one whose release only its JAR says, which runs on
both, is set up as a new one. Where a profile the player renamed runs the install from a game folder of its own, a move
back to 26.4 installs into that folder, and the profile the Fabric installer registers for 26.4 runs from it beside the
renamed one, which the run names, before any other profile in that folder, and says will not start there beside
Distant Horizons 3.4.1."""

import json
import os
import zipfile
from pathlib import Path
from typing import Any

import pytest

from . import installer_bundle
from .installer_bundle import (
    INSTALLED_JAR,
    PACK,
    WORLD,
    Bundle,
    Computer,
    installer_written_pack,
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

LINE = "26.4"
RELEASE = "26.4.1"
KEPT = "26.4"
LOADER = "0.20.1"
FABRIC_API = "fabric-api-0.169.5+26.4.1.jar"
EARLIER_FABRIC_API = "fabric-api-0.169.4+26.4.jar"
EARLIER_BUILD = "0.1.5-202612161200-1a2b3c4"
PROFILE_NAME = "NVIDIA RTX Remix for Minecraft"
DISTANT_HORIZONS = "DistantHorizons-3.4.1-26.4-fabric-neoforge.jar"
# The data version 26.4 writes, which the catalog does not declare: it declares 26.4.1's, 5141.
DATA_VERSION_26_4 = 5136


def write_fabric_mod(path: Path, metadata: dict[str, Any] | str | None) -> Path:
    """A mod JAR whose fabric.mod.json is `metadata`, its text as given for a string, or none at all for None."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\n")
        if metadata is not None:
            archive.writestr("fabric.mod.json", metadata if isinstance(metadata, str) else json.dumps(metadata))
    return path


def mod_metadata(minecraft: Any, *, mod_id: str = "example", name: str | None = "Example Mod") -> dict[str, Any]:
    metadata: dict[str, Any] = {"schemaVersion": 1, "id": mod_id, "version": "1.0"}
    if name is not None:
        metadata["name"] = name
    metadata["depends"] = {"fabricloader": ">=0.20.1", "minecraft": minecraft, "java": ">=25"}
    return metadata


def add_distant_horizons(game: Path) -> Path:
    """Distant Horizons 3.4.1 for 26.4 in the game folder's mods/, as its JAR declares itself."""
    metadata = {
        "schemaVersion": 1,
        "id": "distanthorizons",
        "version": "3.4.1",
        "name": "Distant Horizons",
        "depends": {
            "fabricloader": ">=0.20.1",
            "fabric-api-base": "*",
            "minecraft": ["26.4"],
            "java": ">=25",
        },
    }
    return write_fabric_mod(game / "mods" / DISTANT_HORIZONS, metadata)


def keep_line(mods: Path, lead: str = f"Keeping this install on Minecraft {KEPT}") -> str:
    return (
        f"{lead}: Distant Horizons 3.4.1 in {mods} starts only on Minecraft 26.4. RTX Remix Renderer runs on "
        f"Minecraft 26.4 and 26.4.1; run the installer again to move up once that mod has a build for Minecraft "
        f"{RELEASE}."
    )


def newer_worlds_line(saves: Path, *worlds: str) -> str:
    """What a run kept on 26.4 says about the worlds in `saves` that 26.4.1 or a newer Minecraft saved."""
    named = ", ".join(f"'{world}'" for world in worlds)
    return (
        f"Minecraft {KEPT} cannot safely open a world that a newer Minecraft has saved, and {saves} holds "
        f"{len(worlds)}: {named}. They stay as they are, for the Minecraft that saved them."
    )


def opens_them_line(mods: Path) -> str:
    """What a run kept on 26.4 says lets the install move up to 26.4.1, which opens those worlds."""
    return (
        f"Minecraft {RELEASE} opens them, and RTX Remix Renderer runs on it: to play them with RTX Remix, remove "
        f"Distant Horizons 3.4.1 from {mods}, or replace it with a build for Minecraft {RELEASE}, and run the "
        "installer again."
    )


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    return Computer(tmp_path / "computer")


@pytest.fixture
def bundle(tmp_path: Path) -> Bundle:
    """The release's bundle, which carries both versions."""
    return write_bundle(tmp_path / "bundle", "26.3", LINE)


def upgrade(bundle: Bundle, computer: Computer, minecraft: str = LINE, **parameters: str) -> str:
    given: dict[str, Any] = {"launcher": "Prism", "mod_loader": "Fabric"} | parameters
    return passed(run(bundle, computer, mode="Upgrade", unattended=True, minecraft_version=minecraft, **given))


def minecraft_of(computer: Computer) -> str:
    """The Minecraft the RTX Remix Prism instance starts."""
    components = read_pack(computer)["components"]
    [minecraft] = [component["version"] for component in components if component["uid"] == "net.minecraft"]
    return minecraft


def play_the_line_on_26_4(computer: Computer) -> None:
    """A Prism instance an install of the line made before its hotfix, as Prism saved it, with the mod and Fabric API
    of 26.4 and options and worlds 26.4 wrote."""
    game = computer.game()
    write_pack(computer, prism_saved_pack(KEPT, LOADER, "3.4.3-mojang"))
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, KEPT)
    (game / "mods" / EARLIER_FABRIC_API).write_bytes(b"fabric api for 26.4")
    (game / "options.txt").write_bytes(f"version:{DATA_VERSION_26_4}\r\n{resource_packs('vanilla')}\r\n".encode())
    write_world(game / "saves", WORLD, DATA_VERSION_26_4)
    write_world(game / "saves", "My World", DATA_VERSION_26_4)


# --- Prism ------------------------------------------------------------------------------------------------------------


def test_a_mod_made_for_26_4_alone_keeps_a_prism_install_on_26_4(bundle: Bundle, computer: Computer):
    play_the_line_on_26_4(computer)
    add_distant_horizons(computer.game())
    saved = {component["uid"]: component for component in read_pack(computer)["components"]}
    worlds = tree(computer.game() / "saves")

    output = upgrade(bundle, computer, world="Install")

    mods = computer.game() / "mods"
    assert keep_line(mods) in output
    # The instance still starts 26.4, with the LWJGL and Intermediary Mappings Prism resolved for it: nothing moved.
    loader = {"cachedName": "Fabric Loader", "uid": "net.fabricmc.fabric-loader", "version": LOADER}
    assert {component["uid"]: component for component in read_pack(computer)["components"]} == saved | {
        "net.minecraft": {"cachedName": "Minecraft", "important": True, "uid": "net.minecraft", "version": KEPT},
        "net.fabricmc.fabric-loader": loader,
    }
    assert "Updated the Prism instance's Minecraft" not in output and "Removed the Prism instance's" not in output
    for unsaid in ("Moving this install", "newer Minecraft", "cannot safely", "Fabric Loader will not start"):
        assert unsaid not in output, unsaid
    # The line's mod, which runs on 26.4, and the catalog's Fabric API, which accepts 26.4, beside the player's mod.
    assert names(mods) == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])
    assert read_mod_jar(mods / INSTALLED_JAR)["depends"]["minecraft"] == ["26.4", "26.4.1"]
    assert f"Replacing stale Fabric API: {EARLIER_FABRIC_API}" in output
    # The worlds 26.4 saved are its own: nothing claims an upgrade or warns about them.
    assert tree(computer.game() / "saves") == worlds
    assert f"Kept the {WORLD} world already in {computer.game() / 'saves'}." in output
    assert f"Open Singleplayer and choose {WORLD}." in output
    assert "upgrades it" not in output


def test_the_menus_still_offer_the_line_and_the_keep_is_said_when_it_applies(bundle: Bundle, computer: Computer):
    play_the_line_on_26_4(computer)
    add_distant_horizons(computer.game())

    # The version question, the main menu and the checklist, each at the item its cursor starts on.
    output = passed(run(bundle, computer, picks=["<Enter>", "<Enter>", "<Enter>"]))

    assert "Item: Minecraft 26.4.1 | Fabric; installed in Prism | disabled=False" in output
    assert "Minecraft:      26.4.1 (this download also carries 26.3)" in output
    assert output.index("Picked: Upgrade") < output.index(keep_line(computer.game() / "mods"))
    assert minecraft_of(computer) == KEPT


@pytest.mark.parametrize(
    "minecraft",
    ["~26.4", ">=26.4", "26.4.x", ">=26.4 <26.5", "*", ["26.4", "26.4.1"], ["=26.4", "=26.4.1"]],
    ids=["tilde", "at-least", "x-range", "conjunction", "any", "both-releases", "both-releases-equals"],
)
def test_a_mod_that_does_not_pin_26_4_alone_lets_the_install_move_on(
    bundle: Bundle, computer: Computer, minecraft: Any
):
    play_the_line_on_26_4(computer)
    write_fabric_mod(computer.game() / "mods" / "example-1.0.jar", mod_metadata(minecraft))

    output = upgrade(bundle, computer)

    assert "Updated the Prism instance's Minecraft from 26.4 to 26.4.1." in output
    assert read_pack(computer) == installer_written_pack(RELEASE, LOADER)
    assert "Keeping this install" not in output and "Fabric Loader will not start" not in output


def test_a_move_to_the_line_stays_on_the_release_the_mod_needs(bundle: Bundle, computer: Computer):
    upgrade(bundle, computer, minecraft="26.3")
    add_distant_horizons(computer.game())

    output = upgrade(bundle, computer)

    mods = computer.game() / "mods"
    assert keep_line(mods, f"Installing for Minecraft {KEPT}, not {RELEASE}") in output
    # The move that follows is said for the kept release.
    assert "Moving this install from Minecraft 26.3 to Minecraft 26.4. Minecraft 26.4 upgrades each world" in output
    assert read_pack(computer) == installer_written_pack(KEPT, LOADER)
    assert names(mods) == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])


def test_an_install_kept_on_26_4_names_the_worlds_26_4_1_saved(bundle: Bundle, computer: Computer):
    play_the_line_on_26_4(computer)
    add_distant_horizons(computer.game())
    # The Showcase World, and a world of the player's, that 26.4.1 saved while the instance started it.
    saves = computer.game() / "saves"
    (saves / WORLD / "level.dat").write_bytes(installer_bundle.level_dat(5141))
    write_world(saves, "Played On 26.4.1", 5141)
    worlds = tree(saves)

    output = upgrade(bundle, computer, world="Install")

    mods = computer.game() / "mods"
    assert keep_line(mods) in output
    # The worlds 26.4 saved itself, My World among them, are not named.
    assert newer_worlds_line(saves, WORLD, "Played On 26.4.1") in output
    assert opens_them_line(mods) in output
    assert "This download also carries" not in output
    assert (
        f"Kept the {WORLD} world already in {saves}, which a newer Minecraft has saved: Minecraft 26.4 cannot safely "
        "open it."
    ) in output
    assert f"{WORLD} in Singleplayer was saved by a newer Minecraft: do not open it in Minecraft 26.4." in output
    assert "Moving this install" not in output and "Asked:" not in output
    assert minecraft_of(computer) == KEPT
    assert tree(saves) == worlds


def test_a_move_from_26_3_to_the_line_names_a_mod_made_for_26_3_alone(bundle: Bundle, computer: Computer):
    upgrade(bundle, computer, minecraft="26.3")
    other = write_fabric_mod(computer.game() / "mods" / "sodium-26.3.jar", mod_metadata("26.3", name="Sodium"))

    output = upgrade(bundle, computer)

    assert (
        f"Sodium 1.0 starts only on Minecraft 26.3, so Fabric Loader will not start Minecraft 26.4.1 with it while "
        f"it stays in {other.parent}. Remove it from that folder, or replace it with a build for Minecraft 26.4.1."
    ) in output
    # The run goes on and moves the install, as asked.
    assert "Moving this install from Minecraft 26.3 to Minecraft 26.4.1." in output
    assert read_pack(computer) == installer_written_pack(RELEASE, LOADER)
    assert other.is_file()


def test_mods_that_name_no_common_release_are_named_together(bundle: Bundle, computer: Computer):
    play_the_line_on_26_4(computer)
    add_distant_horizons(computer.game())
    write_fabric_mod(computer.game() / "mods" / "other.jar", mod_metadata(["26.4.1"], mod_id="other", name=None))
    write_fabric_mod(computer.game() / "mods" / "old.jar", mod_metadata("26.3", mod_id="old", name="Old Mod"))

    output = upgrade(bundle, computer)

    # The one that names 26.4.1 is no obstacle to it, so only the other two are named.
    assert (
        f"Distant Horizons 3.4.1 starts only on Minecraft 26.4, and Old Mod 1.0 only on Minecraft 26.3, so Fabric "
        f"Loader will not start Minecraft 26.4.1 with them while they stay in {computer.game() / 'mods'}."
    ) in output
    assert read_pack(computer) == installer_written_pack(RELEASE, LOADER)


def test_without_the_mod_a_kept_install_takes_the_pack_and_the_world_for_its_release(
    bundle: Bundle, computer: Computer
):
    play_the_line_on_26_4(computer)
    add_distant_horizons(computer.game())
    upgrade(bundle, computer)
    # A world 26.3 saved, which 26.4 upgrades when it opens it, under the Showcase World's name.
    world = computer.game() / "saves" / WORLD
    (world / "level.dat").write_bytes(installer_bundle.level_dat(5023))

    output = upgrade(bundle, computer, minecraft="26.3", mod="Skip", art_pack="Install", world="Install")

    assert (
        "This game folder holds an install for Minecraft 26.4, which only RTX Remix Renderer's steps move, so the "
        "pack and the world are installed for Minecraft 26.4."
    ) in output
    assert "The first time, Minecraft 26.4 upgrades it from the older Minecraft that saved it." in output
    assert "26.4.1" not in output.split("Next steps:")[1]
    assert minecraft_of(computer) == KEPT
    assert f"file/{PACK}" in (computer.game() / "options.txt").read_text(encoding="utf-8")


# --- The Microsoft launcher -------------------------------------------------------------------------------------------


def test_the_microsoft_launcher_is_set_up_for_26_4_for_the_mod(bundle: Bundle, computer: Computer):
    computer.add_microsoft_launcher()
    calls = computer.add_fabric_installer()
    game = computer.game("Microsoft")
    add_distant_horizons(game)

    output = upgrade(bundle, computer, launcher="Microsoft")

    assert keep_line(game / "mods", f"Installing for Minecraft {KEPT}, not {RELEASE}") in output
    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(f" client -mcversion {KEPT} -loader {LOADER}")
    profiles = computer.microsoft_profiles()
    assert list(profiles) == [f"fabric-loader-{KEPT}"]
    profile = profiles[f"fabric-loader-{KEPT}"]
    assert (profile["name"], profile["lastVersionId"]) == (PROFILE_NAME, f"fabric-loader-{LOADER}-{KEPT}")
    assert "javaArgs" in profile
    assert (game / "versions" / f"fabric-loader-{LOADER}-{KEPT}").is_dir()
    assert not (game / "versions" / f"fabric-loader-{LOADER}-{RELEASE}").exists()
    assert "Moved the Microsoft launcher profile" not in output
    assert names(game / "mods") == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])


def test_a_new_install_kept_on_26_4_names_the_worlds_a_vanilla_26_4_1_saved(bundle: Bundle, computer: Computer):
    # The Microsoft launcher's game folder, which the player's vanilla 26.4.1 shares: a world it saved, and one that
    # 26.4 saved before.
    vanilla = {"name": "", "type": "latest-release", "lastVersionId": "latest-release"}
    computer.add_microsoft_launcher({"vanilla": vanilla})
    computer.add_fabric_installer()
    game = computer.game("Microsoft")
    add_distant_horizons(game)
    saves = game / "saves"
    write_world(saves, "Vanilla 26.4.1 World", 5141)
    write_world(saves, "Vanilla 26.4 World", DATA_VERSION_26_4)
    worlds = tree(saves)

    output = upgrade(bundle, computer, launcher="Microsoft")

    mods = game / "mods"
    assert keep_line(mods, f"Installing for Minecraft {KEPT}, not {RELEASE}") in output
    assert newer_worlds_line(saves, "Vanilla 26.4.1 World") in output
    assert opens_them_line(mods) in output
    assert "This download also carries" not in output and "Asked:" not in output
    assert tree(saves) == worlds


def test_a_move_from_26_3_kept_on_26_4_names_the_worlds_26_4_1_saved(bundle: Bundle, computer: Computer):
    computer.add_microsoft_launcher()
    computer.add_fabric_installer()
    upgrade(bundle, computer, minecraft="26.3", launcher="Microsoft")
    game = computer.game("Microsoft")
    add_distant_horizons(game)
    saves = game / "saves"
    write_world(saves, "Vanilla 26.4.1 World", 5141)
    write_world(saves, "RTX 26.3 World", 5023)

    output = upgrade(bundle, computer, launcher="Microsoft")

    mods = game / "mods"
    assert keep_line(mods, f"Installing for Minecraft {KEPT}, not {RELEASE}") in output
    # 26.4 upgrades the world 26.3 saved, and cannot safely open the one 26.4.1 saved.
    assert "Moving this install from Minecraft 26.3 to Minecraft 26.4. Minecraft 26.4 upgrades each world" in output
    assert newer_worlds_line(saves, "Vanilla 26.4.1 World") in output
    assert opens_them_line(mods) in output
    assert "Asked:" not in output
    assert list(computer.microsoft_profiles()) == [f"fabric-loader-{KEPT}"]


def test_the_microsoft_launcher_install_on_26_4_keeps_its_profile_for_the_mod(bundle: Bundle, computer: Computer):
    earlier = {
        "name": PROFILE_NAME,
        "type": "custom",
        "lastVersionId": f"fabric-loader-{LOADER}-{KEPT}",
        "javaArgs": "-Xmx6G -XX:+UseG1GC",
    }
    computer.add_microsoft_launcher({f"fabric-loader-{KEPT}": earlier})
    calls = computer.add_fabric_installer()
    game = computer.game("Microsoft")
    (game / "versions" / f"fabric-loader-{LOADER}-{KEPT}").mkdir(parents=True)
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, KEPT)
    add_distant_horizons(game)

    output = upgrade(bundle, computer, launcher="Microsoft")

    assert keep_line(game / "mods") in output
    # Its version entry and profile are reused as they are, and nothing is handed over to a profile for 26.4.1.
    assert not calls.exists()
    assert f"Reusing existing Fabric {LOADER} for MC {KEPT}" in output
    assert computer.microsoft_profiles() == {f"fabric-loader-{KEPT}": earlier}
    assert "Moved the Microsoft launcher profile" not in output
    assert names(game / "mods") == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])


# --- An install on 26.4.1 that the mod moves back to 26.4 ------------------------------------------------------------

RENAMED = {"name": "My RTX", "type": "custom", "lastVersionId": f"fabric-loader-{LOADER}-{RELEASE}"}
# The installer's profile for 26.4.1, with the memory the player gave it.
ON_26_4_1 = {
    "name": PROFILE_NAME,
    "type": "custom",
    "lastVersionId": f"fabric-loader-{LOADER}-{RELEASE}",
    "javaArgs": "-Xmx6G -XX:+UseG1GC",
}


def play_the_line_on_26_4_1(computer: Computer, launcher: str, *, newer_world: bool) -> Path:
    """An install of the line on 26.4.1, as an earlier build left it, beside which the player put Distant Horizons
    3.4.1: the Prism instance as Prism saved it for 26.4.1, or in the Microsoft launcher the installer's profile for
    26.4.1 and its version entry, beside a profile the player made from it and renamed. A world 26.3 saved is there,
    and with `newer_world` one 26.4.1 saved. Returns the game folder."""
    game = computer.game(launcher)
    if launcher == "Prism":
        write_pack(computer, prism_saved_pack(RELEASE, LOADER, "3.4.3-mojang"))
    else:
        computer.add_microsoft_launcher({f"fabric-loader-{RELEASE}": ON_26_4_1, "5e1f": RENAMED})
        (game / "versions" / f"fabric-loader-{LOADER}-{RELEASE}").mkdir(parents=True)
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, ["26.4", "26.4.1"])
    (game / "mods" / FABRIC_API).write_bytes(b"fabric api for the line")
    add_distant_horizons(game)
    write_world(game / "saves", "Old World", 5023)
    if newer_world:
        write_world(game / "saves", "My World", 5141)
    return game


@pytest.mark.parametrize("launcher", ["Prism", "Microsoft"])
@pytest.mark.parametrize(
    ("newer_world", "answer", "moves"),
    [(False, "", True), (True, "yes", True), (True, "no", False), (True, "unattended", False)],
    ids=["no-newer-world", "newer-world-yes", "newer-world-no", "newer-world-unattended"],
)
def test_an_install_on_26_4_1_moves_back_to_26_4_for_the_mod_as_any_move_back_does(
    bundle: Bundle, computer: Computer, launcher: str, newer_world: bool, answer: str, moves: bool
):
    game = play_the_line_on_26_4_1(computer, launcher, newer_world=newer_world)
    calls = computer.add_fabric_installer()
    worlds = tree(game / "saves")
    given: dict[str, Any] = {"mode": "Upgrade", "minecraft_version": LINE, "launcher": launcher, "mod_loader": "Fabric"}

    if answer == "unattended":
        output = passed(run(bundle, computer, unattended=True, **given))
    else:
        # Interactive, with the mod alone ticked: a question with no answer given would fail the run. The Microsoft
        # launcher's profile then asks about the JVM arguments the player gave it, which they keep.
        answers = ([answer] if answer else []) + (["no"] if launcher == "Microsoft" else [])
        output = passed(
            run(bundle, computer, picks=["Continue"], answers=answers, art_pack="Skip", world="Skip", **given)
        )

    mods = game / "mods"
    saves = game / "saves"
    question = "Asked: Move this install back to Minecraft 26.4?"
    if newer_world and answer != "unattended":
        # The worlds 26.4 cannot safely open, 26.3's left out, are named before the one question.
        assert f"Saved by a newer Minecraft, in {saves}: 'My World'." in output
        assert output.count(question) == 1
        assert output.index(f"{question} -> {answer}") < output.index("Preparing launcher")
    else:
        assert question not in output
    if moves:
        assert keep_line(mods, f"Moving this install back to Minecraft {KEPT}") in output
        assert "Fabric Loader will not start" not in output
        assert f"Configuring Minecraft {KEPT} launcher JVM defaults" in output
    else:
        assert "Moving this install back" not in output
        lead = (
            f"Distant Horizons 3.4.1 starts only on Minecraft 26.4, so Fabric Loader will not start Minecraft 26.4.1 "
            f"with it while it stays in {mods}."
        )
        if answer == "no":
            assert (
                f"{lead} This install stays on Minecraft 26.4.1, as you chose. Remove it from that folder, or replace "
                "it with a build for Minecraft 26.4.1."
            ) in output
        else:
            assert (
                f"{lead} This install is on Minecraft 26.4.1, and an unattended run does not move it back to 26.4 "
                f"while {saves} holds worlds a newer Minecraft has saved, which Minecraft 26.4 cannot safely open: "
                "'My World'. Remove it from that folder, or replace it with a build for Minecraft 26.4.1, or run the "
                "installer without -Unattended, which asks before it moves the install back."
            ) in output
            assert output.count("Distant Horizons 3.4.1") == 1
    # Declining is no cancel: the run goes on, and the mod is upgraded either way.
    assert "Cancelled" not in output
    assert "RTX Remix for Minecraft install complete" in output
    assert read_mod_jar(mods / INSTALLED_JAR)["version"] == bundle.build
    assert names(mods) == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])
    assert tree(saves) == worlds
    release = KEPT if moves else RELEASE
    if launcher == "Prism":
        if moves:
            # Prism adds the LWJGL and Intermediary Mappings of 26.4 again itself.
            assert "Updated the Prism instance's Minecraft from 26.4.1 to 26.4." in output
            assert read_pack(computer) == installer_written_pack(KEPT, LOADER)
        else:
            assert minecraft_of(computer) == RELEASE
            assert {component["uid"] for component in read_pack(computer)["components"]} >= {"org.lwjgl3"}
        return
    profiles = computer.microsoft_profiles()
    # The profile the player renamed is theirs, and stays as it is.
    assert profiles["5e1f"] == RENAMED
    assert profiles[f"fabric-loader-{release}"] == ON_26_4_1 | {"lastVersionId": f"fabric-loader-{LOADER}-{release}"}
    assert sorted(profiles) == sorted(["5e1f", f"fabric-loader-{release}"])
    if moves:
        [call] = calls.read_text(encoding="utf-8-sig").splitlines()
        assert call.endswith(f" client -mcversion {KEPT} -loader {LOADER}")
        assert (
            f"Moved the Microsoft launcher profile to Minecraft {KEPT}: 'fabric-loader-{KEPT}' takes over from "
            f"fabric-loader-{RELEASE}."
        ) in output
    else:
        assert not calls.exists()
        assert f"Reusing existing Fabric {LOADER} for MC {RELEASE}" in output


def test_a_move_to_26_3_from_26_4_1_with_the_mod_still_asks_and_cancels_as_before(bundle: Bundle, computer: Computer):
    # The mod starts on no release of 26.3's line, so nothing moves within a line: the move back to 26.3 is the one
    # the player chose, with its own question, whose No ends the run.
    play_the_line_on_26_4_1(computer, "Prism", newer_world=True)
    before = tree(computer.prism)

    output = passed(
        run(
            bundle,
            computer,
            mode="Upgrade",
            minecraft_version="26.3",
            launcher="Prism",
            mod_loader="Fabric",
            picks=["Continue"],
            answers=["no"],
            art_pack="Skip",
            world="Skip",
        )
    )

    assert (
        "Distant Horizons 3.4.1 starts only on Minecraft 26.4, so Fabric Loader will not start Minecraft 26.3" in output
    )
    assert "Moving this install from Minecraft 26.4.1 back to Minecraft 26.3." in output
    assert output.count("Asked:") == 1
    assert "Asked: Move this install back to Minecraft 26.3? -> no" in output
    assert "Cancelled. Nothing was changed." in output
    assert tree(computer.prism) == before


def test_an_install_on_a_release_the_line_does_not_run_on_is_asked_about_once(bundle: Bundle, computer: Computer):
    # The player set the Prism instance to a later hotfix that the line's JAR does not run on, and saved a world there.
    game = computer.game()
    write_pack(computer, prism_saved_pack("26.4.2", LOADER, "3.4.3-mojang"))
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, ["26.4", "26.4.1"])
    add_distant_horizons(game)
    write_world(game / "saves", "My World", 5150)
    before = tree(computer.prism)

    output = passed(
        run(
            bundle,
            computer,
            mode="Upgrade",
            minecraft_version=LINE,
            launcher="Prism",
            mod_loader="Fabric",
            picks=["Continue"],
            answers=["no"],
            art_pack="Skip",
            world="Skip",
        )
    )

    # No move back within the line: the move back to the line's own release asks, once, and its No ends the run.
    assert "Moving this install back to Minecraft 26.4:" not in output
    assert output.count("Asked:") == 1
    assert "Moving this install from Minecraft 26.4.2 back to Minecraft 26.4.1." in output
    assert "Asked: Move this install back to Minecraft 26.4.1? -> no" in output
    assert "Cancelled. Nothing was changed." in output
    assert tree(computer.prism) == before


def play_the_line_on_26_4_1_without_the_installers_profile(computer: Computer, profiles: dict[str, Any]) -> Path:
    """An install of the line in the Microsoft launcher's own game folder that 26.4.1 has started and saved a world in,
    with the launcher profiles `profiles` in place of the installer's: one the player renamed, or none. Returns the
    game folder."""
    computer.add_microsoft_launcher(profiles)
    game = computer.game("Microsoft")
    (game / "versions" / f"fabric-loader-{LOADER}-{RELEASE}").mkdir(parents=True)
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, ["26.4", "26.4.1"])
    (game / "mods" / FABRIC_API).write_bytes(b"fabric api for the line")
    write_world(game / "saves", "Played On 26.4.1", 5141)
    return game


def test_an_install_a_renamed_profile_starts_on_26_4_1_is_not_kept_on_26_4(bundle: Bundle, computer: Computer):
    # The player renamed the installer's profile, which still starts 26.4.1, and added Distant Horizons.
    game = play_the_line_on_26_4_1_without_the_installers_profile(computer, {f"fabric-loader-{RELEASE}": RENAMED})
    calls = computer.add_fabric_installer()
    add_distant_horizons(game)

    output = upgrade(bundle, computer, launcher="Microsoft")

    # The renamed profile says the install is on 26.4.1, not the JAR, which runs on 26.4 as well: a move back to 26.4,
    # which an unattended run does not make while a world 26.4.1 saved is there.
    assert "Keeping this install" not in output and "Installing for Minecraft" not in output
    assert (
        f"This install is on Minecraft 26.4.1, and an unattended run does not move it back to 26.4 while "
        f"{game / 'saves'} holds worlds a newer Minecraft has saved, which Minecraft 26.4 cannot safely open: "
        "'Played On 26.4.1'."
    ) in output
    assert not calls.exists()
    assert list(computer.microsoft_profiles()) == [f"fabric-loader-{RELEASE}"]
    assert computer.microsoft_profiles()[f"fabric-loader-{RELEASE}"]["name"] == "My RTX"


@pytest.mark.parametrize("vanilla_first", [False, True], ids=["renamed-profile-alone", "vanilla-profile-listed-first"])
def test_an_install_a_renamed_profile_runs_from_a_folder_of_its_own_moves_back_to_26_4_in_that_folder(
    bundle: Bundle, computer: Computer, tmp_path: Path, vanilla_first: bool
):
    # The player renamed the installer's profile for 26.4.1, gave it a game folder of its own and put Distant Horizons
    # in that folder's mods/. The launcher's own folder holds no install, and a world a vanilla 26.4.1 saved. A vanilla
    # profile of the player's may run from that folder too, listed before the renamed one.
    folder = tmp_path / "RTX"
    renamed = RENAMED | {"gameDir": str(folder), "javaArgs": "-Xmx6G"}
    vanilla = {"name": "", "type": "latest-release", "lastVersionId": "latest-release"}
    before: dict[str, Any] = {f"fabric-loader-{RELEASE}": renamed, "vanilla": vanilla}
    if vanilla_first:
        in_folder = {
            "name": "Vanilla in RTX",
            "type": "custom",
            "lastVersionId": "latest-release",
            "gameDir": str(folder),
        }
        before = {"vanilla-in-rtx": in_folder} | before
    computer.add_microsoft_launcher(before)
    calls = computer.add_fabric_installer()
    launchers = computer.game("Microsoft")
    (launchers / "versions" / f"fabric-loader-{LOADER}-{RELEASE}").mkdir(parents=True)
    write_world(launchers / "saves", "Vanilla 26.4.1 World", 5141)
    write_mod_jar(folder / "mods" / INSTALLED_JAR, EARLIER_BUILD, ["26.4", "26.4.1"])
    (folder / "mods" / FABRIC_API).write_bytes(b"fabric api for the line")
    add_distant_horizons(folder)
    write_world(folder / "saves", "My World", DATA_VERSION_26_4)
    worlds = {"launcher": tree(launchers / "saves"), "own": tree(folder / "saves")}

    output = upgrade(bundle, computer, launcher="Microsoft")

    # The move back is said, checked and made for the install in that folder, which holds no world 26.4 cannot safely
    # open: the world in the launcher's own folder is not this install's, so it asks nothing.
    mods = folder / "mods"
    assert keep_line(mods, f"Moving this install back to Minecraft {KEPT}") in output
    assert "Vanilla 26.4.1 World" not in output and "Asked:" not in output
    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(f" client -mcversion {KEPT} -loader {LOADER}")
    # The profile the Fabric installer registered for 26.4 takes that folder, and the renamed one, which is the
    # player's, stays beside it as it is, on 26.4.1, which Distant Horizons 3.4.1 keeps from starting. The run names
    # the renamed profile, the one that starts the mod there, not another one that runs from that folder.
    assert (
        f"Moved the Microsoft launcher profile to Minecraft {KEPT}: 'fabric-loader-{KEPT}' runs from {folder}, the "
        f"game folder of 'My RTX', which is your own profile and stays as it is, on Minecraft {RELEASE}, so it will "
        "not start while Distant Horizons 3.4.1 is in that folder."
    ) in output
    profiles = computer.microsoft_profiles()
    assert sorted(profiles) == sorted([*before, f"fabric-loader-{KEPT}"])
    assert {key: profiles[key] for key in before} == before
    added = profiles[f"fabric-loader-{KEPT}"]
    assert (added["name"], added["lastVersionId"]) == (PROFILE_NAME, f"fabric-loader-{LOADER}-{KEPT}")
    assert added["gameDir"] == str(folder)
    # The mod goes into that folder too, and the launcher's own gets no mods/.
    assert f"Installing mod files to {folder}" in output
    assert names(mods) == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])
    assert read_mod_jar(mods / INSTALLED_JAR)["version"] == bundle.build
    assert names(launchers) == ["launcher_profiles.json", "launcher_profiles.json.bak", "saves", "versions"]

    # The next run finds the install in that folder on 26.4, keeps it there, and changes no profile.
    again = upgrade(bundle, computer, launcher="Microsoft")

    assert keep_line(mods) in again
    assert "Moving this install" not in again and "Moved the Microsoft launcher profile" not in again
    assert f"Installing mod files to {folder}" in again
    assert computer.microsoft_profiles() == profiles
    assert len(calls.read_text(encoding="utf-8-sig").splitlines()) == 1
    assert names(launchers) == ["launcher_profiles.json", "launcher_profiles.json.bak", "saves", "versions"]
    assert {"launcher": tree(launchers / "saves"), "own": tree(folder / "saves")} == worlds


MOVE_BESIDE = r"""
Set-MinecraftVersion -VersionId '26.4'
Set-MinecraftRelease -Release '26.4'
$new = $env:RTX_TEST_NEW -eq 'yes'
Move-MsProfilesOfOtherVersions -SelectedModLoader Fabric -InstallFolder $env:RTX_TEST_FOLDER -NewProfile:$new
"""


@pytest.mark.parametrize("new", [True, False], ids=["registered-by-this-run", "there-before"])
def test_only_a_profile_this_run_registered_takes_the_folder_of_a_profile_the_move_leaves_alone(
    bundle: Bundle, computer: Computer, tmp_path: Path, new: bool
):
    # The renamed profile for 26.4.1 runs the install in a folder of its own, and the run moves the install back to
    # 26.4, whose profile runs from the launcher's own folder.
    folder = tmp_path / "RTX"
    renamed = RENAMED | {"gameDir": str(folder)}
    selected = {"name": PROFILE_NAME, "type": "custom", "lastVersionId": f"fabric-loader-{LOADER}-{KEPT}"}
    path = computer.add_microsoft_launcher({f"fabric-loader-{RELEASE}": renamed, f"fabric-loader-{KEPT}": selected})
    before = path.read_bytes()
    computer.environment |= {"RTX_TEST_FOLDER": str(folder), "RTX_TEST_NEW": "yes" if new else "no"}

    output = passed(run(bundle, computer, code=MOVE_BESIDE))

    if new:
        # The Fabric installer has just registered it, so it runs no install yet.
        assert computer.microsoft_profiles() == {
            f"fabric-loader-{RELEASE}": renamed,
            f"fabric-loader-{KEPT}": selected | {"gameDir": str(folder)},
        }
        assert f"'fabric-loader-{KEPT}' runs from {folder}, the game folder of 'My RTX'" in output
    else:
        # One the selected release had before may run an install of its own where it is, and keeps that folder.
        assert path.read_bytes() == before
        assert "Moved the Microsoft launcher profile" not in output


def test_an_install_whose_profile_the_player_deleted_is_set_up_for_26_4_as_a_new_one(
    bundle: Bundle, computer: Computer
):
    game = play_the_line_on_26_4_1_without_the_installers_profile(computer, {})
    calls = computer.add_fabric_installer()
    add_distant_horizons(game)

    output = upgrade(bundle, computer, launcher="Microsoft")

    # Only the JAR, which runs on 26.4 and 26.4.1, says anything, so the installer does not know which of them the
    # install starts: it says what a new install says, worlds included.
    mods = game / "mods"
    assert keep_line(mods, f"Installing for Minecraft {KEPT}, not {RELEASE}") in output
    assert "Keeping this install" not in output
    assert newer_worlds_line(game / "saves", "Played On 26.4.1") in output
    assert opens_them_line(mods) in output
    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(f" client -mcversion {KEPT} -loader {LOADER}")
    assert list(computer.microsoft_profiles()) == [f"fabric-loader-{KEPT}"]


@pytest.mark.parametrize("profiles", [{f"fabric-loader-{RELEASE}": RENAMED}, {}], ids=["renamed-profile", "no-profile"])
def test_without_the_mod_a_renamed_profile_or_none_has_the_pack_and_the_world_installed_for_26_4_1(
    bundle: Bundle, computer: Computer, profiles: dict[str, Any]
):
    # The renamed profile starts 26.4.1; without it nothing says which release the line's JAR is started on.
    game = play_the_line_on_26_4_1_without_the_installers_profile(computer, profiles)
    write_world(game / "saves", WORLD, 5141)

    output = upgrade(bundle, computer, minecraft="26.3", launcher="Microsoft", mod="Skip", world="Install")

    assert (
        "This game folder holds an install for Minecraft 26.4.1, which only RTX Remix Renderer's steps move, so the "
        "pack and the world are installed for Minecraft 26.4.1."
    ) in output
    # 26.4.1 saved the Showcase World there, which it opens.
    saves = game / "saves"
    assert f"Kept the {WORLD} world already in {saves}. For a fresh copy, rename or delete that folder" in output
    assert "newer Minecraft" not in output


def install_again_after_uninstall(
    bundle: Bundle, computer: Computer, release: str, *, world: bool = True
) -> tuple[str, dict[str, Any]]:
    """Install the line in the Microsoft launcher, unattended, into its game folder as Uninstall left an install on
    `release`: the installer's profile for that release and its version entry stay, with a world that release saved
    unless `world` is false, the mod is gone, and Distant Horizons is in mods/. Returns the output and the profile as
    it was."""
    left = {
        "name": PROFILE_NAME,
        "type": "custom",
        "lastVersionId": f"fabric-loader-{LOADER}-{release}",
        "javaArgs": "-Xmx6G",
    }
    computer.add_microsoft_launcher({f"fabric-loader-{release}": left})
    game = computer.game("Microsoft")
    (game / "versions" / f"fabric-loader-{LOADER}-{release}").mkdir(parents=True)
    if world:
        write_world(game / "saves", "My World", 5141 if release == RELEASE else DATA_VERSION_26_4)
    add_distant_horizons(game)
    result = run(
        bundle,
        computer,
        mode="Install",
        unattended=True,
        minecraft_version=LINE,
        launcher="Microsoft",
        mod_loader="Fabric",
    )
    return passed(result), left


def test_the_profile_an_uninstall_left_on_26_4_1_moves_back_to_26_4_as_an_install_on_it_does(
    bundle: Bundle, computer: Computer
):
    calls = computer.add_fabric_installer()

    output, left = install_again_after_uninstall(bundle, computer, RELEASE)

    # The profile says 26.4.1 ran in that folder and saved a world there, so the run is a move back to 26.4, which an
    # unattended run does not make while that world is there.
    game = computer.game("Microsoft")
    mods = game / "mods"
    assert (
        f"Distant Horizons 3.4.1 starts only on Minecraft 26.4, so Fabric Loader will not start Minecraft 26.4.1 "
        f"with it while it stays in {mods}. The RTX Remix profile in the Microsoft launcher starts Minecraft 26.4.1 "
        f"in this game folder, and an unattended run does not move it back to 26.4 while {game / 'saves'} holds "
        "worlds a newer Minecraft has saved, which Minecraft 26.4 cannot safely open: 'My World'."
    ) in output
    assert "Installing for Minecraft" not in output and "Moved the Microsoft launcher profile" not in output
    assert not calls.exists()
    assert computer.microsoft_profiles() == {f"fabric-loader-{RELEASE}": left}
    assert names(mods) == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])


def test_the_profile_an_uninstall_left_on_26_4_1_with_no_newer_world_moves_back_to_26_4(
    bundle: Bundle, computer: Computer
):
    calls = computer.add_fabric_installer()

    output, left = install_again_after_uninstall(bundle, computer, RELEASE, world=False)

    # Nothing is lost, so the install moves back without a question, and the profile for 26.4 takes over.
    mods = computer.game("Microsoft") / "mods"
    assert keep_line(mods, f"Moving this install back to Minecraft {KEPT}") in output
    assert "Fabric Loader will not start" not in output
    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(f" client -mcversion {KEPT} -loader {LOADER}")
    assert computer.microsoft_profiles() == {
        f"fabric-loader-{KEPT}": left | {"lastVersionId": f"fabric-loader-{LOADER}-{KEPT}"}
    }
    assert names(mods) == sorted([DISTANT_HORIZONS, FABRIC_API, INSTALLED_JAR])


def test_the_profile_an_uninstall_left_on_26_4_sets_the_install_up_for_26_4_again(bundle: Bundle, computer: Computer):
    calls = computer.add_fabric_installer()

    output, left = install_again_after_uninstall(bundle, computer, KEPT)

    # No install was there to keep, so the line is said as for a new install, and the profile for 26.4 serves it.
    assert keep_line(computer.game("Microsoft") / "mods", f"Installing for Minecraft {KEPT}, not {RELEASE}") in output
    assert "Fabric Loader will not start" not in output
    assert not calls.exists()
    assert computer.microsoft_profiles() == {f"fabric-loader-{KEPT}": left}


def keep_in_the_microsoft_launcher(computer: Computer, folder: Path | None = None) -> dict[str, Any]:
    """An install of the line in the Microsoft launcher that Distant Horizons kept on 26.4, as a run of the installer
    leaves it once the player has taken Distant Horizons out: the installer's profile for 26.4, with the memory the
    player gave it, its version entry, and the line's mod, its Fabric API and a world 26.4 saved in the launcher's own
    game folder or in `folder`, which the player gave the profile. Returns the profile."""
    profile = {
        "name": PROFILE_NAME,
        "type": "custom",
        "lastVersionId": f"fabric-loader-{LOADER}-{KEPT}",
        "javaArgs": "-Xmx6G -XX:+UseG1GC",
    } | ({"gameDir": str(folder)} if folder else {})
    computer.add_microsoft_launcher({f"fabric-loader-{KEPT}": profile})
    (computer.game("Microsoft") / "versions" / f"fabric-loader-{LOADER}-{KEPT}").mkdir(parents=True)
    game = folder or computer.game("Microsoft")
    write_mod_jar(game / "mods" / INSTALLED_JAR, EARLIER_BUILD, ["26.4", "26.4.1"])
    (game / "mods" / FABRIC_API).write_bytes(b"fabric api for the line")
    write_world(game / "saves", "My World", DATA_VERSION_26_4)
    return profile


@pytest.mark.parametrize("own_folder", [False, True], ids=["launchers-folder", "folder-of-its-own"])
def test_an_install_kept_on_26_4_moves_to_26_3_with_its_profile(
    bundle: Bundle, computer: Computer, tmp_path: Path, own_folder: bool
):
    folder = tmp_path / "RTX" if own_folder else None
    profile = keep_in_the_microsoft_launcher(computer, folder)
    calls = computer.add_fabric_installer()
    game = folder or computer.game("Microsoft")

    output = upgrade(bundle, computer, minecraft="26.3", launcher="Microsoft")

    # The move back is said for the install where its profile runs it, and the Fabric installer sets 26.3 up.
    assert "Moving this install from Minecraft 26.4 back to Minecraft 26.3." in output
    assert f"Saved by a newer Minecraft, in {game / 'saves'}: 'My World'." in output
    [call] = calls.read_text(encoding="utf-8-sig").splitlines()
    assert call.endswith(f" client -mcversion 26.3 -loader {LOADER}")
    # The profile for 26.4 is the installer's, and gives way: one profile is left, with what the player gave it.
    where = f" and runs from its game folder, {folder}" if folder else ""
    assert (
        f"Moved the Microsoft launcher profile to Minecraft 26.3: 'fabric-loader-26.3' takes over from "
        f"fabric-loader-{KEPT}{where}."
    ) in output
    assert computer.microsoft_profiles() == {
        "fabric-loader-26.3": profile | {"lastVersionId": f"fabric-loader-{LOADER}-26.3"}
    }
    # The mod for 26.3 and its Fabric API take the line's place in that folder.
    assert names(game / "mods") == sorted([bundle.fabric_api("26.3"), INSTALLED_JAR])
    assert read_mod_jar(game / "mods" / INSTALLED_JAR)["depends"]["minecraft"] == bundle.dependency("26.3")
    if folder:
        launchers = computer.game("Microsoft")
        assert names(launchers) == ["launcher_profiles.json", "launcher_profiles.json.bak", "versions"]


def test_uninstall_named_for_26_3_finds_an_install_kept_on_26_4_in_a_folder_of_its_own(
    bundle: Bundle, computer: Computer, tmp_path: Path
):
    folder = tmp_path / "RTX"
    keep_in_the_microsoft_launcher(computer, folder)

    result = run_script(
        bundle,
        computer,
        mode="Uninstall",
        unattended=True,
        acknowledge_data_loss=True,
        launcher="Microsoft",
        minecraft_version="26.3",
        mod_loader="Fabric",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert f"({folder})" in result.stdout
    assert "Uninstall complete." in result.stdout
    assert names(folder / "mods") == []


DETECTED = r"""
Set-MinecraftVersion -VersionId '26.4'
Write-DetectedStateBlock -State (Get-DetectedState)
"""


def test_the_detected_state_finds_the_loader_of_an_install_kept_on_26_4(bundle: Bundle, computer: Computer):
    keep_in_the_microsoft_launcher(computer)

    output = passed(run(bundle, computer, code=DETECTED, prism_data_dir=None))

    shown = [" ".join(line.split()) for line in output.splitlines()]
    # The version entry and the profile for 26.4 start the install, not those for 26.4.1, which the line installs.
    assert "Loaders: Microsoft: Fabric" in shown
    build = f"{EARLIER_BUILD} for Minecraft 26.4 and 26.4.1"
    assert f"Mod installed: Microsoft [Fabric] : {INSTALLED_JAR} ({build}) [differs]" in shown


# --- Which mods pin Minecraft -----------------------------------------------------------------------------------------

PINNING = r"""
foreach ($mod in Get-MinecraftPinningMods -McDir $env:RTX_TEST_GAME) {
    Write-Host "Pins: $($mod.File) = $($mod.Name) | $($mod.Releases -join ',')"
}
"""


def test_a_mod_pins_minecraft_when_it_names_exact_releases_alone(bundle: Bundle, computer: Computer, tmp_path: Path):
    game = tmp_path / "game"
    mods = game / "mods"
    cases: dict[str, Any] = {
        "list.jar": mod_metadata(["26.4"]),
        "string.jar": mod_metadata("26.4"),
        "equals.jar": mod_metadata("=26.4"),
        "spaced.jar": mod_metadata(" 26.4.1 "),
        "several.jar": mod_metadata(["26.4", "=26.4.1"]),
        "candidate.jar": mod_metadata("26.4-rc.1"),
        "at-least.jar": mod_metadata(">=26.4"),
        "below.jar": mod_metadata("<26.5"),
        "tilde.jar": mod_metadata("~26.4"),
        "caret.jar": mod_metadata("^26.4"),
        "x-range.jar": mod_metadata("26.4.x"),
        "any.jar": mod_metadata("*"),
        "conjunction.jar": mod_metadata(">=26.4 <26.5"),
        "exact-and-range.jar": mod_metadata(["26.4", ">=26.4.1"]),
        "empty.jar": mod_metadata([]),
        "number.jar": mod_metadata([26.4]),
    }
    for name, metadata in cases.items():
        write_fabric_mod(mods / name, metadata)
    no_minecraft = mod_metadata("26.4")
    del no_minecraft["depends"]["minecraft"]
    write_fabric_mod(mods / "no-minecraft.jar", no_minecraft)
    write_fabric_mod(mods / "id-only.jar", mod_metadata("26.4", mod_id="idonly", name=None))
    write_fabric_mod(mods / "no-metadata.jar", None)
    write_fabric_mod(mods / "broken.jar", "{ not json")
    (mods / "not-a-zip.jar").write_bytes(b"not a JAR")
    # Fabric Loader reads neither subfolders nor disabled JARs, and the mod's own JAR is not another mod.
    write_fabric_mod(mods / "26.4" / "nested.jar", mod_metadata("26.4"))
    write_fabric_mod(mods / "disabled.jar.disabled", mod_metadata("26.4"))
    write_mod_jar(mods / INSTALLED_JAR, EARLIER_BUILD, KEPT)
    computer.environment["RTX_TEST_GAME"] = str(game)

    output = passed(run(bundle, computer, code=PINNING))

    pins = [line.removeprefix("Pins: ") for line in output.splitlines() if line.startswith("Pins:")]
    found = dict(pin.split(" = ", 1) for pin in pins)
    assert found == {
        "candidate.jar": "Example Mod 1.0 | 26.4-rc.1",
        "equals.jar": "Example Mod 1.0 | 26.4",
        "id-only.jar": "idonly 1.0 | 26.4",
        "list.jar": "Example Mod 1.0 | 26.4",
        "several.jar": "Example Mod 1.0 | 26.4,26.4.1",
        "spaced.jar": "Example Mod 1.0 | 26.4.1",
        "string.jar": "Example Mod 1.0 | 26.4",
    }
