# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""Each Minecraft version the catalog declares has a development Prism instance of its own, whichever versions those
are.

The default version keeps rtx-remix-dev, the instance every checkout already has, so nobody's worlds, options and mods
move. Every other version gets rtx-remix-dev-mc<version>, with its own game directory: a world a newer Minecraft has
opened no longer opens in an older one, options.txt is stamped with one game's data version, and a mod or a staged pack
made for one version does not load in another. --minecraft-version or RTXREMIX_MINECRAFT_VERSION selects the version,
and the launcher, the game directory the commands write into, and the game process they look for follow it. The ID
names the version by its catalog key, and the name and the pinned Minecraft are the release the version builds against,
26.4.1 for 26.4, so a version that moves to a hotfix of its Minecraft keeps its instance."""

import json
import os
import subprocess
from pathlib import Path

import pytest
from conftest import write_jdk

from rtx_tools import cli, client, install, launcher, prism, prism_launcher, sdk
from rtx_tools.benchmark import runner, util

from .target import fork_registry, registry_for

VERSIONS = fork_registry().available_versions
DEFAULT = fork_registry().default_version
OTHERS = [version for version in VERSIONS if version != DEFAULT]


def release(version: str) -> str:
    """The Minecraft release the catalog's `version` builds against and its instance runs."""
    return registry_for(version).minecraft_version


def expected_instance(version: str) -> tuple[str, str]:
    if version == DEFAULT:
        return "rtx-remix-dev", "RTX Remix Dev"
    return f"rtx-remix-dev-mc{version}", f"RTX Remix Dev (Minecraft {release(version)})"


def portable_prism(tmp_path: Path) -> Path:
    exe = tmp_path / "prism" / "prismlauncher.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_bytes(b"")
    (exe.parent / "portable.txt").write_text("")
    return exe


def installed_prism(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    exe = tmp_path / "installed" / "prismlauncher.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_bytes(b"")
    monkeypatch.delenv(prism.DATA_DIR_ENV, raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    return exe


def game_jvm(instance: Path) -> str:
    """A game JVM's command line as Prism builds it: the instance's natives folder is the only path to the instance."""
    return f'"C:/jdk/bin/javaw.exe" -Djava.library.path={instance.as_posix()}/natives org.prismlauncher.EntryPoint'


def test_the_catalog_declares_more_than_its_default_version():
    assert DEFAULT in VERSIONS
    assert OTHERS, "the catalog declares the default version alone"


def test_the_default_version_keeps_the_instance_every_checkout_already_has(tmp_path, monkeypatch):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)
    checkout_data = tmp_path / "checkout" / "run-prism"

    layout = prism.launcher_layout(portable_prism(tmp_path), checkout_data, tmp_path / "checkout")

    assert prism.instance_identity() == ("rtx-remix-dev", "RTX Remix Dev")
    assert (layout.instance_id, layout.instance_name) == ("rtx-remix-dev", "RTX Remix Dev")
    assert layout.game_dir == checkout_data / "instances" / "rtx-remix-dev" / ".minecraft"
    # The directory the tools name before any launcher is active is that same instance.
    assert util.RUN_DIR == util.PRISM_DATA_DIR / "instances" / "rtx-remix-dev" / ".minecraft"


@pytest.mark.parametrize("version", OTHERS)
def test_every_other_version_has_an_instance_named_for_it(tmp_path, monkeypatch, version):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
    checkout_data = tmp_path / "checkout" / "run-prism"

    layout = prism.launcher_layout(portable_prism(tmp_path), checkout_data, tmp_path / "checkout")

    assert prism.instance_identity() == expected_instance(version)
    assert (layout.instance_id, layout.instance_name) == expected_instance(version)
    assert layout.game_dir == checkout_data / "instances" / f"rtx-remix-dev-mc{version}" / ".minecraft"
    assert prism.launch_command(layout, profile="Alex", world=None)[3:5] == ["--launch", f"rtx-remix-dev-mc{version}"]


def test_no_two_versions_share_a_game_directory_or_a_game_process(tmp_path, monkeypatch):
    exe = portable_prism(tmp_path)
    instances = {}
    for version in VERSIONS:
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        instances[version] = prism.launcher_layout(exe, tmp_path / "run-prism", tmp_path).game_dir.parent

    assert len(set(instances.values())) == len(VERSIONS)
    for version, instance in instances.items():
        # What the launcher looks for in a running game's command line names this version's instance and no other's,
        # although one instance ID begins another.
        needles = prism_launcher._game_needles(instance)
        matched = [
            other
            for other, other_instance in instances.items()
            if any(needle in game_jvm(other_instance).lower().replace("/", "\\") for needle in needles)
        ]
        assert matched == [version]


@pytest.mark.parametrize("version", VERSIONS)
def test_an_installed_prism_instance_carries_the_version_before_the_checkout(tmp_path, monkeypatch, version):
    exe = installed_prism(tmp_path, monkeypatch)
    checkout = tmp_path / "Source Tree"
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)
    default_layout = prism.launcher_layout(exe, checkout / "run-prism", checkout)
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)

    layout = prism.launcher_layout(exe, checkout / "run-prism", checkout)

    base_id, _ = expected_instance(version)
    digest = default_layout.instance_id.removeprefix("rtx-remix-dev-source-tree-")
    assert len(digest) == 10 and default_layout.instance_name == f"RTX Remix Dev (Source Tree, {digest})"
    assert layout.instance_id == f"{base_id}-source-tree-{digest}"
    assert layout.uses_default_data_dir
    assert layout.game_dir == tmp_path / "appdata" / "PrismLauncher" / "instances" / layout.instance_id / ".minecraft"
    if version == DEFAULT:
        assert layout.instance_name == default_layout.instance_name
    else:
        assert layout.instance_name == f"RTX Remix Dev (Minecraft {release(version)}, Source Tree, {digest})"
        # A checkout's name cannot spell another version's instance: a label holds no dot, and a version does.
        assert layout.instance_id != default_layout.instance_id
        assert "." in layout.instance_id.removeprefix("rtx-remix-dev-").split("-")[0]


