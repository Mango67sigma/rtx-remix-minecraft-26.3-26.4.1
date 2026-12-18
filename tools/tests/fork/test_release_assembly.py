# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""One release for every Minecraft version the checkout builds, whichever versions its catalog builds today.

A release carries one installer bundle with each built version's thin component and the runtime once, each built
version's self-contained JAR, one Materials zip whose pack every built version accepts, and the Showcase World. Gradle
configures one version per invocation, so each version's pieces come from an invocation of their own
(releaseComponents), and the invocation that assembles the release takes the other versions' pieces only once
packaging/verify-release-components.ps1 has found each one there, built from the current commit and tree and unchanged
since, and every self-contained JAR carrying the runtime the bundle carries. tools\\rtx.bat release runs the
invocations in order. The script runs here on scratch checkouts, under Windows PowerShell 5.1 as Gradle runs it."""

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from rtx_tools import release
from rtx_tools.benchmark import util

from . import release_scratch
from .release_scratch import COMMIT, RUNTIME, TREE, VERIFIER, Piece, write_runtime
from .target import CHECKOUT_PROJECT_STATE, FORK_TARGET, REPO_ROOT, catalog_building

BOTH = (FORK_TARGET, "26.4")
POWERSHELL = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"]
windows = pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell runs the release check")


# --- The check of every version's pieces -----------------------------------------------------------------------------


def checkout(root: Path, *built: str) -> dict[str, Any]:
    """A scratch checkout at `root` whose catalog builds `built`, or has no builtVersions with none given."""
    state = catalog_building(*built) if built else catalog_building(FORK_TARGET)
    if not built:
        del state["builtVersions"]
    root.mkdir(parents=True, exist_ok=True)
    (root / "project-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    return state


def verify(
    root: Path,
    *,
    selected: str = FORK_TARGET,
    commit: str = COMMIT,
    tree: str = TREE,
    runtime: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    command = [*POWERSHELL, "-File", str(VERIFIER), "-ProjectRoot", str(root), "-MinecraftVersion", selected]
    command += ["-Commit", commit, "-TreeState", tree]
    if runtime is not None:
        command += ["-RuntimeDirectory", str(runtime)]
    return subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", check=False, env=env)


def refusal(result: subprocess.CompletedProcess[str]) -> str:
    """The message of a refused check, which Gradle shows as the build's failure, on one line."""
    assert result.returncode == 1, result.stdout + result.stderr
    return " ".join(result.stderr.split())


@pytest.fixture
def built(tmp_path: Path) -> tuple[Path, dict[str, Any], dict[str, Piece]]:
    """A checkout that builds 26.3 and 26.4, after both versions' releaseComponents ran on one commit."""
    root = tmp_path / "checkout"
    state = checkout(root, *BOTH)
    pieces = {version: Piece(root, state, version).write() for version in BOTH}
    return root, state, pieces


@windows
def test_every_version_built_from_this_commit_passes(built: tuple[Path, dict[str, Any], dict[str, Piece]]):
    root, _, _ = built

    result = verify(root)

    assert result.returncode == 0, result.stdout + result.stderr
    assert f"Release pieces of Minecraft 26.3 and 26.4 are built from commit {COMMIT} (clean tree)." in result.stdout


@windows
def test_the_runtime_check_passes_when_every_jar_carries_the_bundles_runtime(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], tmp_path: Path
):
    root, _, _ = built

    result = verify(root, runtime=write_runtime(tmp_path / "runtime"))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "The runtime of the installer bundle is the payload of every self-contained JAR (2)." in result.stdout


@windows
@pytest.mark.parametrize("missing", BOTH)
def test_a_version_never_built_for_the_release_is_named_with_the_build_to_run(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], missing: str
):
    root, _, pieces = built
    pieces[missing].record.unlink()

    message = refusal(verify(root))

    # The piece is named for the release its version builds against.
    assert (
        f"Minecraft {pieces[missing].release} (fabric) has not been built for a release: "
        f"versions/{missing}/fabric/build/release-components.json is missing." in message
    )
    # What to run: that version's build, and only that one, or the one command that does everything.
    assert f'.\\gradlew.bat releaseComponents "-PmcVersion={missing}"' in message
    other = next(version for version in BOTH if version != missing)
    assert f'"-PmcVersion={other}"' not in message
    assert "or run .\\tools\\rtx.bat release, which builds every version and assembles it." in message


