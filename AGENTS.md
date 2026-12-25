# AGENTS.md: rtx-remix-minecraft

Context for AI coding agents working in this repository.

## Project Overview

`rtx-remix-minecraft` renders Minecraft through NVIDIA RTX Remix. This
repository is the unofficial community port to Minecraft 26.3 and 26.4, a fork
of NVIDIA's project that is not affiliated with or supported by NVIDIA. It
builds two targets, a Fabric mod for Minecraft 26.3 and one for Minecraft
26.4, each of which captures terrain, entities, particles, sky, and clouds
from the client and submits them to the Remix runtime as a path-traced scene.
The Java facade and JNI bridge are tracked under `rtxremix-java/`; the native
runtime and the Remix C API come from dxvk-remix. A change often spans all
three layers.

The checkout follows NVIDIA's multi-version layout. The root
`project-state.json` catalogs every Minecraft target; it declares NVIDIA's
Minecraft 1.21.1 with Fabric, Forge, and NeoForge as well as 26.3 and 26.4 with
Fabric, and its `builtVersions` lists 26.3 and 26.4. 26.3 is the default
target, `defaultMinecraftVersion`. The 26.4 target is the line of Minecraft
26.4: it builds and tests against the hotfix 26.4.1, and its JAR runs on
Minecraft 26.4 and 26.4.1 alone. NVIDIA's 1.21.1 sources
(`versions/1.21.1/`) and shared core (`renderer-core/`) are carried
byte-identical to NVIDIA's so that their changes merge cleanly. They are never
edited here and are not built here: one Gradle wrapper serves the checkout,
26.3 and 26.4 need Gradle 9.9 and Java 25, and upstream's 1.21.1 targets need
Gradle 8. Minecraft 26.4 is built beside 26.3: it inherits the sources of 26.3
and holds only what differs. See [Source Inheritance](#source-inheritance). A
world that Minecraft 26.4 or 26.4.1 has opened cannot be opened by 26.3 again,
nor one that 26.4.1 has opened by 26.4, which is why the developer tools give
each version its own game directory and the installer names the worlds a
newer Minecraft has saved and asks before it moves an install back to an
older one.

The 26.3 port lives in `versions/26.3/`:

- `minecraft/`: the 26.3 integration (`main/java`, `main/resources`,
  `test/java`), including everything only the port has.
- `fabric/`: the Gradle project `:versions:26.3:fabric`, with the Fabric entry
  points (`RtxRemixMod`, `RtxRemixCommonMod`), `fabric.mod.json`, the access
  widener, and `WindowMixin` (`src/main`, `src/test`).
- `renderer-core/`: the port's own copy of the core (`src`, `test`,
  `main/resources`), the counterpart of `renderer-core/`.

The 26.4 target lives in `versions/26.4/`: `minecraft/` holds the files that
override 26.3's at the same path and the files only 26.4 has, `fabric/` is the
Gradle project `:versions:26.4:fabric`, whose `build.gradle` names the
optional mods 26.4 compiles against, and `base-excludes.txt` lists the 26.3
files 26.4 does not compile.