def test_the_active_launcher_and_the_game_directory_follow_the_selected_version(portable_prism_data, monkeypatch):
    for version in (*VERSIONS, DEFAULT):
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)

        active = client.active()

        instance_id, instance_name = expected_instance(version)
        assert isinstance(active, prism_launcher.PrismLauncher)
        assert (active.instance_id, active.instance_name) == (instance_id, instance_name)
        assert active.game_dir == portable_prism_data / "instances" / instance_id / ".minecraft"
        assert util.RUN_DIR == active.game_dir


@pytest.mark.parametrize("version", VERSIONS)
def test_without_a_prism_the_game_directory_is_still_the_selected_versions(portable_prism_data, monkeypatch, version):
    monkeypatch.setattr(prism, "find_executable", lambda config: None)
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)

    active = client.active()

    instance_id, _ = expected_instance(version)
    assert active.game_dir == util.RUN_DIR == portable_prism_data / "instances" / instance_id / ".minecraft"


@pytest.mark.parametrize("version", OTHERS)
def test_the_version_flag_selects_the_instance_for_one_command(portable_prism_data, monkeypatch, capsys, version):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)
    default_root = portable_prism_data / "instances" / "rtx-remix-dev" / ".minecraft" / "hang-dumps"
    version_root = portable_prism_data / "instances" / f"rtx-remix-dev-mc{version}" / ".minecraft" / "hang-dumps"

    # The flag is accepted on either side of the command.
    assert cli.main(["--minecraft-version", version, "diag", "hang", "--print-output-root"]) == 0
    assert cli.main(["diag", "hang", "--print-output-root", f"--minecraft-version={version}"]) == 0
    assert cli.main(["diag", "hang", "--print-output-root"]) == 0

    assert capsys.readouterr().out.splitlines() == [str(version_root), str(version_root), str(default_root)]


def test_every_version_signs_in_to_the_one_prism_profile(portable_prism_data, tmp_path, monkeypatch, capsys):
    # The account store belongs to the profile, not to an instance, so prism signin is done once for all versions.
    opened: list[list[str]] = []
    monkeypatch.setattr(subprocess, "Popen", lambda command, **kwargs: opened.append(list(command)))
    jdk = write_jdk(tmp_path / "jdk-25", version="25.0.1")
    monkeypatch.setattr(runner, "detect_java_home", lambda: jdk)
    monkeypatch.setattr(runner, "host_arch", lambda override=None: "win64")
    java_targets = set()

    for version in VERSIONS:
        java_targets.add(registry_for(version).java_target)
        if registry_for(version).java_target != 25:
            continue
        assert cli.main(["prism", "signin", "--minecraft-version", version]) == 0

    signed_in_for = [version for version in VERSIONS if registry_for(version).java_target == 25]
    assert len(signed_in_for) > 1 and 25 in java_targets
    assert opened == [[str(tmp_path / "prism" / "prismlauncher.exe"), "--dir", str(portable_prism_data)]] * len(
        signed_in_for
    )
    assert (portable_prism_data / "prismlauncher.cfg").is_file()
    assert not (portable_prism_data / "instances").exists()


def test_the_runtime_the_bridge_and_the_results_are_shared_by_every_version(tmp_path, monkeypatch):
    # rtx sdk stages one runtime for an architecture, and the bridge is built once: neither depends on Minecraft.
    monkeypatch.setattr(util, "PROJECT_DIR", tmp_path)
    monkeypatch.delenv("REMIX_BUILD", raising=False)
    seen = set()
    for version in VERSIONS:
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        seen.add((sdk.sdk_source_status("win64")["sdkDir"], str(install.runtime_source(tmp_path, "win64"))))

    assert seen == {(str(tmp_path / "remix-runtime" / "win64"), str(tmp_path / "remix-runtime" / "win64"))}
    assert util.RESULTS_DIR == util.TOOLS_DIR / "results"


