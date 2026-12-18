# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""A benchmark of the 26.4 target, selected with --minecraft-version 26.4: the Gradle tasks it builds with, the
Minecraft version its result records, and what the commands that read results make of two versions in one results
folder. A run of one version is never evidence for the other, and comparing one with the other says so. The version is
the release line of Minecraft 26.4 and launches the hotfix it builds against, so a result records exactly that
release, 26.4.1, and a run of 26.4 from before the hotfix is evidence for neither."""

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from rtx_tools import cli, loader_registry, target_status
from rtx_tools.benchmark import runner, util

from .target import FORK_TARGET, catalog_building

TARGET = "26.4"
# The Minecraft release a run of the target launches and records.
RELEASE = "26.4.1"
CAMERA_PATH = {
    "version": 1,
    "interpolation": "catmull-rom",
    "waypoints": [
        {"timeMs": 0, "x": 0.0, "y": 64.0, "z": 0.0, "yaw": 0.0, "pitch": 0.0},
        {"timeMs": 1000, "x": 8.0, "y": 64.0, "z": 0.0, "yaw": 0.0, "pitch": 0.0},
    ],
}


@pytest.fixture(autouse=True)
def target_26_4(fork_target: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select 26.4 as --minecraft-version 26.4 does, after the fork's default target."""
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", TARGET)
    return TARGET


def test_the_run_plan_builds_and_records_the_26_4_target(tmp_path):
    bench = tmp_path / "benchmark"
    world = bench / "worlds" / "DemoWorld"
    (world / "world").mkdir(parents=True)
    (world / "world" / "level.dat").write_text("world", encoding="utf-8")
    (world / "cameras").mkdir()
    (world / "cameras" / "simple.json").write_text(json.dumps(CAMERA_PATH), encoding="utf-8")
    (bench / "config.json").write_text('{"world": {"name": "DemoWorld", "camera": "simple"}}', encoding="utf-8")
    args = SimpleNamespace(
        world=None,
        camera=None,
        ci=False,
        runs=0,
        strip_entities=False,
        sdk_variant="release",
        no_build=False,
        dry_run=True,
    )

    with (
        patch.object(runner.util, "BENCHMARK_DIR", bench),
        patch.object(runner.util, "ASSETS_DIR", bench),
        patch.object(runner.util, "SHARED_CONFIG_PATH", bench / "config.json"),
        patch.object(runner.util, "PROJECT_DIR", tmp_path / "project"),
        patch.object(runner, "host_arch", return_value="win64"),
    ):
        plan = runner.benchmark_run_plan(args)

    assert plan["minecraftVersion"] == RELEASE
    assert plan["modLoader"] == "fabric"
    assert plan["build"]["task"] == ":versions:26.4:fabric:package"
    assert plan["build"]["args"] == [
        ":versions:26.4:fabric:package",
        "-x",
        ":versions:26.4:fabric:test",
        "-PmcVersion=26.4",
        "-Ploader=fabric",
        "-Parch=win64",
        "--quiet",
    ]


@pytest.mark.parametrize(
    ("packaged", "task"), [(True, ":versions:26.4:fabric:package"), (False, ":versions:26.4:fabric:build")]
)
def test_the_benchmark_build_runs_the_26_4_modules_tasks(tmp_path, monkeypatch, packaged, task):
    monkeypatch.setattr(util, "PROJECT_DIR", tmp_path)
    run = Mock(return_value=subprocess.CompletedProcess(args=[], returncode=0))
    monkeypatch.setattr(util, "run", run)

    runner.run_gradle_build("win64", ci=False, mod_loader="fabric", packaged=packaged)

    assert run.call_args.args[0] == [
        str(tmp_path / "gradlew.bat"),
        task,
        "-x",
        ":versions:26.4:fabric:test",
        "-PmcVersion=26.4",
        "-Ploader=fabric",
        "-Parch=win64",
        "--console=plain",
        "--quiet",
    ]


def test_the_result_records_the_version_it_measured(tmp_path, fake_launcher, monkeypatch):
    # config_for_run stamps the selected target into the configuration the manifest keeps.
    config = runner.config_for_run({"modLoader": "fabric"}, ci=False)

    manifest = runner.write_manifest(
        tmp_path,
        run_id="20261215_120000",
        started=runner.dt.datetime(2026, 12, 15, 12, 0, tzinfo=runner.dt.UTC),
        git={},
        machine_info={},
        sdk={},
        config=config,
        summary={},
        notes="",
        tags=[],
        source={"type": "local"},
    )

    assert manifest["config"]["minecraftVersion"] == RELEASE
    assert manifest["config"]["modLoader"] == "fabric"
    assert json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["config"]["minecraftVersion"] == RELEASE
    assert cli.minecraft_version_of(manifest) == RELEASE
    # The same call for the default version records that one: the stamp follows the selection, not a constant.
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", FORK_TARGET)
    assert runner.config_for_run({"modLoader": "fabric"}, ci=False)["minecraftVersion"] == FORK_TARGET


