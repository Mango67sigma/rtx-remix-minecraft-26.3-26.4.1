# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""A Minecraft version that inherits another's sources (versions.<v>.sourceBase in project-state.json), whichever
versions those are.

Such a version compiles its base's Minecraft module, its base's loader module of the same loader id and its base's
renderer core beneath its own two modules. A file under an own source root hides the inherited file at the same path
relative to its root, versions/<v>/base-excludes.txt lists the inherited files the version does not compile, and
whatever two roots still both provide is an error. gradle/loader-module.gradle applies those rules to the selected
target and fails its build when one is broken. These tests hold the same rules for every declared version without a
build, and what the catalog's other readers make of the field."""

import copy
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from rtx_tools import loader_registry, version_catalog
from rtx_tools.loader_registry import ManifestError

from .target import FORK_TARGET, REPO_ROOT

CATALOG: dict[str, Any] = json.loads((REPO_ROOT / loader_registry.MANIFEST_NAME).read_text(encoding="utf-8-sig"))
VERSIONS: dict[str, Any] = CATALOG["versions"]
# Every declared version that names a sourceBase, with that base.
INHERITING = {version: entry["sourceBase"] for version, entry in VERSIONS.items() if "sourceBase" in entry}
# One case per loader module the build composes: an inheriting version and one of its loaders.
TARGETS = [(version, loader) for version in INHERITING for loader in VERSIONS[version]["loaders"]]

# The source roots of a module by kind, as gradle/loader-module.gradle lays them out.
MINECRAFT_ROOTS = {
    "main java": "main/java",
    "main resources": "main/resources",
    "test java": "test/java",
    "test resources": "test/resources",
}
LOADER_ROOTS = {kind: f"src/{path}" for kind, path in MINECRAFT_ROOTS.items()}
RENDERER_CORE_ROOTS = {"main java": "src", "main resources": "main/resources", "test java": "test"}
# Shared by every version and never overridden.
SHARED_ROOTS = {"main java": ["rtxremix-java/src"]}

MIXIN_PACKAGE = "com.nvidia.rtxremix.minecraft.mixin"
SHARED_MIXIN_CONFIG = "rtx-remix-renderer.mixins.json"
VERSION_MIXIN_CONFIG = "rtx-remix-renderer.version.mixins.json"
# The same rule as the transition ledger's, and upstream's CanonicalArchitectureTest.LOADER_IMPORT.
LOADER_IMPORT = re.compile(r"(?m)^\s*import\s+(?:static\s+)?net\.(?:fabricmc|minecraftforge|neoforged)\.")


def registry(version: str) -> loader_registry.LoaderRegistry:
    return loader_registry.load_registry(REPO_ROOT, minecraft_version=version)


def excludes_file(version: str) -> Path:
    return REPO_ROOT / "versions" / version / "base-excludes.txt"


