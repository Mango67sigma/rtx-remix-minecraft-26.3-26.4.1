# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The development Prism instance for the 26.4 Fabric target, selected with --minecraft-version 26.4: an instance of
its own beside the default version's, its pins, its JDK 25, the Gradle tasks that prepare it, its Fabric API, and the
development and packaged installs into it. test_dev_instances.py holds the rule that gives every version its own
instance.

The version is the release line of Minecraft 26.4 and launches the hotfix it builds against, 26.4.1. The instance is
named for the line, so the one the tools made for 26.4 is the same instance: the next write of its mmc-pack.json moves
it to 26.4.1, which opens and upgrades the worlds 26.4 saved."""

import json
import re
import subprocess
import zipfile
from pathlib import Path
from unittest.mock import Mock

import pytest
from conftest import write_jdk

from rtx_tools import cli, client, install, prism, runtime_compat
from rtx_tools.benchmark import runner, util
from rtx_tools.client import LaunchBlocked
from rtx_tools.prism_launcher import PrismLauncher

from .target import FORK_TARGET, registry_for

TARGET = "26.4"
RELEASE = "26.4.1"
INSTANCE_ID = "rtx-remix-dev-mc26.4"
REGISTRY = registry_for(TARGET)
FABRIC = REGISTRY.get("fabric")
DEFAULT_FABRIC = registry_for(FORK_TARGET).get("fabric")
ALEX = prism.PrismAccount(kind="MSA", name="Alex", owns_minecraft=True, active=True)


@pytest.fixture(autouse=True)
def target_26_4(fork_target: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select 26.4 as --minecraft-version 26.4 does, after the fork's default target."""
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", TARGET)
    return TARGET


def test_26_4_is_another_version_than_the_default_so_it_has_its_own_instance(tmp_path):
    exe = tmp_path / "prism" / "prismlauncher.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"")
    (exe.parent / "portable.txt").write_text("")
    checkout_data = tmp_path / "checkout" / "run-prism"

    layout = prism.launcher_layout(exe, checkout_data, tmp_path / "checkout")

    assert REGISTRY.default_version == FORK_TARGET
    # The ID names the line; the name names the release the instance runs.
    assert layout.instance_id == INSTANCE_ID
    assert layout.instance_name == "RTX Remix Dev (Minecraft 26.4.1)"
    assert layout.game_dir == checkout_data / "instances" / INSTANCE_ID / ".minecraft"


def test_the_instance_pins_26_4_1_on_fabric_loader_from_the_catalog(tmp_path):
    prism.write_instance(tmp_path, java=Path("C:/jdk/bin/javaw.exe"), jvm_args=[])

    pack = json.loads((tmp_path / "instances" / INSTANCE_ID / "mmc-pack.json").read_text(encoding="utf-8"))
    # No LWJGL component: Prism adds the one Minecraft 26.4.1's metadata suggests, 3.4.3-mojang, which is not 26.3's.
    assert pack["components"] == [
        {"cachedName": "Minecraft", "important": True, "uid": "net.minecraft", "version": RELEASE},
        {"cachedName": "Fabric Loader", "uid": "net.fabricmc.fabric-loader", "version": "0.20.1"},
    ]
    assert not (tmp_path / "instances" / "rtx-remix-dev").exists()


