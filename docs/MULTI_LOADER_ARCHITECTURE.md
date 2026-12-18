# Multi-Loader And Version Architecture

This project is one canonical renderer reached through symmetric loader
adapters. The root `project-state.json` declares every supported Minecraft
target and its loader catalog. Minecraft 1.21.1 currently contains Fabric,
Forge, and NeoForge.

> **Fork note.** This guide is NVIDIA's and describes NVIDIA's targets. This
> checkout is the unofficial port to Minecraft 26.3 and 26.4, which builds
> both on Fabric only and departs from this design in stated ways; see
> [This Fork: The 26.3 Port](#this-fork-the-263-port) at the end.

## Ownership

There are four boundaries:

1. `renderer-core/` owns Remix scene policy, resources, frame ordering, queues,
   and budgets. It does not depend on Minecraft or a loader.
2. `versions/<version>/minecraft/` owns behavior shared by that Minecraft
   version: capture, lifecycle, menus, networking, and translation into
   renderer inputs.
3. Each `versions/<version>/<loader>/` module owns only registration, metadata,
   hook-signature translation, and a narrow provider for genuine loader
   differences.
4. The host graphics provider owns window, graphics-API, framebuffer-transfer,
   and presentation details. The current Minecraft host is Windows/OpenGL; that
   is not a property of the canonical scene renderer.

Equivalent policy in multiple loader modules belongs in a shared layer.
Conversely, Fabric API setup, Forge JarJar/remapping, and NeoForge's ordinary
module JAR are real provider differences and should not be hidden behind
generic conditionals. The same rule applies below APIs: Fabric and Forge select
the shared vanilla-shaped section-compiler mixin, while NeoForge's patched
compiler signature has a thin mixin that delegates to the same canonical
section-capture implementation.

## Project State And Loader Catalog

`project-state.json` is the machine-readable state of the whole checkout. Its
schema-versioned contents identify the mod version, default Minecraft target,
and a keyed catalog of Minecraft versions. Each version declares its support
tier, shared integration module, default loader, Java target, and loader map.
A loader entry supplies the Gradle module and tasks, artifact and metadata
information, Prism component, companion dependencies, and provider identity
needed by build, tooling, CI, and installation.

Consumers enumerate the catalog; they do not carry a second closed loader list.
Unknown schemas, duplicate IDs, missing providers, or disagreement between a
declaration and its module fail clearly. Adding a loader therefore means adding
one declaration, one module, and only the provider behavior that is truly
different. It does not mean copying the renderer.

Minecraft 1.21.1 and Fabric remain the defaults for compatibility. Fabric,
Forge, and NeoForge are the loaders declared by that target, not a permanent
closed list.

## Build, Tools, And Releases

The neutral Gradle root applies no loader plugin. Shared conventions own common
sources, tests, licenses, runtime payload, and package contracts; each loader
module keeps its plugin and remapping verification local. Gradle selects one
Minecraft target with `-PmcVersion` and can narrow configuration to one loader
with `-Ploader`. The resulting JAR contains only that target's sources.

`renderer-core` deliberately remains within the Java 8 source-language subset
even though the current Minecraft target requires Java 21. This keeps stable
renderer policy reusable by an older Minecraft target without creating a
second core; version and loader integrations may use their target's Java level.

The root Gradle wrapper and loader plugins are one compatibility set. Gradle
8.11.1 is the newest shared baseline supported by the pinned ForgeGradle 6
toolchain, while Fabric Loom 1.9 remains on that Gradle generation. The public
branch therefore does not inherit main's Gradle 9/Loom 1.15 pair. Upgrade these
pins together only after every declared loader configures, builds, tests, and
packages on the proposed set.

```powershell
.\gradlew.bat build "-PmcVersion=1.21.1" "-Ploader=fabric"
.\gradlew.bat package "-PmcVersion=1.21.1" "-Ploader=forge"
tools\rtx.bat launch --minecraft-version 1.21.1 --loader neoforge
```

CI validates the checked-out manifest, derives its target matrix, then builds
and tests every supported Minecraft-version/loader combination. Its packaging
job produces one dual-architecture universal JAR for each combination.

Published loader JARs include the mod version, Minecraft target, and loader ID;
the installer bundle includes the Minecraft target and mod version. Release
staging contains one universal JAR per declared loader plus the target's
other release content, so asset count is derived rather than fixed.

## Version Folders

Every supported version is self-describing and buildable in the same checkout:

```text
versions/
  1.21.1/
    minecraft/
    fabric/
    forge/
    neoforge/
```

A port adds a catalog entry, a version-specific Minecraft integration, and the
loader adapters that target supports. It does not copy `renderer-core/` or use
source-level version switches. `tools\rtx.bat versions` reports the catalog;
`tools\rtx.bat target-status` summarizes proportionate automated-contract,
build, artifact, and automated-live-run evidence for a selected target. These
commands report state; they do not rewrite source or treat a log as proof of
visual parity.

## Semantic Parity

Source equality is not the goal across Minecraft versions or loader providers.
Semantic parity is: the same scene decisions, ownership invariants, and visible
result for equivalent game state. Deterministic world, camera, and shot fixtures
provide reusable evidence across loaders and versions. Automated tests
cover contracts and artifacts; recorded fixture results and an actual launch
cover behavior that compilation cannot prove.

## Why There Is No Preprocessor

The current split already isolates stable renderer policy, version-specific
Minecraft integration, and small loader providers. Gradle performs
configuration-time module selection, producing a lean target without
preprocessor directives in Java sources. Stonecutter or another source
preprocessor would add conditional source paths before repeated port work
demonstrates that they reduce maintenance. Revisit that choice only with
measured, recurring duplication that the existing boundaries cannot absorb.

## This Fork: The 26.3 Port

*This section is the fork's own. Everything above it is NVIDIA's text, kept
as NVIDIA wrote it so that its changes merge cleanly, and describes NVIDIA's
targets, not what this checkout builds.*

This checkout is the unofficial community port of the renderer to Minecraft
26.3 and 26.4, not affiliated with or supported by NVIDIA. It builds, tests,
packages, and releases Minecraft 26.3 and 26.4 on Fabric only, for
Windows x64, with Java 25, the
Gradle 9.9.4 wrapper and Fabric Loom 1.20.2; 26.3 is the default target.
Upstream's 1.21.1 sources
(`versions/1.21.1/`) and shared core (`renderer-core/`) are carried
byte-identical to NVIDIA's so that NVIDIA's changes merge cleanly. They are
never edited here, and they are not built here: one Gradle wrapper serves the
checkout, 26.3 and 26.4 need Gradle 9.9 and Java 25,
and upstream's 1.21.1 targets need Gradle 8 (ForgeGradle 6, Loom 1.9). The
catalog records that in `builtVersions`.

Minecraft 26.4 on Fabric is built beside 26.3. It inherits the sources of 26.3
and holds only what differs. [Source Inheritance](#source-inheritance)
describes the mechanism. The 26.4 target is the line of Minecraft 26.4: it
builds and tests against the hotfix 26.4.1, and its JAR runs on 26.4 and
26.4.1 alone. One release carries both versions.

### Layout

```text
renderer-core/            NVIDIA's shared core: carried, not built here
gradle/
  loader-module.gradle    NVIDIA's shared loader convention, with the fork's source inheritance
  fabric-module.gradle    the Fabric build the fork's versions share
versions/
  1.21.1/                 NVIDIA's 1.21.1 integration and loaders: carried, not built here
  26.3/
    minecraft/            the 26.3 integration (main/java, main/resources, test/java)
    fabric/               Fabric entry points, metadata, access widener, Gradle project
    renderer-core/        the port's own copy of the core (src, main/resources, test)
  26.4/                   built: inherits 26.3 and holds what differs
    minecraft/            the files that override 26.3's and those only 26.4 has (main/java, main/resources, test/java)
    fabric/               the Gradle project, with its optional mods
    base-excludes.txt     the 26.3 files 26.4 does not compile
```

`versions/26.3/fabric/` is the Gradle project `:versions:26.3:fabric`. Its
`build.gradle` applies the loader plugin, names the optional mods the version
compiles against, and applies `gradle/fabric-module.gradle`, which holds the
rest of a Fabric module once for the fork's versions. Like NVIDIA's loader
modules, that script applies `gradle/loader-module.gradle`, which compiles
one source set from the minecraft module, the renderer core, and
`rtxremix-java/src`. For 26.3 the renderer core is
`versions/26.3/renderer-core/`, named by the catalog's `rendererCore`, so the
shared `renderer-core/` is not compiled into the 26.3 JAR. Every class keeps
its `com.nvidia.rtxremix` package; a file sits in the directory NVIDIA moved
its counterpart to. The port's Fabric-specific code is not yet confined to
`fabric/`: some classes in `versions/26.3/minecraft/` still import Fabric.

### The Transitional Copy Of The Core

The guide above says a port does not copy `renderer-core/`. This port still
does: `versions/26.3/renderer-core/` is the 26.3 counterpart of
`renderer-core/`, and it is not limited to Java 8. Most of its files sit at
their upstream counterpart's relative path, while the files upstream renamed or
rewrote when it extracted the core keep the port's names or live in
`versions/26.3/minecraft/`. That is a deliberate, transitional state, and
converging the port onto the shared core is the next project. Until then:

- A fix to shared renderer logic for 26.3 goes into the matching file under
  `versions/26.3/renderer-core/`. Never edit `renderer-core/` or
  `versions/1.21.1/`.
- Nothing new is added to `versions/26.3/renderer-core/`, and no new
  `net.fabricmc` import appears in `versions/26.3/minecraft/`. The ledgers in
  `tools/tests/fork/test_transition_ledgers.py` enforce both: their lists may
  lose entries, never gain them. New 26.3 code and tests go in
  `versions/26.3/minecraft/` or `versions/26.3/fabric/`.
- An upstream change that a merge brings into `renderer-core/` or
  `versions/1.21.1/` is a porting to-do for its counterpart under
  `versions/26.3/`, found by class and content rather than by path.
  [Syncing With Upstream](../CONTRIBUTING.md#syncing-with-upstream) describes
  the merge and how to list those changes with `git diff` over the two
  directories.

[`versions/26.3/renderer-core/README.md`](../versions/26.3/renderer-core/README.md)
states the same rule beside the copy.

### Source Inheritance

A second Minecraft version of the fork does not copy the first. It names the
first as its `sourceBase` in the catalog and holds only the files that differ.
Minecraft 26.4 names 26.3, and `gradle/loader-module.gradle` composes each of
its source sets, main Java, main resources, test Java, and test resources,
from two groups of roots:

| Group | Roots |
|---|---|
| Own | `versions/26.4/minecraft/` (`main/java`, `main/resources`, `test/java`, `test/resources`) and the loader module `versions/26.4/fabric/` (`src/main/java`, `src/main/resources`, `src/test/java`, `src/test/resources`) |
| Inherited | The same directories of `versions/26.3/minecraft/` and `versions/26.3/fabric/`, and the renderer core, `versions/26.3/renderer-core/` (`src`, `main/resources`, `test`) |

`rtxremix-java/src` is shared by every version and is never overridden. Three
rules decide what a version with a `sourceBase` compiles:

- Override: a file under an own root hides the file at the same path,
  relative to its source root, under every inherited root of that kind. A
  renderer-core file is overridden from `versions/26.4/minecraft/main/java/` at
  the same package path, so there is no `versions/26.4/renderer-core/`.
- Exclude: `versions/26.4/base-excludes.txt` lists the inherited files 26.4
  does not compile at all, such as a mixin whose target class 26.4 no longer
  has, one root-relative path per line with `#` comments. The build fails when
  a line names no inherited file, and when an own root holds a file at the
  same path.
- No duplicates: when two roots of a kind still provide the same path after
  those two rules, the build fails and names both files.

A version without a `sourceBase`, such as 26.3, is neither filtered nor
checked: its source sets are its directories as they are.
`.\gradlew.bat printSourceRoots "-PmcVersion=<version>"` prints the selected
target's roots by group, the files it overrides, and the files it excludes.
`gradle/fabric-module.gradle` resolves the access widener through the same
roots, so 26.4 uses the access widener and the `fabric.mod.json` of 26.3 until
it has its own.

Mixins follow the same split, so that a mixin class can exist for one version
only. `rtx-remix-renderer.mixins.json` lists the mixins every version
compiles, and `rtx-remix-renderer.version.mixins.json`, a second config of the
same package at the same path in both Minecraft modules, lists the mixins only
that version has; the 26.4 copy hides the 26.3 one. `fabric.mod.json`
registers both. A mixin class only 26.3 has is also listed in
`versions/26.4/base-excludes.txt`, while a mixin both versions have under one
name, with a body that differs, is overridden like any other file and stays in
the shared config. Both versions keep `defaultRequire` 1, so no injector is
made optional to fit both, and the access widener stays one file whose entries
exist in both versions; a member one version lacks is reached through an
accessor mixin in the other's config.

Where the versions differ, the difference goes in the first place that holds
it: one source for both, when the API both versions share serves and the
change is neutral for 26.3; a seam, a small class with the same name and
methods in both trees that holds only the expressions that differ; or, when
most of a file differs, a whole-file variant. A non-mixin class 26.4 overrides
keeps the non-private signatures of 26.3's, apart from an `@Override`;
`tools/tests/fork/test_source_inheritance.py` checks that.
[AGENTS.md](../AGENTS.md#source-inheritance) lists what 26.4 holds
today, and
[CONTRIBUTING.md](../CONTRIBUTING.md#differences-between-the-minecraft-versions)
how to add to it.

JVM tests follow the selected target the same way. A test that reads a source
file finds it through `TargetSources`, which reads the roots
`gradle/loader-module.gradle` gives every test task as `rtxremix.target.*`
system properties, own roots first.

26.4 is in `builtVersions`: `"-PmcVersion=26.4"` selects it, and it compiles,
runs its own tests and the ones it inherits, and packages its own JAR, and a
release carries it beside 26.3.

### Catalog Fields The Fork Adds

Each field has a default that leaves NVIDIA's 1.21.1 block valid unchanged.

| Field | Meaning | Default when absent | Readers |
|---|---|---|---|
| `builtVersions` (root) | The versions this checkout builds, tests, and releases; any other declared version is catalog data only, with the sources upstream carries for it (1.21.1) or before its port is finished. Must list the default version. Here `["26.3", "26.4"]` | Every declared version | `settings.gradle` refuses an unlisted `-PmcVersion` unless `-PbuildUnlistedVersion=true`; `validate-project-state.ps1` builds the CI matrix and the versions a release carries from it; `gradle/release-versions.gradle` and `rtx release` build one release of them all; `rtx versions` and `target-status` report it |
| `versions.<v>.sourceBase` | The declared version whose Minecraft module, loader module of the same loader id, and renderer core the version compiles beneath its own modules. It is another version, has no `sourceBase` itself, and declares every loader id the version declares. `26.3` for 26.4 | The version inherits nothing | `settings.gradle` validates it; `gradle/loader-module.gradle` composes the source sets; the validator and the tools validate it, and the validator and `rtx versions` report it |
| `versions.<v>.rendererCore` | Repository-relative directory whose `src`, `main/resources`, and `test` are the target's renderer core. Here `versions/26.3/renderer-core`, for 26.3 and, through its `sourceBase`, 26.4 | The base's for a version with a `sourceBase`, else `renderer-core` | `settings.gradle`, `gradle/loader-module.gradle`, the validator, the tools |
| `versions.<v>.minecraft.resourcePackFormat` | The target game's resource pack format. The tools' staged art pack declares the selected version's as `min_format` = `max_format`, and the RTX Remix Materials zip the range from the lowest to the highest among the built versions, with `pack_format` and `supported_formats` removed. Here 97 for 26.3 and 104 for 26.4 | The pinned pack's own `pack.mcmeta` | Root `build.gradle` (`materialsPackMeta`), the tools' art-pack staging, `packaging/installer.ps1`, which refuses a pack whose range leaves the chosen version out |
| `versions.<v>.minecraft.acceptedVersions` | The Minecraft releases the version's JAR runs on, oldest first, each the key or a patch release of it, `minecraft.version` among them. A Fabric JAR that runs on more than one depends on an array of exactly those releases, which `gradle/loader-module.gradle` writes in place of the one release NVIDIA's unchanged `fabric.mod.json` template names; `processResources` fails unless the written metadata lists them. `["26.4", "26.4.1"]` for 26.4 | `minecraft.version` alone | `settings.gradle` validates it; `gradle/loader-module.gradle`, `gradle/fabric-module.gradle` (`fabricDistantHorizonsTest`), the validator, the tools; the installer reads the releases from the JAR's own metadata |
| `versions.<v>.loaders.<l>.builtinResourcePackListed` | Whether the loader's `builtinResourcePack` is written to `options.txt`. `false` for 26.3 and 26.4 Fabric, which keep mod resources in a hidden pack above vanilla; a stale `fabric` entry is removed instead | `true` | The tools' `options.txt` writer, `packaging/installer.ps1`, `packaging/migrate_resource_packs.ps1`, the validator |

The fork also replaces one rule of NVIDIA's schema. NVIDIA's
`minecraft.version` equals its version key; the fork's is the key or a patch
release of it, the key, a dot, and a number, so a line can move to a hotfix of
its Minecraft and keep its key, its `versions/<key>/` modules, its
`-PmcVersion`, and its development instance. 26.4's `minecraft.version` is
`26.4.1`, data version 5141, with Fabric API `0.169.5+26.4.1` and the declared
range `>=0.169.4+26.4`. `settings.gradle`, `validate-project-state.ps1`,
`tools/src/rtx_tools/loader_registry.py`, and `packaging/installer.ps1`
enforce the rule. The key selects a version, in Gradle, the tools, and the
installer's `-MinecraftVersion`, which also takes the release; the release
names what is built against and installed, the artifacts, the installer's
components, labels, and launcher profiles, and the version a benchmark
records. NVIDIA's `versionRange` for 26.4 reads `[26.4,26.4.1]`, in agreement
with `acceptedVersions`.

One field NVIDIA's schema already has takes another value here:
`architectures` (root) is `["win64"]` where NVIDIA declares
`["win64", "arm64"]`. The fork has never built, tested, or released ARM64. The
"universal" JAR, the installer bundle's `runtime/`, the release tasks'
bridge builds and runtime fetches (`stageReleaseArchive`, marked `Fork:` in
the root `build.gradle`), the bridge symbol check, and CI all follow the list,
so they cover x64 alone and need no ARM64 toolset; Gradle refuses
`-Parch=arm64`, and the installer stops on an ARM64 computer before it changes
anything, saying the release supports x64 only.

The mod version is `mod.version` (0.1.4 for this fork's release line) and the
default target `defaultMinecraftVersion` (26.3).

### Commands And Artifacts

A bare `.\gradlew.bat build`, `test`, or `package` builds the
26.3 Fabric target; `-PmcVersion` and `-Ploader` are optional, and a dotted
`-PmcVersion` must be quoted in PowerShell. `"-PmcVersion=26.4"` builds the 26.4
Fabric target, whose JARs are built under `versions/26.4/fabric/build/`.
`-PmcVersion=1.21.1` stops at settings evaluation with
a message that the version is declared in `project-state.json` but not built in
this checkout.

| Artifact | Path |
|---|---|
| Development JAR | `versions/<version>/fabric/build/libs/rtx-remix-renderer-<buildVersion>.jar` |
| Self-contained JAR | `versions/26.3/fabric/build/distributions/rtx-remix-renderer-<mod-version>-mc26.3-fabric.jar` and `versions/26.4/fabric/build/distributions/rtx-remix-renderer-<mod-version>-mc26.4.1-fabric.jar`, named for the release each builds against, universal, which here is x64 alone; `-Parch=win64` appends the architecture |
| Installer bundle | `build/distributions/rtx-remix-renderer-mc26.3-mc26.4.1-<buildVersion>-installer.zip`, with each built version's thin Fabric component under `components/fabric/` and the x64 runtime once under `runtime/`; always universal |
| Installed mod | `<game>/mods/rtx-remix-renderer-fabric.jar`, replacing the versioned `rtx-remix-renderer-*.jar` earlier fork releases installed |

Gradle configures one version per invocation, so a release is
`.\tools\rtx.bat release`: `releaseComponents "-PmcVersion=26.4"` builds and
records 26.4's pieces, and `stageReleaseAssets` for 26.3 assembles the release
after `verifyReleaseComponents` has found every version's pieces built from
the current commit and tree (`gradle/release-versions.gradle`). It stages the
two self-contained JARs, the RTX Remix Materials and Showcase World zips, and
the installer bundle in `build/release-assets/`.

`tools\rtx.bat launch`, `run`, and `install` default to 26.3 and Fabric;
`--minecraft-version 26.4` selects 26.4, which launches Minecraft 26.4.1 in a
Prism instance of its own. The installer in the bundle asks which Minecraft
version to install, `Minecraft 26.3` or `Minecraft 26.4.1`, and does not ask
for a loader. CI builds, tests, and packages each version in `builtVersions`,
and the release workflow builds the release of all of them, tagged
`v<mod.version>`.

### Boundaries That Still Hold

Every boundary and invariant of the port holds in the new layout, with paths
under `versions/26.3/` and, for what 26.4 holds, `versions/26.4/`:

- Only mixins live in the mixin package,
  `versions/26.3/minecraft/main/java/com/nvidia/rtxremix/minecraft/mixin/`,
  its 26.4 counterpart, and its Fabric counterpart (`MixinPackageBoundaryTest`).
- Nothing outside `lod/dh/` and `mixin/distanthorizons/` names a Distant
  Horizons type, and nothing outside `entity/ec/` an Entity Culling type
  (`EntityCullingBoundaryTest`); both mods stay compile-only dependencies,
  which each version's `fabric/build.gradle` names, never packaged.
- `rtxremix-java/` imports no Minecraft or loader API
  (`RemixJavaBoundaryTest`).

[AGENTS.md](../AGENTS.md) carries the full architecture and invariants of the
port.