def excluded_paths(version: str) -> list[str]:
    """The entries of the version's exclude list: every line that is neither blank nor a '#' comment."""
    path = excludes_file(version)
    if not path.is_file():
        return []
    lines = (line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def files_under(root: str) -> dict[str, Path]:
    """Every file under a repository-relative source root, by its path relative to that root."""
    directory = REPO_ROOT / root
    return {path.relative_to(directory).as_posix(): path for path in directory.rglob("*") if path.is_file()}


def own_roots(version: str, loader: str, kind: str) -> list[str]:
    entry = VERSIONS[version]
    return [
        f"{entry['loaders'][loader]['module']}/{LOADER_ROOTS[kind]}",
        f"{entry['minecraft']['module']}/{MINECRAFT_ROOTS[kind]}",
    ]


def inherited_roots(version: str, loader: str, kind: str) -> list[str]:
    base = VERSIONS[INHERITING[version]]
    roots = [
        f"{base['minecraft']['module']}/{MINECRAFT_ROOTS[kind]}",
        f"{base['loaders'][loader]['module']}/{LOADER_ROOTS[kind]}",
    ]
    if kind in RENDERER_CORE_ROOTS:
        roots.append(f"{registry(version).renderer_core}/{RENDERER_CORE_ROOTS[kind]}")
    return roots


def effective_files(version: str, loader: str, kind: str) -> dict[str, list[Path]]:
    """What the target's roots of a kind provide once own files hide inherited ones and the exclude list is applied:
    each root-relative path with every file that still provides it, which the build requires to be one."""
    excluded = set(excluded_paths(version))
    provided: dict[str, list[Path]] = {}
    for root in own_roots(version, loader, kind):
        for path, file in files_under(root).items():
            provided.setdefault(path, []).append(file)
    overridden = set(provided)
    for root in inherited_roots(version, loader, kind):
        for path, file in files_under(root).items():
            if path not in overridden and path not in excluded:
                provided.setdefault(path, []).append(file)
    for root in SHARED_ROOTS.get(kind, []):
        for path, file in files_under(root).items():
            provided.setdefault(path, []).append(file)
    return provided


def effective_resource(version: str, loader: str, name: str) -> Path:
    files = effective_files(version, loader, "main resources").get(name, [])
    assert len(files) == 1, f"Minecraft {version} needs exactly one {name} in its main resources, found {files}"
    return files[0]


def test_the_catalog_declares_a_version_that_inherits_the_fork_target():
    assert INHERITING, "no declared version names a sourceBase"
    assert set(INHERITING.values()) == {FORK_TARGET}


@pytest.mark.parametrize("version", list(VERSIONS))
def test_the_tools_read_source_base_and_the_renderer_core_that_follows_from_it(version: str):
    selected = registry(version)

    assert selected.source_base == INHERITING.get(version)
    if version in INHERITING:
        # No rendererCore of its own, so the base's: never NVIDIA's shared renderer-core/ by default.
        assert "rendererCore" not in VERSIONS[version]
        assert selected.renderer_core == registry(INHERITING[version]).renderer_core
        assert not (REPO_ROOT / "versions" / version / "renderer-core").exists()


@pytest.mark.parametrize(("version", "base"), list(INHERITING.items()))
def test_a_base_inherits_nothing_and_declares_every_loader_of_its_inheritor(version: str, base: str):
    assert base in VERSIONS and base != version
    assert "sourceBase" not in VERSIONS[base]
    assert set(VERSIONS[version]["loaders"]) <= set(VERSIONS[base]["loaders"])
    # The base's modules are where NVIDIA's layout puts them, which is where the build looks for them.
    assert VERSIONS[base]["minecraft"]["module"] == f"versions/{base}/minecraft"
    for loader in VERSIONS[version]["loaders"]:
        assert VERSIONS[base]["loaders"][loader]["module"] == f"versions/{base}/{loader}"


def base_is_itself(versions: dict[str, Any]) -> None:
    versions["26.4"]["sourceBase"] = "26.4"


def base_is_undeclared(versions: dict[str, Any]) -> None:
    versions["26.4"]["sourceBase"] = "9.9"


def base_is_not_a_string(versions: dict[str, Any]) -> None:
    versions["26.4"]["sourceBase"] = 26.3


def base_inherits_too(versions: dict[str, Any]) -> None:
    versions["26.3"]["sourceBase"] = "1.21.1"


def base_lacks_loaders(versions: dict[str, Any]) -> None:
    versions["1.21.1"]["sourceBase"] = "26.3"


def bad_base_core(versions: dict[str, Any]) -> None:
    versions["26.3"]["rendererCore"] = "../renderer-core"
    # Declared after 26.4, so the inheritor is the first to read its base's renderer core.
    versions["26.3"] = versions.pop("26.3")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (base_is_itself, "versions.26.4.sourceBase' must name another declared version"),
        (base_is_undeclared, "versions.26.4.sourceBase' must name another declared version"),
        (base_is_not_a_string, "versions.26.4.sourceBase' must be a non-empty string"),
        (base_inherits_too, "versions.26.4.sourceBase' names '26.3', which has a sourceBase of its own"),
        (base_lacks_loaders, "versions.1.21.1.sourceBase' names '26.3', which does not declare the loaders forge"),
        (bad_base_core, "versions.26.3.rendererCore' must be a repository-relative path"),
    ],
)
def test_the_tools_validate_source_base(tmp_path: Path, change: Callable[[dict[str, Any]], None], message: str):
    value = copy.deepcopy(CATALOG)
    change(value["versions"])
    (tmp_path / loader_registry.MANIFEST_NAME).write_text(json.dumps(value), encoding="utf-8")

    # Every declared version is validated on any load, whichever is selected.
    with pytest.raises(ManifestError, match=re.escape(message)):
        loader_registry.load_registry(tmp_path, minecraft_version="1.21.1")