NVIDIA's architecture says a port does not copy the core. This fork still
does, as a stated transitional state; converging onto the shared core is the
next project. Meanwhile, a fix to shared renderer logic goes into the matching
file under `versions/26.3/renderer-core/`, and nothing new is added there (a
ledger test enforces it). An upstream change that a merge brings into
`renderer-core/` or `versions/1.21.1/` is a porting to-do for the matching
file under `versions/26.3/`. See [Upstream And The 26.3 Port](#upstream-and-the-263-port).

## Source Of Truth

Prefer these sources in this order:

1. the 26.3 sources under `versions/26.3/` (`minecraft/main/java/`,
   `renderer-core/src/`, `fabric/src/main/java/`), and for 26.4 the files
   under `versions/26.4/minecraft/` that override them
2. `project-state.json`, root `build.gradle`, `settings.gradle`,
   `gradle/loader-module.gradle`, `gradle/fabric-module.gradle`,
   `gradle/release-versions.gradle`, and each
   `versions/<version>/fabric/build.gradle`
3. the Architecture section below
4. `README.md` and the guides under `docs/`

The three 26.3 directories compile as one source set, and a class keeps its
`com.nvidia.rtxremix` package wherever it sits: each file is in the directory
NVIDIA moved its counterpart to. 26.4 compiles the same set beneath its own
files. A package path named below, such as `lod/dh/` or `mixin/`, is relative
to `com/nvidia/rtxremix/minecraft/` in whichever directory holds it. NVIDIA's
`renderer-core/` and `versions/1.21.1/` describe NVIDIA's targets, not this
build.

There is deliberately no exhaustive standalone architecture specification; one
went stale faster than the code it described.
[Multi-Loader Architecture](docs/MULTI_LOADER_ARCHITECTURE.md) is NVIDIA's
guide to the ownership boundary, and its last section, written for this fork,
describes how the port departs from it. The code and the Architecture section
below remain authoritative for implementation details. Code standards and
review expectations are in [CONTRIBUTING.md](CONTRIBUTING.md) and apply to
agent-written code too. A subdirectory may carry its own `AGENTS.md`; read the
nearest one as well.

## Build, Run, Package, Test

Java 25, Windows, and the C++ toolchain are required. Gradle fetches a missing
Remix runtime automatically. [Getting Started](docs/GETTING_STARTED.md) covers local overrides.

```powershell
.\gradlew.bat build
.\gradlew.bat build "-PmcVersion=26.4"
.\tools\rtx.bat launch
.\tools\rtx.bat launch --minecraft-version 26.4
.\gradlew.bat test
.\gradlew.bat package
.\tools\rtx.bat release
```

`tools\rtx.bat launch` builds the mod, installs it into a checkout-specific
Prism Launcher instance of the selected Minecraft version, and starts
Minecraft through Prism. Installed Prism reuses its normal account profile;
portable Prism keeps its profile under `run-prism/`. Use
`tools\rtx.bat prism signin` with a Microsoft account that owns Minecraft:
Java Edition. See [Getting Started](docs/GETTING_STARTED.md#sign-in-to-prism).
The tools default to the catalog's default target, Minecraft 26.3 and Fabric;
`--minecraft-version` and `--loader` select another declared one, and
`tools\rtx.bat versions` reports which versions this checkout builds. Each
version has an instance of its own: the default keeps `rtx-remix-dev`, and
another gets `rtx-remix-dev-mc<version>`, so `--minecraft-version 26.4` builds
the 26.4 target and launches Minecraft 26.4.1 in `rtx-remix-dev-mc26.4`,
named `RTX Remix Dev (Minecraft 26.4.1)`. The Prism profile, its account, the
fixtures, the results, and the runtime are shared
([One Instance Per Minecraft Version](tools/docs/LAUNCHER.md#one-instance-per-minecraft-version)).

The neutral root applies no loader plugin. `project-state.json` is the
schema-versioned authority for the repository's Minecraft targets, Java
targets, support tiers, loader catalogs, dependency pins, module paths, and
the mod version (`mod.version`, 0.1.5 on this fork's release line). A release
commit raises it and changes everything else that
[Releases](CONTRIBUTING.md#releases) lists, the two fork tests that pin it
among them, and the label of the last section of the shipped payload history
unless that section already names the release.
`-PmcVersion=<version>` selects one version at Gradle configuration time and
`-Ploader=<loader>` narrows that build to one loader; both are read from the
command line only. Omitting `-PmcVersion` selects `defaultMinecraftVersion`,
26.3, and omitting `-Ploader` includes every loader declared for the selected
version, for 26.3 and 26.4 only Fabric, so a bare `build` configures only
`:versions:26.3:fabric` and `"-PmcVersion=26.4"` only `:versions:26.4:fabric`.
A version is selected by its catalog key: `26.4` selects the line that builds
against 26.4.1, and `26.4.1`, which is no key, is refused as unknown (the
tools add that it is a release 26.4 runs on). PowerShell callers must quote a
dotted value (`"-PmcVersion=26.3"`); unquoted, PowerShell passes `26`. A version outside
`builtVersions` fails at settings evaluation with "Minecraft <v> is declared in
project-state.json but is not built in this checkout";
`-PbuildUnlistedVersion=true` overrides that check, though 1.21.1 still cannot
configure on this wrapper. The resulting JAR contains only the selected target; no runtime
version switch or alternate loader code is packaged. Shared conventions in
`gradle/loader-module.gradle` apply common source, test, license,
runtime-payload, and package contracts. `gradle/fabric-module.gradle` holds
everything else about a Fabric mod JAR once for the fork's versions, and
`versions/<version>/fabric/build.gradle` keeps only the loader plugin (the
non-remapping `net.fabricmc.fabric-loom` 1.20.2, no mappings), the optional
mods its version compiles against, and the `apply`.

The root owns native compilation, runtime fetching, and `setupRuntime`. The
loader module's `classes` depends on `setupRuntime`, which compiles the JNI
bridge, fetches a missing runtime, and stages it into `run/`, so even `test`
needs the C++ toolchain. Only `runClient` also applies the resource-pack
migration. `build` leaves the lightweight development JAR,
`versions/<version>/fabric/build/libs/rtx-remix-renderer-<buildVersion>.jar`.
`<buildVersion>` is `mod.version`, a UTC timestamp, the short commit hash,
and `-dirty` for an uncommitted tree.
This fork builds, tests, and releases for Windows x64 only: the catalog's
`architectures` is `["win64"]`, and everything that follows it, the
packaged JAR, the installer bundle's `runtime/`, the bridge symbol check, and
CI, covers x64 alone, so nothing needs an ARM64 toolset. "Universal" means
every architecture the catalog declares, so x64 here.
`package` embeds the runtime and payload in one self-contained universal JAR,
`versions/26.3/fabric/build/distributions/rtx-remix-renderer-<mod.version>-mc26.3-fabric.jar`
for 26.3 and
`versions/26.4/fabric/build/distributions/rtx-remix-renderer-<mod.version>-mc26.4.1-fabric.jar`
for 26.4: the catalog's `packagedArtifact` pattern, whose `{minecraftVersion}`
is the release the version builds against, `minecraft.version`. `-Parch=` narrows local
packaging to one declared architecture, in a JAR whose filename carries that
architecture after the loader, and refuses one the catalog does not declare,
`arm64` here. Packaging verifies inclusion of every
`packaging/licenses/` file and excludes PDB symbols plus Python interpreter
and binding payloads. Staged and packaged contents must agree with
`NativeExtractor`. Tests run with the repository root as their working
directory.

A release carries every version in `builtVersions`, in four kinds of files,
which `stageReleaseAssets` collects in `build/release-assets/`: each built
version's universal JAR, `rtx-remix-renderer-<mod.version>-mc26.3-fabric.jar`
and `rtx-remix-renderer-<mod.version>-mc26.4.1-fabric.jar`; the RTX Remix
Materials and RTX Remix Showcase World zips,
`RTX-Remix-Materials-<version>.zip` and
`RTX-Remix-Showcase-World-<version>.zip`, which `materialsArchive` and
`worldArchive` build from what `fetchReleaseContent` pulls for the
`resourcePack` and `world` pins in `tools/config.json`; and one installer
bundle, which `releaseArchive` makes from those artifacts and the installer
and names for the release of every built version,
`build/distributions/rtx-remix-renderer-mc26.3-mc26.4.1-<buildVersion>-installer.zip`.
Gradle configures one version per invocation, so `.\tools\rtx.bat release`
(`--dry-run` prints the invocations) runs
`.\gradlew.bat releaseComponents "-PmcVersion=26.4"`, which builds, tests, and
packages 26.4's JAR and thin component and records in
`versions/26.4/fabric/build/release-components.json` the commit and the state
of the tracked files, read before the build starts, and the SHA-256 of each
piece, and then
`.\gradlew.bat stageReleaseAssets` for the default version
(`gradle/release-versions.gradle`). `verifyReleaseComponents`
(`packaging/verify-release-components.ps1`) stops the assembly, naming the
invocation that rebuilds what is missing, unless every built version's pieces
are there, were built from the current commit and tree, and are unchanged
since, and it checks that the one runtime the bundle carries is the runtime
payload of every version's JAR. The installer release is always universal,
so `releaseComponents`, `releaseArchive`, and `stageReleaseAssets` refuse
`-Parch`. The bundle stages each built version's thin Fabric component under
`components/fabric/`, named for the release it installs
(`...-mc26.3-fabric-thin.jar`, `...-mc26.4.1-fabric-thin.jar`), and each
declared architecture's runtime once under `runtime/`, x64 alone here, beside
`project-state.json`. Its `install.bat` asks which Minecraft version to install,
offering the versions whose components it carries, labelled with the release
each installs (`Minecraft 26.3`, `Minecraft 26.4.1`), asks for no loader, and
assembles that version's component and the host architecture's runtime into a
self-contained JAR, the host-specific subset of the universal JAR published
separately for manual launcher installs. On a Windows ARM64
computer the installer stops before it changes anything and says that the
release supports x64 only. The installer installs the mod as
`mods/rtx-remix-renderer-fabric.jar` and removes the versioned
`rtx-remix-renderer-*.jar` earlier fork releases installed. `build`, `test`,
`package`, and `releaseComponents` never fetch the pack or world. Both were
made for 1.21.1: `materialsPackMeta` declares in the pack zip a range every
built version accepts, `min_format` the lowest and `max_format` the highest
`minecraft.resourcePackFormat` among them, 97 (26.3) and 104 (26.4), because a
game drops a pack whose range leaves its own format out from `options.txt`,
and each version upgrades the world when a player first opens it. See
[Getting Started](docs/GETTING_STARTED.md) and root
[`build.gradle`](build.gradle) for the shared staging inventory.

`releaseComponents` fails when the commit or the tracked files changed while
its pieces were built, and the verifier also requires each record's
`buildVersion` to end in a prefix of the recorded commit, with `-dirty`
exactly when the tree had changes. `checkReleaseComponents` starts Windows
PowerShell without `PSModulePath`: a PowerShell 7 prompt or workflow step
would hand on PowerShell 7's, whose modules leave `Get-FileHash` undefined in
Windows PowerShell, and the verifier hashes with .NET and otherwise calls
compiled cmdlets, which that module path does not hide
(`tools/tests/fork/test_release_assembly.py`). The release workflow,
`.github/workflows/release.yml`, NVIDIA's with `Fork:` notes, runs the same
invocations and then checks the staged files with
`validate-project-state.ps1 -ReleaseAssetsDirectory`. `tools\rtx.bat release`
does not run that check; the hand-made steps in
[Releases](CONTRIBUTING.md#releases) do.

The installer keeps one Prism instance or launcher profile and moves it
between the built versions in place, in the game folder the install is in.
In Prism, `mmc-pack.json` gets the chosen Minecraft and Fabric Loader and
drops the LWJGL and Intermediary Mappings Prism added for the old Minecraft.
In the Microsoft launcher, the profile the Fabric installer registers for the
new release runs from that folder and takes the settings it lacks from the
installer's profile for the old one, which is removed, while a profile the
player renamed stays. There an install's release is read from the profile
that starts it (`Get-MsProfileRelease`), because the 26.4 line's JAR runs on
both 26.4 and 26.4.1. The other built version's pinned Fabric API leaves
`mods/`. An install still on Minecraft 26.4 counts as the 26.4 line's and goes
on to 26.4.1 without a question. A move back to 26.3 names the worlds in
`saves/` that a newer Minecraft has saved, by the `DataVersion` in each
`level.dat`, and with any there asks first: No ends the run with nothing
changed, and an unattended run warns and moves. Before anything changes, the
other mods in the game folder's `mods/` may hold the install on an earlier
release of the line: one whose `depends.minecraft` names exact releases that
leave out the one the line installs, as Distant Horizons 3.4.1-26.4 does,
puts the install on the newest release of `acceptedVersions` every such mod
names, and every launcher name, message, and step follows that release. A
mod that declares a range, such as Entity Culling 1.11.3's `~26.3`, is
neither counted nor named, even where Fabric Loader refuses it. An install on
a newer release, such as 26.4.1, moves back to the release kept: where
`saves/` holds worlds a newer Minecraft saved, they are named and an
interactive run asks first, but here No, or an unattended run, keeps the
install on 26.4.1, and the run goes on (`Select-ReleaseForOtherMods` in
`packaging/installer.ps1`). Install, Upgrade, and Repair never change,
replace, or delete a world.
[Moving An Install To Another Minecraft Version](packaging/INSTALLER_REFERENCE.md#moving-an-install-to-another-minecraft-version)
has the rest.

Do not run Gradle while a client from the same checkout is up: staging can fail
on locked DLLs or replace its live configuration. Stop the client or use another
worktree. Build guards should prevent a silently wrong artifact rather than
police checkout cleanliness.

Keep the unconditional tuning arguments in `loom.runs.client.vmArgs` in
`gradle/fabric-module.gradle`, which the Fabric module of every version the
fork declares applies, and `RECOMMENDED_JVM_ARGS` in
`packaging/installer.ps1` identical, and when `RECOMMENDED_JVM_ARGS` changes,
append its outgoing value to `PREVIOUS_RECOMMENDED_JVM_ARGS`. Opt-in benchmark
and profiling arguments are excluded. See
[JVM Arguments](docs/TUNING.md#jvm-arguments). NVIDIA's
`versions/1.21.1/fabric/build.gradle` keeps its own copy, which is carried, not
kept in step.

## Upstream And The 26.3 Port

NVIDIA's `main` contains every Minecraft target it maintains under
`versions/`, marks each `primary`, `active`, `maintenance`, or `archived` in
`project-state.json`, and expects a port to add a catalog entry, a
version-specific Minecraft integration, and loader adapters without copying
`renderer-core/`. This fork adds six catalog fields to that schema, each with
a default that leaves NVIDIA's 1.21.1 block valid unchanged:

- `builtVersions` (root): the versions this checkout builds, tests, and
  releases; absent means every declared version. Here `["26.3", "26.4"]`.
  `settings.gradle` refuses another `-PmcVersion`,
  `.github/scripts/validate-project-state.ps1` derives the CI matrix and the
  versions a release carries from it, and `rtx versions` and
  `rtx target-status` report it.
- `versions.<v>.sourceBase`: the declared version whose sources the version
  compiles beneath its own; absent means it inherits nothing. The base is
  another version, has no `sourceBase` itself, and declares every loader id the
  version declares. For 26.4 it is `26.3`. See
  [Source Inheritance](#source-inheritance).
- `versions.<v>.rendererCore`: the directory whose `src`, `main/resources`,
  and `test` `gradle/loader-module.gradle` compiles as the core; default
  `renderer-core`, or the base's for a version with a `sourceBase`. For 26.3
  it is `versions/26.3/renderer-core`, which 26.4 therefore compiles too.
- `versions.<v>.minecraft.resourcePackFormat`: the game's resource pack
  format, 97 for 26.3 and 104 for 26.4. The tools' staged art pack declares
  exactly the selected version's, the Materials zip the range from the lowest
  to the highest among the built versions, and the installer refuses a pack
  whose range leaves the chosen version's out; absent keeps the pack's own
  `pack.mcmeta`.
- `versions.<v>.minecraft.acceptedVersions`: the Minecraft releases the
  version's JAR runs on, oldest first, each the key or a patch release of it,
  `minecraft.version` among them; absent means `minecraft.version` alone. For
  26.4 it is `["26.4", "26.4.1"]`. A Fabric JAR that runs on more than one
  release depends on an array of exactly those releases
  (`"minecraft": ["26.4", "26.4.1"]`), which `gradle/loader-module.gradle`
  writes in place of the one release NVIDIA's unchanged `fabric.mod.json`
  template names, and `processResources` fails unless the written metadata
  lists exactly them. 26.3's JAR still depends on `"26.3"`.
- `versions.<v>.loaders.<l>.builtinResourcePackListed` (default `true`):
  whether the loader's built-in pack is written to `options.txt`. For 26.3
  and 26.4 Fabric it is `false`, so the tools, installer, and migration never
  list `fabric` and remove a stale entry.

The fork also replaces one of NVIDIA's rules. NVIDIA's `minecraft.version`
equals its version key; the fork's is the key or a patch release of it, the
key, a dot, and a number, so a line moves to a hotfix of its Minecraft and
keeps its key. 26.4's `minecraft.version` is `26.4.1`, data version 5141,
with Fabric API `0.169.5+26.4.1` and the declared range `>=0.169.4+26.4`.
`settings.gradle`, the validator, `tools/src/rtx_tools/loader_registry.py`,
and `packaging/installer.ps1` enforce the rule. The key names the version:
`versions/26.4/`, `-PmcVersion=26.4`, `builtVersions`, the
`:versions:26.4:fabric` tasks, `--minecraft-version 26.4`, the development
instance's ID, and the installer's `-MinecraftVersion 26.4`, which also takes
`26.4.1`. The release names what is built against and installed: artifact and
component names, the Prism component and launcher profiles, the installer's
labels, and the `config.minecraftVersion` a benchmark records. NVIDIA's
`versionRange` for 26.4 reads `[26.4,26.4.1]`, in agreement with
`acceptedVersions`; the fork's JAR metadata does not use it.

The 26.4 line is compiled, tested, and launched against 26.4.1 alone, and
nothing checks its JAR against 26.4's own client, so code that 26.4 compiles
may name only classes, members, and mixin targets that 26.4 has as 26.4.1 has
them. The developer tools launch the line on 26.4.1, where Fabric Loader
refuses Distant Horizons 3.4.1, so the capture of Distant Horizons on 26.4
shows in game only in an instance on Minecraft 26.4 set up outside the tools,
such as one the release installer kept there.

Converging the port onto the shared `renderer-core/` is the next project; until
then, these rules hold:

- Never edit, add, or delete anything under `renderer-core/` or
  `versions/1.21.1/`. `git diff upstream/main -- renderer-core versions/1.21.1`
  stays empty.
- The file list of `versions/26.3/renderer-core/` and the set of files under
  `versions/26.3/minecraft/` that import a loader API only shrink. Their
  ledgers sit beside `tools/tests/fork/test_transition_ledgers.py`; a deleted
  file's line is deleted with it. New code and tests go in
  `versions/26.3/minecraft/` (tests in `test/java/`) or `versions/26.3/fabric/`,
  and what only 26.4 has in `versions/26.4/minecraft/`.
  There is no `versions/26.4/renderer-core/`, and a file under
  `versions/26.4/minecraft/` imports a loader API only where it overrides a
  file on that ledger (`tools/tests/fork/test_source_inheritance.py`).
- To sync, fetch `upstream`, merge `upstream/main` with `--no-ff` (never
  rebase), and resolve shared files by taking upstream's structure and
  re-applying the port's needs through the catalog where upstream made a thing
  catalog data. Then list the porting to-dos with
  `git diff --stat HEAD MERGE_HEAD -- renderer-core versions/1.21.1` during the
  merge (`HEAD^1 HEAD` after it) and port each changed file to its counterpart
  under `versions/26.3/`, and to the 26.4 file that overrides that
  counterpart, if any. [Syncing With Upstream](CONTRIBUTING.md#syncing-with-upstream)
  has the procedure.
- Upstream's Python tests run against 1.21.1 as their ambient reference target
  (`tools/tests/conftest.py`) and stay as close to byte-identical as possible;
  every assertion about the fork's own versions goes in a file under
  `tools/tests/fork/`: `*_26_3.py` for 26.3, `*_26_4.py` for 26.4, and a file
  named for neither for a rule that holds for any version, such as
  `test_source_inheritance.py` for the rules of any version with a
  `sourceBase` and `test_release_assembly.py` for the release of whichever
  versions the catalog builds.

Do not add source preprocessors or runtime version switches.

## Source Inheritance

A version that names a `sourceBase` in `project-state.json` holds only what
differs from its base. Minecraft 26.4 names 26.3, and
`gradle/loader-module.gradle` composes its source sets for main Java, main
resources, test Java, and test resources from two groups of roots:

- Own roots: `versions/26.4/minecraft/` (`main/java`, `main/resources`,
  `test/java`, `test/resources`) and the loader module `versions/26.4/fabric/`
  (`src/main/java`, `src/main/resources`, `src/test/java`,
  `src/test/resources`).
- Inherited roots: the same directories of `versions/26.3/minecraft/` and
  `versions/26.3/fabric/`, and the renderer core, `versions/26.3/renderer-core/`
  (`src`, `main/resources`, `test`).

`rtxremix-java/src` is shared by every version and never overridden. Three
rules apply to each kind of root, and a version without a `sourceBase` is
neither filtered nor checked:

- Override: a file under an own root hides the file at the same path, relative
  to its source root, under every inherited root of that kind. A renderer-core
  file is overridden from `versions/26.4/minecraft/main/java/` at the same
  package path.
- Exclude: `versions/26.4/base-excludes.txt` lists the inherited files 26.4
  does not compile at all, one root-relative path per line with `#` comments.
  The build fails when a line names no inherited file, and when an own root
  holds a file at the same path.
- No duplicates: when two roots of a kind still provide the same path after
  those rules, the build fails and names both files.

`.\gradlew.bat printSourceRoots "-PmcVersion=<version>"` prints the selected
target's own, inherited, and shared roots, the files it overrides, and the
files it excludes. Build logic that reads a source file, the access widener
path in `gradle/fabric-module.gradle`, resolves it through the same roots, so
26.4 uses the access widener and `fabric.mod.json` of 26.3 until it has its
own.

Mixins follow the same split. `rtx-remix-renderer.mixins.json` lists the
mixins every version compiles. A mixin only one version has is listed in that
version's `rtx-remix-renderer.version.mixins.json`, a second config of the
same package, at the same path in both Minecraft modules, so the 26.4 copy
hides the 26.3 one. `fabric.mod.json` registers both configs. A mixin class
only 26.3 has goes on `versions/26.4/base-excludes.txt`. A mixin both versions
have under one name, with a body that differs, is overridden like any other
file and stays in the shared config. Every config keeps `defaultRequire` 1 in
both versions: no injector is made optional so that one source fits both. The
Distant Horizons config, `rtx-remix-renderer.distanthorizons.mixins.json`, is
overridden whole, because 26.4 lists a mixin 26.3 does not have. The access
widener stays one file whose entries exist in both versions; a member only one
version has is reached through an accessor mixin in that version's config
(`RenderTypePipelineAccessor`, `ExternalTextureProviderAccessor`).

A difference between the versions goes in the first place that holds it:

1. One source for both, written against API both versions have unchanged,
   when that is neutral for 26.3: the same behaviour, no new per-frame or
   per-quad allocation, no extra render pass (the atlas lookups through
   `AtlasManager`, `Math.clamp` for `Mth.clamp`, `VanillaStarField` reading
   `DefaultVertexFormat.POSITION`).
2. A seam: a small class with the same name and methods in both trees, 26.3's
   under `versions/26.3/` and 26.4's at the same path under
   `versions/26.4/minecraft/main/java/`, holding only the expressions that
   differ while the logic that calls it stays shared. A seam is a final class,
   or, where the difference is in a vanilla supertype, a thin base class the
   mod's classes extend in place of that supertype
   (`block/FullySyncedBlockEntity`, `block/InputSlot`,
   `screen/PanelContainerScreen`).
3. A whole-file 26.4 variant, only when most of the file differs.

`test_source_inheritance.py` requires a non-mixin class 26.4 overrides to
declare every public, protected, and package-private method and constructor of
26.3's, with the same parameter types once package qualifiers are dropped, so
shared code compiles against either copy; an `@Override` follows its version's
vanilla supertype and is left out.

What 26.4 holds today (`printSourceRoots` lists it):

- Seams: `gl/PassPipeline`, `gl/GlStateCache`, `entity/RenderLayerPipelines`,
  `entity/QuadVertexColor`, `texture/DynamicTextureRelease`,
  `terrain/capture/FluidIdentity`, `terrain/capture/BlockCrashDetails`,
  `input/OverlayCursor`, `ClientContentRegistration`, `block/BlockSounds`,
  `block/DyeTextureColor`, `block/InputSlot`, `block/FullySyncedBlockEntity`,
  `screen/PanelContainerScreen`, `particle/ParticleSpriteSets`,
  `entity/ec/EntityCullingFlags`, and `lod/dh/DistantHorizonsSupport`.
- A whole-file variant: `gl/ExternalGlTexture`.
- Mixins overridden under the same name: `ChunkSectionsToRenderMixin`,
  `WeatherEffectRendererMixin`, `TextureManagerMixin`,
  `ParticleResourcesAccessor`, `MinecraftTextureTickMixin`,
  `SectionOcclusionGraphPropagationQueueMixin`, and
  `mixin/distanthorizons/LodRenderSectionMixin`.
- Mixins only 26.4 has: `ExternalTextureProviderAccessor`,
  `FontTextureRegistrationMixin`, `NativeImageTextureWriteMixin`,
  `RenderTypePipelineAccessor`, and `SectionTaskCancelMixin` in its version
  config, and `BlazeDhRenderApiDefinitionMixin` in its Distant Horizons
  config; and one ordinary class, `texture/DynamicTextureCapture`.
- Excluded, listed in 26.3's version config: `CloudRendererOitMixin`,
  `CompileTaskCancelMixin`, `MouseHandlerRawPositionMixin`, and
  `NativeImageBackedTextureMixin`, whose target method or class 26.4 does not
  have.
- The tests of what differs, beside it in `versions/26.4/minecraft/test/java/`.

Minecraft 26.4 is in `builtVersions`, so `"-PmcVersion=26.4"` alone selects
it: it compiles, runs its tests, and packages its own JAR, CI builds, tests,
and packages it beside 26.3, and a release carries it beside 26.3.

## Runtime And Install Model

The mod needs the native runtime, not only Java code, and `NativeExtractor`
unpacks the bundled payload on first launch, version or architecture change,
or when `remix-sdk/` or its `d3d9.dll` is missing. Deleting
`.rtx-remix-version` also forces full re-extraction. Full extraction replaces
the mod-owned `remix-sdk/`, `rtx.conf`, and the shipped runtime textures in
`textures/`, now only `overcast_thunderstorm_bc6u.dds`, leaving anything else
in that folder alone, so a JAR installed without the release installer is
complete. With a matching marker and runtime present, launch restores a
missing `rtx.conf`, a missing runtime texture, and any missing shipped files
under `rtx-remix/` without replacing existing files. Both paths delete the
obsolete `textures/water_normals_flipbook.dds`, retrying on the next launch if
the delete fails; a development JAR carries no `native/` root and skips this.
The `rtx-remix/` payload is author-owned: an existing file is replaced only
when its content is a version of that file that has shipped, so an untouched
old default takes the current one and edited confs are never overwritten, even
during full extraction. Each file is written to a staging file beside it,
flushed to disk, and moved into place, because a partial file matches no
shipped version and would be kept as an edit.
`versions/26.3/renderer-core/main/resources/rtx-remix-shipped-payload.sha256`
records every shipped version; a payload change appends its line, under a
last section named for the release it will ship in, and never removes one,
and `ShippedPayloadHistoryTest` fails with the missing line.
Deleting a shipped conf restores its default on the next launch. A present
conf that fails to acquire still prevents renderer initialization; the error
identifies the file.

The runtime resolves `rtx.conf`, `dxvk.conf`, its `rtx-remix/` folder, its
caches, and its dump files against the process working directory, which a
launcher need not set to the game directory. When the two differ,
`RuntimeHome` moves each of those into the game directory through the
environment variable the runtime reads it from, set in the process before the
runtime loads, and leaves alone a variable the process started with. The
bridge's `crash\` folder is always under the game directory. `user.conf` and
`imgui.ini` have no such variable and stay in the working directory; a
`user.conf` in the game directory that will not be read is logged.

Baseline LabPBR textures live in
`versions/26.3/minecraft/main/resources/assets/` and load through the mod's
own hidden `rtx-remix-renderer` resource pack, which Fabric API keeps above
vanilla and below user packs and leaves out of `options.txt`. Development
setup, `rtx install`, and the release installer use
`packaging/migrate_resource_packs.ps1` to remove their exactly identified
legacy baseline copies and migrate existing pack order.

## Architecture

**Orchestration.** `RtxRemixMod` is the Fabric entrypoint: lifecycle hooks, key
bindings, and the `/rtx` command tree. `RemixRenderer` is the render thread's
bridge into Remix and owns the frame. Thread-safe stores wrap Remix-side meshes,
instances, textures, materials, and lights over raw `long` handles from the JNI
wrapper. `JoinBurstHold` keeps vanilla's level-loading screen up for a bounded
wait for stable frames after a world join (`LevelLoadingScreenMixin`), hiding
first-sight mesh, pipeline, and BLAS costs without holding the screen
indefinitely.

**Frame.** Minecraft 26.3 and 26.4 extract render state before they render,
and the mod's frame follows that split. `LevelExtractorFrameMixin` begins the frame at
the head of `LevelExtractor.extract`, before anything a pending texture or
material reload invalidates is extracted; while RTX is on, that is also where
the render origin moves (`RemixRenderer.beginWorldRenderFrame`), before any of
the frame is captured or submitted. `LevelRendererFrameMixin` brackets
`LevelRenderer.render`: its head opens the entity frame and its return marks the
world ready to submit. `GameRendererMixin` submits the Remix frame in
`GameRenderer.render3dHud`, after the first-person hand and before the screen
effects and the GUI. `TextureOverlay` composites the traced image onto the main
render target through a `RenderPass`, and `RemixWeatherRenderer` draws weather
over it the same way. Both open their passes and bind their pipelines through
`gl/PassPipeline`, which holds each pipeline with the kind of pass it draws in:
colour only for the composite, depth only for the weather's depth seed, colour
with depth for the weather. 26.4 creates a pass for a `RenderPassLayout` and
compiles a pipeline for one subpass of it, so its copy opens vanilla's layout
of each kind (`COLOR_ONLY`, `DEPTH_ONLY`, `COLOR_DEPTH`) and compiles each
pipeline for the subpass it is declared for, and binding it in a pass of
another kind fails loudly; the full-screen vertex stage is `core/screenquad`
on 26.3 and `core/screentriangle` on 26.4. `gl/GlStateCache` sets the active
texture unit and the colour write mask and deletes a texture through the
backend's state cache, the static `GlStateManager` on 26.3 and the GL device's
on 26.4, where `GlTexture` takes the device and `gl/ExternalGlTexture` has a
26.4 copy. Present goes through Remix by wrapping the backend call in
`FrontendGpuSurface.present` (`FrontendGpuSurfaceMixin`). Remix presents into a
child window it owns over Minecraft's window, so the host's default framebuffer
holds nothing usable and the present copies the main render target's colour
texture (`GlInterop.copyFromTexture`). That copy shares the image the
composite reads, so it zeroes the alpha it writes: Remix's output is opaque,
and while Remix renders nothing, such as during a shader compile, the
composite's `remix_blit.fsh` discards the zero-alpha texels and leaves
vanilla's frame in place instead of drawing the previous one upside down; the
weather overlay's `rain_refraction.fsh` discards them too. `GlInterop` marks each imported memory
object a dedicated allocation (`GL_DEDICATED_MEMORY_OBJECT_EXT`) before
`glImportMemoryWin32HandleEXT`, which Proton and Wine need. Vanilla skips the
present while the window is iconified, so `MinecraftClientMixin` presents then
too and every Remix submit stays paired with a present. The GL interop needs
the OpenGL backend. `MinecraftClientMixin` starts the game on OpenGL when the
launcher passes no `--graphicsBackend`, and `RemixRenderer.initialize` refuses
any other backend with a logged message, so the game keeps rendering through
vanilla (`GraphicsBackendPolicy`, `-Drtxremix.forceOpenGl=false` turns the
force off). On 26.3 the force changes the outcome only for a player who chose
Vulkan in Video Settings. On 26.4 the game's Default graphics setting tries
Vulkan first, so the force applies on every launch without
`--graphicsBackend`, a default install included; `RemixRenderer` logs the
preference it overrode.

**Overlay input.** `RemixInputGate` owns the Minecraft-side capture session for
the Remix overlays; `KeyboardMixin` and `MouseMixin` route the SDL input events
vanilla queues (keys, text input and IME composition, buttons, motion, scroll)
through it. Left Alt+X is matched by scancode with the event's modifier mask, so it
is the same physical key on every layout. A cancelled event still reports input
to vanilla's `FramerateLimitTracker`, so an open menu never trips the AFK frame
cap. Capture follows whether a native menu is shown, which `rtx.showUI` records:
`GameRendererMixin` has the gate read it through `GetConfigVariableResolved` at
the head of `GameRenderer.update`, the first game-renderer work of each frame.
The mod opens and closes menus by writing it, and the menus' own close and
switch controls, the runtime's menu hotkey, and its First Use Guide change it
too. Left Alt+X without Control toggles the developer menu over
gameplay or a screen. The only other open command in the mod is the RTX Remix
Graphics Settings button on the settings landing page; both open through
`RtxRemixMod.openRemixMenu`, and the button queues its request so the click
finishes dispatching first. Opening, by the mod or the runtime, finalizes held
key bindings, vanilla's F3 combination state, and active mouse interactions
because their releases will not reach Minecraft. Capture excludes Minecraft
input and cursor-lock requests, and screens see an off-screen cursor through
`MouseHandler.getScaledXPos` and `getScaledYPos` (`MouseMixin`) to clear hover
state; 26.3 also has the unscaled `xpos` and `ypos`, which
`MouseHandlerRawPositionMixin`, a 26.3-only mixin, hides as well. 26.4 hides
the cursor after keyboard navigation until the next mouse event, which never
reaches Minecraft while a menu holds input, so when a menu takes input
`input/OverlayCursor` tells Minecraft the mouse is in use, as a click does;
its 26.3 copy does nothing. Remix
resolves a write a frame or more later, so after the mod's own write the gate
ignores reads until one agrees with it. After
`OWN_WRITE_OVERDUE_FRAMES` frames without one, it logs that a config layer above
Derived Settings likely sets `rtx.showUI` and follows reads again. The native
controls take effect only because `SetConfigVariable` writes `NoSave` options
such as `rtx.showUI` to the Derived layer, where the menus write them; a User
Settings value would mask every native close. The packaged `rtx.conf` parks the
runtime binding on a chord Windows cannot deliver.

**Camera paths.** A time-aware shape-preserving cubic Hermite path over
nonuniform waypoint times with shortest-route unwrapped yaw, a strict version 1
JSON codec, and world-scoped storage. Playback applies each pose just before
`Minecraft.renderFrame`, so `GameRenderer.update` builds that frame's camera
from it. A waypoint's time of day is the overworld clock
(`Level.getOverworldClockTime`); playback writes it to the client clock
manager at once and, in single player, to the integrated server's clock on the
server thread. The default clock follows wall time; the fixed-60 clock
advances one deterministic sample per rendered frame, which benchmarks reuse
with their own frame index. `docs/CAMERA_PATHS.md` is the canonical guide.

**Gameplay-driven conf layers.** Option layers come from a mod root shipping
archetypes, acquired at init, and a world root inside a save supplying zone and
biome profiles, acquired on join. A world layer sits just above its mod
counterpart, so a map overrides per option rather than replacing an archetype,
and it needs the integrated server, so it is single-player only. Profiles
resolve above `rtx.conf` and below user settings and quality presets. The
time-of-day layer reads the overworld clock.

**Sky and weather.** Sky textures are generated and published on the render
thread, branched on the dimension's `DimensionType.skybox()`: the End keeps a
constant dark dome and a skyless dimension a black one with no sky ambient. The
sun, star, and moon-phase values come from the environment attributes at the
camera (`CelestialClock`), and the star field is copied from vanilla's own
`SkyRenderer.buildStars` mesh (`SkyRendererMixin`, `VanillaStarField`), so it
can arrive a frame after the sun and moon. `AtmosphericSkyGenerator` dispatches
raw GL compute outside any open `RenderPass` and restores the program, texture
units, and buffer bindings the GL backend caches. Weather is taken from
`WeatherEffectRenderer.prepare` as vanilla's prepared vertex buffer and its rain
and snow textures; vanilla's private draw, which both transparency modes use, is
cancelled, and `RemixWeatherRenderer` draws that buffer over the composited
image against a depth seeded from Remix (`WeatherEffectRendererMixin`). 26.4
draws weather in both modes through one public
`WeatherEffectRenderer.render(WeatherRenderState, RenderPass, OitStage)` over
texture handles, which the 26.4 variant of `WeatherEffectRendererMixin` cancels
at its head; each version's mixin hands `RemixWeatherRenderer` the texture view
and sampler of every kind of column it will draw.

**Procedural clouds.** Cloud identity and motion are stateless functions of cell
coordinates and synchronized world time, so clients reconstruct the same clouds
with no network state. One worker builds the mesh palette lazily, the render
thread uploads one mesh per frame, and each visible cloud submits one palette
mesh with one transform. Choosing the Classic cloud style switches to vanilla
texture partitions that keep vanilla's cloud period and phase; like 26.3
vanilla, they drift by game time, so every client sees them in the same place.
Vanilla's own clouds are withheld for a whole frame or not at all: the decision
is latched in `CloudRenderer.prepare` and applied to its `render`
(`CloudRendererMixin`) and, on 26.3, its `renderOit` (`CloudRendererOitMixin`,
which reads the latch through `cloud/VanillaCloudDrawAccess`). 26.4 has no
`renderOit`: under improved transparency it draws clouds through `render` in a
Clouds pass of its own that clears its target as it opens, so the cancelled
draw leaves what vanilla leaves with clouds off.

**Terrain.** Minecraft workers compile section meshes, and the mod captures
inside that compile (`SectionBuilderMixin` on `SectionCompiler.compile`). Every
block model, vanilla or modded, emits through Fabric's
`FabricBlockStateModel.emitQuads` into the capture emitter
(`BlockQuadEmitter`), fluids are redirected from `FluidRenderer.tesselate`, and
vanilla's own tesselation is skipped by reporting `RenderShape.INVISIBLE` while
capturing, so a capturing compile hands vanilla no layers. Where the emitter
tells two cells of one liquid apart, to cull the faces between them, average
surface heights, and flood covered water, it asks
`terrain/capture/FluidIdentity`: `Fluid.isSame` on 26.3, which pairs a source
with its flowing fluid, and the fluid itself on 26.4, which has one fluid per
liquid. A failed capture's crash report takes the block's details through
`terrain/capture/BlockCrashDetails`, whose vanilla helper is in
`CrashReportUtil` on 26.4. Each emitted quad
carries its own chunk layer, as vanilla now renders, so a block's quads can
land in different layers. A low-concurrency executor merges the captures into
chunk-column assets split into byte-capped pages per category, and the render
thread publishes them under a frame budget and retires replaced pages through a
bounded queue. Concurrent vanilla section builds are capped.
With capture on, `ChunkSectionsToRenderMixin` cancels vanilla's terrain draws
(`ChunkSectionsToRender.renderGroup` and `renderOit` on 26.3; on 26.4, whose
variant of the mixin overrides it, `renderLayers`, which every group is drawn
through) while the visibility walk, section compiles, and uploads around them
keep running. Under improved transparency 26.4 calls `renderLayers` straight
from `LevelRenderer.executeOit`, three times a frame, inside the pass each OIT
stage shares with the features, the world border, the weather, and the cloud
blit, which set their own pipelines and samplers. Vanilla's terrain
dirty state lives in `LevelExtractor` and its `SectionUpdateTracker` in 26.3
and 26.4, so the scheduling hooks sit there (`LevelExtractorTerrainMixin`) and on
`LevelRenderer` (`LevelRendererTerrainMixin`). While capture is on, integrated-server chunk delivery and
chunk unloads are paced by measured render-thread cost under separate budgets,
with chunk caps on delivery and a ring-edge bypass for unloads
(`LocalChunkBatchPacing`, `PacedUnloadQueue`, `ChunkDataSenderMixin`); the
client light engine's `LayerLightSectionStorage.swapSectionMap` publishes the
live section map as the visible snapshot instead of a clone
(`ClientLightSnapshotPolicy`, `LightStorageMixin`) while the integrated server's
engines, which have real readers on other threads, publish an immutable layered
view instead of vanilla's whole-map clone (`ServerLightSnapshot`); and the
client's sky-light surface walk is seeded at the packet's `WORLD_SURFACE`
height (`SeededSurfaceScan`, `SkyLightSurfaceScanPolicy`). `VanillaSectionBuilds`
keeps real copies until every build that latched capture off has finished.
Each policy has a `rtxremix.*` kill switch listed in `docs/TUNING.md`. 26.3
never compiles an uncompiled section until its eight neighbour columns are
loaded and lit (`SectionUpdateTracker.hasAllNeighbors`), and a column's light
comes on in the same render-thread task that re-flags its neighbourhood with
`setSectionRangeDirty`, so the 1.21.1 chunk-load rebuild storm is gone and chunk
loads stay vanilla. `NeighbourReflagFilter` instead drops the light-data
re-flags: while RTX is enabled, `LevelExtractorTerrainMixin` cancels
`LevelExtractor.setSectionDirtyWithNeighbors` at its head, which a light update
packet calls for the 3x3x3 neighbourhood of every section it carries light for.
Remix terrain reads no client light, so those rebuilds would recapture identical
geometry. The switch is `rtxremix.chunk.neighbourReflagFilter`; the rebuilds it
drops are counted as `Chunk.NeighbourReflagsDropped` and, with the switch off,
the ones vanilla then runs as `Chunk.NeighbourReflagsKept`. Block updates and
biome updates stay vanilla. The repeats a chunk load can still cause while the
light queue is behind are only measured: `Chunk.BuildsAheadOfChunkLight` counts
a build whose 3x3 column neighbourhood holds a column that is loaded but not yet
lit. 26.3 also keeps sections that turned to all air out of the visible graph,
so `ClientChunkManagerMixin` reports such sections for removal from the Remix
scene, and `ChunkManager` queues them when an unload is cancelled because the
server re-sent the column. Moving the view centre only moves the client cache's
ring of chunk slots, and the cache ignores the server's unloads for chunks the
ring has already left behind, so the same mixin reports those chunks as unloaded
at the head of `ClientChunkCache.updateViewCenter` (`ClientChunkRing`).

**Visibility.** The occlusion walk is the mod's allocation-free port of
vanilla's `SectionOcclusionGraph.runUpdates`. It runs by default with RTX on, on
a low-priority executor of its own (`ChunkRenderingDataPreparerMixin`,
`terrain/visibility/`); `-Drtxremix.vanillaVisibilityWalk=true` switches to
vanilla's walk instead. Vanilla's incremental propagation is handed the
mod's sliced work queue by `SectionOcclusionGraphPropagationQueueMixin`, one
injector each version has under that name: it redirects Guava's
`Queues.newArrayDeque` in `runPartialUpdate` on 26.3 and the `new ArrayDeque`
in its place on 26.4, and the choice of queue stays in
`ChunkRenderingDataPreparerMixin` behind `terrain/visibility/PropagationQueueAccess`.
Only the frustum cull is left to vanilla: since 1.21.2 the graph keeps reached sections
in an `Octree` that culls whole octants. The mod's coarse frustum index
(`BuiltChunkFrustumIndex`) and its replay of the render-thread slot move log
(`ChunkSlotMoveLog`, still recorded) are therefore not installed. Bringing the
index back would mean reproducing the octree's emit order and its near-section
classification, because in 26.3 that order drives compile scheduling.
`BuiltChunkStorageMixin` re-derives `ViewArea.repositionCamera` so a re-centre
moves only the slot planes whose target changed.

**Allocation.** The collector's concurrent work is what stretches frames at
high render distance, so the hot vanilla paths that run per section or per
frame are ported allocation-free and kept that way: the chunk visibility walk
and its far-section probe (`ChunkRenderingDataPreparerMixin`,
`terrain/visibility/`), whose graph nodes come from a per-state pool, and biome
colour blending. The walk still allocates what vanilla's own containers
allocate: the `Octree`, the propagation queue, and the per-chunk waiting lists.
Block model variant and part selection and the integrated server's per-tick
chunk iteration no longer allocate per call or per chunk in vanilla 26.3, so
the mixins that ported them are gone. Retained section meshes live in
C-allocated direct buffers outside the JDK's direct-memory budget
(`SectionMeshData`, `DirectBufferPool`), under explicit reference counts: the creator's reference travels worker, `BlockDataQueue`,
`TerrainState` entry; a column build retains each snapshot before submission
and releases in its executor task's `finally`; the last release returns the
buffers and makes the surfaces unreadable while the cached hashes stay readable
for diffing. Render-region snapshots are vanilla's per-section `SectionCopy`
objects; their block-state storage comes from pooled heap arrays
(`RenderRegionStoragePool`, `RenderedChunkMixin`). A copy is referenced by its
creator, by each `RenderSectionRegion` built from it, and by the frame's
`RenderRegionCache` until `LevelExtractor.extract` returns; a compile task
releases its region when it finishes, or when it is cancelled before it runs,
and the last release returns the arrays (`ChunkRendererRegionMixin`,
`RebuildTaskMixin` with the version's hook on `cancel`, `CompileTaskCancelMixin`
on 26.3 and `SectionTaskCancelMixin` on 26.4, `LevelExtractorTerrainMixin`).

**LOD terrain.** With the Distant Horizons each version supports installed,
3.3.4 on 26.3 and 3.4.1 on 26.4 (Fabric id `distanthorizons`; a compile-only
dependency that each version's `fabric/build.gradle` names, never packaged),
the far terrain it builds beyond Minecraft's render distance is path traced
instead of drawn by it.
Distant Horizons stays the authority on which sections exist, at what detail, and
whether they are drawn; the mod mirrors each as one retained instance
(`lod/`). Only `lod/dh/` and the Distant Horizons mixin config's
`mixin/distanthorizons/` name its types, and `DistantHorizonsSupport` decides for
both the mixin plugin and the renderer. `LodRenderSectionMixin` copies a
section's quads at the head of `LodRenderSection.uploadToGpuAsync`, before
Distant Horizons returns its pooled buffers, into a reference-counted
`LodGeometry`, and follows `setRenderingEnabled` and `close`; every change queues
the section once in `LodCapture`, and a copy carries its capture session's
generation. While capturing, `DistantHorizonsLodSource` cancels
`DhApiBeforeRenderEvent` and `DhApiBeforeDeferredRenderEvent` (Distant Horizons
still runs its render-thread tasks first, so uploads complete and its detail
swaps proceed) and overrides LOD shading to `DISABLED` and transparency to
`COMPLETE`, the one mode that builds the ground under water; `ClientApiMixin`
skips its vanilla fade passes; `LodBufferContainerMixin` completes
`uploadBuffersAsync` without uploading, so Distant Horizons keeps no GPU copy;
`MinecraftClientWrapperMixin` keeps vanilla's cloud setting. Stopping restores
both options. Distant Horizons reloads every section itself about two seconds
after either option changes, so a start resends the sections built before it
and a stop rebuilds them with real buffers. 3.4.1's `uploadToGpuAsync` also
takes a third buffer list and the vertex format the buffers were written in,
so 26.4's `LodRenderSectionMixin` has a five-argument handler and publishes a
section only in the 16-byte format the capture reads. 3.4.1 builds a 24-byte
format by default, with block models, sloped fluids, and textured grass tops;
26.4's `BlazeDhRenderApiDefinitionMixin` makes the Blaze3D render definition
name the 16-byte format while the capture runs, the only time Distant Horizons
does not draw, and leaves its answer alone otherwise, so captured LOD terrain
is whole blocks, as with 3.3.4. Distant Horizons discards and rebuilds a
buffer container whose format no longer matches, so on 26.4 a start rebuilds
every section once and a stop twice. Distant Horizons 3.4.1-26.4 depends on
exactly Minecraft 26.4, and Fabric Loader refuses to start 26.4.1 with it, so
the 26.4 JAR captures it on Minecraft 26.4 alone, and the installer keeps an
install that holds it on 26.4.
`LodTerrain` builds meshes on low-priority threads, nearest
the camera first (`LodMeshBuilder`: vertex colour over a white texel as albedo,
water as its own surface with the water material, normals from the face index),
and installs them under a frame budget. `LodClip` removes exactly the chunk
columns `ChunkManager.isColumnDrawn` reports, published up to the highest
section of the live chunk that holds a block, or within a chunk of the camera
published at all; merged quads split along chunk borders, what still overlaps
sinks 1/32 block, and a per-section clip signature rebuilds only sections whose
clipped set changed, at most every four frames while columns stream in.
`LodSwapTracker` keeps a section Distant Horizons stops drawing on screen while
the sections replacing it are built and holds a ready one while what it
overlaps lingers, so a detail swap shows neither a hole nor both. A section
Distant Horizons does not draw gives its mesh up and keeps its geometry.
`LodBudget` caps installed mesh bytes at a sixteenth of video memory, 256 MiB to
2 GiB, spent nearest first. `confs/view_distance_lod.conf` moves Remix's fade
out to the LOD radius, and the camera's far plane follows it (the weather
overlay's projection with it).

**Textures and atlases.** Atlas capture produces atlas-level materials plus
atlas-level PBR, emissive, and luminance textures; sprites carry UV bounds and
flags, never their own textures, and the atlas albedo is uploaded once, after
the atlas edits (`BlockTextureManager`). Every atlas is looked up through the
atlas manager, which owns every atlas on both versions:
`AtlasManager.getAtlasOrThrow` by id for the block, item, and particle atlases
and `AtlasManager.forEach` matched on the texture id for an entity atlas. The
texture manager never returns an atlas on 26.4. The block atlas holds only
block sprites in 26.3 and 26.4; items have their own atlas. The stitcher surrounds every
sprite with a padding ring that vanilla fills with the sprite's edge texels, so
every CPU atlas copy the mod builds fills that ring the same way for every
layer (`LabPBRConverter.fillPaddingRing`): Remix builds its own mip chain from
those copies, and an empty ring showed as a dark line along every block edge.
Vanilla animates atlases on the GPU, so no animated frame ever exists on the
CPU: after each `SpriteContents$AnimationState.tick` the mod rebuilds the frame
patch, or for an interpolated sprite the blend of two frames, from the
animation state (`SpriteAnimationStateMixin`, `TextureAtlasSpriteMixin`) and
forwards the batched patches (`AtlasAnimationForwarder`); each patch covers the
padded slot so the ring follows the frame. That needs the patch types in the
wrapper and runtime support for updating a texture from memory. Vanilla ticks
the atlases from `TextureManager.tick` on 26.3 and from `AtlasManager.tick` on
26.4, under the same condition; `MinecraftTextureTickMixin`, one per version
under that name, brackets whichever runs as the texture-tick profiling scope
(`profiling/TextureTickScope`). Glyph pages are
mirrored from the texture writes and buffer-to-texture copies of the frontend
command encoder (`FrontendCommandEncoderMixin`, `GlyphAtlasTextureMixin`),
because vanilla assembles them on the GPU and never keeps them on the CPU. On
26.3 a page reaches `TextureManager.register`; on 26.4, where it registers its
own resources, `FontTextureRegistrationMixin` registers its mirror at the
return of the `FontTexture` constructor, which is given the page's id.
Downloaded skins and other dynamic textures are snapshotted at
`TextureManager.register` and `DynamicTexture.upload` on 26.3. 26.4 has no
texture objects: its `TextureManagerMixin` variant reports at
`TextureManager.registerProvider` every texture an `ExternalTextureProvider`
provides (`ExternalTextureProviderAccessor`), `NativeImageTextureWriteMixin`
hooks the whole-texture `NativeImage.writeToGpuTexture`, and
`texture/DynamicTextureCapture` joins the two, which come in either order, so a
skin or an icon is snapshotted when it is registered and a map at every write.
`DynamicTextureCache` holds a tracked texture as an opaque object and asks
`texture/DynamicTextureRelease` whether it has given up its pixels: by the
image a `DynamicTexture` holds on 26.3, by `GpuTexture.isClosed` on 26.4. LabPBR sidecars are read
from their files and kept out of every atlas vanilla stitches:
`SpriteSourceListMixin` appends `LabPBRSidecarFilter` to each atlas's
`SpriteSourceList` in `SpriteSourceList.load`, after every source the packs
define, and it drops a sprite named another sprite's name in the same atlas
plus `_n`, `_s`, or `_sss` (the list is `LabPBRConverter.VARIANT_SUFFIXES`)
when one of that atlas's directory sources, whose folder and prefix the mixin
passes in, maps it to a real texture file. A suffixed texture with no base
stays, and so does a colour alias that only borrows a sidecar name, such as a
`single` source's `panel_n` for stone. The runtime builds a full mip chain over
the atlas copy it is given, and past a sprite's own size a mip texel averages
the sprite with its neighbours, so a stitched sidecar tinted them. The water
normal flipbook is generated in memory by the bridge
(`RemixAPI.generateWaterNormals`, `rtxremix-java/native/water_normals.cpp`,
seed 225) rather than shipped: `BlockTextureManager` creates it once per
renderer lifetime as a 12288x10240 `RG8_UNORM` normal texture (12 by 10 frames
of 1024 pixels), keeps it across resource reloads and water-setting commits,
destroys it with the renderer, and falls back to a flat normal if generation
fails.

**Particles.** Vanilla still ticks and extracts particles; the mod withholds
only the submit of the extracted state (`LevelRendererParticleMixin` on
`ParticlesRenderState.submit`) and reads the live particles from vanilla's
particle groups. Slot preparation and CPU mesh snapshots run on a dedicated
worker and are double buffered: the render thread publishes the previous
frame's payload at the top of the frame and joins the worker after submit, so
particles trail the scene by exactly one frame. Each particle's bucket follows
its `SingleQuadParticle.Layer` atlas: the particle atlas and the block atlas
have Remix materials, while particles on the item atlas or a mod atlas have no
route yet and are not drawn. Vanilla particle colours are lightmap tints, not
albedos, and the runtime lights a blended particle from the radiance cache with
no self-shadowing, so `ParticleTint` draws soot near-black to keep smoke dark
over a lit floor.

**Entities.** Since 26.2 vanilla renderers do not write vertices; they push
submit nodes into a `SubmitNodeCollector` that feature renderers later batch
by render type. The mod captures at the submit stage, where the owner and the
live pose stack are still known. `LevelRendererEntityMixin` and
`BlockEntityRenderDispatcherMixin` hand an extracted render state, whose entity
or block entity `EntityRenderStateMixin` and `BlockEntityRenderStateMixin`
attach at extraction, to `RemixSubmitNodeCollector`. That collector executes
each submit the way its feature renderer would, into the capture, so a model is
evaluated once and vanilla's collector receives nothing for a captured entity;
shadows, outline copies, crumbling overlays, and Fabric `submitCustom` nodes
are dropped. A glowing entity is also submitted to vanilla, without its blob
shadow, so the outline post-process still draws. Entities outside vanilla's
frustum are swept up closest-first under a budget, because a path tracer needs
them for shadows and reflections, and an entity that owns a Remix light this
frame is swept at any distance so its light never arrives without its housing.
With Entity Culling installed (Fabric id `entityculling`, any version whose
culling flags the mod can read; a compile-only dependency, never packaged, on
the build for each Minecraft version, 1.11.3 on 26.3 and 1.12.3 on 26.4, which
moved the culling test `entity/ec/EntityCullingFlags` reads to its `util`
package), what it hides stays in the scene at little cost. It hands vanilla's traversal an empty
state for an entity no ray from the camera reaches, which leaves the entity to the
sweep. The sweep admits such an entity as far as vanilla itself would render it,
within the `MAX_ENTITIES` budget, and replays the pose recorded on its first
culled frame under a transform taken fresh each frame: refreshed every 120 sweep
frames, and only while the sweep reaches it on every frame (`RemixEntityPass`). It
cancels `BlockEntityRenderDispatcher.tryExtractRenderState` at its head, where no
RETURN injector sees the cancel, so the Entity Culling mixin config,
`rtx-remix-renderer.entityculling.mixins.json`, applied only while
`EntityCullingMixinPlugin` finds the mod and its switch on, wraps the method
(`mixin/entityculling/`): a block entity left without a state although vanilla's
own early returns pass keeps its retained parts as last captured
(`RemixBlockEntityPass`, `RemixEntitySubmitter.keepOwner`), unless it is a placed
Copper Beacon, whose light follows its live pose, or holds a streamed mesh. One
that holds no parts is asked back into view for the second of grace Entity
Culling gives whatever comes back into view. `EntityCullingSupport` gates both
halves.
`GameRendererMixin` diverts the first-person
`FirstPersonHandsAndItemsRenderer.submitHandsWithItems` into the capture.
Rigid occurrences retain instances keyed by owner, category, layer, and part;
`CuboidMixin` keys a cube by its sprite at `ModelPart.Cube.compile`; strips and
beams stream transient meshes per frame. A baked quad's vertex colour comes
from `entity/QuadVertexColor`: the finished colour 26.3 keeps per vertex, or
on 26.4 the tint scaled by the vertex's brightness, as 26.4's own
`putBakedQuad` does, so a moving block keeps its ambient occlusion.
`RenderLayerUtils` decides a layer's surface from its pipeline's identity,
blend function, and depth state, and `entity/RenderLayerPipelines` names the
pipelines the special surfaces are known by and hands over a layer's
pipeline: 26.3's `RenderPipelines` constants and `RenderType.pipeline()`; on
26.4 the instances vanilla's cached pipeline factories return, each fetched
once without an OIT stage, and `RenderType.nonOitPipeline` through
`RenderTypePipelineAccessor`. The vanilla beacon beam is an
emissive surface, not a light: its translucent glow blends as `EMISSIVE` and
its opaque core stays alpha-tested as `EMISSIVE_CUTOUT`, so the core still
occludes where the beam runs through glass (`RenderLayerUtils`). Enchantment
glint is a second sampler of one pipeline in 26.3 and 26.4, so a glinted surface is
captured once, under its
glinted render type, and `RemixEntitySubmitter` gives that layer its plain
material with the glint as emission: vanilla's glint transform evaluated at
time zero over the surface texture's coordinates, the texel squared
(`GlintEmission`). That happens only with `rtxremix.entity.glint` set, at the
intensity `rtxremix.entity.glintIntensity` gives. Vanilla's separate glint
passes, over patterned shields and trimmed armour, are not captured, and
glinted block items keep their plain atlas material. `RemixBlockDamagePass` submits
static terrain damage decals from `LevelRenderer.submitBlockDestroyAnimation`
(`LevelRendererBlockDamageMixin`), and the block outline is captured at
`LevelRenderer.submitBlockOutline` (`LevelRendererBlockOutlineMixin`).
`CopperBeaconBlockEntityRenderer` submits the articulated beacon model; the
mount stays in terrain. `CopperBeaconPose` is shared with the per-frame disk
light. Server-authoritative block-entity state owns the axis parameters and
anchor tick; clients reconstruct motion from those and synchronized world time.
`ClientContentRegistration` registers the beacon's renderer and screen,
through `BlockEntityRenderers.register` and `MenuScreens.register` on 26.3 and
into the client registries on 26.4, which Fabric API's registry sync leaves
open while Fabric Loader runs the client initializers inside the `Minecraft`
constructor. The lines of the
beacon's blocks and screen that differ between the versions sit in
`block/BlockSounds`, `block/DyeTextureColor`, `block/InputSlot`,
`block/FullySyncedBlockEntity`, and `screen/PanelContainerScreen`.

**Lights.** Block lights are created, updated, and destroyed on the render
thread under their own budget, from resource-pack rules keyed by block state. A
hand-held item whose placed block shows a lit particle gets the same element in
hand, emitted from the capture collector's item submit once the item's pose is
on the pose stack (`RemixSubmitNodeCollector`, `HeldItemEffectsRenderer`), so
first person, the hidden shadow model, and other players share one hook. The
held flame and smoke draw vanilla's sprite set of their particle type, which
`particle/ParticleSpriteSets` finds through `ParticleResourcesAccessor`: in a
map on the `ParticleResources` instance keyed by the type's id on 26.3, in one
static map keyed by the provider's registry key on 26.4. The
sun and moon light follow the `SUN_ANGLE` attribute at the camera and exist
only in a dimension whose skybox is the overworld's. `HeldLightState` is the
one decision on whether a held item's lit element is burning: the local
player's Toggle Held Lights key puts out everything in their own hands, and by
default an open flame goes out for any holder whose eyes are under water. A
torch's own texture glows, so an item whose flame is out is drawn through the
atlas material with its emission off: `RemixSubmitNodeCollector.submitItem`
marks the item's own quads doused (`HeldItemEffectsRenderer.isDoused`), and
`RemixEntitySubmitter` gives those parts the `DOUSED` surface mode.

Terrain block lights are per-frame draws, not retained instances: every frame
`ChunkManager.draw` submits each surviving `TerrainLight` (the `RemixLight`
plus its position, power, and last drawn frame), so not drawing a light is a
complete cull. Culling applies the column Chebyshev box and the section
connectivity flood in `TerrainState`, then a power-aware reach test with
hysteresis. A light cull distance of 0 means Auto: `ChunkManager` resolves it,
and any explicit value, against Minecraft's render distance and pushes the
radius into `TerrainState` only on change, so `TerrainState` is always finite.
The flood rebuilds into a second set in per-frame slices and swaps it in when
complete; a section added mid-build marks the set dirty rather than expanding a
set about to be replaced. `LightManager` lights are never culled. Some small
emitters use `BuiltinEmission` instead of built-in analytic-light rules to avoid
diluting the sampler's candidate pool.

## Invariants

- Every Remix handle is created, updated, and destroyed on the render thread;
  workers hand over CPU data through bounded, generation-tagged queues
  (`BlockDataQueue`, `ChunkManager`, `LodCapture`).
- A retained instance is submitted where it is created or mutated, never once
  per frame (`ChunkManager`, `RemixEntitySubmitter`).
- A retained part keeps its ordinal and its transform moves without jumps,
  because the runtime takes motion vectors from each instance's previous
  transform and frame generation follows them: held smoke slots never share a
  pose, which would merge them into one part, the held-effect clock is summed
  in double precision, and a vanilla beam's spin, the beacon's and the end
  gateway's, wraps on a whole turn where each sets its clock (`HeldItemSmoke`,
  `HeldItemFlame`, `BeaconBeamSpin`, `BeaconRendererMixin`,
  `TheEndGatewayRendererMixin`).
- Every position submitted to Remix is relative to `RenderOrigin`, subtracted
  in double precision before the cast to float. Workers keep world or local
  coordinates and never read the origin; work prepared off the render thread
  copies the origin it used (`RenderOrigin`, `RemixParticleRenderer`).
- The render origin moves only in `RemixRenderer.beginWorldRenderFrame`, before
  anything of the frame is submitted, because the runtime's `SetWorldOrigin`
  moves everything submitted before the call and nothing after it. A retained
  terrain page or LOD section takes its translation afresh wherever it is
  submitted anyway; nothing is resubmitted because the origin moved, except
  that, as a fork-only addition, a retained entity part resubmits its transform
  after a move even when it reads the same, which a teleport by an exact
  multiple of the origin's step would otherwise leave displaced
  (`RemixEntitySubmitter.onRenderOriginMoved`).
- A prepared particle payload holds one frame's vertices, relative to the
  render origin it was prepared with, and a live bucket, so every path that
  suspends or tears down rendering discards it rather than
  publishing it, including a world swap that keeps the connection alive
  (`RemixParticleRenderer`).
- A coplanar decal stack, such as a banner's pattern layers, is one mesh in
  paint order, because Remix orders coplanar decals by primitive index rather
  than by depth; text turns draw order into depth the same way
  (`RemixEntitySubmitter`).
- An overlay that covers a whole surface and only adds light to it, the
  enchantment glint, is that surface's emission, never a layer in front of it.
  The runtime resumes a ray past a non-opaque hit from an origin pushed further
  than a shell offset, so the surface beneath would be skipped and the model
  would show its dark inside (`RemixEntitySubmitter.glintFor`, `GlintEmission`).
- A local first-person light is submitted with a zero volumetric radiance scale,
  because the volumetric grid reuses the previous frame's radiance and a
  camera-locked emitter would smear into distant geometry (`LightManager`).
- A LabPBR sidecar is never a sprite. An atlas copied to Remix holds base
  colour only, so a sidecar stitched into it would tint its neighbours at
  coarse mip levels; every consumer loads sidecars from their files through
  `LabPBRConverter.VariantCache` (`LabPBRSidecarFilter`, `SpriteSourceListMixin`).
- A resource reload overwrites a block-atlas, item-atlas, or entity texture
  whose size and format are unchanged instead of destroying it, a baked glint
  emission included. The runtime keeps the image of a destroyed texture that a
  material has used, so every recreated texture would stay in GPU memory until
  the game exits. DirectX normal maps are encoded to the runtime's octahedral
  form in the mod, because the runtime refuses to overwrite a texture it
  converted itself (`PersistentTextures`, `OctahedralNormals`,
  `BlockTextureManager`, `RemixEntitySubmitter`).
- Ordinary classes must not live in the mixin package, in any version's
  Minecraft or Fabric module (`MixinPackageBoundaryTest`).
- Nothing in this checkout edits, adds, or deletes a file under
  `renderer-core/` or `versions/1.21.1/`; both stay byte-identical to NVIDIA's.
  Nothing is added to `versions/26.3/renderer-core/`, and no new loader import
  appears in `versions/26.3/minecraft/`
  (`tools/tests/fork/test_transition_ledgers.py`).
- A version with a `sourceBase` differs from its base by files, never at
  runtime: an own file hides the inherited file at its root-relative path, an
  inherited file the version cannot compile is on its `base-excludes.txt`, and
  no preprocessor, version check, or reflection bridges the two. No two roots
  provide the same file, every exclude names an inherited file the version
  does not also hold, the mixins a version's configs list are exactly the
  mixin sources it compiles, and a non-mixin class the version overrides
  declares every non-private method and constructor of the base's, apart
  from an `@Override` (`gradle/loader-module.gradle`,
  `tools/tests/fork/test_source_inheritance.py`).
- Every injector of either version is required (`defaultRequire` 1 in every
  config) apart from the profiling-phase injectors marked `require = 0`, so an
  anchor a Minecraft version lacks fails a launch of that version that applies
  the config. One in the shared or the version config also fails that
  version's `MixinApplicationTest`, and one in the Distant Horizons config its
  `DistantHorizonsMixinApplicationTest`. No test applies the Entity Culling
  config, whose wrap of `BlockEntityRenderDispatcher.tryExtractRenderState`
  fails only a launch with Entity Culling installed. A hook whose anchor
  differs between the versions is a mixin of each version, a same-name variant
  or one in that version's own config, never an injector made optional so
  that it matches on one version and silently misses on the other
  (`MinecraftTextureTickMixin`).
- Nothing outside `lod/dh/` and `mixin/distanthorizons/` names a Distant
  Horizons type, and `DistantHorizonsSupport` gates the hooks and the capture
  together, so without the version's supported Distant Horizons installed,
  3.3.4 on 26.3 and 3.4.1 on 26.4, or with
  `rtxremix.lod.distantHorizons=false`, the mod behaves as if it were absent
  (`DistantHorizonsMixinPlugin`, `DistantHorizonsLod`).
- On 26.4, Distant Horizons is held to its 16-byte vertex format only while the
  capture runs, which is exactly when its draw is cancelled, because its
  Blaze3D pipeline draws only the 24-byte layout; it discards and rebuilds any
  buffer container whose format no longer matches the definition
  (`BlazeDhRenderApiDefinitionMixin`, `LodRenderSectionMixin`).
- Every atlas is looked up through `AtlasManager`, never by narrowing what
  `TextureManager.getTexture` returns to `TextureAtlas`: on 26.4 that compiles
  and is always false, so no atlas material would ever be built and nothing
  would say so (`AtlasLookupBoundaryTest`).
- Nothing outside `entity/ec/` names an Entity Culling type, and inside it only
  `EntityCullingFlags` does; `EntityCullingSupport` gates every use and
  `EntityCullingMixinPlugin` the hook, so without the mod, or with
  `rtxremix.entity.entityCulling=false`, the capture behaves as if it were absent
  (`EntityCullingBoundaryTest`). An entity Entity Culling culls keeps its last pose
  under a live transform while the closing sweep admits it (as far as vanilla
  would render it, within the `MAX_ENTITIES` budget), and a block entity it
  withholds keeps its retained parts unless it is a placed Copper Beacon, holds a
  streamed mesh, or holds none, never captured or cleared by a reload, in which
  case it is asked back into view (`RemixEntityPass`, `RemixBlockEntityPass`).
- The LOD clip removes the columns `ChunkManager.isColumnDrawn` reports (near the
  camera, `isColumnPublished`) and follows `drawnColumnGeneration` at most
  `CLIP_INTERVAL_FRAMES` frames late, so any change to when or how a column
  counts as published or drawn bumps the generation. A section's mesh catches up
  with its clip a build later, and a mesh built against a clip that has since
  moved on is installed anyway; whatever overlaps Minecraft's terrain in between
  sits `LodMeshBuilder.SINK` below its surfaces, so neither the clip nor the sink
  may be removed (`ChunkManager`, `LodTerrain`, `LodMeshBuilder`).
- A shown LOD section is hidden or replaced only in the frame what replaces it
  is ready, or after its maximum linger, except where ground is given up rather
  than swapped: a mesh the budget evicts, the meshes a material release, a level
  change or the end of capture drops, and a lingering or starved mesh that may
  lie over columns Minecraft's terrain now draws (`LodSwapTracker`, `LodBudget`,
  `LodTerrain.install`, `LodTerrain.starve`).
- The game runs on the OpenGL backend. The GL interop, the composite, the
  weather overlay, and the sky generator's raw GL depend on it; on any other
  backend the renderer refuses to initialize rather than half-work. The force
  that starts OpenGL when the launcher names no backend is what lets the
  renderer come up on a default 26.4 install at all, since 26.4's Default
  tries Vulkan first (`GraphicsBackendPolicy`, `MinecraftClientMixin`,
  `RemixRenderer`).
- A mixin that cancels vanilla render work leaves its caller the state it
  relies on: the render-pass bindings later draws in the same pass read, any
  work outside the pass (buffer writes, index-buffer growth, matrix and
  projection stacks), and the pass a method opens for itself
  (`ChunkSectionsToRenderMixin`, `CloudRendererMixin`, `CloudRendererOitMixin`,
  `WeatherEffectRendererMixin`, `LevelRendererParticleMixin`). Each hook is a
  mixin class named after its target, and a hook both versions have keeps its
  name in both; there is no catch-all `LevelRenderer` mixin.
- Never cancel `LevelExtractor.extract` or `LevelRenderer.render`, or return
  early from either. Remix is hosted inside vanilla's extraction and traversal
  and captures entities, block entities, the hand, and decals at their submits.
  Cancel only replaced draws; see
  [Cancelling Vanilla Render Work](CONTRIBUTING.md#cancelling-vanilla-render-work).
- The mod's own draws into Minecraft's targets go through `RenderPass` and
  `RenderPipeline` (`TextureOverlay`, `RemixWeatherRenderer`). Raw GL runs only
  outside an open pass and restores what the GL backend caches
  (`AtmosphericSkyGenerator`).
- A terrain recapture must clear Remix terrain, reload vanilla terrain, and
  explicitly queue the previous built set. Snapshot `builtSections` before
  `LevelExtractor.allChanged()` invalidates the compiled geometry, then call
  `recaptureTerrainForRemix`. The reload lands at the next extraction, and the
  queued set is applied there, right after `LevelRenderer.invalidateCompiledGeometry`
  (`LevelExtractorTerrainMixin`). `RtxRemixMod.rebuildLoadedTerrain()` owns
  this sequence. Commit settings once per transaction, never once per slider
  step.
- Schedule world-transition work through `client.execute`, not a flag drained
  by a world-render hook: those hooks stop when `client.level` is null, so the
  clear would land in the next world's initialization. Re-check the session
  after an executor hop.
- `JOIN` and `DISCONNECT` are not paired across server reconfiguration. A join
  handler must release the previous session's state before acquiring new state.
- Keep terrain budget loops allocation-free and do not time individual native
  calls with additional `System.nanoTime` reads. Reuse `ProfileScope`, the
  loop's deadline read, and clock-free `TerrainNativeCallStats` tallies.
  Avoid per-block/per-quad capture allocation and per-frame render allocation.
- Terrain capture has one path: every block model emits through Fabric's
  `emitQuads` into the capture emitter inside `SectionCompiler.compile`, the
  same path for vanilla and modded models (`SectionBuilderMixin`,
  `BlockQuadEmitter`).
- `BakedQuad` is an immutable record, so the entity capture's geometry digest
  is cached once per quad object in fields `BakedQuadMixin` adds to the record,
  without content verification; a resource reload bakes new quads with empty
  caches. A quad that does not carry the cache is re-hashed on every capture
  (`BakedQuadStaticGeometryCache`). That the JVM accepts the added record
  fields at runtime is not yet confirmed by a launch.
- Every retained `SectionMeshData` or render-region reference is released
  exactly once: `SectionMeshData` rejects an over-release, `DirectBufferPool`
  ignores a buffer that is already idle, and `RenderRegionStoragePool` relies
  on its callers' counts (`SectionMeshData`, `DirectBufferPool`,
  `RenderRegionStoragePool`).
- The visibility walk port produces vanilla's graph exactly: every reached
  node with its step and direction masks, which decide every later partial
  update. `-Drtxremix.vanillaVisibilityWalk` and `-Drtxremix.logVisibleSet` are
  how to prove it on a live world (`ChunkRenderingDataPreparerMixin`,
  `FarChunkProbeTest`). Frustum application and its octree stay vanilla's,
  because their emit order schedules compiles.
- A queued chunk unload is cancelled by the column's re-send, and a queued
  column that reaches the client ring's edge is sent at once regardless of
  budget (`PacedUnloadQueue`).
- Nothing a `ServerLightSnapshot` has published is ever mutated; the engine
  copies a nibble array before its first write after a publish
  (`LightStorageMixin`).
- The camera schema stays strict version 1 and its discriminator stays
  `"catmull-rom"` (`CameraPathCodec`); still shots are a separate file with
  their own strict codec, never extra waypoint fields (`StillShotCodec`).
- Authored camera paths stay separate from launcher-owned fixture staging,
  and shot sets live in the directory the trigger names, never inside a world
  fixture (`CameraController`).
- A value meant to stay dynamically blended is written as a conf layer, never
  through a user-layer config write (`ConfLayerDriver`).
- `remix-sdk/` and `rtx.conf` stay mod-owned and the `rtx-remix/` payload
  author-owned, and the native compile tasks, `setupRuntime`, and `package` stay
  aligned with the packaged contents they verify (`NativeExtractor`,
  `build.gradle`, `gradle/loader-module.gradle`,
  `packaging/runtime-payload.gradle`).
- The runtime's and the bridge's files follow the game directory, not the
  process working directory, and `RuntimeHome` is applied before the runtime
  loads, because the runtime decides where `metrics.txt` goes while it loads
  (`RuntimeHome`, `RemixRenderer`).
- The water-normal flipbook is generated, never shipped, and is created once
  per renderer lifetime on the render thread; the buffer it is generated into
  is direct and released after upload (`BlockTextureManager`,
  `RemixAPI.generateWaterNormals`).
- The launcher's account options (`--username`, `--accessToken`, `--uuid`,
  `--xuid`, `--clientId`) are blanked in the process command line before the
  runtime loads, because its crash dumps copy that line (`RemixRenderer`,
  `CommandLineRedaction`).
- Vanilla's shared worker pool and section-builder concurrency stay capped
  (`WorkerPoolCap`, `SectionBuildConcurrency`).
- Nothing but the render thread reads client light
  (`BlockAndLightGetter.getBrightness`, `LevelLightEngine.getLayerListener`)
  while capture is on: the published snapshot is then the engine's live map
  (`ClientLightSnapshotPolicy`, `LightStorageMixin`).
- There is one overlay toggle path. `RemixInputGate` alone owns the capture
  session. Every open request goes through `RtxRemixMod.openRemixMenu`, and
  every menu the runtime shows or hides reaches the gate through
  `RtxRemixMod.followRemixMenuVisibility`, which `GameRendererMixin` calls at
  the head of `GameRenderer.update` each frame and which allocates nothing on
  the Java heap. The packaged runtime menu binding stays away from Left Alt+X
  (`KeyboardMixin`, `MouseMixin`, `RtxSettingsScreen`, `packaging/rtx.conf`).
- The placed Copper Beacon is not a `BlockLightDefaults` rule: its block entity
  owns a dynamic articulated light, and a static rule would light it twice
  (`LightManager`, `CopperBeaconBlockEntityRenderer`).
- The vanilla beacon and its beam get no analytic light: a cylinder light that
  strong shimmers in unrelated areas, so the beam lights the scene only through
  its emissive surfaces (`RenderLayerUtils`, `RemixEntitySubmitter`).
- Whether a held item's lit element burns is decided once, in `HeldLightState`;
  the flame, the smoke, the hand light, the held beam, and the glow of the
  item's own texture all consult it (`HeldItemEffectsRenderer`, `LightManager`,
  `RemixSubmitNodeCollector`, `RemixEntitySubmitter`).
- A terrain light's cull is the decision not to draw it this frame, never a
  destroy; the radius `TerrainState` holds is finite and pushed only on
  change, because a changed radius dirties the whole flood (`ChunkManager`,
  `TerrainState`).
- Keep `rtx.showUICursor = false` in `packaging/rtx.conf`. The mod does not
  write this key; the runtime software cursor can leave the OS cursor hidden.
- Change `BlockLightDefaults` and `BlockLightIntensityControls` together.
  Their rule-id sets are validated during resource reload, not just unit tests.
- Run entity capture on the render thread. Vanilla shares mutable renderer and
  model instances; gathering entities in parallel races on their part angles.
- A captured entity, block entity, or first-person hand is submitted to
  `RemixSubmitNodeCollector`, not to vanilla's collector; only a glowing
  entity's outline submit also reaches vanilla, with its blob shadow cleared,
  because Remix traces the real shadow (`LevelRendererEntityMixin`,
  `BlockEntityRenderDispatcherMixin`, `GameRendererMixin`).
- The developer tools launch only through a signed-in Prism; they never pass
  Prism's `--offline` or launch `runClient` (`test_public_boundary.py`).

## Focused Engineering Guides

- [Multi-Loader Architecture](docs/MULTI_LOADER_ARCHITECTURE.md): NVIDIA's
  ownership boundary, and, in its last section, the fork's layout, catalog
  fields, and transitional rules.
- [Rendering Diagnostics](docs/RENDERING_DIAGNOSTICS.md): lifecycle, recapture,
  material updates, entity precision, and runtime surface-capacity symptoms.
- [Tuning](docs/TUNING.md): queue waiting, retirement gates, worker limits, and
  JVM argument ownership. Named source classes own the defaults.
- [Benchmarking](tools/docs/BENCHMARKING.md) and
  [Profiling](tools/docs/PROFILING.md): counter interpretation and measurement.
- [Getting Started](docs/GETTING_STARTED.md): runtime staging, initialization
  failures, debug views, and worktree setup. Debug-view indices belong to the
  matching dxvk-remix source, not this repository.
- [Installer Reference](packaging/INSTALLER_REFERENCE.md) and
  [packaging/INSTALL.md](packaging/INSTALL.md), which the bundle ships as its
  `README.md`: the version question, moves between versions and between
  releases of a line, the other mods in `mods/`, launcher profiles and game
  folders, worlds, the Materials pack, and JVM arguments. Both change with
  `packaging/installer.ps1`. NVIDIA's installer tests under
  `tools/tests/benchmark/` run against this checkout's catalog cut down to
  1.21.1, the target they were written for
  (`tools/tests/fork/installer_reference.py`). The fork's,
  `tools/tests/fork/test_installer_*.py` and
  `tools/tests/benchmark/test_installer_upgrade.py`, which moves an install
  NVIDIA's installer made for 1.21.1 to 26.3, its Java included, against the
  checkout's own catalog, run the installer under Windows PowerShell 5.1 as
  `install.bat` does, most of them in a scratch bundle and computer that
  `tools/tests/fork/installer_bundle.py` lays out, where only what a test
  cannot have, such as the network and the console, is replaced.
  `tools/tests/fork/test_installer_reference_catalog.py` runs only the
  fork's checks of the Materials pack in `Install-ArtPack` under the cut-down
  catalog.

## Integrated JNI Wrapper

`rtxremix-java/` is a Minecraft-agnostic Java facade and JNI shim over the
RTX Remix C API. It must never import `net.minecraft`, `net.fabricmc`,
`net.minecraftforge`, or `net.neoforged`. In this checkout
`RemixJavaBoundaryTest.shimSourcesDoNotImportMinecraftOrFabric`
(`versions/26.3/minecraft/test/java/`) enforces the `net.minecraft` and
`net.fabricmc` part of this boundary across `rtxremix-java/src/`. Keep
game-state capture and loader integration in the mod, not in the shim. Wrapper and affected mod callers
change in the same pull request.

The wrapper's source of truth, in order, is:

1. `rtxremix-java/src/com/nvidia/rtxremix/`: `RemixAPI.java` is the facade,
   `RemixBridge.java` declares static JNI entry points, and the other API types
   are data holders, builders, constants, and handles.
2. `rtxremix-java/native/remixbridge.cpp`: loads `d3d9.dll`, calls
   `remixapi_InitializeLibrary`, stores the native interface, and forwards calls.
3. `rtxremix-java/native/water_normals.{h,cpp}`: deterministic in-memory water-normal generation.
4. `rtxremix-java/native/include/remix_c.h`: the copied C API header.
5. `rtxremix-java/native/build_native.bat`: the MSVC bridge build.
6. `packman/remix-sdk.packman.xml`: the published runtime pins.
7. SDK source management in `tools/src/rtx_tools/sdk.py` and fetching in `build.gradle`.

The loader module compiles the Java sources directly, while the neutral root
builds `remixbridge.dll` into
`build/native/{win64|arm64}/`. There is no separate wrapper Java build or
example launcher. The native build needs Visual Studio C++ tools and
`JAVA_HOME` pointing to a 64-bit JDK 25. It uses the copied header unless
`REMIX_INCLUDE` explicitly selects another directory.
The bridge builds for Windows x64 and ARM64, but this fork builds and
releases only the catalog's `architectures`, x64; agent shells may be POSIX
even though the Gradle wrapper and native compiler entry points are batch scripts.

Runtime payloads live in `remix-runtime/{win64|arm64}/`, outside `build/` so
Gradle `clean` cannot traverse Packman junctions into the shared package cache.
The junctions for the runtime textures, `remix-runtime/textures/`, and for the
release's Materials pack and showcase world, `remix-runtime/art-pack/` and
`remix-runtime/world/`, sit beside them.
Treat these junctions as read-only, and keep every Packman link under
`remix-runtime/`, which git has never tracked: a checkout of a commit that
tracks files under a junction writes and deletes them in the shared cache. Staging and packaging combine the selected
SDK with the separately built bridge; never write the bridge into a
Packman-managed directory. The SDK contains `d3d9.dll`, dependent runtime DLLs,
and USD plugin payload under `usd/`. SDK payloads and bridge outputs stay
ignored by Git.

Gradle fetches a missing SDK before `syncRuntimeSdk` and fetches the selected
architectures before packaging. Existing runtime directories and local overrides
are left alone. Run source-management commands from the repository root:

- `tools\rtx.bat sdk status --arch {win64|arm64}` reports the staged source and
  local-copy freshness without changing it.
- `tools\rtx.bat sdk local --arch {win64|arm64} --path <path>` replaces the
  selected junction with a snapshot copy and writes `.local-sdk-source`.
  Without a path, it reuses the sentinel's source, then `sdk.localPath` from
  ignored `tools/config.local.json`, then `../dxvk-remix/_output`. Relative
  paths start at the repository root. Worktrees can set that local default
  once or pass `--path`. `sdk restage` refreshes the recorded snapshot.
- `tools\rtx.bat sdk packman --arch {win64|arm64|all}` clears local staging
  and restores the pinned runtime. It is a no-op on the pinned version unless
  `--force` is passed.
- Bridge-only builds use `gradlew.bat compileNativeWin64` (and
  `compileNativeArm64`, which needs the MSVC ARM64 tools and which no task of
  this fork's x64-only catalog depends on), or
  `rtxremix-java/native/build_native.bat x64` or `arm64`.

Every call from the bridge into the runtime, the Remix C API, its D3D9
objects, and its Tracy exports, goes through `remixCall`. The exceptions are
`LoadLibraryW` and `FreeLibrary` of `d3d9.dll`, which run its `DllMain` under
the loader lock. Remix calls run on Java threads, where on x64 HotSpot catches
a native fault before any unhandled-exception filter; there the guard hands a
fatal fault in the runtime to the runtime's crash reporter first and leaves
faults in `jvm.dll`, stack overflows, and floating-point exceptions to
HotSpot. Other architectures leave every fault to HotSpot until forwarding is
checked on them, and `-Drtxremix.forwardRemixFaults=false` does the same on
x64. Keep the guarded body to the call itself: marshalling, string lengths,
and vtable loads stay outside it.

The C API is reached only through JNI, never a JNA interface table. Java-side
handles stay raw `long` values, not JNA `Pointer`s or wrapper objects. Native
methods that require direct `ByteBuffer`s must never receive heap buffers;
document buffer directness on every new JNI entry point.

## Runtime And Java API Changes

A change to native API functions, structure layouts, atlas animation forwarding,
or runtime assets may span the separate native runtime, the integrated wrapper,
and the mod, so check all three layers explicitly. Renderer behavior and the
C API surface belong in dxvk-remix; marshalling and Java API types belong in
the shim.

Once the matching runtime package is published, update both architecture pins
in `packman/remix-sdk.packman.xml`, the copied header, JNI marshalling in
`rtxremix-java/native/remixbridge.cpp`, `RemixBridge.java`, `RemixAPI.java`,
affected data-holder types, and mod callers together. The copied header
matches the pinned runtime, which can be ahead of dxvk-remix `main`; never
edit it in isolation. From the repository root, restore the SDKs with
`.\tools\rtx.bat sdk packman --arch all` and rebuild the bridge of each
declared architecture, here `.\gradlew.bat compileNativeWin64`.

`StructType.java` constants must exactly match `REMIXAPI_STRUCT_TYPE_*` in
the copied header. Parallel API additions can claim the same number; after
rebasing, assign any colliding new type the next free value in all four places:

1. `public/include/remix/remix_c.h` in dxvk-remix.
2. `src/dxvk/rtx_render/rtx_remix_specialization.inl` in dxvk-remix.
3. `rtxremix-java/native/include/remix_c.h` here.
4. `rtxremix-java/src/com/nvidia/rtxremix/StructType.java` here.

The copied header defines `REMIXAPI_VERSION_{MAJOR,MINOR,PATCH}`. The JNI
bridge passes those constants through `REMIXAPI_VERSION_MAKE(...)` to
`remixapi_InitializeLibrary`; version changes must keep the header, bridge,
facade, and runtime payload in step.

Verify the full root `build`, `test`, and `tools\rtx.bat launch` path of both
targets before requesting review. Compilation and JVM tests do not exercise JNI loading or
rendering. Open the pull request only once the runtime package that implements
the change is published and pinned: the runtime is distributed as binaries, so
the package is what makes a change public. The header and facade must never run
ahead of it.

## Tests

`.\gradlew.bat test` runs the 26.3 suite, `:versions:26.3:fabric:test`, from
`versions/26.3/minecraft/test/java/`, `versions/26.3/renderer-core/test/`, and
`versions/26.3/fabric/src/test/java/`, with the repository root as the working
directory. `.\gradlew.bat test "-PmcVersion=26.4"` runs the 26.4 suite,
`:versions:26.4:fabric:test`, from 26.4's own test roots and the ones it
inherits, against Minecraft 26.4.1. Each target has to pass its own: a change
to a file 26.4 inherits changes both. To run a subset, filter the module task,
`.\gradlew.bat :versions:26.3:fabric:test --tests "<pattern>"`, because the
root `test` task accepts no `--tests`. A test tagged `@Tag("fabric")` runs
instead in `fabricTest`, which `test` depends on: a second JVM under Fabric
Loader's JUnit runner, where the game's classes load through Knot with the
access widener and the mixins in effect and the game's registries can be
bootstrapped. The Distant Horizons and Entity Culling configs are not in
effect there, because their plugins apply them only with those mods
installed. `MixinApplicationTest`, `FluidIdentityTest`, and
`CopperBeaconContentTest` are three of the tagged tests; on 26.4,
`DynamicTextureHooksTest` runs vanilla's own skin, icon, map, glyph-page, and
reload code with the texture hooks applied, and the 26.4 copy of
`RemixSubmitNodeCollectorGlintTest` runs there too, because 26.4 reads a
render type's pipeline through `RenderTypePipelineAccessor`, which a plain JVM
test does not apply. A test
tagged `distanthorizons` runs in `fabricDistantHorizonsTest`, which `test` also
depends on, under Fabric Loader with the Distant Horizons jar the version
compiles against installed as a mod, in
`versions/<version>/fabric/build/fabricDistantHorizonsTest/`: there
`DistantHorizonsMixinApplicationTest` applies every mixin of the Distant
Horizons config to its target, in 3.3.4 on 26.3 and in 3.4.1 on 26.4, and on
26.4 `CapturedVertexFormatTest` checks that the forced vertex format follows
the capture. Distant Horizons 3.4.1-26.4 names only Minecraft 26.4, so for the
26.4 line `gradle/fabric-module.gradle` tells Fabric Loader the game is 26.4
(`fabric.gameVersion`, read from the jar's own metadata) while the 26.4.1
classes stay; the capture mixins target Distant Horizons' own classes. The jar
is test-only and never packaged.
NVIDIA's tests under `renderer-core/` and `versions/1.21.1/` are carried
and do not run here. A test that reads a source file names it by its path
relative to a source root and finds it through `TargetSources`, never under a
`versions/<version>/` directory of its own choosing:
`gradle/loader-module.gradle` gives every test task the selected target's
roots, own before inherited, as `rtxremix.target.*` system properties, so the
same test reads 26.3's file for 26.3 and an override for a version that
inherits it. Tests that inspect compiled classes or packaged resources
(`MixinPackageBoundaryTest`, `EntityCullingBoundaryTest`,
`AtlasLookupBoundaryTest`) read the target's build output and need no such
help. A test of what differs between the versions sits beside the file in each
version's test tree; one that asks the version under test, such as the biome
count compared with the game jar's biome files, stays shared.
`TerrainStateTest` is the entry point for the JVM-side chunk-pipeline tests.
The suite does not cross the JNI boundary or render, so a rendering change is
verified by launching each target it touches, `tools\rtx.bat launch` and
`tools\rtx.bat launch --minecraft-version 26.4`, and looking. The plain tests
never apply the mixins. `MixinApplicationTest` does, in `fabricTest`: it loads
the target class of every mixin the reserved package's two configs list, the
shared one and the selected version's, and
because the configs set `defaultRequire` to 1, an anchor that no longer
matches, like a shadow or an accessor whose member is gone, fails that load
with the mixin's name, as it fails a launch, instead of silently capturing
nothing. That proves a hook binds, not that it sits in the right place or
fires, which only a launch shows. The exceptions are the profiling-phase
injectors marked `require = 0` in `MinecraftClientMixin`,
`ParticleManagerMixin`, and `ParticleGroupMixin`, which may match nothing; see
[Verifying A Mixin Injection](CONTRIBUTING.md#verifying-a-mixin-injection).
Entity Culling's hook is applied only by a launch with the mod installed; the
LOD tests build their input in Distant Horizons' vertex format and need no
Distant Horizons at all.

Python tooling uses `tools\rtx.bat check --tests` for its test suite.
Upstream's tests there run against 1.21.1 as the ambient reference target; the
fork's tests of its own versions, including the transition ledgers and the
source-inheritance rules, live in `tools/tests/fork/`.
Its shared defaults pin the demo world and art pack without selecting a
graphics preset; machine-local choices belong in ignored
`tools/config.local.json`. See `tools/AGENTS.md` for the configuration and
benchmark contracts.

Keep implementation plans and task checklists outside the repository. Source
and maintained guides are the durable record, not planning scaffolding. A
change that a player, a map author, or a contributor would notice adds a line
under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md); internal refactoring
does not.
