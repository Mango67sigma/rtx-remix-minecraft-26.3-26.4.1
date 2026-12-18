# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""options.txt as the tools write it into the 26.4 instance: the layout 26.3 has, stamped with the data version of the
release the version launches, the hotfix 26.4.1. test_options_26_3.py holds what the layout is; this holds what differs
for 26.4 and that the rest does not."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest
from conftest import FakeLauncher

from rtx_tools.benchmark import runner

from .target import FORK_TARGET, registry_for
from .test_options_26_3 import options_value

TARGET = "26.4"
DATA_VERSION = registry_for(TARGET).minecraft_data_version
EARLIER_DATA_VERSION = registry_for(FORK_TARGET).minecraft_data_version


@pytest.fixture(autouse=True)
def target_26_4(fork_target: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select 26.4 as --minecraft-version 26.4 does, after the fork's default target."""
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", TARGET)
    return TARGET


@pytest.mark.usefixtures("target_26_4")
class WriteOptionsTests(unittest.TestCase):
    def setUp(self):
        self.run_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(runner.util, "RUN_DIR", self.run_dir))
        self.options_path = self.run_dir / "options.txt"

    def written(self, config: dict | None = None, **kwargs) -> str:
        runner.write_options({"render": {}} if config is None else config, **kwargs)
        return self.options_path.read_text(encoding="utf-8")

    def test_a_new_file_is_stamped_with_26_4_1s_data_version(self):
        options = self.written()

        # world_version in 26.4.1's version.json, which the game stamps into the options.txt it saves.
        self.assertEqual((EARLIER_DATA_VERSION, DATA_VERSION), (5023, 5141))
        self.assertEqual(options.splitlines()[0], "version:5141")

    def test_a_file_26_4_stamped_before_the_hotfix_is_restamped_for_26_4_1(self):
        # The instance the tools made for 26.4 moves to 26.4.1 and keeps its options.
        self.options_path.write_text(
            'version:5136\ngraphicsPreset:"custom"\nkey_key.jump:key.keyboard.space\n', encoding="utf-8"
        )

        options = self.written()

        self.assertEqual(options.splitlines()[0], "version:5141")
        self.assertEqual(options.count("version:"), 1)
        self.assertEqual(options_value(options, "key_key.jump"), "key.keyboard.space")

    def test_the_layout_is_the_one_26_3_has(self):
        self.assertTrue(runner.options_split_graphics())
        options = self.written({"render": {"graphicsMode": 0, "overrideWidth": 1920, "overrideHeight": 1080}})

        self.assertEqual(options_value(options, "graphicsPreset"), '"fast"')
        self.assertIsNone(options_value(options, "graphicsMode"))
        self.assertIsNone(options_value(options, "hideBundleTutorial"))
        self.assertIsNone(options_value(options, "fullscreenResolution"))
        # The options 26.4's data fixer still derives from an old graphicsMode: the same four as 26.3's. improvedFog,
        # which 26.4 added to its presets, is not one of them and keeps the game's default.
        self.assertEqual(
            {
                key: options_value(options, key)
                for key in ("cutoutLeaves", "weatherRadius", "vignette", "improvedTransparency")
            },
            {"cutoutLeaves": "false", "weatherRadius": "5", "vignette": "false", "improvedTransparency": "false"},
        )
        self.assertIsNone(options_value(options, "improvedFog"))

    def test_a_pinned_display_writes_the_json_video_mode(self):
        options = self.written({"render": {"overrideWidth": 1920, "overrideHeight": 1080}}, pin_display=True)

        self.assertEqual(
            options_value(options, "fullscreenResolution"),
            '{"width":1920,"height":1080,"red_bits":8,"green_bits":8,"blue_bits":8,"refresh_rate":60.0}',
        )

    def test_a_file_the_earlier_game_stamped_is_restamped_and_keeps_its_other_lines(self):
        # An options.txt copied over from the 26.3 instance. 26.4's fixers would run over it otherwise.
        self.options_path.write_text(
            f'version:{EARLIER_DATA_VERSION}\ngraphicsPreset:"custom"\nkey_key.jump:key.keyboard.space\n',
            encoding="utf-8",
        )

        options = self.written()

        self.assertEqual(options.splitlines()[0], f"version:{DATA_VERSION}")
        self.assertEqual(options.count("version:"), 1)
        self.assertEqual(options_value(options, "graphicsPreset"), '"fancy"')
        self.assertEqual(options_value(options, "key_key.jump"), "key.keyboard.space")

    def test_a_data_version_26_4_1_or_a_later_game_wrote_is_left_alone(self):
        for version in (str(DATA_VERSION), str(DATA_VERSION + 1)):
            with self.subTest(version=version):
                self.options_path.write_text(f'version:{version}\ngraphicsPreset:"custom"\n', encoding="utf-8")

                options = self.written()

                self.assertEqual(options.splitlines()[0], f"version:{version}")

    def test_no_fabric_pack_is_listed(self):
        # As for 26.3: Fabric API 26.x loads the mod's resources as a hidden pack of its own.
        options = self.written(resource_pack_files=["rtx-remix-art"])

        self.assertEqual(options_value(options, "resourcePacks"), '["vanilla","file/rtx-remix-art"]')
        self.assertIsNone(options_value(options, "incompatibleResourcePacks"))