def test_versions_reports_which_version_inherits_which(capsys: pytest.CaptureFixture[str]):
    report = version_catalog.report(REPO_ROOT)
    entries = {entry["version"]: entry for entry in report["versions"]}

    for version, entry in entries.items():
        assert entry.get("sourceBase") == INHERITING.get(version)
    for version, base in INHERITING.items():
        assert entries[version]["rendererCore"] == entries[base]["rendererCore"]

    version_catalog.print_report(report)
    lines = {line.split(":")[0].strip(): line for line in capsys.readouterr().out.splitlines()[1:]}
    for version in VERSIONS:
        line = lines[f"Minecraft {version}{' (default)' if version == report['defaultMinecraftVersion'] else ''}"]
        if version in INHERITING:
            assert f"; inherits the sources of Minecraft {INHERITING[version]}; Java " in line
        else:
            assert "inherits" not in line


@pytest.mark.parametrize("version", list(VERSIONS))
def test_only_an_inheriting_version_has_an_exclude_list(version: str):
    assert excludes_file(version).is_file() == (version in INHERITING)


@pytest.mark.parametrize(("version", "loader"), TARGETS)
def test_each_exclude_names_a_file_the_version_inherits_and_does_not_have(version: str, loader: str):
    text = excludes_file(version).read_text(encoding="utf-8-sig")
    assert text.startswith("#"), "the exclude list opens with the comment that states its rule"
    entries = excluded_paths(version)

    assert len(entries) == len(set(entries)), "an inherited file is excluded once"
    kinds = list(MINECRAFT_ROOTS)
    inherited = {
        path for kind in kinds for root in inherited_roots(version, loader, kind) for path in files_under(root)
    }
    own = {path for kind in kinds for root in own_roots(version, loader, kind) for path in files_under(root)}
    for entry in entries:
        segments = entry.split("/")
        assert "\\" not in entry and ":" not in entry, f"{entry}: a root-relative path with forward slashes"
        assert all(segment and segment not in (".", "..") for segment in segments), entry
        assert entry in inherited, f"{entry} names no file Minecraft {version} inherits"
        assert entry not in own, f"{entry} is excluded and Minecraft {version} has it too"


@pytest.mark.parametrize(("version", "loader"), TARGETS)
def test_no_two_roots_of_an_inheriting_version_provide_the_same_file(version: str, loader: str):
    for kind in MINECRAFT_ROOTS:
        twice = {path: files for path, files in effective_files(version, loader, kind).items() if len(files) > 1}
        assert not twice, f"{kind} of Minecraft {version}: override or exclude {sorted(twice)}"