def run_of(version: str | None, run_id: str = "run") -> dict:
    config = {} if version is None else {"minecraftVersion": version, "modLoader": "fabric"}
    return {"id": run_id, "launcher": "prism", "config": config, "summary": {"avgFps": 60.0, "avgMs": 16.67}, "git": {}}


def test_comparing_runs_of_two_minecraft_versions_says_so():
    assert (
        cli.minecraft_mismatch(run_of(FORK_TARGET), run_of(RELEASE)) == "A measured Minecraft 26.3, B Minecraft 26.4.1"
    )
    assert cli.minecraft_mismatch(run_of(RELEASE), run_of(RELEASE)) is None
    # A run from before the line moved to its hotfix measured another game.
    assert cli.minecraft_mismatch(run_of("26.4"), run_of(RELEASE)) == "A measured Minecraft 26.4, B Minecraft 26.4.1"
    # A manifest from before the tools recorded the version measured one nobody can name now.
    assert cli.minecraft_mismatch(run_of(None), run_of(RELEASE)) is None
    assert cli.minecraft_mismatch(run_of(None), run_of(None)) is None


def test_compare_warns_about_two_minecraft_versions_before_the_table(monkeypatch, capsys):
    runs = {"a": run_of(FORK_TARGET, "a"), "b": run_of(RELEASE, "b")}
    monkeypatch.setattr(cli, "resolve_run", runs.__getitem__)
    monkeypatch.setattr(cli.catalog, "write_dashboard", Mock())

    assert cli.cmd_compare(SimpleNamespace(a="a", b="b")) == 0

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "WARNING: A measured Minecraft 26.3, B Minecraft 26.4.1"
    assert "Avg FPS" in lines[1]


def test_list_names_the_version_each_run_measured(monkeypatch, capsys):
    runs = [run_of(FORK_TARGET, "20261215_100000"), run_of(RELEASE, "20261215_110000"), run_of(None, "20261101_090000")]
    monkeypatch.setattr(cli.catalog, "write_dashboard", lambda: {"runs": runs})

    assert cli.cmd_list(SimpleNamespace(limit=0)) == 0

    listed = {line.split()[0]: line for line in capsys.readouterr().out.splitlines()}
    assert listed["20261215_100000"].endswith("  Minecraft 26.3")
    assert listed["20261215_110000"].endswith("  Minecraft 26.4.1")
    assert "Minecraft" not in listed["20261101_090000"]


def test_the_dashboard_shows_the_version_and_loader_of_a_run():
    from rtx_tools.benchmark.dashboard import DASHBOARD_HTML

    assert "function minecraftLine(run)" in DASHBOARD_HTML
    assert "config.minecraftVersion" in DASHBOARD_HTML
    assert "${minecraftLine(run)}" in DASHBOARD_HTML


def write_result(project: Path, run_id: str, version: str, commit: str) -> None:
    manifest = {
        "id": run_id,
        "git": {"commit": commit, "dirty": False},
        "config": {"minecraftVersion": version, "modLoader": "fabric", "world": "RTXDemo", "camera": "benchmark"},
        "outcome": {"status": "passed"},
    }
    path = project / "tools" / "results" / run_id / "manifest.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(manifest), encoding="utf-8")


def test_a_run_is_live_evidence_only_for_the_version_it_measured(tmp_path):
    write_result(tmp_path, "20261215_100000", FORK_TARGET, "abc")
    write_result(tmp_path, "20261215_110000", RELEASE, "abc")
    # A later run of the other version does not stand in for this one, nor does one of 26.4 before its hotfix.
    write_result(tmp_path, "20261215_120000", FORK_TARGET, "abc")
    write_result(tmp_path, "20261215_130000", "26.4", "abc")

    evidence = target_status._benchmark_evidence(tmp_path, "abc", RELEASE, "fabric")
    other = target_status._benchmark_evidence(tmp_path, "abc", FORK_TARGET, "fabric")

    assert evidence is not None and (evidence["run"], evidence["minecraftVersion"]) == ("20261215_110000", RELEASE)
    assert other is not None and (other["run"], other["minecraftVersion"]) == ("20261215_120000", "26.3")
    assert target_status._benchmark_evidence(tmp_path, "abc", "1.21.1", "fabric") is None


