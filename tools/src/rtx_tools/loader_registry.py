# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Typed loader catalog read from the repository's project-state manifest."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

from .benchmark import util

SCHEMA = "multi-version/v1"
MANIFEST_NAME = "project-state.json"
PROJECT_STATE_PATH = util.PROJECT_DIR / MANIFEST_NAME
DEFAULT_RENDERER_CORE = "renderer-core"


class ManifestError(RuntimeError):
    """A project-state manifest is missing or does not satisfy the tooling contract."""


@dataclass(frozen=True)
class PrismComponent:
    uid: str
    name: str
    version: str


@dataclass(frozen=True)
class Loader:
    id: str
    display_name: str
    module: str
    gradle_project_path: str
    provider: str
    development_jar_dir: str
    development_jar_pattern: str
    packaged_jar_dir: str
    packaged_jar_pattern: str
    installed_jar: str
    builtin_resource_pack: str
    build_task: str
    test_task: str
    package_task: str
    prepare_tasks: tuple[str, ...]
    prism: PrismComponent
    support_tier: str
    coordinate: str
    version: str
    version_range: str
    api_coordinate: str | None
    api_version: str | None
    api_version_range: str | None
    gradle_plugin_version: str
    gradle_plugin_id: str
    metadata_file: str
    archive_base_name: str
    package_source_task: str
    # Whether the target's options.txt lists builtin_resource_pack. A loader that keeps mod resources in a hidden pack
    # (Fabric API on 26.3) never has it listed, so the tools never write the id and drop a stale one.
    builtin_resource_pack_listed: bool = True

    def release_archive_base_name(self, mod_id: str, minecraft_version: str) -> str:
        return f"{mod_id}-{self.id}-mc{minecraft_version}"

    def project_path(self, project_dir: Path, value: str) -> Path:
        return project_dir.joinpath(*Path(value).parts)


@dataclass(frozen=True)
class LoaderRegistry:
    loaders: tuple[Loader, ...]
    default_id: str
    support_tier: str
    mod_id: str
    mod_group: str
    mod_version: str
    mod_display_name: str
    minecraft_version: str
    minecraft_module: str
    minecraft_version_range: str
    java_target: int
    minecraft_data_version: int
    host_graphics_backend: str
    available_versions: tuple[str, ...]
    default_version: str
    architectures: tuple[str, ...]
    # Fork: the version's catalog key, which names its modules, -PmcVersion and its place in builtVersions. The fork's
    # minecraft_version is the key or a patch release of it, the release the version builds against (26.4.1 for 26.4).
    version_id: str
    # Fork: the Minecraft releases the version's JAR runs on, oldest first (minecraft.acceptedVersions, or
    # minecraft_version alone when the catalog lists none).
    minecraft_accepted_versions: tuple[str, ...]
    # The repository-relative renderer core this version compiles (versions.<v>.rendererCore).
    renderer_core: str = DEFAULT_RENDERER_CORE
    # The resource pack format the target's packs declare (min_format = max_format), or None to keep a pack's own.
    resource_pack_format: int | None = None
    # The versions this checkout builds, tests and releases (root builtVersions; absent means every declared one).
    built_versions: tuple[str, ...] = ()
    # The declared version whose sources this version compiles beneath its own (versions.<v>.sourceBase), or None.
    source_base: str | None = None

    @property
    def built(self) -> bool:
        """Whether this checkout builds the selected version, rather than only declaring it."""
        return self.version_id in self.built_versions

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(loader.id for loader in self.loaders)

    # Fork: Gradle selects a version by its catalog key, which a version built against a patch release does not share
    # with its minecraft_version.
    @property
    def target_arguments(self) -> tuple[str, str]:
        return (f"-PmcVersion={self.version_id}", f"-Ploader={self.default_id}")

    def gradle_arguments(self, loader_id: str) -> tuple[str, str]:
        loader = self.get(loader_id)
        return (f"-PmcVersion={self.version_id}", f"-Ploader={loader.id}")

    def get(self, loader_id: str) -> Loader:
        normalized = loader_id.strip().lower()
        for loader in self.loaders:
            if loader.id == normalized:
                return loader
        choices = ", ".join(self.ids)
        raise ManifestError(f"Unknown mod loader {loader_id!r}; project-state.json declares: {choices}")


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ManifestError(f"project-state.json field '{field}' must be an object")
    return value


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"project-state.json field '{field}' must be a non-empty string")
    return value.strip()