@pytest.mark.parametrize(("version", "base"), list(INHERITING.items()))
def test_an_inheriting_minecraft_module_imports_a_loader_api_only_where_its_base_already_does(version: str, base: str):
    # The ledger of the base's Minecraft module lists the files that still import a loader API. A file of the
    # inheriting module may import one only by overriding a listed file, so the transitional state cannot grow there.
    assert base == FORK_TARGET, "the loader-import ledger is the fork target's"
    ledger = (Path(__file__).parent / "minecraft_loader_imports_ledger.txt").read_text(encoding="utf-8").splitlines()
    allowed = {line.strip() for line in ledger if line.strip() and not line.startswith("#")}
    module = REPO_ROOT / VERSIONS[version]["minecraft"]["module"]
    importing = {
        path.relative_to(module).as_posix()
        for path in module.rglob("*.java")
        if LOADER_IMPORT.search(path.read_text(encoding="utf-8"))
    }

    assert importing <= allowed, f"new loader imports in {module.relative_to(REPO_ROOT)}: {sorted(importing - allowed)}"


def mixin_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def listed_mixins(config: dict[str, Any]) -> list[str]:
    return [name for key in ("mixins", "client", "server") for name in config.get(key, [])]


@pytest.mark.parametrize(("version", "loader"), TARGETS)
def test_each_version_lists_its_own_mixins_in_a_config_shaped_like_the_shared_one(version: str, loader: str):
    # rtx-remix-renderer.mixins.json lists the mixins every version compiles. A mixin only one version has is listed
    # in that version's rtx-remix-renderer.version.mixins.json, at the same path in both Minecraft modules, so the
    # inheriting version's copy hides its base's.
    base = INHERITING[version]
    shared = mixin_config(effective_resource(version, loader, SHARED_MIXIN_CONFIG))
    assert shared["package"] == MIXIN_PACKAGE
    for owner in (version, base):
        resources = REPO_ROOT / VERSIONS[owner]["minecraft"]["module"] / "main" / "resources"
        own = mixin_config(resources / VERSION_MIXIN_CONFIG)
        for key in ("required", "minVersion", "package", "compatibilityLevel", "plugin", "injectors"):
            assert own.get(key) == shared.get(key), f"{key} of {VERSION_MIXIN_CONFIG} for Minecraft {owner}"
        assert own["compatibilityLevel"] == f"JAVA_{VERSIONS[owner]['minecraft']['javaTarget']}"
        assert not set(listed_mixins(own)) & set(listed_mixins(shared)), "a mixin is listed in one config"
    assert effective_resource(version, loader, VERSION_MIXIN_CONFIG).is_relative_to(REPO_ROOT / "versions" / version)

    metadata = json.loads(
        effective_resource(version, loader, VERSIONS[version]["loaders"][loader]["metadataFile"]).read_text("utf-8")
    )
    assert metadata["mixins"][:2] == [SHARED_MIXIN_CONFIG, VERSION_MIXIN_CONFIG]


@pytest.mark.parametrize(("version", "loader"), TARGETS)
def test_the_mixins_a_version_lists_are_the_mixin_sources_it_compiles(version: str, loader: str):
    # A config that lists a class the version excludes, or misses one it compiles, fails only at launch. The same
    # holds for the base, which MixinPackageBoundaryTest checks on its compiled classes.
    sources = effective_files(version, loader, "main java")
    resources = effective_files(version, loader, "main resources")
    metadata = json.loads(
        effective_resource(version, loader, VERSIONS[version]["loaders"][loader]["metadataFile"]).read_text("utf-8")
    )
    listed: dict[str, set[str]] = {}
    for name in metadata["mixins"]:
        assert name in resources, f"Minecraft {version} registers {name} and has no such resource"
        config = mixin_config(effective_resource(version, loader, name))
        listed.setdefault(config["package"], set()).update(listed_mixins(config))

    for package, names in listed.items():
        directory = package.replace(".", "/")
        compiled = {
            path[len(directory) + 1 : -len(".java")]
            for path in sources
            if path.startswith(f"{directory}/") and path.endswith(".java") and "/" not in path[len(directory) + 1 :]
        }
        assert names == compiled, f"mixins of {package} for Minecraft {version}"


FABRIC_MODULE_SCRIPT = "gradle/fabric-module.gradle"
FORK_FABRIC_PLUGIN = "net.fabricmc.fabric-loom"