def test_the_instance_the_tools_made_for_26_4_goes_on_to_26_4_1_with_its_worlds(tmp_path):
    # The instance as Prism saved it after a launch on 26.4, with the LWJGL and Intermediary Mappings of 26.4, a
    # component the developer added, and a world 26.4 saved.
    instance = tmp_path / "instances" / INSTANCE_ID
    world = instance / ".minecraft" / "saves" / "rtx-benchmark" / "level.dat"
    world.parent.mkdir(parents=True)
    world.write_bytes(b"a world 26.4 saved")
    saved = {
        "components": [
            {"cachedName": "LWJGL 3", "dependencyOnly": True, "uid": "org.lwjgl3", "version": "3.4.3-mojang"},
            {"cachedName": "Minecraft", "important": True, "uid": "net.minecraft", "version": "26.4"},
            {"cachedName": "Intermediary Mappings", "dependencyOnly": True, "uid": "net.fabricmc.intermediary"},
            {"cachedName": "Fabric Loader", "uid": "net.fabricmc.fabric-loader", "version": "0.20.1"},
        ],
        "formatVersion": 1,
    }
    (instance / "mmc-pack.json").write_text(json.dumps(saved), encoding="utf-8")
    (instance / "instance.cfg").write_text("InstanceType=OneSix\nname=RTX Remix Dev (Minecraft 26.4)\n", "utf-8")

    game_dir = prism.write_instance(tmp_path, java=Path("C:/jdk/bin/javaw.exe"), jvm_args=[])

    # The same instance, now pinned to 26.4.1 alone: Prism resolves LWJGL and the mappings of 26.4.1 itself.
    assert game_dir == instance / ".minecraft"
    assert sorted(path.name for path in (tmp_path / "instances").iterdir()) == [INSTANCE_ID]
    pack = json.loads((instance / "mmc-pack.json").read_text(encoding="utf-8"))
    assert [(component["uid"], component["version"]) for component in pack["components"]] == [
        ("net.minecraft", RELEASE),
        ("net.fabricmc.fabric-loader", "0.20.1"),
    ]
    assert "name=RTX Remix Dev (Minecraft 26.4.1)" in (instance / "instance.cfg").read_text("utf-8").splitlines()
    assert world.read_bytes() == b"a world 26.4 saved"


@pytest.fixture
def launcher(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> PrismLauncher:
    """A PrismLauncher over a portable Prism, with the checkout's 26.4 instance resolved as client.active does."""
    data_dir = tmp_path / "run-prism"
    monkeypatch.setattr(util, "PRISM_DATA_DIR", data_dir)
    exe = tmp_path / "prism" / "prismlauncher.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"")
    (exe.parent / "portable.txt").write_text("")
    monkeypatch.setattr(prism, "find_executable", lambda config: exe)
    monkeypatch.setattr(prism, "supports_launch_flags", lambda exe: True)
    monkeypatch.setattr(prism, "running_prism_pids", lambda data_dir, **kwargs: [])
    monkeypatch.setattr(prism, "read_accounts", lambda data_dir: [ALEX])
    monkeypatch.setattr(runner, "host_arch", lambda override=None: "win64")
    monkeypatch.setattr(runner, "java_process_command_lines", lambda **kwargs: [])
    monkeypatch.setenv("GRADLE_USER_HOME", str(tmp_path / "no-gradle"))
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "no-program-files"))
    launcher = PrismLauncher({}, sleep=lambda seconds: None)
    client.use(launcher)
    assert client.active() is launcher
    return launcher


def test_the_launcher_resolves_the_26_4_instance(launcher, tmp_path):
    assert launcher.instance_id == INSTANCE_ID
    assert launcher.game_dir == tmp_path / "run-prism" / "instances" / INSTANCE_ID / ".minecraft"
    assert util.RUN_DIR == launcher.game_dir


@pytest.mark.parametrize("java_home", [None, "21.0.5"])
def test_check_needs_a_jdk_25(launcher, monkeypatch, tmp_path, java_home):
    home = None if java_home is None else write_jdk(tmp_path / "jdk-21", version=java_home)
    monkeypatch.setattr(runner, "detect_java_home", lambda: home)

    with pytest.raises(LaunchBlocked, match=re.escape("Minecraft 26.4.1 in Prism needs a 64-bit JDK 25 for win64")):
        launcher.check()


def test_check_passes_on_the_jdk_25_that_also_runs_26_3(launcher, monkeypatch, tmp_path):
    home = write_jdk(tmp_path / "jdk-25", version="25.0.1")
    monkeypatch.setattr(runner, "detect_java_home", lambda: home)

    launcher.check()

    assert registry_for(FORK_TARGET).java_target == REGISTRY.java_target == 25