def test_each_versions_options_carry_its_own_stamp_side_by_side(tmp_path, monkeypatch):
    # Two instances, two games: the stamp written into one never follows the other's catalog entry.
    for version in (FORK_TARGET, TARGET, FORK_TARGET):
        game_dir = tmp_path / version
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        with patch.object(runner.util, "RUN_DIR", game_dir):
            runner.write_options({"render": {}})

    stamps = {
        version: (tmp_path / version / "options.txt").read_text(encoding="utf-8").splitlines()[0]
        for version in (FORK_TARGET, TARGET)
    }
    assert stamps == {FORK_TARGET: "version:5023", TARGET: "version:5141"}


def test_a_main_menu_launch_of_26_4_stages_and_stamps_for_26_4_and_says_so(
    tmp_path, fake_launcher: FakeLauncher, capsys
):
    # The whole launch up to the game's start, through the real staging, with an art pack published for 1.21.1.
    pack = tmp_path / "art"
    pack.mkdir()
    (pack / "pack.mcmeta").write_text(json.dumps({"pack": {"pack_format": 34, "description": "PBR"}}), encoding="utf-8")
    run_dir = tmp_path / "rtx-remix-dev-mc26.4" / ".minecraft"
    config = {
        "render": {"overrideWidth": 1920, "overrideHeight": 1080},
        "resourcePack": {"mode": "local", "localPath": str(pack), "stageName": "rtx-remix-art"},
    }

    with (
        patch.object(runner.util, "RUN_DIR", run_dir),
        patch.object(runner, "load_config", return_value=config),
        patch.object(runner, "ensure_no_live_client"),
        patch.object(runner, "host_arch", return_value="win64"),
        patch.object(runner, "fetch_sdk", return_value=tmp_path / "d3d9.dll"),
        patch.object(runner, "gradle_env", return_value={}),
        patch.object(runner, "park_stale_runtime_state"),
    ):
        runner.launch_client_main_menu(sdk_variant="release", quiet=True)

    assert fake_launcher.prepared == [("win64", True)]
    assert len(fake_launcher.requests) == 1
    options = (run_dir / "options.txt").read_text(encoding="utf-8")
    assert options.splitlines()[0] == "version:5141"
    assert options_value(options, "resourcePacks") == '["vanilla","file/rtx-remix-art"]'
    staged = json.loads((run_dir / "resourcepacks" / "rtx-remix-art" / "pack.mcmeta").read_text(encoding="utf-8"))
    assert staged == {"pack": {"description": "PBR", "min_format": 104, "max_format": 104}}
    assert "Launching Minecraft 26.4.1 (main menu): sdk=release/win64" in capsys.readouterr().out