def fork_fabric_modules() -> list[str]:
    """The Fabric modules of the fork's own versions: those on Loom's non-remapping plugin. NVIDIA's 1.21.1 Fabric
    module keeps its own build script."""
    return [
        entry["loaders"]["fabric"]["module"]
        for entry in VERSIONS.values()
        if entry["loaders"].get("fabric", {}).get("gradlePlugin", {}).get("id") == FORK_FABRIC_PLUGIN
    ]


def test_the_forks_fabric_modules_are_the_fork_target_and_its_inheritors():
    expected = {VERSIONS[version]["loaders"]["fabric"]["module"] for version in (FORK_TARGET, *INHERITING)}
    assert set(fork_fabric_modules()) == expected


@pytest.mark.parametrize("module", fork_fabric_modules())
def test_a_fabric_module_keeps_only_its_plugins_its_optional_mods_and_the_shared_script(module: str):
    build = (REPO_ROOT / module / "build.gradle").read_text(encoding="utf-8")
    code = re.sub(r"(?s)/\*.*?\*/", "", build)
    code = "\n".join(line for line in code.splitlines() if line.strip() and not line.strip().startswith("//"))

    statement = re.fullmatch(
        r"plugins \{\n"
        r"    id 'net\.fabricmc\.fabric-loom'\n"
        r"    id 'java'\n"
        r"\}\n"
        r"apply from: rootProject\.file\('gradle/fabric-module\.gradle'\)\n"
        r"dependencies \{\n"
        r'    compileOnly "maven\.modrinth:distanthorizons:[^"\s]+"\n'
        r'    compileOnly "maven\.modrinth:entityculling:[^"\s]+"\n'
        r"\}",
        code,
    )
    assert statement is not None, f"{module}/build.gradle holds more than its plugins, optional mods and the apply"
    # What the modules share is in the shared script, so in none of them.
    shared = (REPO_ROOT / FABRIC_MODULE_SCRIPT).read_text(encoding="utf-8")
    for owned in ("apply from: rootProject.file('gradle/loader-module.gradle')", "loom {", "vmArgs", "stageFabricApi"):
        assert owned in shared, owned


def test_the_shared_fabric_script_resolves_module_files_through_the_source_roots():
    # A module that inherits another's sources may have no access widener of its own, and sits in its own directory.
    shared = (REPO_ROOT / FABRIC_MODULE_SCRIPT).read_text(encoding="utf-8")
    convention = (REPO_ROOT / "gradle" / "loader-module.gradle").read_text(encoding="utf-8")

    assert "accessWidenerPath = effectiveSourceFile('mainResources', 'rtx-remix-renderer.accesswidener')" in shared
    assert "ext.effectiveSourceFile = " in convention
    assert "file('src/main/resources" not in shared
    assert "runDir clientRunDir" in shared
    assert "'../../../run'" not in shared
    assert "tasks.register('printSourceRoots')" in convention


def test_the_build_fails_on_a_broken_exclude_and_on_a_duplicate():
    # The three failures of the source rules, each named in the build's own words.
    convention = (REPO_ROOT / "gradle" / "loader-module.gradle").read_text(encoding="utf-8")

    for failure in (
        "names no file that ${targetName} inherits from Minecraft",
        "is excluded, and ${targetName} also has it as",
        "Two source roots of ${targetName} provide the same file",
    ):
        assert failure in convention, failure


