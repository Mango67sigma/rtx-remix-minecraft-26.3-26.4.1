# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""World fixtures and more than one Minecraft version.

A fixture under tools/assets/worlds is shared by every version. A launch copies it into the selected version's own
instance and the game opens that copy, so launching one version never changes the world another version stages. The
one command that writes a save back, `world update`, takes it from the selected version's instance, and a world a
later Minecraft has saved no longer opens in an earlier one, so the command says which versions the fixture is lost
to.

A fixture written back that way is in the save layout of Minecraft 26.3 and 26.4, which keeps each dimension's
entities under dimensions/ where a save in the 1.21.1 layout keeps the overworld's in entities/ at its root. Stripping
saved entities from the staged copy removes the overworld's in either layout."""

import json
from pathlib import Path

import pytest

from rtx_tools import cli, client
from rtx_tools.benchmark import runner, util

from .target import fork_registry, registry_for

VERSIONS = fork_registry().available_versions
DEFAULT = fork_registry().default_version
LATER = "26.4"


def write_fixture(assets: Path, name: str = "DemoWorld") -> Path:
    fixture = assets / "worlds" / name
    (fixture / "world").mkdir(parents=True)
    (fixture / "world" / "level.dat").write_text("as published", encoding="utf-8")
    (fixture / "cameras").mkdir()
    (fixture / "cameras" / "simple.json").write_text("{}", encoding="utf-8")
    return fixture


def instance(data_dir: Path, version: str) -> Path:
    name = "rtx-remix-dev" if version == DEFAULT else f"rtx-remix-dev-mc{version}"
    return data_dir / "instances" / name / ".minecraft"


def test_26_4_is_later_than_the_default_version_and_nothing_is_earlier_than_the_default():
    assert registry_for(LATER).minecraft_data_version > registry_for(DEFAULT).minecraft_data_version
    # The default version is the earliest one the fork builds, so the default workflow never loses a fixture.
    for version in fork_registry().built_versions:
        assert registry_for(version).minecraft_data_version >= registry_for(DEFAULT).minecraft_data_version


@pytest.mark.parametrize("version", VERSIONS)
def test_the_earlier_built_versions_are_those_with_a_lower_data_version(monkeypatch, version):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
    selected = registry_for(version)

    earlier = runner.built_versions_before_target()

    assert version not in earlier
    assert earlier == [
        other
        for other in selected.built_versions
        if registry_for(other).minecraft_data_version < selected.minecraft_data_version
    ]
    if version == DEFAULT:
        assert earlier == []
    if version == LATER:
        assert DEFAULT in earlier


def test_each_version_stages_its_own_copy_and_the_fixture_stays_as_published(
    portable_prism_data, tmp_path, monkeypatch
):
    assets = tmp_path / "assets"
    fixture = write_fixture(assets)
    monkeypatch.setattr(util, "ASSETS_DIR", assets)
    selection = runner.BenchmarkSelection(
        world="DemoWorld",
        camera="simple",
        world_dir=fixture,
        world_path=fixture / "world",
        cameras_dir=fixture / "cameras",
        camera_path=fixture / "cameras" / "simple.json",
    )

    for version in (DEFAULT, LATER):
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        client.active()
        runner.install_fixtures({"render": {}}, selection)
        # What the game does to the copy it opens.
        staged = instance(portable_prism_data, version) / "saves" / "rtx-benchmark" / "level.dat"
        assert staged.read_text(encoding="utf-8") == "as published"
        staged.write_text(f"saved by Minecraft {version}", encoding="utf-8")

    assert (fixture / "world" / "level.dat").read_text(encoding="utf-8") == "as published"
    for version in (DEFAULT, LATER):
        game_dir = instance(portable_prism_data, version)
        save = game_dir / "saves" / "rtx-benchmark" / "level.dat"
        assert save.read_text(encoding="utf-8") == f"saved by Minecraft {version}"
        assert (game_dir / "camera-paths" / "DemoWorld" / "simple.json").is_file()
        stamp = (game_dir / "options.txt").read_text(encoding="utf-8").splitlines()[0]
        assert stamp == f"version:{registry_for(version).minecraft_data_version}"


@pytest.fixture
def played(portable_prism_data: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A fixture, and the save each version's instance holds after its game played it. Returns the fixture."""
    assets = tmp_path / "assets"
    fixture = write_fixture(assets)
    monkeypatch.setattr(util, "ASSETS_DIR", assets)
    for version in (DEFAULT, LATER):
        save = instance(portable_prism_data, version) / "saves" / "rtx-benchmark"
        save.mkdir(parents=True)
        (save / "level.dat").write_text(f"saved by Minecraft {version}", encoding="utf-8")
    return fixture


def test_world_update_from_the_default_version_says_nothing_more(played, monkeypatch, capsys):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)

    assert cli.main(["world", "update", "DemoWorld"]) == 0

    assert (played / "world" / "level.dat").read_text(encoding="utf-8") == f"saved by Minecraft {DEFAULT}"
    assert capsys.readouterr().out.splitlines() == [f"Updated world: {played}"]