def write_project(project: Path) -> None:
    """What a prepare reads from a checkout besides the catalog: the installer's recommended JVM arguments."""
    (project / "packaging").mkdir(parents=True)
    (project / "packaging" / "installer.ps1").write_bytes(
        (util.PROJECT_DIR / "packaging" / "installer.ps1").read_bytes()
    )


def default_instance_with_mods(launcher: PrismLauncher) -> dict[Path, bytes]:
    """The default version's instance as a developer has it, with the mods the 26.3 launches and they put there."""
    mods = launcher.data_dir / "instances" / "rtx-remix-dev" / ".minecraft" / "mods"
    files = {
        mods / f"fabric-api-{DEFAULT_FABRIC.api_version}.jar": b"fabric api for 26.3",
        mods / "entityculling-fabric-1.11.3-mc26.3.jar": b"entity culling for 26.3",
        mods / DEFAULT_FABRIC.installed_jar: b"the 26.3 mod",
        mods.parent / "options.txt": b"version:5023\n",
        mods.parent / "saves" / "rtx-benchmark" / "level.dat": b"a world 26.3 opened",
    }
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return files


def test_prepare_builds_the_26_4_fabric_module_and_installs_its_fabric_api(launcher, tmp_path, monkeypatch):
    project = tmp_path / "project"
    write_project(project)
    fabric_api = project / "versions" / "26.4" / "fabric" / "build" / "dev" / "fabric-api.jar"
    fabric_api.parent.mkdir(parents=True)
    fabric_api.write_bytes(b"fabric api for 26.4")
    # The 26.3 module's outputs sit beside them and are never the ones installed.
    other_api = project / "versions" / "26.3" / "fabric" / "build" / "dev" / "fabric-api.jar"
    other_api.parent.mkdir(parents=True)
    other_api.write_bytes(b"fabric api for 26.3")
    other_jar = project / DEFAULT_FABRIC.development_jar_dir / "rtx-remix-renderer-9.9.9.jar"
    other_jar.parent.mkdir(parents=True)
    other_jar.write_bytes(b"the 26.3 mod")
    mod_jar = project / "versions" / "26.4" / "fabric" / "build" / "libs" / "rtx-remix-renderer-0.1.4.jar"
    mod_jar.parent.mkdir(parents=True)
    mod_jar.write_bytes(b"the 26.4 mod")
    default_instance = default_instance_with_mods(launcher)
    monkeypatch.setattr(util, "PROJECT_DIR", project)
    commands: list[list[str]] = []
    monkeypatch.setattr(
        util,
        "run",
        lambda args, **kwargs: commands.append([str(a) for a in args]) or subprocess.CompletedProcess(args, 0),
    )
    installs = []
    monkeypatch.setattr(
        install, "install_development_build", lambda project_dir, **kwargs: installs.append(kwargs) or 0
    )
    monkeypatch.setattr(runtime_compat, "warn_if_incompatible", lambda project, arch: None)
    monkeypatch.setattr(launcher, "_java", lambda arch: Path("C:/jdk-25/bin/javaw.exe"))

    launcher.prepare("win64", build=True)

    assert commands == [
        [
            str(project / "gradlew.bat"),
            "setupRuntime",
            ":versions:26.4:fabric:stageFabricApi",
            ":versions:26.4:fabric:build",
            "-x",
            ":versions:26.4:fabric:test",
            "-PmcVersion=26.4",
            "-Ploader=fabric",
            "-Parch=win64",
            "--console=plain",
            "--quiet",
        ]
    ]
    assert [(call["mod_jar"], call["game_dir"]) for call in installs] == [(mod_jar, launcher.game_dir)]
    mods = launcher.game_dir / "mods"
    assert {path.name: path.read_bytes() for path in mods.iterdir()} == {
        "fabric-api-0.169.5+26.4.1.jar": b"fabric api for 26.4"
    }
    pack = json.loads((launcher.game_dir.parent / "mmc-pack.json").read_text(encoding="utf-8"))
    assert [component["version"] for component in pack["components"]] == [RELEASE, "0.20.1"]
    # The default version's instance keeps its mods, options and world: a 26.4 launch never reaches into it.
    assert {path: path.read_bytes() for path in default_instance} == default_instance
    assert not (launcher.game_dir.parent.parent / "rtx-remix-dev" / "mmc-pack.json").exists()