def test_jvm_tests_take_the_targets_source_roots_from_the_build():
    # gradle/loader-module.gradle names the selected target's roots to every Test task, TargetSources reads them, and
    # no test names a versions/<version>/ directory itself.
    convention = (REPO_ROOT / "gradle" / "loader-module.gradle").read_text(encoding="utf-8")
    helper = (
        REPO_ROOT / "versions" / FORK_TARGET / "minecraft/test/java/com/nvidia/rtxremix/minecraft/TargetSources.java"
    ).read_text(encoding="utf-8")
    for name in ("rtxremix.target.minecraftVersion", "rtxremix.target.excludedSources"):
        assert f"systemProperty '{name}'" in convention, name
        assert f'"{name}"' in helper, name
    assert 'systemProperty "rtxremix.target.sourceRoots.${kind}"' in convention
    assert '"rtxremix.target.sourceRoots."' in helper
    for kind in ("mainJava", "mainResources"):
        assert f"{kind}: [title: " in convention, kind
        assert f'"{kind}"' in helper, kind

    version_directory = re.compile(r'"versions"|versions[/\\]+\d')
    naming = []
    for version in (FORK_TARGET, *INHERITING):
        for root in ("minecraft/test", "fabric/src/test", "renderer-core/test"):
            directory = REPO_ROOT / "versions" / version / root
            naming += [path for path in directory.rglob("*.java") if version_directory.search(path.read_text("utf-8"))]
    assert not naming, f"these tests name a versions/<version>/ directory: {naming}"


# What a Java declaration may carry before its type and name.
JAVA_MODIFIERS = set(
    "public protected private static final abstract synchronized native default strictfp sealed non-sealed".split()
)
ANNOTATION = re.compile(r"@[\w.]+(?:\s*\([^()]*\))?")


def java_without_comments_and_literals(source: str) -> str:
    """The source without comments, and with every string, text block and char literal emptied."""
    out: list[str] = []
    i, n = 0, len(source)
    while i < n:
        if source.startswith("/*", i):
            end = source.find("*/", i + 2)
            i = n if end < 0 else end + 2
            out.append(" ")
        elif source.startswith("//", i):
            end = source.find("\n", i)
            i = n if end < 0 else end
        elif source.startswith('"""', i):
            end = source.find('"""', i + 3)
            i = n if end < 0 else end + 3
            out.append('""')
        elif source[i] in "\"'":
            quote, j = source[i], i + 1
            while j < n and source[j] != quote:
                j += 2 if source[j] == "\\" else 1
            out.append(quote * 2)
            i = j + 1
        else:
            out.append(source[i])
            i += 1
    return "".join(out)


def top_level_declarations(source: str) -> list[str]:
    """The member declarations of the file's top-level type, each without its body or initializer."""
    depth, text = 0, []
    for ch in java_without_comments_and_literals(source):
        if ch == "{":
            if depth == 1:
                text.append(";")
            depth += 1
        elif ch == "}":
            depth -= 1
        elif depth == 1:
            text.append(ch)
    return [statement.strip() for statement in "".join(text).split(";") if statement.strip()]


def without_type_parameters(text: str) -> str:
    """text without a leading <...> type parameter list, which may nest."""
    if not text.startswith("<"):
        return text
    depth = 0
    for index, ch in enumerate(text):
        depth += {"<": 1, ">": -1}.get(ch, 0)
        if depth == 0:
            return text[index + 1 :].strip()
    return text


def simple_type(text: str) -> str:
    """A type as written, without annotations, whitespace or package qualifiers, which differ when a class moved."""
    text = re.sub(r"\s+", "", ANNOTATION.sub("", text))
    return re.sub(r"\b(?:[a-z_]\w*\.)+(?=[A-Z])", "", text)


def parameter_types(parameters: str) -> tuple[str, ...]:
    parts, depth, current = [], 0, []
    for ch in parameters:
        depth += {"<": 1, ">": -1}.get(ch, 0)
        if ch == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
    parts.append("".join(current))
    types = []
    for part in (ANNOTATION.sub(" ", part).replace("final ", " ").strip() for part in parts):
        if part:
            types.append(simple_type(part.rsplit(None, 1)[0]))
    return tuple(types)