@windows
def test_pieces_of_another_commit_are_refused(built: tuple[Path, dict[str, Any], dict[str, Piece]]):
    root, state, pieces = built
    earlier = "fedcba9876543210fedcba9876543210fedcba98"
    pieces["26.4"].stamp(commit=earlier)

    message = refusal(verify(root))

    assert f"Minecraft 26.4.1 (fabric) was built from commit {earlier} (build {state['mod']['version']}-" in message
    assert f"and the checkout is on {COMMIT}." in message
    assert "Minecraft 26.3 (fabric)" not in message


@windows
def test_pieces_of_other_uncommitted_changes_are_refused(built: tuple[Path, dict[str, Any], dict[str, Piece]]):
    root, _, pieces = built
    pieces["26.4"].stamp(tree="a" * 64)

    message = refusal(verify(root))

    assert (
        "Minecraft 26.4.1 (fabric) was built from other changes to the tracked files than the checkout holds now"
        in (message)
    )
    # And pieces built from a tree with changes are refused once those changes are committed or reverted.
    pieces["26.4"].stamp(tree=TREE)
    assert "other changes to the tracked files" in refusal(verify(root, tree="b" * 64))


@windows
@pytest.mark.parametrize(
    ("which", "what"), [("thin_jar", "installer component"), ("packaged_jar", "self-contained JAR")]
)
def test_a_piece_rebuilt_after_its_record_is_refused(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], which: str, what: str
):
    # What a later plain package or build of that version leaves: the same names, other files.
    root, _, pieces = built
    jar: Path = getattr(pieces["26.4"], which)
    release_scratch.write_zip(jar, {"fabric.mod.json": b"{}"})

    message = refusal(verify(root))

    assert f"Minecraft 26.4.1 (fabric): the {what} {jar.name} has changed since its release build" in message


@windows
@pytest.mark.parametrize(
    ("which", "what"), [("thin_jar", "installer component"), ("packaged_jar", "self-contained JAR")]
)
def test_a_missing_piece_is_named(built: tuple[Path, dict[str, Any], dict[str, Piece]], which: str, what: str):
    root, _, pieces = built
    jar: Path = getattr(pieces["26.4"], which)
    jar.unlink()

    message = refusal(verify(root))

    assert f"Minecraft 26.4.1 (fabric): the {what} {jar.name} is missing." in message


def restamp_build(piece: Piece, build: str) -> None:
    """Make the record of `piece` name another build version."""
    record = json.loads(piece.record.read_text(encoding="utf-8"))
    record["buildVersion"] = build
    piece.record.write_text(json.dumps(record), encoding="utf-8")


@windows
def test_a_record_whose_build_names_another_commit_is_refused(built: tuple[Path, dict[str, Any], dict[str, Piece]]):
    root, state, pieces = built
    # The build version carries the commit and tree it was taken from; the record has to agree with it.
    restamp_build(pieces["26.4"], f"{state['mod']['version']}-202612200900-fedcba9")

    message = refusal(verify(root))

    assert (
        f"Minecraft 26.4.1 (fabric) records build {state['mod']['version']}-202612200900-fedcba9, which is not a build "
        f"of commit {COMMIT} with a clean tree."
    ) in message
    assert "Minecraft 26.3 (fabric)" not in message


@windows
@pytest.mark.parametrize(("suffix", "passes"), [("", False), ("-dirty", True)], ids=["without-dirty", "dirty"])
def test_a_build_from_a_tree_with_changes_is_marked_dirty(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], suffix: str, passes: bool
):
    root, state, pieces = built
    changed = "c" * 64
    # A mod version may carry dashes of its own; the hash and -dirty are read from the end.
    for piece in pieces.values():
        piece.stamp(tree=changed)
        restamp_build(piece, f"{state['mod']['version']}-beta.1-202612200900-0123456{suffix}")

    result = verify(root, tree=changed)

    if passes:
        assert result.returncode == 0, result.stdout + result.stderr
    else:
        assert "which is not a build of commit" in refusal(result)
        assert "with changes to the tracked files." in refusal(result)