def packaged_jar(project: Path, registry=REGISTRY, arch: str = "win64") -> Path:
    fabric = registry.get("fabric")
    name = f"rtx-remix-renderer-{registry.mod_version}-mc{registry.minecraft_version}-fabric-{arch}.jar"
    path = project / fabric.packaged_jar_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(f"native/remix-sdk-{arch}/d3d9.dll", b"runtime")
        archive.writestr("native/rtx.conf", b"config")
        archive.writestr("fabric.mod.json", json.dumps({"version": f"{registry.mod_version}+test"}))
    return path


def test_prepare_packaged_installs_the_26_4_release_jar_into_the_26_4_instance(launcher, tmp_path, monkeypatch):
    project = tmp_path / "project"
    write_project(project)
    fabric_api = project / "versions" / "26.4" / "fabric" / "build" / "dev" / "fabric-api.jar"
    fabric_api.parent.mkdir(parents=True)
    fabric_api.write_bytes(b"fabric api for 26.4")
    packaged = packaged_jar(project)
    packaged_jar(project, registry_for(FORK_TARGET))
    default_instance = default_instance_with_mods(launcher)
    monkeypatch.setattr(util, "PROJECT_DIR", project)
    commands: list[list[str]] = []
    monkeypatch.setattr(
        util,
        "run",
        lambda args, **kwargs: commands.append([str(a) for a in args]) or subprocess.CompletedProcess(args, 0),
    )
    monkeypatch.setattr(runtime_compat, "warn_if_incompatible", lambda project, arch, runtime_dir=None: None)
    monkeypatch.setattr(launcher, "_java", lambda arch: Path("C:/jdk-25/bin/javaw.exe"))

    launcher.prepare_packaged("win64")

    gradle, migration = commands
    assert gradle == [
        str(project / "gradlew.bat"),
        ":versions:26.4:fabric:stageFabricApi",
        "-PmcVersion=26.4",
        "-Ploader=fabric",
        "-Parch=win64",
        "--console=plain",
        "--quiet",
    ]
    assert migration[migration.index("-McDir") + 1] == str(launcher.game_dir)
    # The migration selects the version by the release it installs.
    assert migration[migration.index("-MinecraftVersion") + 1] == RELEASE
    mods = launcher.game_dir / "mods"
    assert {path.name: path.read_bytes() for path in mods.iterdir()} == {
        "fabric-api-0.169.5+26.4.1.jar": b"fabric api for 26.4",
        "rtx-remix-renderer-fabric.jar": packaged.read_bytes(),
    }
    assert {path: path.read_bytes() for path in default_instance} == default_instance


