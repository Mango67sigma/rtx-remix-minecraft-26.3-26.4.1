# Changelog

Notable changes to RTX Remix for Minecraft, newest first. Changes that a
player, a map author, or a contributor would notice go here; internal
refactoring does not.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
The version in a release is `mod.version` in `project-state.json`, and it is
also part of every release file name.

## 0.1.6 - 2026-12-25

NVIDIA's changes to the project through 2026-12-22 are merged and carried over
to both Minecraft versions. The cauldron water, the reloads and the look of a
held torch and of the beacon beam were checked in a launched game on Minecraft
26.3 and 26.4.1. What DLSS Frame Generation shows was measured by NVIDIA on
1.21.1 and not again here.

Distant Horizons 3.5.0, released on 2026-12-24, is not path traced by this
release, which supports 3.3.4 on Minecraft 26.3 and 3.4.1 on 26.4 as before.
With 3.5.0 installed and path tracing on, no distant terrain shows and the
clouds are gone, so keep 3.3.4 or 3.4.1 for now. The installer does not
check this: with Distant Horizons 3.5.0 for 26.4.1 in `mods\` it sets up
Minecraft 26.4.1 and says nothing.

### Changed

- Water in a cauldron is still. It keeps the look of the water outside, with
  the same refraction and tint, but without the moving waves, which next to a
  torch showed as a dark pattern drifting across the surface. Lakes and
  rivers are unchanged.
- The repository is now named `rtx-remix-minecraft-26.3-26.4.1`, and GitHub
  redirects its old address. The guides, the installer's README, the mod's
  own metadata, and the READMEs inside the Materials and Showcase World zips
  link to the new one, and those two READMEs now name both Minecraft
  versions, where they still said 26.3 alone.

### Fixed

- A resource reload, F3+T or a change of resource packs, no longer adds to
  video memory every time. Each reload used to leave behind a copy of the
  block and item atlas textures and of the entity textures in use, which the
  runtime keeps until the game exits; the mod now overwrites those textures in
  place. In a test world on Minecraft 26.3, six reloads took the game from
  3,170 MiB to 4,505 MiB with 0.1.5. They now take it from 3,196 MiB to
  3,555 MiB: the first reload after the game starts still adds about 350 MiB
  once, and the five after it add nothing. Minecraft 26.4.1 behaves the same.
  A reload that changes the size of an atlas still leaves the old one behind,
  once for each change of size, and the particle atlas and the sun and moon
  textures are still made anew, under 1 MiB a reload. That replaces the note
  in 0.1.5 that video memory grows with every reload.
- With DLSS Frame Generation on, a held torch no longer throws a ghost flame
  between the hands, and the beam of a vanilla beacon no longer tears for a
  frame every two seconds. The beam of an end gateway, which turns on the same
  clock, is steadied the same way. With Frame Generation off, the flame and
  smoke of a held torch animate smoothly in an old world, where they moved in
  steps once the world was tens of millions of ticks old, as the showcase
  world is.

### For Contributors

- A texture that a resource reload rebuilds is uploaded under a stable name
  through `PersistentTextures`, which overwrites a texture of the same size
  and format in place and destroys only what a reload no longer uploads. A
  DirectX normal map is encoded to the runtime's octahedral form in the mod
  (`OctahedralNormals`), because the runtime refuses to overwrite a normal
  map it converted itself. This port keeps the item atlas and the baked glint
  emissions there too.
- A retained part keeps its ordinal, and its transform moves without jumps,
  because the runtime takes motion vectors from each instance's previous
  transform: see the invariant in [AGENTS.md](AGENTS.md#invariants).
- Distant Horizons 3.5.0 still takes the six capture mixins of the 26.4
  target, which compiles against it unchanged, but it builds its terrain in a
  new indexed vertex format by default, where 3.4.1 built the 24-byte one, so
  `CapturedVertexFormatTest` fails against it and the capture stays on 3.4.1.

## 0.1.5 - 2026-12-18

This release adds Minecraft 26.4 and its hotfix 26.4.1 beside 26.3, and
NVIDIA's changes to the project through 2026-12-17 are merged and carried over
to both. Both Minecraft versions have run the showcase-world benchmark in game
without an error, but most of the changes below have not yet been looked at
one by one in a launched game: they build, and the mod's tests pass.

### Added

- **Minecraft 26.4 and 26.4.1.** The mod runs on Minecraft 26.4 and its hotfix
  26.4.1 as well as on 26.3, with Fabric. One download carries both versions:
  the installer asks which Minecraft to set up, Minecraft 26.3 or Minecraft
  26.4.1, and the release lists one standalone mod for each,
  `rtx-remix-renderer-<version>-mc26.3-fabric.jar` for 26.3 and
  `rtx-remix-renderer-<version>-mc26.4.1-fabric.jar` for 26.4 and 26.4.1. On
  26.4 and 26.4.1 the mod needs Java 25, Fabric Loader 0.20.1 or newer, and
  Fabric API 0.169.4+26.4 or newer; the installer sets up 0.169.5+26.4.1. 26.3
  stays the default. On Minecraft 26.4 the showcase world renders as it does on
  26.3, and as fast, with the default graphics and with Fabulous, and signs and
  text displays, enchanted armour and swords, chests, banners, the beacon beam,
  the Copper Beacon, falling water and lava, rain, thunder, snow, and a held
  torch at night look the same on both. These checks ran on Minecraft 26.4. On
  26.4.1 the showcase-world benchmark runs without an error and looks as it
  does on 26.4, and maps in item frames and in the hand, glowing outlines, and
  a downloaded skin on a mannequin and a player head look as they do on 26.3.
- The installer moves an install from one Minecraft version to the other in
  place, keeping its settings, packs, and worlds. A world that Minecraft 26.4
  or 26.4.1 has opened cannot safely be opened by 26.3 again: 26.3 warns that
  downgrading a world is not supported and could corrupt it. So before it moves
  an install back to 26.3, the installer names the worlds a newer Minecraft has
  saved and asks first; a move never changes a world. A new install into a
  folder that already holds such worlds, such as a Microsoft launcher folder
  shared with a vanilla 26.4.1, names them too, and a Showcase World a newer
  Minecraft has saved is kept with a warning. An install made for 26.4 goes on
  to 26.4.1 without a question, unless its other mods keep it on 26.4, as
  below. In the Microsoft launcher, an install whose profile you gave a game
  folder of its own moves in that folder, and one profile is left; a move also
  removes the other version's Fabric API from the shared `mods\` folder, and
  Uninstall removes both. For scripted installs, `-MinecraftVersion` takes the
  release as well as the version, so `26.4.1` selects the 26.4 line as `26.4`
  does.
- Distant Horizons 3.4.1 is supported on Minecraft 26.4, as 3.3.4 is on 26.3,
  and its far terrain is path traced as on 26.3. While path tracing is on, the
  mod has Distant Horizons build that terrain from whole blocks, as 3.3.4 does,
  without its block models, sloped water, or textured grass tops; with path
  tracing off, Distant Horizons builds and draws its own terrain again. Distant
  Horizons has no build for 26.4.1 yet, and its 3.4.1 build for 26.4 starts
  only on 26.4, so a player who uses it stays on 26.4, which the mod runs on
  too. Its 3.4.0 and 3.4.1 builds for 26.3 are not path traced: on 26.3 the mod
  still supports 3.3.4 alone.
- The installer reads the other mods in an install's `mods\` folder before it
  changes anything. Where one starts only on Minecraft 26.4, such as Distant
  Horizons 3.4.1's build for 26.4, it keeps the install on 26.4, or sets a new
  one up for 26.4, instead of 26.4.1, and says so; run it again once those mods
  have a build for 26.4.1 to move up. To use Distant Horizons 3.4.1 with the
  installer, put its build for Minecraft 26.4 in the install's `mods\` folder,
  in place of Distant Horizons 3.3.4 on an install for 26.3, and run
  `install.bat` again, choosing Minecraft 26.4.1. It names the worlds in
  `saves\` that 26.4.1 or a newer Minecraft has saved, which 26.4 cannot safely
  open, such as those of a vanilla 26.4.1 that shares the Microsoft launcher's
  game folder, and leaves them as they are. An install already on 26.4.1 moves
  back to 26.4 the way a move back to 26.3 does: with no such world it moves
  without a question; with some, the installer names them and asks first, and
  No keeps the install on 26.4.1 with a warning that Fabric Loader will not
  start 26.4.1 with that mod, and goes on. An unattended run keeps it on 26.4.1
  beside such worlds and says so. A mod that names exact Minecraft releases,
  such as Distant Horizons 3.3.4, which names 26.3 alone, is named in the same
  kind of warning where the release the run installs is not among them. A mod
  that declares a range of releases is not named, even where Fabric Loader
  refuses it, as it refuses Entity Culling 1.11.3, which declares `~26.3`, on
  26.4.1. In the Microsoft launcher, an install is on the Minecraft its profile
  starts, also one you renamed; with no such profile left, the installer sets
  it up as a new one. Where a profile you renamed runs the install from a game
  folder you gave it, a move back to 26.4 checks and installs into that folder,
  and the installer's profile for 26.4 runs from it beside yours, which stays
  as it is, on 26.4.1: the installer says that yours will not start while
  Distant Horizons 3.4.1 is in that folder.
- With Entity Culling, use its build for your Minecraft version: 1.11.3 on
  26.3, 1.12.3 on 26.4 and 26.4.1. When the installer moves an install
  between versions, it leaves Entity Culling in `mods\` and does not name it,
  so replace it with the other build yourself before you play.
- The Lighting settings page has a Held Lights group with an **Underwater
  Torches** switch. It is the same switch `/rtx heldlights underwater` flips,
  and it is now saved with the other settings. Off, the default, water still
  puts a held torch out until its holder surfaces.

### Changed

- The vanilla beacon's beam glows. It used to be lit like any other surface,
  so at night it was as dark as the sky behind it. Its core stays solid where
  the beam passes through stained glass. The beam lights its surroundings only
  through its own glow: it adds no light of its own, because a light that
  strong flickers across unrelated parts of the scene.
- A held torch whose flame is out, under water or with Toggle Held Lights,
  shows a dark head instead of a bright one. A lantern or glowstone keeps its
  glow, and so does a torch held by a mob or another player whose flame is
  still lit.
- Far from the world's centre, such as a million blocks out, the scene keeps
  the precision it has near spawn: positions are sent to RTX Remix relative
  to a point near the camera that moves along in 512-block steps, rather than
  as world coordinates. NVIDIA checked on 1.21.1, out to ten million blocks,
  that the rendering errors that grew with distance are gone.
  `-Drtxremix.renderOrigin=false` brings the old behaviour back for
  comparison. The sky's ambient light now reaches the scene there as it does
  near spawn: it was a square of light 8,000 blocks across over the world's
  centre, so more than about 4,000 blocks from the centre the scene lost it,
  and it now follows the camera.
- When a launcher starts the game in a folder other than its game directory,
  as the Minecraft Launcher does with a custom game directory, RTX Remix now
  reads `rtx.conf` and keeps its logs, caches and `rtx-remix\` folder in the
  game directory. It used to run on its own defaults there, which could
  scramble block faces under a pack with height maps. The mod's own `crash\`
  folder, with its crash reports and minidumps, is now in the game directory
  too, where it used to be in the folder the launcher started the game in.
  `user.conf` and `imgui.ini` still stay in that folder, and a `user.conf` in
  the game directory that will not be read is logged.
- RTX Remix's crash reports and session data name the mod, its version and
  build, the Minecraft version and the loader, where they used to say only
  `java.exe` or `javaw.exe`. The name they carry is this port's,
  `rtx-remix-minecraft-26.3`, on either Minecraft version, not that of
  NVIDIA's mod. Nothing about the player or the computer is added, and the
  consent questions are unchanged.
- The release still ships for Windows x64 only. The installer bundle is
  `rtx-remix-renderer-mc26.3-mc26.4.1-<build>-installer.zip`, where `<build>`
  is the version followed by the build stamp, one download for both
  Minecraft versions. It carries the mod for each version without its
  runtime, under `components\fabric\`, and the runtime once, under
  `runtime\`; the installer joins the chosen version's mod and the runtime
  and installs the mod as `mods\rtx-remix-renderer-fabric.jar`, as before.
  Unlike the JAR that 0.1.4's bundle kept under `mods\fabric\`, the bundle's
  mod files carry no runtime and are for the installer only: for a manual
  install, take the standalone mod for your Minecraft version, now named
  without the build stamp,
  `rtx-remix-renderer-<version>-mc<minecraft>-fabric.jar`. The newer runtime
  makes the downloads larger: the bundle is 745 MB, up from 712 MB, though it
  now carries both versions, each standalone mod is 508 MB, up from 478 MB,
  and the runtime unpacks into `remix-sdk\` about 90 MB more than before. On
  a Windows ARM64 computer the installer now stops before it changes anything
  and says that the release supports x64 only.
- RTX Remix Materials declares the resource pack formats of Minecraft 26.3 and
  26.4 as one range, so both versions keep it turned on. The pack an earlier
  release installed declares 26.3's alone, and 26.4 turns it off: keep RTX
  Remix Materials ticked when you move an install to 26.4.1, and the
  installer warns when it leaves such a pack in place. Where 26.4 or 26.4.1
  has saved the options while the earlier pack was off, the installer turns
  the new one on again in its place. Minecraft turns such a pack off without
  a trace in `options.txt`, so the installer cannot tell that from a pack you
  turned off yourself, and turns the new one on either way; one you turned
  off in a Minecraft that accepts it stays off until a newer one saves the
  options. The zip keeps its name, `RTX-Remix-Materials-0.61.0.zip`, so
  replace a copy you installed by hand even though the name is the same.
- On Minecraft 26.4, whose Default graphics setting tries Vulkan first, the
  mod starts the game on OpenGL on every launch unless the launcher names a
  graphics backend, as RTX Remix needs. On 26.3 that still changes only a
  Vulkan choice.
- The mod finds every texture atlas through Minecraft's atlas manager, the
  only way to find one on 26.4. On 26.3 too, a layer whose texture is an atlas
  another mod registered only with the texture manager, past Fabric API's
  atlas registry, is no longer drawn, and the log says
  `Atlas texture <texture> belongs to no stitched atlas`.
- Export's `README.txt` names the Minecraft version the exported instance
  runs.
- The mod moves to a newer RTX Remix runtime, `2555bbc3`, with Remix API
  0.19.0. In the showcase-world benchmark a frame takes about 0.5 ms longer
  than with 0.1.4, about 8.4 ms against 7.85 ms, all of it in the runtime's
  present.

### Fixed

- Open water seen at a low angle reflects the sky evenly. Every earlier release
  handed RTX Remix the waves' surface directions in a form it reads
  differently, both in the texture shipped up to 0.1.3 and in the one 0.1.4
  generates, so the reflection came out blotchy.
- While RTX Remix compiles its shaders, on a first launch or after a driver or
  runtime update, the world no longer shows the previous frame doubled and
  upside down once the loading screen has closed: until RTX Remix draws, the
  screen shows what Minecraft draws itself, the sky and the HUD.
- A resource reload no longer uploads atlas textures that nothing reads: a
  second copy of the block atlas and one set of textures per block sprite are
  gone, so each reload leaves less video memory behind. The runtime still
  keeps the textures a reload destroys, among them the atlas textures the mod
  uploads again, so video memory still grows with every reload; that needs a
  runtime fix.
- An atlas colour texture whose name merely ends like a LabPBR sidecar, such
  as a `single` alias named `panel_n` that points at stone, is kept as a
  texture again. Only a sidecar with its own texture file is kept out of the
  atlas.
- An interrupted write of a shipped lighting profile no longer leaves a
  half-written file that later launches would keep as your edit, and an
  interrupted restore of a missing `rtx.conf` no longer leaves a truncated one
  that stayed until the mod was next updated. Each of these files, and each
  runtime texture, is written beside its target, flushed to disk, and moved
  into place only once complete, and a failed write leaves no `.staging` file
  behind.
- An installer run over an install of 0.1.4 offers Upgrade, not Repair. Since
  0.1.4 the installed mod has one name for every build, so comparing names
  took any build for the installed one. The installer now reads which build
  each JAR holds, and for which Minecraft version, and shows both beside the
  file names.
- A mod JAR built for another architecture no longer suggests a "dual-platform"
  JAR, which no release has: it says to install the matching JAR and names the
  runtime folder of the architecture the computer needs, such as
  `remix-sdk-arm64`. No release of this port has a JAR for Windows ARM64.

### For Contributors

- Minecraft 26.4 is built beside 26.3 from one checkout. `versions/26.4/`
  holds only the files that differ and compiles 26.3's sources beneath them:
  `sourceBase` in `project-state.json` names the version it inherits, a file
  under `versions/26.4/` hides 26.3's at the same path relative to its source
  root, so a renderer-core class is overridden from
  `versions/26.4/minecraft/main/java/`, and `versions/26.4/base-excludes.txt`
  lists the 26.3 files it leaves out. A mixin only one version has goes in
  that version's `rtx-remix-renderer.version.mixins.json`, or, for Distant
  Horizons, in its `rtx-remix-renderer.distanthorizons.mixins.json`.
  `tools/tests/fork/test_source_inheritance.py` fails when a class 26.4
  overrides lacks a public, protected or package-private method or
  constructor of 26.3's, an `@Override` excepted, and when a file under
  `versions/26.4/minecraft/` imports a loader API without overriding a 26.3
  file that does. `.\gradlew.bat build "-PmcVersion=26.4"` builds it, and
  `printSourceRoots` lists what it overrides and excludes.
  [AGENTS.md](AGENTS.md#source-inheritance) and
  [CONTRIBUTING.md](CONTRIBUTING.md#differences-between-the-minecraft-versions)
  say where a difference between the versions goes.
- The Fabric build of the fork's versions is `gradle/fabric-module.gradle`,
  which now holds the unconditional JVM arguments that must stay equal to the
  installer's `RECOMMENDED_JVM_ARGS`; `versions/<version>/fabric/build.gradle`
  keeps only its plugins, Fabric Loom and `java`, the optional mods its
  version compiles against, and the `apply`. A test that reads a source file
  names it by its path in a source root and finds it through `TargetSources`,
  so that it reads 26.4's override where there is one.
- The 26.4 target builds and tests against Minecraft 26.4.1, and its JAR
  depends on exactly 26.4 and 26.4.1. A catalog version's `minecraft.version`
  may now be a patch release of its key, and `minecraft.acceptedVersions`
  lists the releases its JAR runs on; the key, `versions/26.4/`,
  `-PmcVersion=26.4`, and `--minecraft-version 26.4` stay.
- One release carries every built version. `.\tools\rtx.bat release` builds
  it: `releaseComponents` for 26.4, then `stageReleaseAssets` for 26.3, which
  refuses another version's pieces unless they were built from the same
  commit and tree, and stages both self-contained JARs, the Materials and
  Showcase World zips, and the installer bundle in `build/release-assets/`.
  The release workflow builds the same release.
- `fabricTest`, which `test` already ran, now holds tests. They run under
  Fabric Loader, where the game's classes load with the mod's mixins as in a
  launch. Among them, `MixinApplicationTest` applies every mixin of the shared
  and the version's own mixin config to its target and fails with the mixin's
  name when one no longer matches. `test` also runs the new
  `fabricDistantHorizonsTest`, which does the same for the Distant Horizons
  mixins against the Distant Horizons jar each version compiles against.
- The developer tools build and launch either version:
  `--minecraft-version 26.4` launches Minecraft 26.4.1 in a Prism instance of
  its own, `rtx-remix-dev-mc26.4`, followed by the checkout's name and a
  digest under an installed Prism, apart from 26.3's. `list` and the results
  dashboard show the Minecraft release a benchmark ran, which results already
  recorded, `compare` warns when two runs measured different releases,
  `doctor` fails for a version the checkout does not build, and a packaged
  install takes the newest packaged JAR and prints the build it holds. A
  benchmark on the release runtime packages a self-contained JAR for the
  computer's architecture and installs it in the Prism instance, so that it
  measures the runtime players get, where it used to run the development JAR;
  a `--sdk-variant tracy` run still does. `world update` says which built
  versions can no longer open a save it writes back from a newer version's
  instance.
- `--strip-entities` and a fixture's `worldSanitizer.stripEntitiesOnStage`
  also remove the overworld's saved entities from a save Minecraft 26.3 or
  26.4 has written, which keeps them in
  `dimensions/minecraft/overworld/entities`. They used to remove only the
  root `entities/` folder of a save in the 1.21.1 layout.
- CI runs as one build workflow: the build and tests of every built Minecraft
  version, 26.3 and 26.4, each version's universal JAR's packaging and
  verification, which checks each bridge DLL against its symbols, and the
  tooling suite.
- The mod JAR no longer carries the bridge's debug symbols,
  `remixbridge.pdb`, so the `remix-sdk\` folder it unpacks has none either,
  and packaging refuses a JAR or an installer runtime that holds a PDB. The
  release workflow uploads the `remixbridge.dll` and `remixbridge.pdb` it
  built as the `minecraft-bridge-release` Actions artifact, the pair a
  debugger needs for the bridge's frames in a crash dump. A release built by
  hand, as this fork's are, has no such artifact: keep that build's pair from
  `build\native\win64\` privately, since the PDB holds the build's local
  paths.
- Every position the mod submits to RTX Remix is relative to `RenderOrigin`,
  subtracted in double precision before the cast to float, and the Java
  wrapper has `RemixAPI.setWorldOrigin`; new capture code follows the same
  rule (NVIDIA's #136, carried over to 26.3).
- `AtlasLookupBoundaryTest` fails any method that asks `TextureManager` for a
  texture and narrows it to `TextureAtlas`: every atlas is looked up through
  `AtlasManager`, the only way that finds one on 26.4.
- `package` builds one universal JAR, and `-Parch=win64` one JAR for that
  architecture, named from the catalog's `packagedArtifact`. Universal means
  every architecture the catalog's `architectures` declares, which this fork
  sets to `["win64"]`: the JAR, the installer bundle, the release tasks, the
  bridge symbol check and CI cover x64 alone and need no ARM64 toolset, and
  Gradle refuses `-Parch=arm64`. `releaseComponents`, `releaseArchive` and
  `stageReleaseAssets` refuse `-Parch`, so a release, which 0.1.4 built with
  `-Parch=win64`, is now built without it. The build version no longer
  carries an architecture suffix.
- The build runs on Gradle 9.9.4 with Fabric Loom 1.20.2, the Loom
  Minecraft 26.4 needs.
- The developer tools need Pillow 13.0 or newer, and a Tracy benchmark finds
  the runtime's Tracy client in `usdg.dll` as well as `d3d9.dll`.

## 0.1.4 - 2026-11-22

NVIDIA's changes to the project through 2026-11-19 are merged, and the three
of them that change what the game does are carried over to 26.3.

### Changed

- Animated water normals are generated when the game starts rendering instead
  of being shipped as a 168 MB texture, 147 MB of the download, so the download
  and the unpacked game folder are smaller. The renderer builds them once, when
  it first sets up water, which takes under a second, and keeps them across
  resource reloads. The generated texture is not compressed, so it takes more
  video memory than the shipped one did; NVIDIA measured about 131 MiB more in
  use in the showcase world on 1.21.1. The old
  `textures\water_normals_flipbook.dds` is deleted from the game folder on the
  next launch.
- LabPBR sidecar textures, the `_n` normal and `_s` specular maps and the mod's
  `_sss` subsurface maps, are no longer stitched into Minecraft's texture
  atlases, such as the block and item atlases, as if they were textures of
  their own. Indirect light and far terrain lose a blue-violet tint that the
  sidecars bled into them, and the atlases that held them shrink: with RTX
  Remix Materials, the block atlas goes from 4096x4096 to 2048x2048. In the
  showcase-world benchmark with RTX Remix Materials, the frame rate is about
  3% lower with this change. A pack texture named like a sidecar of another
  texture in the same atlas, such as `pipe_n.png` beside `pipe.png`, is now
  treated as a sidecar, so a model that uses it as a texture shows the missing
  texture.
- The download names carry the Minecraft version, and the standalone mod's
  also the loader: the bundle is
  `rtx-remix-renderer-mc26.3-<version>-installer.zip`, the standalone mod is
  `rtx-remix-renderer-fabric-mc26.3-<version>.jar`, and the bundle keeps the
  mod under `mods\fabric\`. The installer now installs the mod as
  `mods\rtx-remix-renderer-fabric.jar` and removes the versioned file an
  earlier release left; `latest.log` still names the exact build. It asks for
  no mod loader, since Fabric is the only one this port offers, and it switches
  a Prism instance that NVIDIA's installer set up with Forge or NeoForge to
  Fabric.

### Fixed

- The images RTX Remix shares with Minecraft's OpenGL window are marked as
  dedicated allocations, as OpenGL requires of an importer. Under Proton and
  Wine, leaving them unmarked was reported to show the world upside down and
  without Minecraft's interface. This has not been tested on Proton or Wine.

### For Contributors

- The repository follows NVIDIA's multi-version layout. `src/` is gone: the
  26.3 port lives in `versions/26.3/` (`minecraft/`, `fabric/`, and its own
  copy of the renderer core in `renderer-core/`), and `project-state.json`
  catalogs the targets and holds the mod version. NVIDIA's shared
  `renderer-core/` and its Minecraft 1.21.1 sources in `versions/1.21.1/` are
  carried unchanged and are not built here. A bare `gradlew build` still builds
  26.3; the development JAR is now under `versions/26.3/fabric/build/libs/`.
  [Multi-Loader Architecture](docs/MULTI_LOADER_ARCHITECTURE.md#this-fork-the-263-port)
  explains the layout and its rules.

## 0.1.3 - 2026-11-06

NVIDIA's changes to the 1.21.1 project through 2026-11-05 are merged and
carried over to 26.3.

### Changed

- A release ships as an installer bundle,
  `rtx-remix-renderer-<version>-installer.zip`, that also carries the RTX Remix
  Materials texture pack and the RTX Remix Showcase World, both optional.
  Install, Upgrade, and Repair offer the mod, the pack, and the
  world as a checklist with all three ticked. The pack goes in turned on, above
  the mod's built-in textures and below your own packs; the world goes into
  `saves\NVIDIA RTX Demo` and never over a copy already there. The release also
  lists the mod, the pack, and the world as files of their own. The pack was
  made for 1.21.1, so its copy declares 26.3's resource pack format, and
  Minecraft upgrades the world, saved in 1.21.1, the first time it is opened.
- The installer runs on PCs that give every program administrator rights, such
  as with User Account Control turned off or in the built-in Administrator
  account; it still refuses administrator rights as an account other than the
  one signed in. A Prism Launcher it does not find, such as a portable copy kept
  anywhere, can be named at the launcher question with Use a Prism I already
  have, and later runs remember it. A portable Prism it does find gets the
  instance in its own folder rather than in `%APPDATA%\PrismLauncher`.
- End portals and end gateways show their speckled surface, path traced, where
  the frame showed what lay beneath. The pattern is fixed to the world and does
  not drift with the time of day as vanilla's does.
- DLSS Frame Generation is on by default and presents on a graphics queue, so
  overlays that draw at present time, such as RivaTuner's, no longer lose the
  graphics device. Benchmark runs keep it off, since they measure rendered
  frames.
- RTX Remix presents the picture through a window of its own inside Minecraft's
  window, on a newer RTX Remix runtime, while Minecraft keeps its OpenGL window.
- A native crash inside an RTX Remix call reaches RTX Remix's crash reporting,
  when it is on, where the Java runtime used to close the game first and nothing
  was sent. Before relaunching after a crash, copy `remix-dxvk.log`: its Sentry
  session id finds the report.
- The minidump the mod writes to `crash\` after a native crash no longer copies
  the memory that thread stacks point at, which could include the Minecraft
  sign-in token the launcher passes to the game. Dumps from 0.1.2 and earlier
  can still hold it, so bug reports ask for the text crash files and leave the
  `.dmp` files out. `-Drtxremix.crashDumpDetail=true` brings the full detail
  back for dumps that stay private.
- An upgrade delivers changed defaults for the shipped lighting profiles under
  `rtx-remix/mods/minecraft-logic/`: a profile that still holds an earlier
  release's default is updated on the next launch, and profiles you edited are
  kept as before.
- On a first launch, while another program such as an antivirus scanner holds
  the freshly unpacked runtime, the mod retries putting it in place for about
  ten seconds, where it used to run without path tracing until the next launch.

### Fixed

- In single player, loading a sky-light section below every one loaded before
  no longer makes the integrated server's light engine throw.

## 0.1.2 - 2026-11-01

### Added

- Entity Culling works alongside the path tracer: what it hides from the camera
  stays in the path-traced scene for shadows and reflections. A block entity it
  hides keeps the model it was last drawn with, where before it vanished, and an
  entity it hides replays its last pose while moving with its live position,
  rather than being captured afresh every frame, which keeps most of Entity
  Culling's saving. A placed Copper Beacon it hides keeps its light and its
  mount; only its yoke and lens leave the scene, so a head held at an older angle
  never stands in its own beam. `-Drtxremix.entity.entityCulling=false` captures
  as if Entity Culling were absent.

## 0.1.1 - 2026-10-29

### Added

- Distant Horizons 3.3.4, experimental: with it installed, the distant terrain
  it builds beyond Minecraft's render distance is path traced instead of drawn
  by Distant Horizons, so far land casts shadows, shows in reflections and takes
  the sky's light. Distant Horizons still decides which terrain exists and at
  what detail. Its terrain gives way exactly where Minecraft's own is drawn,
  changes detail without holes, keeps to a sixteenth of the graphics card's
  memory, nearest first, and the view fade moves out to its radius. Turning
  path tracing off hands the terrain back to Distant Horizons.
  `-Drtxremix.lod.distantHorizons=false` leaves it to Distant Horizons
  altogether. With Distant Horizons installed the game needs a 6 GB heap; on
  the installer's 2 GB its terrain generation stalls the game in garbage
  collection.

### Changed

- NVIDIA's changes to the 1.21.1 project through 2026-10-28 are merged: the
  shared Java facade under `rtxremix-java/` stays compatible with Java 8, the
  developer tools' `tools\rtx.bat` clears PowerShell 7's module path, and an
  experimental Forge 1.12.2 bootstrap with a Windows OpenGL interop for legacy
  Java clients lives under `forge-1.12.2/` with its own build. The release
  archive holds the Minecraft 26.3 mod only.

## 0.1.0 - 2026-10-26

The first release of the Minecraft 26.3 port.

### Changed

- The mod targets Minecraft Java Edition 26.3 in place of 1.21.1: Java 25,
  Fabric Loader 0.20.1, Fabric API 0.165.0+26.3, and Mojang's official names
  for Minecraft's code.
- The installer moves a Prism instance an earlier release made to Minecraft
  26.3, Fabric Loader 0.20.1, and Java 25. On Windows ARM64 it downloads
  Microsoft Build of OpenJDK 25, because Eclipse Temurin publishes no build of
  Java 25 for it.
- The developer tools write `options.txt` the way 26.3 reads it, so
  `render.graphicsMode` still picks the graphics preset.
- Enchanted items, tridents, shields and armour render without their glint.
  Since 26.2 the glint is a second sampler of the surface's own draw, and a
  separate layer in front of the surface hides it from the path tracer, so the
  capture bakes the glint into the surface's emission instead. The bake is a
  static sheen and is off until it scrolls as vanilla's does;
  `-Drtxremix.entity.glint=true` turns it on.

## 0.1.0 (NVIDIA, Minecraft 1.21.1) - 2026-10-23

The first public release, a beta.

### Added

- Path-traced rendering of Minecraft Java Edition 1.21.1 through RTX Remix:
  terrain, entities and block entities, particles, the sky, and clouds, with
  baseline LabPBR textures built into the mod JAR through Fabric's `fabric` pack.
- Lighting that follows the game: time of day, weather, being underwater, and
  per-dimension skies, with the End's constant dark dome and a black sky with
  no ambient where a dimension has none. Map authors can give zones and biomes
  their own looks through gameplay-driven conf profiles installed beside the
  mod, with an authoring guide.
- Block lights from resource-pack rules, a Light Reach setting and an Auto
  light cull distance, flames and lights on hand-held items, and the `G` key
  to put out and relight what the local player holds.
- The Copper Beacon, a placeable and craftable directional lamp: dye and
  saturation, intensity, cone angle, redstone control, and static, rotating,
  oscillating, or patrolling motion that every player sees the same way.
- An RTX Remix settings screen in Options, a button into Remix's own Graphics
  Settings, the `/rtx` command tree, `F8` to toggle path tracing, and
  session-only quality presets through `/rtx preset <name>` or
  `-Drtxremix.preset=<name>`.
- Camera paths: record a flythrough by walking it and replay it on wall-clock
  time or one fixed step per frame. Still shots keep a pose together with its
  time of day, weather, path-tracing state, and cloud style.
- Procedural clouds, selectable in place of vanilla's.
- Steadier frames at high render distance: paced chunk delivery and unloads
  in single-player, a hold behind the loading screen after joining a world,
  and allocation-free hot paths that keep garbage collection out of the frame.
- A self-contained mod JAR that any Fabric launcher can install on its own,
  and a Windows installer for Prism Launcher and the Microsoft launcher that
  sets up Java, Fabric, the mod, and tuned JVM arguments, and repairs,
  upgrades, uninstalls, or exports an install.
- Developer tools under `tools/` through the `rtx` CLI: launching, benchmarks
  on the pinned demo world, built by [BlockWorks](https://www.blockworks.uk/),
  and the LabPBR art pack, created by an art team at NVIDIA, or on locally
  staged fixtures, JFR and Tracy profiling, and the contributor checks.
- Developer tools launch Minecraft through a Prism Launcher data folder for
  each checkout, signed in to a Microsoft account that owns Minecraft: Java
  Edition. `tools\rtx.bat prism signin` signs a checkout in, and
  `launch.jvmArgs` carries developer JVM options.