def test_an_instance_written_without_a_name_is_the_selected_versions(tmp_path, monkeypatch):
    java = Path("C:/jdk/bin/javaw.exe")
    for version in VERSIONS:
        monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
        instance_id, instance_name = expected_instance(version)

        game_dir = prism.write_instance(tmp_path, java=java, jvm_args=[])

        assert game_dir == tmp_path / "instances" / instance_id / ".minecraft"
        cfg = (game_dir.parent / "instance.cfg").read_text(encoding="utf-8").splitlines()
        assert f"name={instance_name}" in cfg
    # Each instance pins its own Minecraft: writing one version's never repoints another's.
    for version in VERSIONS:
        pack = json.loads((tmp_path / "instances" / expected_instance(version)[0] / "mmc-pack.json").read_text("utf-8"))
        assert pack["components"][0] == {
            "cachedName": "Minecraft",
            "important": True,
            "uid": "net.minecraft",
            "version": release(version),
        }


@pytest.mark.parametrize("version", VERSIONS)
def test_an_instance_names_minecraft_and_its_loader_and_leaves_the_rest_to_prism(tmp_path, monkeypatch, version):
    # Prism adds what the two require when it loads the instance: LWJGL at the version that Minecraft's own metadata
    # suggests, which differs between versions (3.4.3 for 26.3, 3.4.3-mojang for 26.4), and the intermediary mappings.
    # An instance that named one would keep it across a change of Minecraft, so the tools name neither, and they
    # rewrite the file before every launch, so nothing Prism resolved for an earlier pin is left either.
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
    loader = registry_for(version).get(registry_for(version).default_id)
    java = Path("C:/jdk/bin/javaw.exe")
    pack_file = prism.write_instance(tmp_path, java=java, jvm_args=[]).parent / "mmc-pack.json"
    # As Prism leaves the file once it has resolved the instance for some Minecraft.
    resolved = json.loads(pack_file.read_text(encoding="utf-8"))
    resolved["components"] += [
        {"cachedName": "LWJGL 3", "dependencyOnly": True, "uid": "org.lwjgl3", "version": "3.4.3"},
        {"cachedName": "Intermediary Mappings", "dependencyOnly": True, "uid": "net.fabricmc.intermediary"},
    ]
    pack_file.write_text(json.dumps(resolved), encoding="utf-8")

    prism.write_instance(tmp_path, java=java, jvm_args=[])

    components = json.loads(pack_file.read_text(encoding="utf-8"))["components"]
    assert {component["uid"]: component["version"] for component in components} == {
        "net.minecraft": release(version),
        loader.prism.uid: loader.prism.version,
    }


@pytest.mark.parametrize("version", VERSIONS)
def test_the_dashboard_names_the_version_it_launches(monkeypatch, version):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
    registry = fork_registry()

    label = launcher.minecraft_label()

    assert label.split(" ")[0] == version
    assert ("default" in label) == (version == DEFAULT)
    assert ("not built here" in label) == (version not in registry.built_versions)


@pytest.mark.parametrize("version", VERSIONS)
def test_the_command_the_launcher_resolves_names_a_version_other_than_the_default(monkeypatch, version):
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", version)
    named = [] if version == DEFAULT else ["--minecraft-version", version]

    for mode in ("menu", "play", "benchmark"):
        args = launcher.build_command({"world": {"name": "DemoWorld"}}, mode=mode)

        # Last, so every other argument stays where it is for the default version.
        assert args[len(args) - len(named) :] == named
        assert args.count("--minecraft-version") == len(named) // 2


@pytest.mark.parametrize("version", OTHERS)
@pytest.mark.usefixtures("isolated_tools_config")
def test_a_dry_run_prints_a_command_that_runs_the_same_version_when_typed_again(monkeypatch, capsys, version):
    monkeypatch.setattr(util, "load_env_file", lambda: None)
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)

    flags = ["menu", "--mode", "play", "--world", "MyWorld", "--minecraft-version", version, "--dry-run"]
    assert cli.main(flags) == 0

    printed = capsys.readouterr().out.strip()
    assert printed == (
        f"Launcher -> .\\rtx.bat launch --world MyWorld --sdk-variant release --minecraft-version {version}"
    )
    remaining, selected = cli._extract_minecraft_version(printed.removeprefix("Launcher -> .\\rtx.bat ").split())
    assert selected == version
    assert remaining == ["launch", "--world", "MyWorld", "--sdk-variant", "release"]


@pytest.mark.parametrize("version", OTHERS)
@pytest.mark.usefixtures("isolated_tools_config")
def test_the_launcher_dispatches_its_command_for_the_selected_version(monkeypatch, version):
    monkeypatch.setattr(util, "load_env_file", lambda: None)
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", DEFAULT)
    launched = []
    monkeypatch.setattr(cli, "cmd_launch", lambda args: launched.append(os.environ["RTXREMIX_MINECRAFT_VERSION"]) or 0)

    assert cli.main(["menu", "--mode", "menu", "--minecraft-version", version]) == 0

    assert launched == [version]
    # The selection lasts for the one command.
    assert os.environ["RTXREMIX_MINECRAFT_VERSION"] == DEFAULT