@windows
def test_a_record_of_another_mod_version_is_refused(built: tuple[Path, dict[str, Any], dict[str, Piece]]):
    root, _, pieces = built
    record = json.loads(pieces["26.4"].record.read_text(encoding="utf-8"))
    record["modVersion"] = "0.1.3"
    pieces["26.4"].record.write_text(json.dumps(record), encoding="utf-8")

    message = refusal(verify(root))

    assert (
        "versions/26.4/fabric/build/release-components.json records Minecraft 26.4.1 (fabric) of mod version 0.1.3"
        in (message)
    )


@windows
@pytest.mark.parametrize("different", BOTH)
def test_a_jar_whose_runtime_is_not_the_bundles_is_refused(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], tmp_path: Path, different: str
):
    # One version built against another runtime or bridge: the bundle carries one runtime, so it cannot serve both.
    root, _, pieces = built
    pieces[different].write(runtime=RUNTIME | {"native/remix-sdk-win64/d3d9.dll": b"another runtime"})

    message = refusal(verify(root, runtime=write_runtime(tmp_path / "runtime")))

    assert "the self-contained JARs do not all carry the runtime staged at" in message
    jar = pieces[different].packaged_jar.name
    release = pieces[different].release
    assert f"Minecraft {release} (fabric): {jar} holds another native/remix-sdk-win64/d3d9.dll." in message
    other = next(version for version in BOTH if version != different)
    assert f"Minecraft {pieces[other].release} (fabric):" not in message


@windows
def test_a_runtime_that_lacks_or_adds_a_file_is_refused(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], tmp_path: Path
):
    root, _, pieces = built
    runtime = write_runtime(tmp_path / "runtime")
    (runtime / "native" / "rtx.conf").unlink()
    (runtime / "native" / "extra.dll").write_bytes(b"extra")

    message = refusal(verify(root, runtime=runtime))

    for version in BOTH:
        assert f"Minecraft {pieces[version].release} (fabric):" in message
    assert "lacks native/extra.dll" in message
    assert "also holds native/rtx.conf" in message


@windows
def test_the_release_is_assembled_by_a_build_of_a_version_it_carries(tmp_path: Path):
    root = tmp_path / "checkout"
    checkout(root, FORK_TARGET)
    Piece(root, catalog_building(FORK_TARGET), FORK_TARGET).write()

    message = refusal(verify(root, selected="26.4"))

    assert (
        "A release carries Minecraft 26.3, the versions project-state.json builds, and is assembled by a build of"
        in (message)
    )


@windows
def test_a_catalog_without_built_versions_releases_the_selected_version_alone(tmp_path: Path):
    # NVIDIA's catalog: each version is released on its own, so nothing of another version is asked for.
    root = tmp_path / "checkout"
    state = checkout(root)
    Piece(root, state, "26.4").write()

    result = verify(root, selected="26.4")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Release pieces of Minecraft 26.4 are built from commit" in result.stdout


def powershell_7_module_path(root: Path) -> dict[str, str]:
    """The environment of a program started from a PowerShell 7 prompt, as far as Windows PowerShell 5.1 is concerned:
    PowerShell 7's own Microsoft.PowerShell.Utility first on PSModulePath. PowerShell 7 ships it as a manifest of the
    Core edition whose binary is in its own folder; Windows PowerShell loads that manifest with its own binary, so the
    compiled commands it lists resolve, while Get-FileHash, a script function of Windows PowerShell's own module, is
    found nowhere."""
    module = root / "Microsoft.PowerShell.Utility"
    module.mkdir(parents=True)
    (module / "Microsoft.PowerShell.Utility.psd1").write_text(
        "@{ GUID='1DA87E53-152B-403E-98DC-74D7B4D63D59'; ModuleVersion='7.0.0.0'; CompatiblePSEditions=@('Core'); "
        "PowerShellVersion='3.0'; NestedModules=@('Microsoft.PowerShell.Commands.Utility.dll'); FunctionsToExport=@(); "
        "CmdletsToExport=@('Add-Type','ConvertFrom-Json','ConvertTo-Json','Write-Host','Select-Object','Sort-Object',"
        "'Get-FileHash') }",
        encoding="ascii",
    )
    system = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "Modules"
    return {key: value for key, value in os.environ.items() if key.upper() != "PSMODULEPATH"} | {
        "PSMODULEPATH": f"{root};{system}"
    }