def checkout_with(tmp_path: Path, state: dict) -> Path:
    (tmp_path / loader_registry.MANIFEST_NAME).write_text(json.dumps(state), encoding="utf-8")
    return tmp_path


def test_target_status_reports_the_26_4_modules_own_artifact_and_tasks(tmp_path):
    project = checkout_with(tmp_path, catalog_building(FORK_TARGET, TARGET))
    for version, name in ((TARGET, "rtx-remix-renderer-0.1.4+b.jar"), (FORK_TARGET, "rtx-remix-renderer-0.1.4+a.jar")):
        jar = project / "versions" / version / "fabric" / "build" / "libs" / name
        jar.parent.mkdir(parents=True)
        jar.write_bytes(b"jar")

    report = target_status.report(project, minecraft_version=TARGET)

    # The report names the release the version builds against; the version is selected by its key.
    assert report["target"] == {
        "minecraftVersion": RELEASE,
        "supportTier": "active",
        "defaultLoader": "fabric",
        "built": True,
    }
    (fabric,) = report["loaders"]
    assert fabric["module"] == "versions/26.4/fabric"
    assert fabric["artifact"] == "versions/26.4/fabric/build/libs/rtx-remix-renderer-0.1.4+b.jar"
    assert fabric["build"]["command"] == [
        ":versions:26.4:fabric:build",
        ":versions:26.4:fabric:test",
        "-PmcVersion=26.4",
        "-Ploader=fabric",
    ]
    assert fabric["live"]["minecraftVersion"] == RELEASE


def doctor_for(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *built: str) -> dict:
    """doctor's report for the selected version in a checkout whose catalog builds `built`."""
    project = checkout_with(tmp_path, catalog_building(*built))
    monkeypatch.setattr(loader_registry, "PROJECT_STATE_PATH", project / loader_registry.MANIFEST_NAME)
    return runner.doctor_report(world=None, camera=None, sdk_variant="release")


@pytest.mark.usefixtures("isolated_tools_config", "fake_launcher")
def test_doctor_names_the_version_it_checks_once_the_checkout_builds_it(tmp_path, monkeypatch):
    report = doctor_for(tmp_path, monkeypatch, FORK_TARGET, TARGET)

    check = next(check for check in report["checks"] if check["name"] == "minecraft")
    assert (check["status"], check["detail"], check["version"]) == ("ok", "Minecraft 26.4.1", RELEASE)


@pytest.mark.usefixtures("isolated_tools_config", "fake_launcher")
def test_doctor_fails_for_a_version_the_checkout_does_not_build(tmp_path, monkeypatch):
    report = doctor_for(tmp_path, monkeypatch, FORK_TARGET)

    check = next(check for check in report["checks"] if check["name"] == "minecraft")
    assert check["status"] == "fail"
    assert check["detail"] == (
        "Minecraft 26.4 is declared in project-state.json but not built in this checkout, which builds 26.3 "
        "(builtVersions)"
    )
    # A launch would stop at Gradle, so the readiness check does not pass.
    assert report["ok"] is False


def test_target_status_builds_and_tests_26_4_once_the_checkout_builds_it(tmp_path, monkeypatch):
    project = checkout_with(tmp_path, catalog_building(FORK_TARGET, TARGET))
    registry = loader_registry.load_registry(project, minecraft_version=TARGET)
    runs = []
    monkeypatch.setattr(target_status, "_run", lambda command, project_dir: runs.append(command) or {"state": "passed"})

    validation = target_status.run_validation(project, registry, "build")

    assert registry.built
    assert runs == [
        [
            str(project / "gradlew.bat"),
            ":versions:26.4:fabric:build",
            ":versions:26.4:fabric:test",
            "-PmcVersion=26.4",
            "-Ploader=fabric",
            "--console=plain",
        ]
    ]
    assert validation["build"] == {"fabric": {"state": "passed"}}


def test_target_status_starts_no_build_of_26_4_while_the_checkout_does_not_build_it(tmp_path, monkeypatch):
    project = checkout_with(tmp_path, catalog_building(FORK_TARGET))
    registry = loader_registry.load_registry(project, minecraft_version=TARGET)
    monkeypatch.setattr(target_status, "_run", lambda command, project_dir: pytest.fail(f"started {command}"))

    validation = target_status.run_validation(project, registry, "build")

    assert not registry.built
    assert validation["build"]["fabric"]["state"] == "not-built-here"
    # The report still names the command a checkout that builds the version would run.
    assert validation["build"]["fabric"]["command"] == [
        ":versions:26.4:fabric:build",
        ":versions:26.4:fabric:test",
        "-PmcVersion=26.4",
        "-Ploader=fabric",
        "--console=plain",
    ]