def test_world_update_from_a_later_version_takes_its_instances_save_and_names_who_loses_the_fixture(
    played, monkeypatch, capsys
):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)

    assert cli.main(["world", "update", "DemoWorld", "--minecraft-version", LATER]) == 0

    assert (played / "world" / "level.dat").read_text(encoding="utf-8") == f"saved by Minecraft {LATER}"
    updated, note = capsys.readouterr().out.splitlines()
    assert updated == f"Updated world: {played}"
    # The instance runs the release the version builds against; the version is selected by its key.
    release = registry_for(LATER).minecraft_version
    assert note == (
        f"The save came from the Minecraft {release} instance. A world that Minecraft {release} has saved no longer "
        f"opens in Minecraft {DEFAULT}, so launch this fixture with --minecraft-version {LATER}."
    )


def test_world_update_from_a_named_save_says_nothing_about_versions(played, tmp_path, monkeypatch, capsys):
    source = tmp_path / "elsewhere"
    source.mkdir()
    (source / "level.dat").write_text("from elsewhere", encoding="utf-8")

    assert cli.main(["world", "update", "DemoWorld", "--source", str(source), "--minecraft-version", LATER]) == 0

    assert (played / "world" / "level.dat").read_text(encoding="utf-8") == "from elsewhere"
    assert capsys.readouterr().out.splitlines() == [f"Updated world: {played}"]


def test_the_fixture_a_trigger_names_is_the_shared_one_for_every_version(portable_prism_data, tmp_path, monkeypatch):
    # Camera paths and shot sets hold poses, not world data, so recordings go to the one fixture whichever version
    # recorded them.
    assets = tmp_path / "assets"
    fixture = write_fixture(assets)
    monkeypatch.setattr(util, "ASSETS_DIR", assets)
    selection = runner.BenchmarkSelection(
        world="DemoWorld",
        camera="simple",
        world_dir=fixture,
        world_path=fixture / "world",
        cameras_dir=fixture / "cameras",
        camera_path=fixture / "cameras" / "simple.json",
    )
    triggers = {}
    for version in (DEFAULT, LATER):
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        client.active()
        runner.write_auto_trigger({}, selection, exit_on_complete=False, mode="play")
        trigger = instance(portable_prism_data, version) / "benchmark" / "auto_benchmark.json"
        triggers[version] = json.loads(trigger.read_text(encoding="utf-8"))

    assert triggers[DEFAULT] == triggers[LATER]
    assert triggers[LATER]["cameraCanonicalDirectory"] == str(fixture / "cameras")
    assert triggers[LATER]["shotSetDirectory"] == str(assets / "shots")


# Where a save keeps each dimension's entities, in the layout of 1.21.1 and in the one 26.3 and 26.4 move it to when
# they open it.
ENTITY_FOLDERS = {
    "1.21.1": {"overworld": "entities", "the_nether": "DIM-1/entities", "the_end": "DIM1/entities"},
    "26.3 and 26.4": {
        "overworld": "dimensions/minecraft/overworld/entities",
        "the_nether": "dimensions/minecraft/the_nether/entities",
        "the_end": "dimensions/minecraft/the_end/entities",
    },
}


def stage_entities(data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, layout: str, config: dict) -> Path:
    """Stage, with `config`, a fixture whose save holds an entity region in each dimension's folder of `layout`, into
    the default version's instance. Returns the staged copy."""
    assets = tmp_path / "assets"
    fixture = write_fixture(assets)
    for folder in ENTITY_FOLDERS[layout].values():
        (fixture / "world" / folder).mkdir(parents=True)
        (fixture / "world" / folder / "r.0.0.mca").write_bytes(b"entity region")
    monkeypatch.setattr(util, "ASSETS_DIR", assets)
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)
    client.active()
    selection = runner.BenchmarkSelection(
        world="DemoWorld",
        camera="simple",
        world_dir=fixture,
        world_path=fixture / "world",
        cameras_dir=fixture / "cameras",
        camera_path=fixture / "cameras" / "simple.json",
    )
    runner.install_fixtures(config, selection)
    return instance(data_dir, DEFAULT) / "saves" / "rtx-benchmark"


@pytest.mark.parametrize("layout", ENTITY_FOLDERS)
def test_stripping_entities_removes_the_overworlds_from_the_staged_copy_in_either_save_layout(
    portable_prism_data, tmp_path, monkeypatch, layout
):
    folders = ENTITY_FOLDERS[layout]
    config = {"render": {}, "worldSanitizer": {"stripEntitiesOnStage": True}}

    staged = stage_entities(portable_prism_data, tmp_path, monkeypatch, layout, config)

    assert not (staged / folders["overworld"]).exists()
    # As in a save in the 1.21.1 layout, the other dimensions keep theirs.
    assert (staged / folders["the_nether"] / "r.0.0.mca").is_file()
    assert (staged / folders["the_end"] / "r.0.0.mca").is_file()
    fixture = tmp_path / "assets" / "worlds" / "DemoWorld" / "world"
    assert all((fixture / folder / "r.0.0.mca").is_file() for folder in folders.values())
    report = instance(portable_prism_data, DEFAULT) / "benchmark" / "world-sanitize.json"
    actions = json.loads(report.read_text(encoding="utf-8"))["actions"]
    assert [(action["action"], Path(action["path"])) for action in actions] == [
        ("stripEntities", staged / folders["overworld"])
    ]


@pytest.mark.parametrize("layout", ENTITY_FOLDERS)
def test_without_the_switch_the_staged_copy_keeps_its_entities(portable_prism_data, tmp_path, monkeypatch, layout):
    staged = stage_entities(portable_prism_data, tmp_path, monkeypatch, layout, {"render": {}})

    assert all((staged / folder / "r.0.0.mca").is_file() for folder in ENTITY_FOLDERS[layout].values())
