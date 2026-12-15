# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The art pack as the tools stage it into the 26.4 instance: its pack.mcmeta declares 26.4's resource pack format,
104, where the copy in the 26.3 instance declares 97. Minecraft 26.4 finds a pack whose range ends at 97 too old and
drops it from options.txt, and 26.3 finds one that starts at 104 too new, so each instance holds its own staged copy
of the one published pack. test_art_pack_26_3.py holds how a pack.mcmeta is amended."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from rtx_tools.benchmark import runner

from .target import FORK_TARGET, registry_for
from .test_art_pack_26_3 import LEGACY_METADATA, folder_metadata, write_folder_pack

TARGET = "26.4"


@pytest.fixture(autouse=True)
def target_26_4(fork_target: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select 26.4 as --minecraft-version 26.4 does, after the fork's default target."""
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", TARGET)
    return TARGET


def stage(game_dir: Path, source: Path) -> Path:
    art = runner.ResourcePackSource(name="rtx-remix-art", file_name="rtx-remix-art", source_path=source)
    with patch.object(runner.util, "RUN_DIR", game_dir):
        assert runner.stage_resource_packs({}, None, game_dir, art) == ["rtx-remix-art"]
    return game_dir / "resourcepacks" / "rtx-remix-art"


def test_the_format_is_the_catalogs_for_26_4():
    assert registry_for(TARGET).resource_pack_format == 104
    assert runner.target_resource_pack_format() == 104


def test_the_staged_copy_declares_26_4s_format_and_the_source_keeps_its_own(tmp_path):
    source = write_folder_pack(tmp_path / "source" / "texture_0.61.0")
    published = (source / "pack.mcmeta").read_bytes()

    staged = stage(tmp_path / "game", source)

    assert folder_metadata(staged) == {"pack": {"description": "PBR Test Pack", "min_format": 104, "max_format": 104}}
    assert (source / "pack.mcmeta").read_bytes() == published
    assert json.loads(published) == LEGACY_METADATA


def test_each_instance_holds_a_copy_that_declares_its_own_games_format(tmp_path, monkeypatch):
    source = write_folder_pack(tmp_path / "source" / "texture_0.61.0")
    instances = {FORK_TARGET: tmp_path / "rtx-remix-dev", TARGET: tmp_path / "rtx-remix-dev-mc26.4"}

    # Staging for one version, then the other, then the first again, as alternating launches do.
    for version in (FORK_TARGET, TARGET, FORK_TARGET):
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        stage(instances[version], source)

    declared = {
        version: folder_metadata(game_dir / "resourcepacks" / "rtx-remix-art")["pack"]
        for version, game_dir in instances.items()
    }
    assert declared == {
        FORK_TARGET: {"description": "PBR Test Pack", "min_format": 97, "max_format": 97},
        TARGET: {"description": "PBR Test Pack", "min_format": 104, "max_format": 104},
    }


def test_a_copy_staged_for_26_3_in_the_same_folder_is_replaced_by_one_for_26_4(tmp_path, monkeypatch):
    # Not what the tools do, since each version has its own instance, but what a restage must still get right.
    source = write_folder_pack(tmp_path / "source" / "texture_0.61.0")
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", FORK_TARGET)
    stage(tmp_path / "game", source)
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", TARGET)

    staged = stage(tmp_path / "game", source)

    assert folder_metadata(staged)["pack"] == {"description": "PBR Test Pack", "min_format": 104, "max_format": 104}
