# Contributing to RTX Remix for Minecraft

This project is maintained by NVIDIA and released under the Apache License,
Version 2.0. Contributions are welcome.

This repository is an unofficial community port of NVIDIA's project to
Minecraft 26.3 and 26.4, not affiliated with or supported by NVIDIA. Contributions to
the port are made here, on
[this repository](https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1);
[Syncing With Upstream](#syncing-with-upstream) describes how NVIDIA's own
changes reach it.

## Which Repository

The renderer spans three layers across two repositories, so the first question
for any change is which repository it belongs in.

- Path tracing, denoising, upscaling, and the Remix C API itself live in
  [dxvk-remix](https://github.com/NVIDIAGameWorks/dxvk-remix).
- The Minecraft-agnostic Java facade, API types, marshalling, and JNI bridge
  are tracked here under `rtxremix-java/`. Gradle acquires missing runtimes
  from the package pins in `packman/remix-sdk.packman.xml`.
- Everything that reads Minecraft 26.3 state and hands it to Remix lives here
  under `versions/26.3/`: the terrain, entity, texture, particle, and cloud
  pipelines, the gameplay-driven conf layers, the settings screen, and the
  mixins that feed them in `versions/26.3/minecraft/`; the Fabric entry points
  and metadata in `versions/26.3/fabric/`; and the port's own copy of the
  renderer core in `versions/26.3/renderer-core/`. Minecraft 26.4 compiles
  these files beneath its own under `versions/26.4/`, which hold what differs
  for 26.4.
- NVIDIA's loader-neutral `renderer-core/` and its Minecraft 1.21.1
  integration and Fabric, Forge, and NeoForge adapters under
  `versions/1.21.1/` are carried here byte for byte so that NVIDIA's changes
  merge cleanly. They are never edited in this repository and are not built
  here. A change to them belongs in
  [NVIDIA's repository](https://github.com/NVIDIAGameWorks/rtx-remix-minecraft).

The checkout follows NVIDIA's layout, in which the root `project-state.json`
catalogs every Minecraft target, its support state, integration module, and
loaders, and a version port adds one `versions/<version>/` subtree that uses
the shared renderer core. The 26.3 port does not use the shared core yet: it
compiles its own copy, `versions/26.3/renderer-core/`, the counterpart of
`renderer-core/`, as a stated transitional state. Moving it onto the shared
core is the next project.
[Multi-Loader Architecture](docs/MULTI_LOADER_ARCHITECTURE.md#this-fork-the-263-port)
describes the layout and the rules for changing it.

Wrapper and mod changes belong in the same pull request. The pinned runtime is
built from an NVIDIA branch of dxvk-remix whose source is not public yet, so
runtime changes are made by the maintainers: propose one on the
[RTX Remix tracker](https://github.com/NVIDIAGameWorks/rtx-remix/issues), or as
a pull request to dxvk-remix where it applies there too. Once a matching
runtime is published, the SDK manifest, the copied header, the JNI bridge, the
Java facade, and the mod callers are updated together here. The copied header at
`rtxremix-java/native/include/remix_c.h` matches the pinned runtime build and
must not be edited in isolation or ahead of the published runtime package.

## Set Up

[Getting Started](docs/GETTING_STARTED.md) covers the prerequisites, how to
obtain and stage a Remix runtime, the first build, and the one-time Prism
Launcher sign-in each checkout needs before it can launch. The runtime is the
part that surprises people: the bridge is compiled against a specific Remix C
API version, and a runtime that predates it loads and then fails.

## Where To Start Reading

Read [Multi-Loader Architecture](docs/MULTI_LOADER_ARCHITECTURE.md) first for
the ownership boundary between the canonical renderer, shared Minecraft
integration, and loader adapters.

In NVIDIA's 1.21.1 tree, `RendererFrameCoordinator` and `RendererScene` under
`renderer-core/` own captured-frame order and scene-resource lifecycle, and
`MinecraftClientRuntime`, `MinecraftRuntime`, and the narrow loader contracts
sit in `versions/1.21.1/minecraft/`. The 26.3 port predates that split, so two
classes are the way in here. `RtxRemixMod`, in `versions/26.3/fabric/`, is the
Fabric entrypoint: lifecycle hooks, key bindings, and the `/rtx` command tree.
`RemixRenderer`, in `versions/26.3/minecraft/`, is the render thread's
bridge into Remix, and every frame passes through it.

The three 26.3 directories compile as one source set, and a class sits in the
one NVIDIA moved its counterpart to, so its package name says nothing about
which directory holds it; search all three. New 26.3 tests go under
`versions/26.3/minecraft/test/java/` (or `versions/26.3/fabric/src/test/java/`
for Fabric-only wiring), never under `versions/26.3/renderer-core/test/`,
whose file list may only shrink.

Minecraft 26.4 compiles the same three directories beneath its own,
`versions/26.4/minecraft/` and `versions/26.4/fabric/`. A file there hides the
26.3 file at the same path, so before you change a class, look for its 26.4
copy too; `.\gradlew.bat printSourceRoots "-PmcVersion=26.4"` lists every file
26.4 overrides and every 26.3 file it leaves out.
[Differences Between The Minecraft Versions](#differences-between-the-minecraft-versions)
says where a difference goes.

From there, read by pipeline rather than by file. Packages are named for what
they own, so the package holding a problem is usually the package named after
it, and the class-level Javadoc in each one carries the design decisions that
are not obvious from the code. `AGENTS.md` in the repository root summarises
each pipeline in a paragraph and lists the invariants that hold them together.

## Rules That Bite

These are the mistakes that pass review by looking reasonable and then fail
intermittently, on someone else's machine, weeks later.

**Every Remix call belongs to the render thread.** Creating, updating, or
destroying a mesh, instance, texture, material, or light is a native call into
the runtime, and only the render thread may make one. Worker threads produce
CPU-side data and hand it over through bounded queues tagged with a generation
or epoch that the render thread validates before it publishes anything. A
worker that touches a handle directly works in testing and corrupts the scene
under load.

**Retained instances are mutate-then-submit.** Remix keeps a scene instance
until it is explicitly removed, so terrain and entity instances are submitted
where they are created or mutated, not re-submitted every frame. Any new
mutation of a retained instance must be followed immediately by a submit, or
the change never reaches the scene.

**A mixin that cancels vanilla work inherits its side effects.** Preserve the
render-pass bindings, buffer writes, and other state the caller and the rest
of its pass rely on, not only the entry calls. Never cancel
`LevelExtractor.extract` or `LevelRenderer.render` themselves: that extraction
and traversal host Remix's frame. See
[Cancelling Vanilla Render Work](#cancelling-vanilla-render-work).

**Only mixins live in the mixin package.** Mixin reserves that package, and a
helper class placed there crashes world load. `MixinPackageBoundaryTest` fails
the build if an unconfigured class appears in it.

**NVIDIA's trees are read-only here.** Never edit, add, or delete anything
under `renderer-core/` or `versions/1.21.1/`; they stay byte-identical to
NVIDIA's so that every merge from upstream applies cleanly. A fix to shared
renderer logic for 26.3 goes into the matching file under
`versions/26.3/renderer-core/`.

**The 26.3 copy of the core only shrinks.** Add no file under
`versions/26.3/renderer-core/`, and no new `net.fabricmc` import in
`versions/26.3/minecraft/`. `tools/tests/fork/test_transition_ledgers.py`
holds both lists and fails on a new entry; when a file leaves either list,
delete its line from the ledger beside the test.

**A change to a 26.3 file is a change to 26.4.** Everything under
`versions/26.3/` that 26.4 neither overrides nor excludes is compiled into the
26.4 JAR too, so build and test both targets, `.\gradlew.bat build` and
`.\gradlew.bat build "-PmcVersion=26.4"`, and launch both for a change you can
see. Nothing decides between the versions at run time: no preprocessor, no
check of the Minecraft version, no reflection.

**Runtime file changes touch three places at once.** The per-architecture native
compile tasks, `setupRuntime`, and `package` must agree on what a runtime
payload contains, and `NativeExtractor` must agree with what `package` produced.
A change to any one of them without the others produces a JAR that installs a
broken game directory.

**The JNI shim has no game dependencies.** `rtxremix-java/` must never import
`net.minecraft`, `net.fabricmc`, `net.minecraftforge`, or `net.neoforged`; in
this checkout `RemixJavaBoundaryTest` enforces the `net.minecraft` and
`net.fabricmc` part, and the Fabric-only build has no Forge or NeoForge API to
import. Java-side handles are raw `long` values, not wrapper objects or JNA
`Pointer`s, and the C API is reached only through JNI, never a JNA interface
table. Use direct `ByteBuffer`s wherever the native method requires them, and
document whether buffers must be direct on every new JNI entry point.

**An API change crosses the whole boundary.** Keep `StructType.java` constants
in step with the copied header and native runtime. Update the header, JNI
bridge, Java facade and data types, SDK manifest, and affected mod callers
together. After rebasing parallel API additions, check for conflicting struct
type values; the exact coordination points are in
[Runtime And Java API Changes](AGENTS.md#runtime-and-java-api-changes).

## Code Standards

These are principles, not an exhaustive list. Extrapolate to the situation in
front of you.

Match the surrounding code. The Java facade uses four-space indentation and
the naming conventions in `rtxremix-java/src/com/nvidia/rtxremix/`.

### Comments

Each file should read as if it was always designed this way. Comments guide the
next developer; they do not narrate the development journey.

Remove:

- **Implementation backstories**: "we do this because the other day X happened",
  "added after we found a bug where Y".
- **Obvious narration**: "create the attribute", "loop through keys". If the
  code says it, the comment is noise.
- **Debugging breadcrumbs** and **trial-and-error reasoning**: "we tried X but
  it caused Y so we do Z".
- **Foreign internals**: details of another system in code that is agnostic of
  it.

Keep:

- **Non-obvious design decisions**, stated as what and why this design, not what
  happened to us.
- **Tricky invariants**: conditions that are easy to break by accident.
- **API contracts**: docstrings on public methods with args, returns, raises.

Prefer renaming a variable or function over explaining it, type hints over
comments about types, and a short comment on the *why* over any comment on the
*what*.

### Engineering

Every change should make the codebase better, not just make the problem go
away. If a solution needs a paragraph to justify why it is not a hack, it is a
hack.

Remove:

- **Fixes in the wrong layer**. Put the fix where the problem originates.
- **Tolerance inflation**: widening deltas or adding retries to hide flaky
  behavior. If a value is wrong, find out why.
- **Catch-all exception swallowing** to hide symptoms.
- **Excessive error and null handling**. If an error is expected, handle it. If
  it is unexpected, raise it.
- **God methods**. Break them into named steps; design for the reader, and for
  fewer indentation levels.
- **Leaky abstractions**: implementation details escaping into layers that
  should be agnostic of them.

Design for single responsibility (if describing it needs an "and", split it),
ownership (the component that creates a problem owns its fix), and a minimal
public surface.

Commit to the new code:

- **No legacy fallbacks.** If you replace a system, remove the old one. No
  `try: new_way() except: old_way()` shims.
- **No dead code**: commented-out blocks, unused imports, orphan functions kept
  "just in case". Version control is the safety net.
- **No multiple paths to the same result.** If two exist, one is wrong.
- **No half-migrations.** Rename every reference; remove the API you replaced.

Smell tests:

- "It works if I add a sleep" means broken data flow.
- "It works if I read from the widget instead of storage" means the two are out
  of sync.
- "It passes alone but fails with other tests" means shared mutable state.
- "I added a flag to skip this code path" raises the question of why that path
  runs at all.

New files need the SPDX header used throughout the tree:

```java
/*
 * SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
 * SPDX-License-Identifier: Apache-2.0
 */
```

A file NVIDIA wrote keeps its NVIDIA copyright line when it is modified, and a
new file that descends from one keeps that line above the contributors' line.

PowerShell scripts must be ASCII or start with a UTF-8 BOM. Windows
PowerShell 5.1, used by `packaging/install.bat`, reads a BOM-less script using
the system ANSI code page. Typographic punctuation inside a string can then
cause parse errors pointing at unrelated lines. Use plain ASCII punctuation
for new script text. `packaging/installer.ps1` is pure ASCII and has no BOM; a
change that needs non-ASCII text in it adds one, which
`tools/tests/benchmark/test_license_compliance.py` checks.

### Cancelling Vanilla Render Work

A `HEAD` cancel, `@Redirect`, `@WrapOperation`, or `@WrapWithCondition` that
skips a render method must leave the net state its caller expects. Disassemble
both ends of the target with `javap -p -c` before changing it.

Minecraft 26.3 and 26.4 draw through `RenderPass` objects. A draw sets its
pipeline and its uniforms and samplers on the pass with `setPipeline` and
`setUniform`, and the GL backend applies that state at each draw, so a skipped
draw leaves no stray GL state behind. 26.4 also creates a pass for a
`RenderPassLayout` and compiles a pipeline for one subpass of a layout, which
the pass checks when the pipeline is bound. Three things still need checking:

- **Bindings later draws read.** A binding set on a pass stays set for the rest
  of that pass. `ChunkSectionsToRender.renderGroup` sets `TerrainUniform`, the
  block atlas, and the lightmap on the main pass before drawing. The solid and
  translucent features that follow it bind their own textures from their render
  types, so skipping it is safe; a later draw that relied on those bindings
  would not be.
- **Work outside the pass.** `CloudRenderer.prepare` writes the cloud buffers
  and requests a larger shared quad index buffer, and
  `WeatherEffectRenderer.prepare` uploads vanilla's weather vertex buffer. Both run before the pass that draws
  them. Skip a draw, not the preparation another consumer needs: the weather
  capture reads the buffer `prepare` filled.
- **Passes a method opens itself.** On 26.3, `ChunkSectionsToRender.renderOit`
  and `CloudRenderer.renderOit` each open and close their own order-independent
  transparency pass with try-with-resources, so skipping either is
  self-contained. 26.4 has neither: under improved transparency it draws
  terrain through `renderLayers` straight from `LevelRenderer.executeOit`,
  inside the pass each OIT stage shares with the features, the world border,
  the weather, and the cloud blit, which set their own pipelines and samplers,
  and it draws clouds through `CloudRenderer.render` in a Clouds pass of its
  own that clears its target as it opens, so a cancelled cloud draw leaves
  what vanilla leaves with clouds off.

What the mod cancels, each only while Remix renders the world:

| Hook | Vanilla method | Why it needs no replay |
|---|---|---|
| `ChunkSectionsToRenderMixin` | On 26.3 `ChunkSectionsToRender.renderGroup` and `renderOit`; on 26.4, whose variant overrides the mixin, `renderLayers`, which `renderGroup` and `LevelRenderer.executeOit` call; at the head | Pure terrain draws; the visibility walk, compiles, and uploads around them still run |
| `WeatherEffectRendererMixin` | On 26.3 the private `WeatherEffectRenderer.render(WeatherRenderState, RenderPass, RenderPipeline)`, which both `render` and `renderOit` call; on 26.4, whose variant overrides the mixin, the public `render(WeatherRenderState, RenderPass, OitStage)`, which both transparency modes call | It sets its own pipeline and bindings; `prepare` still runs and is captured at its return |
| `CloudRendererMixin`, and on 26.3 `CloudRendererOitMixin` | `CloudRenderer.prepare` and `render`, and on 26.3 `renderOit`, decided once in `prepare` for the frame | `prepare` touches only the cloud renderer's own buffers, so when vanilla clouds return it rebuilds what changed |
| `LevelRendererParticleMixin` | `ParticlesRenderState.submit` in `LevelRenderer.submitFeatures` | Skipping a submit queues no nodes and opens no pass; ticking and extraction still run |

Entity, block-entity, first-person, block-damage, and block-outline capture
divert a submit into the mod's own collector rather than cancel a draw, and a
submit vanilla never receives costs it no state. The mod's own draws into
Minecraft's targets, the Remix composite and the weather overlay, go through
their own `RenderPass` and `RenderPipeline`. Raw GL is reserved for work outside
any open pass: `AtmosphericSkyGenerator` restores the current program, the
texture units, and the buffer bindings the GL backend caches.

A pure read or early-return guard needs no replay. In Minecraft 26.3,
`WeatherEffectRenderer.render` returns when there are no columns or no buffer,
and `LevelRenderer` skips cloud preparation and drawing when the cloud option is
Off or the cloud colour is fully transparent. Check the pinned Minecraft version
rather than treating these examples as permanent contracts.

Cancel only draws that Remix replaces, such as terrain, weather, particles and
clouds. Do not bypass vanilla's extraction or the frame graph it feeds: camera,
frustum, matrices, render targets, tick delta, the render states the capture
reads, section scheduling, and Fabric's `LevelRenderEvents` all come from them.
Judge a cancellation by its injection and state correctness, not only a
frame-time delta. A GPU-bound run can hide a real render-thread saving.

### Reading Vanilla Bytecode

Minecraft 26.1 and later ship unobfuscated, so the names in the game's own
jar are the names the mod targets: no mappings, no refmap. The merged jar Loom
caches is enough for `javap`; `gradlew genSources` additionally writes a
decompiled sources jar next to the processed jar under
`.gradle/loom-cache/minecraftMaven/net/minecraft/minecraft-merged-<hash>/<release>/`,
where `<release>` is the Minecraft release the target builds against, `26.3`
or `26.4.1`.
Those sources are decompiled after the mod's and Fabric's access wideners are
applied, so a member they show as `public` may be private in the game. Check
access flags, and whether a member or call exists at all, with `javap -p` on
the unmodified merged jar before adding or deleting an access-widener line.
Earlier versions and the Yarn- or Mojang-mapped jars of the 1.21.1 era remain
in the cache after a version bump; check the version in the path.

A Git Bash example:

```bash
javap -p -c -classpath ~/.gradle/caches/fabric-loom/26.3/minecraft-merged.jar com.mojang.blaze3d.vertex.VertexConsumer
```

For the 26.4 target the jar is under `fabric-loom/26.4.1/`. A hook both
versions share needs its anchor checked in both jars.

If you need to search all callers of a descriptor, extract the whole JAR into
a temporary directory outside the repository. A shell `unzip` wildcard may
stop at a directory separator and silently omit subpackages. Search the
extracted classes for the exact descriptor, disassemble candidates, and remove
the extraction afterwards. Do not leave thousands of class files in the tree.

### Verifying A Mixin Injection

Whether a mixin's injectors, shadows, and accessors still find their targets
is checked without a launch: `MixinApplicationTest`, which `.\gradlew.bat test`
runs in `fabricTest`, loads the target class of every mixin in the main mixin
package under Fabric Loader and fails with the mixin's name when one does not
apply. It checks the selected target only, the shared config and that
version's own, against that version's game, so a mixin is verified on both
targets by running both suites:

```powershell
.\gradlew.bat test
.\gradlew.bat test "-PmcVersion=26.4"
```

A shared mixin that applies to 26.3 can still miss on 26.4, where the target
may have moved or changed its signature; a 26.4 variant of it keeps its name
and its place in `rtx-remix-renderer.mixins.json` and overrides the file, and
only a mixin one version alone has is listed in that version's
`rtx-remix-renderer.version.mixins.json`. The Distant Horizons mixins are
applied the same way in `fabricDistantHorizonsTest`, which `test` also runs,
to the Distant Horizons jar each version compiles against. Entity Culling's
mixin is not covered; it needs the mod installed. Where a hook landed and
whether it fires are checked in a running client of each target the hook
touches, as follows.

`Mixing X from ... into net.minecraft...` (or `com.mojang...` for the
`renderpearl` GPU classes such as `FrontendGpuSurface` and `GlBackend`) in
`run/logs/debug.log` proves registration, not an applied injection or an
executed target. The check reads Loom's development client, which
`:versions:26.3:fabric:runClient`, Fabric's standard Gradle task, starts from
`run/` at the repository root; for 26.4 it is
`.\gradlew.bat :versions:26.4:fabric:runClient "-PmcVersion=26.4"`, which
starts Minecraft 26.4.1 from the same `run/`. Check one target at a time and
clear the export between them, and keep a world you still want in 26.3 out of
`run/saves/`, since one that 26.4.1 has opened no longer opens in 26.3.
Temporarily add `-Dmixin.debug.export=true` to
the client `vmArgs` in `gradle/fabric-module.gradle`, launch
`runClient`, and disassemble the transformed class under
`run/.mixin.out/class/<package path>/<Class>.class` with `javap -p -c`, for
example `run/.mixin.out/class/net/minecraft/client/renderer/chunk/ChunkSectionsToRender.class`.
A mixin on a nested target, such as `RebuildTaskMixin` on
`SectionRenderDispatcher$RenderSection$CompileTask`, exports under the nested
class's binary name. Classes are exported at load, so a later shutdown crash
does not invalidate the export.

An `@Inject` merges a `handler$<id>$rtx-remix-renderer$<handler name>` method
and a call at the intended offset: `invokespecial` for a private instance
handler, `invokestatic` for a static one. MixinExtras injectors
(`@WrapOperation`, `@WrapWithCondition`, `@WrapMethod`,
`@ModifyExpressionValue`) merge handlers under their own prefixes, such as
`wrapOperation$` and `wrapWithCondition$`, and a `@ModifyArg` under
`modify$`; search the export for the handler name. If the call is present but
does not fire, investigate vanilla's frustum, dimension, cloud-mode, weather and
render-state gates, and whether the frame reached `LevelExtractor.extract` at
all. Minecraft 26.3 and 26.4 ship unobfuscated, so the exports, the classes
loaded from `versions/<version>/fabric/build/classes/`, and the JAR in
`versions/<version>/fabric/build/libs/` all use the game's own names; nothing
is remapped. Remove the diagnostic flag and export afterwards.

## Tests

```powershell
.\gradlew.bat test
.\gradlew.bat test "-PmcVersion=26.4"
```

With no `-PmcVersion`, the root task runs the 26.3 Fabric suite,
`:versions:26.3:fabric:test`, which covers JVM-side behavior and data
contracts; `"-PmcVersion=26.4"` runs the 26.4 suite, `:versions:26.4:fabric:test`,
against Minecraft 26.4.1. Each `test` first runs the module's `fabricTest`,
the tests tagged `fabric` under Fabric Loader with the mixins of the shared
and the version's own mixin config in effect, and its
`fabricDistantHorizonsTest`, the tests tagged `distanthorizons` with the
Distant Horizons jar the version compiles against installed as a mod. A test
runs with the repository root as its working directory, so a
test reads `packaging/`, `docs/`, or `rtxremix-java/` by those paths. To run a
subset, filter the module task,
`.\gradlew.bat :versions:26.3:fabric:test --tests "<pattern>"`, because the
root `test` task accepts no `--tests`. Before launch, verify the
distributable artifact too:

```powershell
.\gradlew.bat package
.\gradlew.bat package "-PmcVersion=26.4"
```

The suite does not cross the JNI boundary and it does not render, so it cannot
tell you that a change looks right. Two things follow. First, `test` still
needs the C++ toolchain, because every task that reaches `classes` builds the
bridge and fetches and stages a missing runtime first. Second, a rendering
change is not reviewed until someone has looked at it in a running game: build
and launch it with `tools\rtx.bat launch`, and with
`tools\rtx.bat launch --minecraft-version 26.4` when 26.4 compiles the code
you changed, and say in the pull request what you looked at, on which
versions, and what you saw. Screenshots of the before and after, taken from the
same position, are the most useful thing you can attach.

NVIDIA's offline mixin and packaging gates for its 1.21.1 targets, such as
`ForgeMixinContractTest`, are carried with those sources and do not run here.

For wrapper changes, the same root Gradle workflow compiles the shim with its
mod callers and builds the bridge into `build/native/{win64|arm64}/`.
Visual Studio C++ tools and `JAVA_HOME` pointing to a 64-bit JDK 25 are
required. Gradle fetches the pinned runtime automatically when it is missing.
Use `.\tools\rtx.bat sdk local --path <runtime dir> --arch win64` for a local build,
as described in [Getting Started](docs/GETTING_STARTED.md#get-a-runtime).
Packman-managed runtimes in `remix-runtime/{win64|arm64}/` are junctions into
the shared cache. Never copy bridge outputs into them or commit SDKs or native
build outputs. Launch with `tools\rtx.bat launch` before requesting review on an
API change: Java compilation alone does not validate native loading.

The Python tooling has a separate check command:

```powershell
.\tools\rtx.bat check --tests
```

It uses the shared uv project and tracked `tools/uv.lock` to run Ruff format
checks and linting, ty type checks, and the pytest suite, including the
public-boundary gate. The bootstrap installs uv when needed and manages Python
>=3.15; uv >=0.13 is required. This check needs neither a GPU nor a staged
world, art pack, or runtime. See [Developer tooling](tools/README.md#configuration)
for configuration and assets.

Before publishing, include the commit-message boundary check:

```powershell
$env:PUBLIC_COMMIT_RANGE = "main..HEAD"
.\tools\rtx.bat check --tests
Remove-Item Env:PUBLIC_COMMIT_RANGE
```

Use the actual target branch instead of `main` if the change targets another
branch. Keep machine-local choices in ignored `tools/config.local.json`; the
shipped defaults pin the demo world and art pack and select no graphics preset.

To build an installable release, run `.\tools\rtx.bat release`; `--dry-run`
prints what it would run. A release carries every Minecraft version in
`builtVersions`, 26.3 and 26.4, and Gradle configures one version per
invocation, so the command runs
`.\gradlew.bat releaseComponents "-PmcVersion=26.4"`, which builds, tests and
packages 26.4's pieces and records the commit and tree they come from, read
before the build starts, and then
`.\gradlew.bat stageReleaseAssets "-PmcVersion=26.3"`. Run alone,
`releaseArchive` or `stageReleaseAssets` fails, naming the invocation to run,
unless every other built version's pieces are there and were built from the
current commit and tree. The bundle verifies each version's Fabric component,
stages them all under
`build/release/components/fabric/`, each named for the Minecraft release it
installs (`-mc26.3-` and `-mc26.4.1-`), stages the runtime of every architecture
the catalog declares, x64 alone in this fork, once under
`build/release/runtime/`, and adds the RTX Remix Materials and RTX Remix
Showcase World zips, the installer, its documentation, `project-state.json`,
and the license notices, and writes a ZIP with the same layout,
`build/distributions/rtx-remix-renderer-mc26.3-mc26.4.1-<buildVersion>-installer.zip`.
It checks that the runtime it carries once is the runtime payload of every
version's self-contained JAR. The installer asks which Minecraft version to
install and assembles that version's component and the host architecture's
runtime into a self-contained JAR. The release is always universal, covering
every declared architecture, so the release tasks refuse `-Parch`. Standalone
`package` artifacts remain self-contained: one universal JAR, or with `-Parch`
one JAR for that declared architecture. The baseline resource pack is built
into every JAR.

The pack and world come from the `resourcePack` and `world` pins in
`tools/config.json` that development launches use, so moving a pin changes the
next release too. `stageReleaseAssets` collects the files a release carries in
`build/release-assets/`, four kinds and five files:
`rtx-remix-renderer-<mod-version>-mc26.3-fabric.jar` and
`rtx-remix-renderer-<mod-version>-mc26.4.1-fabric.jar`, the self-contained
JARs of 26.3 and of the 26.4 line, which runs on Minecraft 26.4 and 26.4.1;
`RTX-Remix-Materials-<version>.zip`, whose pack declares the resource pack
formats of 26.3 and 26.4 as one range; `RTX-Remix-Showcase-World-<version>.zip`;
and the installer bundle. Only these release tasks download
the pack and world; `build`, `test`, `package`, and `releaseComponents` never
do.

### Visual Comparisons

Capture both revisions from one dedicated, clean worktree so its
checkout-specific Prism instance keeps the save, pose, and `options.txt`
settings unchanged. Stop the client, check out the comparison revision detached, launch
it with `tools\rtx.bat launch` and capture it, then return to the feature
revision and repeat. The integrated Java facade and JNI sources switch with the
checkout. If its runtime manifest changed, restore that revision's pin with
`tools\rtx.bat sdk packman` before launching, or explicitly select the matching
local runtime. Keep the shipped `packaging/rtx.conf` matched to the runtime too.
`tools\rtx.bat launch` rebuilds and installs each revision, and refuses to start
while a client from the checkout is still running. For a comparison on 26.4,
add `--minecraft-version 26.4` to both launches: that version plays in an
instance of its own, so its save and settings are apart from 26.3's. To
compare the two versions with each other, launch the same revision once for
each.

F1 hides the first-person hand as well as the HUD. Vanilla's
`GameRenderer.renderItemInHand` skips
`FirstPersonHandsAndItemsRenderer.submitHandsWithItems` when the HUD is hidden,
and Remix captures the hand from that call. Do not use F1 for a hand or held-item comparison. To avoid chat text,
wait eleven seconds after the last command, beyond its ten-second fade.

[Remix debug views](docs/GETTING_STARTED.md#viewing-a-remix-debug-view) separate
geometry and material inputs from the final shaded image. Their indices belong
to the matching dxvk-remix source, not a stable mod enum. Read
[Rendering Diagnostics](docs/RENDERING_DIAGNOSTICS.md) before attributing a
clean geometry view with a final-image artifact to the capture path.

## Porting A Minecraft Version

Every supported target lives in the same checkout under
`versions/<minecraft-version>/`. The root `project-state.json` marks each
version `primary`, `maintenance`, or `archived` and declares exactly the
loaders CI must validate.

Keep a port low ceremony:

1. add the version to `project-state.json`;
2. add its `versions/<version>/minecraft/` integration;
3. add only the declared loader-provider hooks affected by API drift;
4. run target-specific build, package, and semantic fixtures; and
5. record live checks in the target-status report and pull request.

Use the same deterministic world, camera path, and shot set when comparing
loaders or versions. These fixtures test semantic parity, not byte-identical
sources. `tools\rtx.bat versions` reports the catalog in the checked-out
manifest; `tools\rtx.bat target-status` reports automated-contract, build,
artifact, and automated-live-run evidence and does not mutate or generate
source. A completed benchmark proves the declared fixture ran to completion;
visual or semantic parity remains an explicit reviewer attestation.

Do not introduce Stonecutter or source preprocessors merely to avoid a small
port. The canonical renderer and provider boundaries already share the stable
code. Gradle selects a version and loader at configuration time, so built JARs
contain no source-level version switches. Reconsider preprocessing only when
repeated ports demonstrate substantial duplication those boundaries cannot
absorb.

This checkout departs from that process in two stated ways. The 26.3 port
keeps its own copy of the renderer core, `versions/26.3/renderer-core/`, named
by the catalog field `rendererCore`, until it moves onto the shared
`renderer-core/`. Until then, a fix to shared renderer logic for 26.3 goes into
that copy, and nothing new is added to it. And a second version of the fork
does not copy the first: 26.4 names 26.3 as its `sourceBase` in the catalog and
holds only the files that differ, as the next section describes.

A hotfix of a version's Minecraft moves that version's line rather than
adding a version: `minecraft.version` becomes the hotfix, which has to be the
key or a patch release of it, with its data version and its pins, and
`minecraft.acceptedVersions` lists every release the JAR runs on. The key, the
`versions/<key>/` directories, `-PmcVersion`, and the development instance
stay. That is how 26.4 builds against 26.4.1 and still runs on 26.4.

## Differences Between The Minecraft Versions

Minecraft 26.4 compiles everything under `versions/26.3/` beneath its own
files in `versions/26.4/`. A file there at the same path relative to its source
root hides 26.3's, and `versions/26.4/base-excludes.txt` lists the 26.3 files
26.4 does not compile, each with a comment that says why.
[Source Inheritance](AGENTS.md#source-inheritance) has the rules and what 26.4
holds today, and
`.\gradlew.bat printSourceRoots "-PmcVersion=26.4"` lists both.

When the two versions need different code, put the difference in the first of
these places that holds it:

1. **One source for both.** Write the shared file against API both versions
   have unchanged, but only when that is neutral for 26.3: the same behaviour,
   no new per-frame or per-quad allocation, no extra render pass. Re-verify
   26.3 after such a change.
2. **A seam.** Move only the expressions that differ into a small class with
   the same name and the same methods in both trees: a final class, or, where
   the difference is in a vanilla supertype, a thin base class the mod's
   classes extend in place of that supertype. 26.3's goes under
   `versions/26.3/`, 26.4's at the same package path under
   `versions/26.4/minecraft/main/java/`, even for a class of the renderer
   core. The logic that calls it stays shared. `FluidIdentity`,
   `PassPipeline`, and `GlStateCache` are final seams;
   `FullySyncedBlockEntity`, `InputSlot`, and `PanelContainerScreen` are base
   classes.
3. **A whole-file variant.** Only when most of the file differs, as for
   `ExternalGlTexture`.

A non-mixin class 26.4 overrides keeps every public, protected, and
package-private method and constructor of 26.3's, with the same parameter
types, because shared code calls it;
`tools/tests/fork/test_source_inheritance.py` fails otherwise. An `@Override`
follows its version's vanilla supertype and is exempt, and so is a mixin
variant, whose members follow the vanilla class it targets: 26.4's
`ParticleResourcesAccessor` is static, 26.3's is not.

Mixins split the same way:

- A mixin whose target exists in both versions keeps its class name and stays
  in `rtx-remix-renderer.mixins.json`; where its injectors differ, a 26.4
  variant overrides the file. Split off the injector that differs into a mixin
  of its own rather than copying a large mixin
  (`SectionOcclusionGraphPropagationQueueMixin`).
- A mixin only one version has goes in that version's
  `rtx-remix-renderer.version.mixins.json`. A 26.3-only mixin class also goes
  on `versions/26.4/base-excludes.txt`.
- `defaultRequire` stays 1. Never mark an injector `require = 0` so that one
  source matches on one version and silently misses on the other; give each
  version its own mixin instead (`MinecraftTextureTickMixin`).
- The access widener stays one file, and every entry has to exist in both
  versions. A member only one version has is reached through an accessor
  mixin in that version's config (`RenderTypePipelineAccessor`).

New code only 26.4 has goes in `versions/26.4/minecraft/`, and a file there
imports a loader API only where it overrides a file on the 26.3 loader-import
ledger. There is no `versions/26.4/renderer-core/`. A test of a difference sits
in each version's test tree beside the file it covers; a test that needs the
mixins, such as one that classifies a real render type on 26.4, is tagged
`fabric`. Nothing chooses between the versions at run time: no preprocessor,
no check of the Minecraft version, and no reflection to reach a member one
version lacks. Build, test, and look at both targets before you open the pull
request.

## Syncing With Upstream

NVIDIA's repository is the upstream. A sync is a merge, never a rebase, so the
fork's history stays intact:

```powershell
git remote add upstream https://github.com/NVIDIAGameWorks/rtx-remix-minecraft.git  # once
git fetch upstream
git switch -c sync/upstream-<date>
git merge --no-ff upstream/main
```

`renderer-core/` and `versions/1.21.1/` merge without conflicts, because
nothing here edits them. Conflicts land in the shared files both sides change:
the guides, `build.gradle`, the installer, the tools, and the workflows. Take
upstream's structure and re-apply what the port needs, through the catalog
where upstream made a thing catalog data.

A merge brings NVIDIA's changes to its own trees but not to the 26.3 port. Each
change under `renderer-core/` or `versions/1.21.1/` is a porting to-do for the
matching file under `versions/26.3/`. List them with:

```powershell
git diff --stat HEAD MERGE_HEAD -- renderer-core versions/1.21.1
```

while the merge is in progress, or `git diff --stat HEAD^1 HEAD -- renderer-core
versions/1.21.1` once the merge commit exists. A file in `renderer-core/`
usually has its counterpart at the same relative path under
`versions/26.3/renderer-core/`. One that upstream renamed or rewrote when it
extracted the core has it under another name there or in
`versions/26.3/minecraft/`, so find it by class and content:
`core/DirectoryRuntimePayload.java` is `minecraft/NativeExtractor.java` in the
copy. A file in `versions/1.21.1/minecraft/` has its counterpart under
`versions/26.3/minecraft/` when the port has one. Read the
upstream commit messages for intent, port each change to the 26.3 API, and add
its tests under `versions/26.3/minecraft/test/java/`. Where 26.4 overrides the
26.3 file, port the change to the 26.4 file too, against the 26.4 API. Changes to
`rtxremix-java/`, `packaging/`, and the tools are shared and merge directly.
Finally run `.\gradlew.bat build`, `.\gradlew.bat build "-PmcVersion=26.4"`,
`.\tools\rtx.bat check --tests`, and `tools\rtx.bat launch` for each version,
and confirm `git diff upstream/main -- renderer-core versions/1.21.1` is still
empty.

## Pull Requests

The GitHub repository is the source of truth. Fork it, make your change on a
branch, and open a pull request against `main`. That is where review and
merging happen, for NVIDIA developers as much as for anyone else. A maintainer
reviews on GitHub and, when a change warrants it, runs it on an RTX machine
before approving.

Keep a pull request to one logical change. Unrelated reformatting, renames, and
drive-by cleanups make review harder and are usually better as their own
request.

Write commit subjects in the imperative, describing what the commit changes
rather than the order it was written in: "Cap concurrent section builds", not
"fixed the thing from yesterday". Squash review fixups into the commits they
belong to before the final review pass, and make sure each commit builds on its
own. Commit messages and the pull request title and body are checked along
with the code, since the squashed commit is composed from them.

Every commit needs a `Signed-off-by` trailer. See
[Developer Certificate of Origin](#developer-certificate-of-origin) below.

Pull requests and pushes to `main` run the [build workflow](.github/workflows/build.yml)
on GitHub-hosted Windows runners. It validates `project-state.json` and runs
the build and tests once for every Minecraft-version/loader target of a
version the catalog lists in `builtVersions`, here 26.3 and 26.4 on Fabric, on the JDK
the catalog declares for it (25). NVIDIA's 1.21.1 targets, which the catalog
declares but this checkout does not build, never enter the matrix.
The `build` and `check` status checks share those results.

For `build`, CI also packages and verifies each loader's universal JAR, which
carries every architecture the catalog's `architectures` declares, x64 alone in
this fork. Each packaging job checks that the bridge DLL of every declared
architecture matches its PDB.

For `check`, the tooling job installs uv and runs `tools\rtx.bat check --tests`
for Ruff formatting and lint, ty, the Python tests, and the public-boundary
gate. On a pull request it also scans the added commit messages.

The workflow uses read-only repository permissions and no secrets, including
for fork pull requests. The builds fetch the pinned runtime from public
Packman, so they need no credentials. Never add private ones to a workflow.
Run `.\tools\rtx.bat release` locally when validating release packaging. A maintainer starts the separate
[`release`](.github/workflows/release.yml) workflow described under
[Releases](#releases).
Benchmarks are a developer tool, not a public pull request or post-merge gate:
measure a performance change locally and put the numbers, workload, and visual
checks in the description. Do not depend on access to additional CI services
or GPU runners to contribute.

A pull request needs the required maintainer approvals before it merges, and
any push to the branch, a rebase included, dismisses the approvals it has, so
push fixups before asking for review and rebase only to resolve a conflict. It
is merged as one squashed commit, so write the pull request description as the
commit message you want to end up with.

## Releases

A maintainer releases by raising `mod.version` in `project-state.json`, which
the build, the installer, and the release workflow all read. The same commit
changes everything else that names the version:

- the two fork tests that pin it on purpose,
  `tools/tests/fork/test_catalog_26_3.py` and
  `tools/tests/fork/test_installer_26_3.py`; the other tests read it from the
  catalog or use sample builds of their own;
- the placeholder of the bug report form,
  `.github/ISSUE_TEMPLATE/bug_report.yml`;
- the guides that name it: [AGENTS.md](AGENTS.md),
  [docs/MULTI_LOADER_ARCHITECTURE.md](docs/MULTI_LOADER_ARCHITECTURE.md), and
  the example in
  [docs/PLAYING.md](docs/PLAYING.md#installing-without-the-installer);
- the `## Unreleased` heading of [CHANGELOG.md](CHANGELOG.md), which becomes
  `## <version> - <date>`;
- the label of the last section of the shipped payload history,
  `versions/26.3/renderer-core/main/resources/rtx-remix-shipped-payload.sha256`,
  which names the releases that shipped its hashes, as an earlier section's
  `# Minecraft 26.3 port 0.1.1, unchanged in 0.1.2` does, unless it already
  names this release. A change to the payload since the last release appends
  its lines under a new last section named for the release they will ship in,
  such as `# Minecraft 26.3 and 26.4 port 0.1.5`, and that label stays; where
  the payload did not change, the release adds itself to the last label.

`.\tools\rtx.bat check --tests` has to pass on that commit; the `check`
status runs it too. The maintainer then merges the commit and runs the
[`release`](.github/workflows/release.yml) workflow from the Actions tab. On a
GitHub-hosted runner it builds the release of every version in
`builtVersions`, as `tools\rtx.bat release` does: `releaseComponents` for each
built version other than the default one, then `stageReleaseAssets` for the
default one, and checks the staged files with
`validate-project-state.ps1 -ReleaseAssetsDirectory`, which expects exactly each
built version's JAR, one bundle named for the built versions that carries each
one's component and the runtime once, a Materials zip whose range covers them,
and the Showcase World zip. The same job verifies and
uploads the `remixbridge.dll` and `remixbridge.pdb` pair of every declared
architecture, x64 here, as
the `minecraft-bridge-release` Actions artifact. The release uses the tag
`v<mod-version>`. Tags are immutable, and existing published tag names are
never rewritten.

A draft has no tag yet. A person writes the release notes from that changelog
section and pastes them into the draft, and smoke-tests the draft's bundle on
an RTX machine, installing it and launching each install:

- once for each Minecraft version it offers;
- once moving an install from one version to the other;
- once upgrading an install that the previous release's bundle made and
  launched;
- while Distant Horizons 3.4.1 starts only on Minecraft 26.4, once with it in
  `mods\`, which the installer sets up for 26.4.

A launch passes when `latest.log` shows the release's build in its
`RTX Remix Renderer v<version> initializing` line and then
`RTX Remix renderer initialized successfully!`, and `/rtx status` in a world
reports `Renderer Initialized: true`. The person then publishes the draft;
GitHub creates the tag at that moment, so do not push the tag beforehand.

The bundle carries `packaging/INSTALL.md`, as its `README.md`, and
`packaging/INSTALLER_REFERENCE.md`, and both name the release's files and
Minecraft versions, so build the release after the last change to either.

This fork's releases so far were made by hand instead, on an x64 computer with
the x64 C++ tools:

1. Make the release commit as above, on the branch that becomes `main`.
2. Check that `.\tools\rtx.bat check --tests` passes on it with the
   commit-message scan, since no pull request scans the messages of commits
   that reach `main` this way:

   ```powershell
   $env:PUBLIC_COMMIT_RANGE = "origin/main..HEAD"
   .\tools\rtx.bat check --tests
   Remove-Item Env:PUBLIC_COMMIT_RANGE
   ```

3. Run `.\tools\rtx.bat sdk packman --arch win64`. It leaves
   `remix-runtime\win64` as it is when that links to the runtime
   `packman/remix-sdk.packman.xml` pins, and otherwise puts that runtime in
   place of a local SDK snapshot or an older Packman junction. Gradle leaves
   either where it is, and with one declared architecture nothing in the
   release build notices.
4. Build the files with `.\tools\rtx.bat release` from a clean tree, where
   `git status` shows no change, so that no build version ends in `-dirty`.
5. Check them as the workflow does, from the repository root:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .github\scripts\validate-project-state.ps1 -ReleaseAssetsDirectory build\release-assets
   ```

6. Keep that build's `build\native\win64\remixbridge.dll` and
   `remixbridge.pdb`, the pair the workflow uploads as
   `minecraft-bridge-release`, somewhere private, since the PDB holds the
   build's local paths. A debugger needs that very pair to read the bridge's
   frames in a player's crash dump, and a rebuild does not reproduce it.
7. Smoke-test the bundle as above.
8. Push the commit to `main` and let the build workflow pass, since the
   bundle's `README.md` links to the guides there. Then push an annotated tag
   `v<mod-version>` and attach the files to a release made from that tag, with
   notes written from its changelog section.

Up to 0.1.4 they were built with `-Parch=win64`. The installer release is now
always universal and refuses `-Parch`, and universal means every architecture
the catalog declares: this fork's `architectures` is `["win64"]`, so on an x64
computer with the x64 C++ tools `.\tools\rtx.bat release`, without `-Parch`,
builds the x64 release and needs no ARM64 toolset or runtime. The workflow
refuses a version whose release or tag exists, so a version takes one path or
the other.

## Developer Certificate of Origin

This project uses the Developer Certificate of Origin (DCO). There is no
Contributor License Agreement to sign. Every commit must carry a
`Signed-off-by` trailer certifying that you have the right to submit the work
under this project's license.

Git adds the trailer for you with `-s`:

```bash
git commit -s -m "Short description of the change"
```

Git uses your configured committer name and email for the trailer. Check your
identity before committing:

```bash
git config user.name
git config user.email
```

Three rules apply:

1. Use your real name. Anonymous contributions and pseudonyms cannot be
   accepted.
2. The sign-off address must match the commit author address.
3. Every commit in the pull request needs the trailer, not only the last one.

To add the trailer to the most recent commit:

```bash
git commit --amend -s --no-edit
```

To add it to every commit on a branch cut from `main`:

```bash
git rebase --signoff main
```

Both commands rewrite history, so force-push the branch afterwards.

### Developer Certificate of Origin 1.1

The full text of the certificate you agree to by signing off is reproduced
below and is also available at <https://developercertificate.org/>.

```
Developer Certificate of Origin
Version 1.1

Copyright (C) 2004, 2006 The Linux Foundation and its contributors.

Everyone is permitted to copy and distribute verbatim copies of this
license document, but changing it is not allowed.


Developer's Certificate of Origin 1.1

By making a contribution to this project, I certify that:

(a) The contribution was created in whole or in part by me and I
    have the right to submit it under the open source license
    indicated in the file; or

(b) The contribution is based upon previous work that, to the best
    of my knowledge, is covered under an appropriate open source
    license and I have the right under that license to submit that
    work with modifications, whether created in whole or in part
    by me, under the same open source license (unless I am
    permitted to submit under a different license), as indicated
    in the file; or

(c) The contribution was provided directly to me by some other
    person who certified (a), (b) or (c) and I have not modified
    it.

(d) I understand and agree that this project and the contribution
    are public and that a record of the contribution (including all
    personal information I submit with it, including my sign-off) is
    maintained indefinitely and may be redistributed consistent with
    this project or the open source license(s) involved.
```

## Reporting Bugs

A bug report is not a contribution you have to build: open an issue on the
project's [issue tracker](https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/issues),
and include everything listed in
[Reporting a Bug](docs/PLAYING.md#reporting-a-bug).
For wrapper failures, include the JDK version and failing Java stack trace or
native crash log as well.
Include the player's F3 coordinates. Held-item precision artifacts can appear
only thousands of blocks from the world origin.

[Reporting a Bug](docs/PLAYING.md#reporting-a-bug) also says which problems
belong to the runtime and go to the
[RTX Remix tracker](https://github.com/NVIDIAGameWorks/rtx-remix/issues)
instead; dxvk-remix itself takes no issues.

## Licensing Of Contributions

Contributions are accepted under the Apache License, Version 2.0, the same
license that covers this repository. See [LICENSE](LICENSE) for the full text,
[NOTICE](NOTICE) for attribution, and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for components carrying other
licenses. If your change vendors third-party code, add it to
`THIRD_PARTY_NOTICES.md` in the same pull request. Vendored code must have a
license compatible with this project's Apache-2.0 distribution. Do not copy,
translate, or lightly rewrite GPL-, LGPL-, or AGPL-licensed rendering-mod code
into this tree. A reference can inform an approach, but the submitted
implementation must be independently written against the Remix API and
Minecraft's interfaces, with rights you can certify through the DCO sign-off.