def _relative(value: Any, field: str) -> str:
    text = _string(value, field).replace("\\", "/")
    path = Path(text)
    if path.is_absolute() or ".." in path.parts:
        raise ManifestError(f"project-state.json field '{field}' must be a repository-relative path")
    return text


def _strings(value: Any, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ManifestError(f"project-state.json field '{field}' must be an array of strings")
    return tuple(_string(item, f"{field}[{index}]") for index, item in enumerate(value))


def _integer(value: Any, field: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ManifestError(f"project-state.json field '{field}' must be a positive integer")
    return value


def _boolean(value: Any, field: str, default: bool) -> bool:
    if value is None:
        return default
    if not isinstance(value, bool):
        raise ManifestError(f"project-state.json field '{field}' must be true or false")
    return value


def _choice(value: Any, field: str, choices: set[str]) -> str:
    text = _string(value, field)
    if text not in choices:
        raise ManifestError(f"project-state.json field '{field}' must be one of: {', '.join(sorted(choices))}")
    return text


def _loader(loader_id: str, value: Any, *, version_id: str, version_field: str) -> Loader:
    field = f"{version_field}.loaders.{loader_id}"
    data = _object(value, field)
    artifact = _object(data.get("developmentArtifact"), f"{field}.developmentArtifact")
    packaged_artifact = _object(data.get("packagedArtifact"), f"{field}.packagedArtifact")
    gradle = _object(data.get("gradle"), f"{field}.gradle")
    prism = _object(data.get("prism"), f"{field}.prism")
    runtime = data.get("loader")
    runtime = _object(runtime, f"{field}.loader")
    api_value = data.get("api")
    api = _object(api_value, f"{field}.api") if api_value is not None else None
    gradle_plugin = _object(data.get("gradlePlugin"), f"{field}.gradlePlugin")
    normalized = loader_id.strip().lower()
    if normalized != loader_id or re.fullmatch(r"[a-z][a-z0-9-]*", normalized) is None:
        raise ManifestError(f"project-state.json loader key {loader_id!r} must be a lowercase slug")
    declared_id = data.get("id")
    if declared_id is not None and declared_id != loader_id:
        raise ManifestError(f"project-state.json loader key {loader_id!r} disagrees with entry id {declared_id!r}")
    module = _relative(data.get("module"), f"{field}.module")
    expected_module = f"versions/{version_id}/{loader_id}"
    if module != expected_module:
        raise ManifestError(f"project-state.json field '{field}.module' must be {expected_module!r}")
    project_path = _string(data.get("projectPath"), f"{field}.projectPath")
    expected_project_path = ":" + module.replace("/", ":")
    if project_path != expected_project_path:
        raise ManifestError(f"project-state.json field '{field}.projectPath' must match module {module!r}")
    provider = _string(data.get("provider"), f"{field}.provider")
    if re.fullmatch(r"[a-z][a-z0-9-]*", provider) is None:
        raise ManifestError(f"project-state.json field '{field}.provider' must be a lowercase slug")
    development_directory = _relative(artifact.get("directory"), f"{field}.developmentArtifact.directory")
    if not development_directory.startswith(f"{module}/"):
        raise ManifestError(
            f"project-state.json field '{field}.developmentArtifact.directory' must be under module {module!r}"
        )
    packaged_directory = _relative(packaged_artifact.get("directory"), f"{field}.packagedArtifact.directory")
    if not packaged_directory.startswith(f"{module}/"):
        raise ManifestError(
            f"project-state.json field '{field}.packagedArtifact.directory' must be under module {module!r}"
        )
    build_task = _string(gradle.get("build"), f"{field}.gradle.build")
    test_task = _string(gradle.get("test"), f"{field}.gradle.test")
    package_task = _string(gradle.get("package"), f"{field}.gradle.package")
    prepare_tasks = _strings(gradle.get("prepare"), f"{field}.gradle.prepare")
    for name, task in (
        ("build", build_task),
        ("test", test_task),
        ("package", package_task),
        *((f"prepare[{index}]", task) for index, task in enumerate(prepare_tasks)),
    ):
        if not task.startswith(f"{project_path}:"):
            raise ManifestError(f"project-state.json field '{field}.gradle.{name}' must belong to {project_path!r}")
    loader_version = _string(runtime.get("version"), f"{field}.loader.version")
    prism_version = _string(prism.get("version"), f"{field}.prism.version")
    if prism_version != loader_version:
        raise ManifestError(f"project-state.json field '{field}.prism.version' must match loader.version")
    installed_jar = _string(data.get("installedJar"), f"{field}.installedJar")
    if Path(installed_jar).name != installed_jar or not installed_jar.lower().endswith(".jar"):
        raise ManifestError(f"project-state.json field '{field}.installedJar' must be a JAR file name without a path")
    return Loader(
        id=normalized,
        display_name=_string(data.get("displayName"), f"{field}.displayName"),
        module=module,
        gradle_project_path=project_path,
        provider=provider,
        development_jar_dir=development_directory,
        development_jar_pattern=_string(artifact.get("pattern"), f"{field}.developmentArtifact.pattern"),
        packaged_jar_dir=packaged_directory,
        packaged_jar_pattern=_string(packaged_artifact.get("pattern"), f"{field}.packagedArtifact.pattern"),
        installed_jar=installed_jar,
        builtin_resource_pack=_string(data.get("builtinResourcePack"), f"{field}.builtinResourcePack"),
        build_task=build_task,
        test_task=test_task,
        package_task=package_task,
        prepare_tasks=prepare_tasks,
        prism=PrismComponent(
            uid=_string(prism.get("uid"), f"{field}.prism.uid"),
            name=_string(prism.get("name"), f"{field}.prism.name"),
            version=prism_version,
        ),
        support_tier=_choice(
            data.get("supportTier"),
            f"{field}.supportTier",
            {"active", "maintenance", "experimental", "archived"},
        ),
        coordinate=_string(runtime.get("coordinate"), f"{field}.loader.coordinate"),
        version=loader_version,
        version_range=_string(runtime.get("versionRange"), f"{field}.loader.versionRange"),
        api_coordinate=_string(api.get("coordinate"), f"{field}.api.coordinate") if api is not None else None,
        api_version=_string(api.get("version"), f"{field}.api.version") if api is not None else None,
        api_version_range=_string(api.get("versionRange"), f"{field}.api.versionRange") if api is not None else None,
        gradle_plugin_version=_string(gradle_plugin.get("version"), f"{field}.gradlePlugin.version"),
        gradle_plugin_id=_string(gradle_plugin.get("id"), f"{field}.gradlePlugin.id"),
        metadata_file=_string(data.get("metadataFile"), f"{field}.metadataFile"),
        archive_base_name=_string(data.get("archiveBaseName"), f"{field}.archiveBaseName"),
        package_source_task=_string(data.get("packageSourceTask"), f"{field}.packageSourceTask"),
        builtin_resource_pack_listed=_boolean(
            data.get("builtinResourcePackListed"), f"{field}.builtinResourcePackListed", True
        ),
    )


def _version_registry(
    root: dict[str, Any],
    version_id: str,
    value: Any,
    *,
    available_versions: tuple[str, ...],
    default_version: str,
    source: str,
    architectures: tuple[str, ...],
    built_versions: tuple[str, ...] = (),
) -> LoaderRegistry:
    field = f"versions.{version_id}"
    version = _object(value, field)
    raw_loaders = _object(version.get("loaders"), f"{field}.loaders")
    if not raw_loaders:
        raise ManifestError(f"{source} field '{field}.loaders' must declare at least one loader")
    loaders = tuple(
        _loader(loader_id, data, version_id=version_id, version_field=field) for loader_id, data in raw_loaders.items()
    )
    default_id = _string(version.get("defaultLoader"), f"{field}.defaultLoader")
    mod = _object(root.get("mod"), "mod")
    minecraft = _object(version.get("minecraft"), f"{field}.minecraft")
    mod_id = _string(mod.get("id"), "mod.id")
    mod_group = _string(mod.get("group"), "mod.group")
    mod_version = _string(mod.get("version"), "mod.version")
    if re.fullmatch(r"[a-z][a-z0-9-]*", mod_id) is None:
        raise ManifestError("project-state.json field 'mod.id' must be a lowercase slug")
    if re.fullmatch(r"[A-Za-z0-9_.-]+", mod_group) is None:
        raise ManifestError("project-state.json field 'mod.group' is malformed")
    if re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", mod_version) is None:
        raise ManifestError("project-state.json field 'mod.version' is malformed")
    for loader in loaders:
        expected_pattern = f"{mod_id}-{{modVersion}}-mc{{minecraftVersion}}-{loader.id}-{{architecture}}.jar"
        if loader.packaged_jar_pattern != expected_pattern:
            raise ManifestError(
                f"project-state.json packaged artifact pattern for {version_id}/{loader.id} "
                f"must be {expected_pattern!r}"
            )
    minecraft_version = _string(minecraft.get("version"), f"{field}.minecraft.version")
    # Fork: the release the version builds against is its key or a patch release of it, as 26.4.1 is for 26.4.
    if patch_of_release(minecraft_version, version_id) is None:
        raise ManifestError(
            f"project-state.json field '{field}.minecraft.version' must be version key {version_id!r} or a patch "
            "release of it"
        )
    if re.fullmatch(r"\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?", minecraft_version) is None:
        raise ManifestError(f"project-state.json field '{field}.minecraft.version' is malformed")
    accepted_versions = _accepted_versions(minecraft.get("acceptedVersions"), version_id, minecraft_version, field)
    minecraft_module = _relative(minecraft.get("module"), f"{field}.minecraft.module")
    expected_minecraft_module = f"versions/{version_id}/minecraft"
    if minecraft_module != expected_minecraft_module:
        raise ManifestError(
            f"project-state.json field '{field}.minecraft.module' must be {expected_minecraft_module!r}"
        )
    java_target = _integer(minecraft.get("javaTarget"), f"{field}.minecraft.javaTarget")
    if java_target < 8:
        raise ManifestError(f"project-state.json field '{field}.minecraft.javaTarget' must be at least 8")
    host_graphics_backend = _string(minecraft.get("hostGraphicsBackend"), f"{field}.minecraft.hostGraphicsBackend")
    if re.fullmatch(r"[a-z][a-z0-9-]*", host_graphics_backend) is None:
        raise ManifestError(
            f"project-state.json field '{field}.minecraft.hostGraphicsBackend' must be a lowercase slug"
        )
    source_base = _source_base(root, version_id, version, tuple(raw_loaders), source=source)
    # A version with a sourceBase compiles its base's renderer core unless it names one.
    renderer_core_field = f"{field}.rendererCore"
    renderer_core_value = version.get("rendererCore")
    if renderer_core_value is None and source_base is not None:
        renderer_core_field = f"versions.{source_base}.rendererCore"
        renderer_core_value = root["versions"][source_base].get("rendererCore")
    renderer_core = (
        DEFAULT_RENDERER_CORE
        if renderer_core_value is None
        else _relative(renderer_core_value, renderer_core_field).rstrip("/")
    )
    pack_format_value = minecraft.get("resourcePackFormat")
    resource_pack_format = (
        None if pack_format_value is None else _integer(pack_format_value, f"{field}.minecraft.resourcePackFormat")
    )
    registry = LoaderRegistry(
        loaders=loaders,
        default_id=default_id,
        support_tier=_choice(
            version.get("supportTier"),
            f"{field}.supportTier",
            {"primary", "active", "maintenance", "archived"},
        ),
        mod_id=mod_id,
        mod_group=mod_group,
        mod_version=mod_version,
        mod_display_name=_string(mod.get("displayName"), "mod.displayName"),
        minecraft_version=minecraft_version,
        minecraft_module=minecraft_module,
        minecraft_version_range=_string(minecraft.get("versionRange"), f"{field}.minecraft.versionRange"),
        java_target=java_target,
        minecraft_data_version=_integer(minecraft.get("dataVersion"), f"{field}.minecraft.dataVersion"),
        host_graphics_backend=host_graphics_backend,
        available_versions=available_versions,
        default_version=default_version,
        architectures=architectures,
        version_id=version_id,
        minecraft_accepted_versions=accepted_versions,
        renderer_core=renderer_core,
        resource_pack_format=resource_pack_format,
        built_versions=built_versions or available_versions,
        source_base=source_base,
    )
    if default_id not in registry.ids:
        raise ManifestError(f"{source} {field}.defaultLoader {default_id!r} is not present in loaders")
    if len({loader.module for loader in loaders}) != len(loaders):
        raise ManifestError(f"{source} {field} loader module values must be unique")
    if len({loader.gradle_project_path for loader in loaders}) != len(loaders):
        raise ManifestError(f"{source} {field} loader projectPath values must be unique")
    installed_jars = [loader.installed_jar.lower() for loader in loaders]
    if len(set(installed_jars)) != len(installed_jars):
        raise ManifestError(f"{source} {field} loader installedJar values must be unique")
    return registry


def patch_of_release(release: str, version_id: str) -> int | None:
    """Fork: the patch number of a Minecraft release in the release line version key `version_id` names: 0 for the key
    itself, N for the key followed by .N (26.4.1 is patch 1 of 26.4), and None for any other release."""
    if release == version_id:
        return 0
    match = re.fullmatch(re.escape(version_id) + r"\.(\d+)", release)
    return int(match.group(1)) if match else None


def _accepted_versions(value: Any, version_id: str, minecraft_version: str, field: str) -> tuple[str, ...]:
    """Fork: versions.<v>.minecraft.acceptedVersions, the Minecraft releases the version's JAR runs on, oldest first:
    each the key or a patch release of it, minecraft.version among them. The loader metadata depends on exactly these
    (gradle/loader-module.gradle). Absent means minecraft.version alone."""
    if value is None:
        return (minecraft_version,)
    accepted = _strings(value, f"{field}.minecraft.acceptedVersions")
    patches = [patch for release in accepted if (patch := patch_of_release(release, version_id)) is not None]
    if (
        not accepted
        or len(patches) != len(accepted)
        or any(later <= earlier for earlier, later in pairwise(patches))
        or minecraft_version not in accepted
    ):
        raise ManifestError(
            f"project-state.json field '{field}.minecraft.acceptedVersions' must list, oldest first and each once, "
            f"releases that are version key {version_id!r} or patch releases of it, minecraft.version "
            f"{minecraft_version!r} among them"
        )
    return accepted


def _source_base(
    root: dict[str, Any], version_id: str, version: dict[str, Any], loader_ids: tuple[str, ...], *, source: str
) -> str | None:
    """versions.<v>.sourceBase: another declared version, itself without a sourceBase, that declares every loader id
    this version declares. Gradle compiles that version's Minecraft module, its loader modules and its renderer core
    beneath this version's own modules, which override them file by file (gradle/loader-module.gradle)."""
    value = version.get("sourceBase")
    if value is None:
        return None
    field = f"versions.{version_id}.sourceBase"
    base_id = _string(value, field)
    base = root["versions"].get(base_id)
    if base_id == version_id or not isinstance(base, dict):
        raise ManifestError(f"{source} field '{field}' must name another declared version, got {base_id!r}")
    if base.get("sourceBase") is not None:
        raise ManifestError(
            f"{source} field '{field}' names {base_id!r}, which has a sourceBase of its own; a version inherits "
            "from a version that inherits nothing"
        )
    base_loaders = base.get("loaders")
    declared_by_base = base_loaders if isinstance(base_loaders, dict) else {}
    missing = [loader_id for loader_id in loader_ids if loader_id not in declared_by_base]
    if missing:
        raise ManifestError(
            f"{source} field '{field}' names {base_id!r}, which does not declare the loaders {', '.join(missing)}"
        )
    return base_id


def _built_versions(
    value: Any, available_versions: tuple[str, ...], default_version: str, *, source: str
) -> tuple[str, ...]:
    """The root builtVersions: the declared versions this checkout builds. Absent means every declared version."""
    if value is None:
        return available_versions
    built = _strings(value, "builtVersions")
    if not built:
        raise ManifestError(f"{source} field 'builtVersions' must list at least one version")
    if len(set(built)) != len(built):
        raise ManifestError(f"{source} field 'builtVersions' must not repeat a version")
    undeclared = [version for version in built if version not in available_versions]
    if undeclared:
        raise ManifestError(f"{source} builtVersions names undeclared versions: {', '.join(undeclared)}")
    if default_version not in built:
        raise ManifestError(f"{source} defaultMinecraftVersion {default_version!r} must be listed in builtVersions")
    return built


def parse_manifest(
    value: Any,
    *,
    source: str = MANIFEST_NAME,
    minecraft_version: str | None = None,
) -> LoaderRegistry:
    root = _object(value, "<root>")
    schema = root.get("schema")
    if schema != SCHEMA:
        raise ManifestError(f"{source} schema must be {SCHEMA!r}, got {schema!r}")
    versions = _object(root.get("versions"), "versions")
    if not versions:
        raise ManifestError(f"{source} field 'versions' must declare at least one Minecraft version")
    available_versions = tuple(versions)
    for version_id in available_versions:
        if (
            not isinstance(version_id, str)
            or re.fullmatch(r"\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?", version_id) is None
        ):
            raise ManifestError(f"project-state.json version key {version_id!r} is malformed")
    default_version = _string(root.get("defaultMinecraftVersion"), "defaultMinecraftVersion")
    if default_version not in versions:
        raise ManifestError(f"{source} defaultMinecraftVersion {default_version!r} is not present in versions")
    built_versions = _built_versions(root.get("builtVersions"), available_versions, default_version, source=source)
    architectures = _strings(root.get("architectures"), "architectures")
    if not architectures or len(set(architectures)) != len(architectures):
        raise ManifestError(f"{source} field 'architectures' must declare unique architecture ids")
    if any(arch not in {"win64", "arm64"} for arch in architectures):
        raise ManifestError(f"{source} field 'architectures' may contain only 'win64' and 'arm64'")

    registries = {
        version_id: _version_registry(
            root,
            version_id,
            version_value,
            available_versions=available_versions,
            default_version=default_version,
            source=source,
            architectures=architectures,
            built_versions=built_versions,
        )
        for version_id, version_value in versions.items()
    }
    selected = (
        minecraft_version
        if minecraft_version is not None
        else os.environ.get("RTXREMIX_MINECRAFT_VERSION", default_version)
    ).strip()
    if selected not in registries:
        choices = ", ".join(available_versions)
        # Fork: a release a declared version builds against or runs on is selected by that version's key.
        lines = [key for key, registry in registries.items() if selected in registry.minecraft_accepted_versions]
        hint = f"; Minecraft {selected} is a release version {lines[0]} runs on, so select {lines[0]}" if lines else ""
        raise ManifestError(f"Unknown Minecraft version {selected!r}; project-state.json declares: {choices}{hint}")
    return registries[selected]


def load_registry(
    project_dir: Path | None = None,
    minecraft_version: str | None = None,
) -> LoaderRegistry:
    path = PROJECT_STATE_PATH if project_dir is None else project_dir / MANIFEST_NAME
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise ManifestError(f"Missing {path}; this checkout has no {SCHEMA} project catalog") from exc
    except (OSError, ValueError) as exc:
        raise ManifestError(f"Cannot read {path}: {exc}") from exc
    return parse_manifest(value, source=str(path), minecraft_version=minecraft_version)