def test_a_first_26_4_launch_waits_for_prism_to_download_26_4_1_whatever_26_3_and_26_4_have(launcher):
    data_dir = launcher.data_dir

    def client_jar(version: str) -> Path:
        return data_dir / "libraries" / "com" / "mojang" / "minecraft" / version / f"minecraft-{version}-client.jar"

    def touch(path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")

    # The default version has been launched before: Prism holds its client jar and its instance has a game log.
    touch(client_jar(FORK_TARGET))
    touch(data_dir / "instances" / "rtx-remix-dev" / ".minecraft" / "logs" / "latest.log")
    assert launcher._first_launch()

    # The instance ran 26.4 before the line moved to its hotfix: Prism has yet to download 26.4.1.
    touch(client_jar("26.4"))
    touch(launcher.game_dir / "logs" / "latest.log")
    assert launcher._first_launch()

    touch(client_jar(RELEASE))
    assert not launcher._first_launch()


@pytest.fixture
def installation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Mock]:
    project = tmp_path / "checkout"
    game = tmp_path / "game"
    (game / "mods").mkdir(parents=True)
    monkeypatch.setattr(util, "PROJECT_DIR", project)
    monkeypatch.setattr(util, "load_env_file", lambda: None)
    for name in ("REMIX_ARCH", "REMIX_BUILD", "REMIX_FORCE_SDK_COPY", "RTXREMIX_MOD_LOADER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PROCESSOR_ARCHITECTURE", "AMD64")
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    files = {
        f"{FABRIC.development_jar_dir}/rtx-remix-renderer-0.1.4.jar": b"the 26.4 mod",
        f"{DEFAULT_FABRIC.development_jar_dir}/rtx-remix-renderer-9.9.9.jar": b"the 26.3 mod",
        "packaging/rtx.conf": b"runtime defaults",
        "packaging/rtx-remix/mods/minecraft-logic/weather/rain.conf": b"shipped rain",
        "remix-runtime/textures/overcast_thunderstorm_bc6u.dds": b"overcast texture",
        "remix-runtime/win64/d3d9.dll": b"runtime",
        "build/native/win64/remixbridge.dll": b"bridge",
    }
    for name, content in files.items():
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_bytes(content)
    migration = Mock(return_value=subprocess.CompletedProcess(args=[], returncode=0))
    monkeypatch.setattr(util, "run", migration)
    return project, game, migration


def test_install_takes_the_26_4_development_jar_and_migrates_packs_for_26_4(
    installation, isolated_tools_config, monkeypatch, capsys
):
    project, game, migration = installation
    # The flag, not the environment, selects the target here, as on a command line.
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", FORK_TARGET)

    assert cli.main(["install", "--minecraft-version", TARGET, "--game-dir", str(game)]) == 0

    assert (game / "mods" / "rtx-remix-renderer-fabric.jar").read_bytes() == b"the 26.4 mod"
    args = migration.call_args.args[0]
    assert args[args.index("-MinecraftVersion") + 1] == RELEASE
    assert args[-2:] == ["-ModLoader", "Fabric"]
    output = capsys.readouterr().out
    assert "fabric-api >=0.169.4+26.4 (https://modrinth.com/mod/fabric-api)" in output
    assert str(project / FABRIC.development_jar_dir / "rtx-remix-renderer-0.1.4.jar") in output


def test_a_packaged_install_finds_the_26_4_jar_and_not_the_26_3_one(installation):
    project, game, migration = installation
    packaged = packaged_jar(project)
    other = packaged_jar(project, registry_for(FORK_TARGET))

    assert install.packaged_mod_jar(project, "fabric", "win64") == packaged
    assert install.install_packaged_build(project, game_dir=game, arch="win64", mod_loader="fabric") == 0

    assert (game / "mods" / "rtx-remix-renderer-fabric.jar").read_bytes() == packaged.read_bytes()
    assert packaged.parent != other.parent
    args = migration.call_args.args[0]
    assert args[args.index("-MinecraftVersion") + 1] == RELEASE


def test_the_pack_migration_lists_no_fabric_pack_for_26_4(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    (game / "options.txt").write_text('resourcePacks:["file/user-pack","fabric","vanilla"]\n', encoding="utf-8")

    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(util.PROJECT_DIR / "packaging" / "migrate_resource_packs.ps1"),
            "-McDir",
            str(game),
            "-LegacyPackName",
            "rtx-remix-labpbr",
            "-MinecraftVersion",
            "26.4",
            "-ModLoader",
            "Fabric",
        ],
        check=True,
    )

    assert (game / "options.txt").read_text(encoding="utf-8") == 'resourcePacks:["vanilla","file/user-pack"]\n'