@windows
def test_the_check_runs_with_powershell_7s_modules_first_on_the_module_path(
    built: tuple[Path, dict[str, Any], dict[str, Piece]], tmp_path: Path
):
    root, _, _ = built
    env = powershell_7_module_path(tmp_path / "powershell-7-modules")
    # What Gradle started from PowerShell 7 hands a Windows PowerShell it runs: Get-FileHash is gone.
    probe = subprocess.run(
        [*POWERSHELL, "-Command", "Get-FileHash -LiteralPath $env:SYSTEMROOT\\win.ini"],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env=env,
    )
    assert "Get-FileHash" in probe.stderr and "is not recognized" in " ".join(probe.stderr.split())

    result = verify(root, runtime=write_runtime(tmp_path / "runtime"), env=env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "The runtime of the installer bundle is the payload of every self-contained JAR (2)." in result.stdout


# --- The Gradle side ------------------------------------------------------------------------------------------------


def test_the_release_tasks_take_every_other_versions_pieces_once_they_are_checked():
    build = (REPO_ROOT / "build.gradle").read_text(encoding="utf-8")
    script = (REPO_ROOT / "gradle" / "release-versions.gradle").read_text(encoding="utf-8")

    assert "apply from: 'gradle/release-versions.gradle'" in build
    staging = re.search(
        r"(?ms)^def stageReleaseArchiveTask = tasks.register\('stageReleaseArchive', Sync\) \{(.+?)^\}", build
    )
    assets = re.search(
        r"(?ms)^def stageReleaseAssetsTask = tasks.register\('stageReleaseAssets', Sync\) \{(.+?)^\}", build
    )
    archive = re.search(r"(?ms)^def releaseArchiveTask = tasks.register\('releaseArchive', Zip\) \{(.+?)^\}", build)
    assert staging is not None and assets is not None and archive is not None
    # The bundle: every other version's component beside the selected version's, after the check, and its runtime
    # compared with every self-contained JAR's payload.
    assert "dependsOn 'verifyReleaseComponents'" in staging.group(1)
    assert "from(component.thinJar) {" in staging.group(1)
    assert 'into "components/${component.loaderId}"' in staging.group(1)
    assert "checkReleaseComponents(layout.buildDirectory.dir('release/runtime').get().asFile)" in staging.group(1)
    # The assets: every other version's self-contained JAR beside the selected version's.
    assert "from(component.packagedJar)" in assets.group(1)
    # The bundle's name states the versions it carries, from the catalog.
    assert 'archiveBaseName.set("rtx-remix-renderer-${releaseMinecraftVersions.collect' in archive.group(1)
    # Each version's pieces are recorded by an invocation of that version, after its tests and package checks, for
    # the commit and tree it read before any task ran, and the record is refused if the checkout moved meanwhile.
    assert "tasks.register('releaseComponents')" in script
    assert "releaseSourceAtStart = releaseSourceState()" in script
    when_ready = script[script.index("gradle.taskGraph.whenReady") :]
    assert "releaseSourceAtStart = releaseSourceState()" in when_ready
    assert "def source = releaseSourceAtStart" in script
    assert "if (source == null || now != source) {" in script
    assert "The checkout changed while Minecraft ${selectedVersionId}'s release pieces were built" in script
    # The check itself reads the checkout afresh.
    check = re.search(r"(?ms)^ext\.checkReleaseComponents = \{(.+?)^\}", script)
    assert check is not None and "def source = releaseSourceState()" in check.group(1)
    assert '"${it.projectPath}:package"' in script
    assert '"${it.projectPath}:verifyInstallerThinJar"' in script
    assert "tasks.register('verifyReleaseComponents')" in script
    assert "outputs.upToDateWhen { false }" in script
    assert "['diff', '--binary', '--no-ext-diff', '--no-color', 'HEAD']" in script
    assert "packaging/verify-release-components.ps1" in script
    # Windows PowerShell runs the check with a module path of its own, whatever shell started Gradle.
    assert "environment = environment.findAll { name, value -> !name.equalsIgnoreCase('PSModulePath') }" in script
    assert re.search(r"(?m)^(?!\s*#).*Get-FileHash", VERIFIER.read_text(encoding="utf-8")) is None


def test_the_record_names_what_the_check_reads():
    script = (REPO_ROOT / "gradle" / "release-versions.gradle").read_text(encoding="utf-8")
    verifier = VERIFIER.read_text(encoding="utf-8")

    for key in ("minecraftVersion", "loader", "modVersion", "buildVersion", "commit", "tree", "thinJar", "packagedJar"):
        assert f"{key}:" in script, key
        assert re.search(rf"\$record\.{key}\b|\$record\.\$key", verifier), key
    assert "build/release-components.json" in script
    assert "$RECORD_FILE = 'release-components.json'" in verifier


# --- tools\rtx.bat release --------------------------------------------------------------------------------------------


def test_the_release_command_builds_every_other_version_then_assembles_in_the_default_one():
    assert release.gradle_invocations(REPO_ROOT) == [
        *(
            ["releaseComponents", f"-PmcVersion={version}"]
            for version in json.loads(CHECKOUT_PROJECT_STATE.read_text(encoding="utf-8"))["builtVersions"]
            if version != FORK_TARGET
        ),
        ["stageReleaseAssets", f"-PmcVersion={FORK_TARGET}"],
    ]


@pytest.mark.parametrize(
    ("built", "expected"),
    [
        (BOTH, [["releaseComponents", "-PmcVersion=26.4"], ["stageReleaseAssets", "-PmcVersion=26.3"]]),
        (
            ("26.4", FORK_TARGET),
            [["releaseComponents", "-PmcVersion=26.4"], ["stageReleaseAssets", "-PmcVersion=26.3"]],
        ),
        ((FORK_TARGET,), [["stageReleaseAssets", "-PmcVersion=26.3"]]),
        ((), [["stageReleaseAssets", "-PmcVersion=26.3"]]),
    ],
)
def test_the_release_command_follows_the_catalog(tmp_path: Path, built: tuple[str, ...], expected: list[list[str]]):
    checkout(tmp_path, *built)

    assert release.gradle_invocations(tmp_path) == expected


def test_a_dry_run_prints_the_invocations_as_powershell_takes_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    checkout(tmp_path, *BOTH)
    monkeypatch.setattr(util, "run", lambda *args, **kwargs: pytest.fail("a dry run runs nothing"))

    assert release.build_release(dry_run=True, project_dir=tmp_path) == 0

    assert capsys.readouterr().out.splitlines() == [
        "Release for Minecraft 26.3, 26.4, assembled by a build of Minecraft 26.3.",
        '> .\\gradlew.bat releaseComponents "-PmcVersion=26.4"',
        '> .\\gradlew.bat stageReleaseAssets "-PmcVersion=26.3"',
    ]


def test_the_release_command_runs_gradle_in_order_and_stops_at_a_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    checkout(tmp_path, *BOTH)
    calls: list[list[str]] = []

    def gradle(command: list[str], **kwargs: Any) -> None:
        calls.append(command)
        assert kwargs["cwd"] == tmp_path

    monkeypatch.setattr(util, "run", gradle)
    (tmp_path / "build" / "release-assets").mkdir(parents=True)
    (tmp_path / "build" / "release-assets" / "rtx-remix-renderer-0.1.4-mc26.3-fabric.jar").write_bytes(b"")

    assert release.build_release(project_dir=tmp_path) == 0

    gradlew = str(tmp_path / "gradlew.bat")
    assert calls == [
        [gradlew, "releaseComponents", "-PmcVersion=26.4", "--console=plain"],
        [gradlew, "stageReleaseAssets", "-PmcVersion=26.3", "--console=plain"],
    ]
    assert "  rtx-remix-renderer-0.1.4-mc26.3-fabric.jar" in capsys.readouterr().out.splitlines()

    def failing(command: list[str], **kwargs: Any) -> None:
        calls.append(command)
        raise RuntimeError("command failed (1)")

    calls.clear()
    monkeypatch.setattr(util, "run", failing)
    with pytest.raises(RuntimeError):
        release.build_release(project_dir=tmp_path)
    assert calls == [[gradlew, "releaseComponents", "-PmcVersion=26.4", "--console=plain"]]