def visible_signatures(path: Path) -> set[tuple[str, str, str, tuple[str, ...]]]:
    """The public, protected and package-private methods and constructors the file's top-level type declares, as
    (static, return type, name, parameter types). An @Override implements its supertype's contract, which is the
    Minecraft version's own, so it is no part of what the class offers the code its versions share."""
    signatures = set()
    for declaration in top_level_declarations(path.read_text(encoding="utf-8")):
        match = re.fullmatch(r"(.*?)\b(\w+)\s*\((.*)\)\s*(?:throws\s+[\w.,\s]+)?(?:default\s+.*)?", declaration, re.S)
        if not match or "=" in match.group(1) or "@Override" in match.group(1):
            continue
        head, name, parameters = match.groups()
        words = ANNOTATION.sub(" ", head).split()
        if "private" in words or not words and not name[:1].isupper():
            continue
        if {"class", "interface", "enum", "record", "new", "return"} & set(words):
            continue
        result = without_type_parameters(" ".join(word for word in words if word not in JAVA_MODIFIERS))
        signatures.add(("static" if "static" in words else "", simple_type(result), name, parameter_types(parameters)))
    return signatures


def overriding_sources(version: str, loader: str) -> list[tuple[Path, Path]]:
    """Each main Java file of the version's own roots that hides an inherited one, with the file it hides."""
    pairs = []
    for own_root in own_roots(version, loader, "main java"):
        for path, own in files_under(own_root).items():
            if not path.endswith(".java"):
                continue
            for inherited_root in inherited_roots(version, loader, "main java"):
                inherited = REPO_ROOT / inherited_root / path
                if inherited.is_file():
                    pairs.append((own, inherited))
    return pairs


@pytest.mark.parametrize(("version", "loader"), TARGETS)
def test_a_class_that_overrides_its_base_keeps_the_signatures_the_shared_code_calls(version: str, loader: str):
    # A class a version holds in place of its base's (a seam, or a whole-file variant) is called by the code both
    # versions compile, so it declares every public, protected and package-private method and constructor of the
    # base's class, with the same parameter types. It may add members only it calls. A mixin is left out: its members
    # are reached through the mixin's own interfaces and hooks, which may differ with the vanilla class it targets.
    mixin_directory = MIXIN_PACKAGE.replace(".", "/") + "/"
    pairs = overriding_sources(version, loader)
    assert pairs, f"Minecraft {version} overrides no class of its base"
    lost = {}
    for own, inherited in pairs:
        if mixin_directory in own.as_posix():
            continue
        missing = visible_signatures(inherited) - visible_signatures(own)
        if missing:
            lost[own.relative_to(REPO_ROOT).as_posix()] = sorted(missing)
    assert not lost, f"these classes of Minecraft {version} drop signatures their base class has: {lost}"


def test_signatures_are_read_from_declarations_only():
    # The reader the seam test relies on, over a class that has every kind of member it must tell apart.
    source = """
        package example;
        /** A doc comment that mentions void ignored(int x); */
        public final class Seam<T> extends Base {
            private static final String TEXT = "static void fromString(int x) {}";
            static int count;
            Seam(T value, int count) { super(value); }
            public static <K extends Comparable<K>, V> java.util.Map<K, V> map(@Nullable K key, final V value) {
                return null;
            }
            static net.minecraft.world.level.block.state.BlockState state(java.util.List<? extends T> list) {
                return null;
            }
            protected abstract void hook();
            @Override
            public String toString() { return TEXT; }
            private static void hidden(int value) {}
            static final class Nested { public void inner() {} }
            interface Callback { void call(int a, int b); }
        }
    """
    path = Path(__file__).parent / "__pycache__" / "SeamSignatureSample.java"
    path.parent.mkdir(exist_ok=True)
    path.write_text(source, encoding="utf-8")
    try:
        assert visible_signatures(path) == {
            ("", "", "Seam", ("T", "int")),
            ("static", "Map<K,V>", "map", ("K", "V")),
            ("static", "BlockState", "state", ("List<?extendsT>",)),
            ("", "void", "hook", ()),
        }
    finally:
        path.unlink()
