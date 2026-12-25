# Installer Reference

Everything the installer can do beyond double-clicking `install.bat`: the
modes, the flags, headless and CI use, and what it verifies before it writes
anything. For a normal install, `README.md` beside this file (`INSTALL.md` in
the source tree) is enough.

`install.bat` is a thin wrapper that starts `installer.ps1` with an execution
policy that lets an unsigned script run. Every flag below works on either
entry point.

## The Terminal Menu

Running `install.bat` with no arguments opens a full-screen menu. The
detected-state block identifies installed launchers and dependencies, missing
profiles, and whether the installed mod matches the archive.

The first item is chosen from what is already on disk. Nothing installed gives
**Install**; an installed mod that is another build than the packaged one
gives **Upgrade**; the packaged build itself gives **Repair**. The installed
file is `rtx-remix-renderer-fabric.jar` whatever its version, so the installer
reads the build from inside each JAR, the installed one and the packaged
component: the `version` in its `fabric.mod.json`, which holds the release's
version, the build time, and the commit, and the Minecraft releases it depends
on. Both have to agree for Repair, and the detected-state block shows them
beside the file names, such as `<build> for Minecraft 26.4 and 26.4.1` for the
26.4 JAR, which depends on exactly those two releases. A JAR that does not
say, such as one another loader's installer left, is compared by file name
instead. When the first
item is Upgrade or Repair, a plain **Install** is offered below it. With the
mod in only one launcher, Upgrade and Repair keep that launcher without asking;
Install asks, so it is how to install into the other launcher. The exception
is Prism with no Microsoft launcher, which Install, Upgrade, and Repair all use
without asking: to use the Microsoft launcher, install it and start it once, so
it creates its profile file, then run the installer again. `-Launcher` names
one in any mode.

The installer detects its own portable copy of Prism, and a Prism on the PATH,
in Prism's default install folders, or behind a Start menu shortcut. Without a
detected Prism, the launcher question also offers **Use a Prism I already
have**, for a portable copy kept elsewhere or any Prism detection misses. It
asks for the folder holding `prismlauncher.exe`, or a data folder holding
`prismlauncher.cfg`. A Prism keeps its data beside `prismlauncher.exe` when
`portable.txt` marks it portable, and in `%APPDATA%\PrismLauncher\` otherwise.
Once the RTX Remix Prism instance is set up in that Prism, the installer
records its data folder in
`%LOCALAPPDATA%\RtxRemixMinecraft\prism-data-dir.txt` so later runs detect that
Prism too. A run that is cancelled or fails before then records nothing, and
removing the RTX Remix Prism instance at uninstall removes the record.

When a bundle carries more than one Minecraft version, as this release's does
with 26.3 and 26.4, the installer asks for the version first, before the main
menu; a bundle with one packaged version selects it automatically. See
[Choosing The Minecraft Version](#choosing-the-minecraft-version).

A version is the catalog key in `project-state.json`, and each installs one
Minecraft release, its `minecraft.version`: 26.3 installs Minecraft 26.3, and
26.4 installs Minecraft 26.4.1, a patch release of 26.4. The mod for 26.4 runs
on the releases its `minecraft.acceptedVersions` lists, 26.4 and 26.4.1. The
installer names a version by its release wherever it means the game: in the
version question, the detected state, the messages, the Prism component, and
the Microsoft launcher's version entry and profile.
Install then asks for the mod loader when the target declares more than one;
this release's Minecraft 26.3 and 26.4 targets declare Fabric alone, so it is
used without asking. Upgrade and Repair preserve an unambiguous loader already
installed in the selected launcher; choose Install to switch loaders. The loader choice selects the packaged JAR, launcher
component or profile, built-in resource-pack ordering, and whether Fabric API
is installed. `-MinecraftVersion` and `-ModLoader` name both parts explicitly.

The offline archive stores each loader as a thin component under
`components\<loader-id>\`, for this release `components\fabric\` alone, which
holds one component for each Minecraft version, and
stores the runtime of each architecture `project-state.json` declares once
under `runtime\`, without debug symbols.
[The Bundle Layout](#the-bundle-layout) lists every part. NVIDIA's bundles declare and carry
win64 and ARM64; this fork's declare and carry win64 alone, so this release
supports Windows x64 only. On a computer whose architecture the catalog does
not declare, an ARM64 one for this release, Install, Upgrade, and Repair stop
before any step with `This release supports Windows x64 only.`, and nothing is
downloaded, installed, or changed.

Before it changes anything, the installer checks that the selected component
and the host architecture's runtime files are in the archive. It assembles the
self-contained JAR later, in the mod-files step, after the launcher, the
loader, and Fabric API are set up: it combines the component with the host's
runtime in a temporary folder, checks that the result holds the required
runtime entries, and only then puts it in `mods\` through the same rollback
path used by older bundles, so a JAR that fails to assemble never replaces the
installed one. Assembling it can take about a minute. A failure in that step,
such as a full drive, puts the launcher's `mmc-pack.json` or launcher
profiles file back as it was before the run. What the earlier steps changed
besides that stays, such as the instance's Java version, its JVM arguments,
and a newer Fabric API in `mods\`, and running the installer again completes
the install.

The available choices come from the `multi-version/v1`
`project-state.json`, staged beside the installer in a release bundle (or at
the repository root for a source-tree run). Its `defaultMinecraftVersion` and
keyed `versions` object select a target; that target's `defaultLoader` and
`loaders` object own display names, provider names, modules, development
artifacts, installed JAR names, built-in resource packs, Gradle tasks, Prism
components, loader versions, and optional APIs. `installer.ps1` supplies narrow
provider behavior for each declared loader. The current providers are Fabric,
Forge, and NeoForge. A missing or invalid manifest, target, or provider
declaration fails before the installer writes anything. A release only offers
versions with staged component subtrees. This fork's catalog also declares
NVIDIA's Minecraft 1.21.1 targets, carried as source; the release stages
only the Fabric components of 26.3 and 26.4 in `components\fabric\`, whose JAR
names carry `-mc26.3-` and `-mc26.4.1-`, so it offers those two.

A run chosen from the menu ends by waiting for a key, so the window a
double-clicked `install.bat` opens stays up to show the result or the error.
Quit closes at once, and a run given `-Mode` never waits.

## The Bundle Layout

An installer bundle is one folder, and the installer reads all of it from
beside itself. This is what it expects there, and what a release's build has
to stage:

| Path | What it holds |
|---|---|
| `install.bat`, `installer.ps1`, `migrate_resource_packs.ps1` | The installer |
| `project-state.json` | The release's catalog: every Minecraft version it declares, each with its Fabric Loader, Fabric API, Java, data version, and resource pack format, and `builtVersions`, the versions the release line builds |
| `components\fabric\rtx-remix-renderer-<mod-version>-mc<release>-fabric-thin.jar` | The mod without a runtime, one JAR for each Minecraft version the bundle carries, named for the release that version installs. This release: `...-mc26.3-fabric-thin.jar` and `...-mc26.4.1-fabric-thin.jar` |
| `runtime\native\remix-sdk-win64\` | The RTX Remix runtime and the bridge for x64, once, for every version |
| `runtime\native\rtx.conf`, `runtime\native\textures\`, `runtime\native\rtx-remix\` | The runtime's configuration, its textures, and the lighting profiles |
| `runtime\packaging\licenses\` | The license texts that go into the assembled JAR |
| `resourcepacks\RTX-Remix-Materials-<version>.zip` | RTX Remix Materials, one zip for every version. Its `pack.mcmeta` declares the range of their resource pack formats, `min_format` 97 and `max_format` 104 for this release |
| `saves\RTX-Remix-Showcase-World-<version>.zip` | RTX Remix Showcase World, one zip for every version, holding the `NVIDIA RTX Demo` folder as Minecraft 1.21.1 saved it |
| `README.md`, `INSTALLER_REFERENCE.md`, `LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES.md`, `packaging\licenses\` | The guides and the licenses |

**Which versions a bundle offers.** For each Minecraft version the catalog
declares, the installer looks for a component, in this order:

1. A folder `components\<minecraft-version>\<loader-id>\`. That version's
   components are then the ones in it. No release of this fork is laid out
   this way; NVIDIA's installer reserves the layout for bundles of several
   versions, and the installer accepts it.
2. With a catalog that declares a single version, a folder
   `components\<loader-id>\`, as in NVIDIA's own bundles.
3. A JAR in `components\<loader-id>\` whose name holds `-mc<release>-`, the
   release the version installs: `-mc26.3-` for 26.3 and `-mc26.4.1-` for
   26.4. This is how the release names both versions' components in the one
   `components\fabric\` folder.

A version with a component is offered, and a version without one is not: the
catalog also declares NVIDIA's Minecraft 1.21.1, which this release never
offers. A bundle that carries one version's component, as a build of that
version alone stages, offers that version without asking, and answers
`-MinecraftVersion` for another with `Minecraft <version> is declared but this
release has no staged components subtree for it. This download carries
Minecraft <version>.`

**Which JAR is a version's component.** Every `rtx-remix-renderer-*.jar` in
the version's loader folder counts, apart from `-sources`, `-dev`, and
`-javadoc` JARs and, where two offered versions share the folder, the JARs
named for the other version. Exactly one has to be left. With two, as after a
newer download was extracted over an older one, the mod cannot be installed for
that version, and the installer names both JARs. The `<mod-version>` in the
name is not read: the installer takes the build from the `fabric.mod.json`
inside the JAR.

**Which versions an install can move between.** The catalog's `builtVersions`
are the Minecraft versions the release line installs, 26.3 and 26.4. An
install for one of them that is installed again for the other is one install
that moves, as [Moving An Install To Another Minecraft
Version](#moving-an-install-to-another-minecraft-version) describes. A
catalog without `builtVersions`, as NVIDIA's, treats every version it declares
that way. An install on any release of a version's line, its key or a patch
release of it, is that version's install: one on Minecraft 26.4 is the 26.4
version's, and installing for 26.4 moves it on to 26.4.1 without a move's
warnings, unless a mod in its `mods\` folder keeps it on 26.4.

## Choosing The Minecraft Version

An interactive run of a bundle with more than one version opens with **Which
Minecraft version should this installation use?** and one item for each
version the bundle carries, labelled with the release it installs:
`Minecraft 26.3` and `Minecraft 26.4.1`. The choice holds for the whole run:
the main menu that follows shows it as `Minecraft:` at the top of the
detected-state block, such as
`Minecraft: 26.4.1 (this download also carries 26.3)`, and the loader pin,
the Fabric API, the packaged component, and the Upgrade-or-Repair comparison
below it are that version's.

- **With RTX Remix already installed,** each version's item says where:
  `installed in Prism`, `installed in the Microsoft launcher`, or both. The
  cursor starts on the installed version, so Enter keeps the install on the
  Minecraft version it has. The installed version of a Prism instance is the
  Minecraft the instance starts, from its `mmc-pack.json`. That of the
  Microsoft launcher's game folder is the release the installer's profile
  starts there: the `NVIDIA RTX Remix for Minecraft` profile that runs from
  that folder names it in its version, `fabric-loader-<loader>-<release>`, or
  else in its key, `fabric-loader-<release>`, and with two such profiles the
  newer release counts. Without such a profile for a release the mod JAR in
  `mods\` runs on, as when you renamed or deleted it, any profile that runs
  from that folder and starts `fabric-loader-<loader>-<release>` for such a
  release names it, the newest of them, since Fabric Loader loads the mod
  from `mods\` whichever profile starts it. Without either, it is the one
  that JAR says it is for, the first release it depends on; the JAR for 26.4
  runs on 26.4 and 26.4.1 alike, so the installer then does not know which
  of them the install starts, and treats the install as a new one where that
  matters: for the other mods and for the worlds a newer Minecraft saved, as
  below, and for a run without the mod, which installs the pack and the
  world for 26.4.1. Each counts for the version whose
  line it is on, so an instance on Minecraft 26.4 starts the cursor on the
  item `Minecraft 26.4.1`. A Prism instance that has no mod in it any more,
  as after Uninstall, still counts, and its item says
  `the RTX Remix Prism instance runs it`.
  Where the two launchers hold installs for different versions, or the install
  is for a version the bundle does not carry, the cursor starts on the default
  version.
- **With nothing installed,** the cursor starts on the catalog's
  `defaultMinecraftVersion`, 26.3 for this release. It is the release line's
  primary target, the version every earlier release of this port was made
  for. It is also the choice a later move leaves open: an install can move on
  from 26.3 to 26.4.1 with nothing lost, while a world that 26.4 or 26.4.1 has
  saved does not go back to 26.3.
- **Choosing another version than the installed one** moves the install once
  the mod is installed, and the main menu then says so: its headline reads
  `The mod is installed for Minecraft 26.3. Upgrade moves that install to
  Minecraft 26.4.1.` An install on Minecraft 26.4, for which the menu offers
  Upgrade, is not moved but brought up to 26.4.1, unless its other mods keep
  it on 26.4: the question and the menu name the line by the release it
  installs either way, and a line in the run says when a mod keeps it. See
  [Moving An Install To Another Minecraft
  Version](#moving-an-install-to-another-minecraft-version).

An unattended run has no question: `-MinecraftVersion` is required, and the
run stops with exit code `2` and `-MinecraftVersion 26.3|26.4 is required with
-Unattended.` without it. It takes a version's key or the release it installs,
so `26.4.1` names the version 26.4. Given another version than the installed
one, the run moves the install.

## Modes

| Mode | What it does |
|---|---|
| Install | A fresh install, or a deliberate reinstall of the packaged files over an existing one. Installs the items ticked under Choosing What To Install: the selected loader and matching mod JAR, RTX Remix Materials, and RTX Remix Showcase World. Fabric API is installed only for Fabric. Baseline PBR textures are built into each JAR, and the mod unpacks its runtime textures on first launch. Safe to re-run: it does not wipe an already-extracted runtime or your conf payload |
| Upgrade | Replaces the selected loader's mod JAR and, for Fabric, Fabric API; with RTX Remix Materials ticked, it also replaces an installed pack. The new mod version refreshes `remix-sdk\`, `rtx.conf`, and the runtime textures on the next launch and adds conf profiles you do not have. Launcher config, JVM arguments, and options other than resource-pack ordering are preserved, and differing JVM arguments prompt before they are replaced. JVM arguments an earlier installer wrote are replaced without asking, in either launcher |
| Repair | Reinstalls the packaged files through the same path as Install and Upgrade. If the `.rtx-remix-version` marker matches, it does not re-extract the runtime or conf payload, but a missing `rtx.conf` is restored on launch. Delete the marker and relaunch to force full extraction |
| Uninstall | Removes the mod files listed in `README.md`, RTX Remix Materials among them, then offers to remove the installer-managed Java, the Prism portable, and the Prism instance, listing only those that exist. It keeps every world, the RTX Remix Showcase World included, unless you also remove the Prism instance or the Prism portable, which deletes the worlds inside it. With both launchers holding the mod it asks Prism, Microsoft, or Both |
| Export | Prism only. Zips the Prism instance into an archive another machine can drop into its own Prism `instances\` folder, stripping the paths listed under Privacy below |

Install, Upgrade, and Repair install for the Minecraft version chosen for the
run. Where the game folder holds an install for another version, each of them
moves it, as [Moving An Install To Another Minecraft
Version](#moving-an-install-to-another-minecraft-version) describes.

An interactive Install, Upgrade, or Repair opens the launcher when it
finishes; `-Unattended` suppresses that. A scripted
`install.bat -Mode Install -Launcher Prism` without it opens a window. With the
Microsoft launcher, an interactive run first waits for you to close a running
launcher.

Installing the mod also migrates the retired generated `RtxRemix-LabPBR`
pack. It identifies the pack by metadata and texture inventory and leaves
other packs alone. In an existing `options.txt`, only `resourcePacks` changes:
vanilla, then the selected loader's built-in resources when the target's
options list names them, then user packs in their existing order, without the
retired baseline entry. 26.3 and 26.4 list no loader pack: Fabric API keeps the mod's
built-in resources in a hidden pack above vanilla and below every listed pack,
so the list is vanilla and then user packs, and a `fabric` entry left from
1.21.1 is dropped (`builtinResourcePackListed` false in `project-state.json`).
It does not create a missing options file for that migration.

## Moving An Install To Another Minecraft Version

Installing the mod, with Install, Upgrade, or Repair, for another Minecraft
version than the one a game folder holds moves that install. It stays one
install: one Prism instance or one launcher profile, one `mods` folder, the
same settings, packs, and worlds. This is how an install goes from 26.3 to
26.4.1 or back with this release's bundle, and how an install an earlier
release made, NVIDIA's for Minecraft 1.21.1 included, comes to a version this
release carries. With RTX Remix Renderer unticked, or `-Mod Skip`, nothing
moves: the pack and the world go into the game folder as it is, for the
version it holds, and the installer says so when another version was chosen.

An install on an earlier release of the chosen version's line, Minecraft 26.4
for the version 26.4, goes on to the release the version installs, 26.4.1, as
part of the same install: nothing below is said or asked, since nothing is
lost going forward. In Prism the installer prints `Updated the Prism
instance's Minecraft from 26.4 to 26.4.1.`; in the Microsoft launcher the
profile for 26.4.1 takes over from the one for 26.4, as below. The other mods
in the game folder can keep it on 26.4, or move an install on 26.4.1 back to
26.4, as follows.

**The other mods in `mods\`.** Fabric Loader refuses to start a Minecraft that
a mod in `mods\` leaves out of its `depends.minecraft`. Once the launcher and
the loader are settled, and before it changes anything, the installer reads
the `fabric.mod.json` of every JAR directly in the game folder's `mods\`, not
in its subfolders, and leaves out its own `rtx-remix-renderer-*.jar` and any
JAR without a readable `fabric.mod.json`. A mod pins Minecraft when
`depends.minecraft` is a version, or a list of versions, each naming exactly
one release, bare or after `=`, such as Distant Horizons 3.4.1's `["26.4"]`.
A range, a wildcard (`x`, `*`), an operator (`>=`, `<`, `~`, `^`), or
predicates joined by spaces does not pin, so Fabric API's `~26.4-` does not.

- **A pinning mod leaves out the release the chosen version installs,** and
  the newest release in the version's `minecraft.acceptedVersions` that every
  pinning mod names is no older than the Minecraft the install already has,
  or there is no install yet: the run installs that release instead and says
  so in one line, such as `Keeping this install on Minecraft 26.4: Distant
  Horizons 3.4.1 in <folder> starts only on Minecraft 26.4. RTX Remix Renderer
  runs on Minecraft 26.4 and 26.4.1; run the installer again to move up once
  that mod has a build for Minecraft 26.4.1.` (`Installing for Minecraft 26.4,
  not 26.4.1` for a new install, one that moves from another version, or one
  whose release only its mod JAR says, which runs on both). The Prism
  instance's Minecraft, the Fabric installer's version and its
  `fabric-loader-26.4` profile, the profiles a move replaces, the JVM
  defaults, and the messages follow that release. The mod's component and
  Fabric API stay the version's: `fabric-api-0.169.5+26.4.1.jar` runs on
  26.4 too. The version question and the menus still name the line by the
  release it installs, and the detected-state block finds the Microsoft
  launcher's loader by the version entry and profile of the release kept.
  The rule reads only which Minecraft a mod starts on, not whether RTX Remix
  Renderer works with that version of the mod: Distant Horizons 3.5.0 starts
  on 26.4.1, so the run installs 26.4.1 beside it without a word, although
  this release path traces 3.4.1 alone on that line.
- **The release that fits is older than the install's,** as for an install
  already on 26.4.1 that you put Distant Horizons 3.4.1 beside: the run moves
  the install back to it, as a move back to another version does, and leaves
  the worlds a newer Minecraft has saved, 26.4.1's among them, which 26.4
  cannot safely open. With no such world in `saves\`, nothing is lost, and
  the run moves the install back without a question and says so in one line,
  `Moving this install back to Minecraft 26.4: Distant Horizons 3.4.1 in
  <folder> starts only on Minecraft 26.4.`, followed by the same advice as
  above. With some, an interactive run says that the installer can move the
  install back for that mod, names those worlds, and asks once: **Move this
  install back to Minecraft 26.4?** Yes moves it back. No, the default, keeps
  the install on 26.4.1, warns that Fabric Loader will not start 26.4.1 with
  that mod, and goes on with the rest of the run: the mod is still installed
  or upgraded, and nothing is cancelled. An unattended run with such worlds
  keeps the install on 26.4.1 and warns, naming those worlds as the reason and
  saying that a run without `-Unattended` asks. Everything that follows a
  kept release follows one moved back to: the Prism instance's Minecraft,
  whose LWJGL and Intermediary Mappings Prism resolves again, the Fabric
  installer's version and its `fabric-loader-26.4` profile, which takes over
  from `fabric-loader-26.4.1` and its settings, such as JVM arguments, while
  a profile you renamed stays, the JVM defaults, and the messages. In the
  Microsoft launcher, a game folder that Uninstall took the mod out of is on
  the release the installer's profile still starts there, which may have
  saved its worlds, and a profile left on 26.4.1 moves back the same way.
  Where only the mod JAR says which release an install is on, no move back
  is known, and the install is set up as a new one, as above.
- **No accepted release fits:** the run warns once, naming each mod and the
  releases it starts on, such as `Old Mod 1.0 starts only on Minecraft 26.3,
  so Fabric Loader will not start Minecraft 26.4.1 with it while it stays in
  <folder>.`, and goes on with the chosen release. An unattended run does the
  same, and neither asks.

The catalog declares the data version of the release a version installs
alone, 5141 for 26.4.1; 26.4's own is lower. Data versions rise with every
release, so for an install kept on 26.4 a world at 5141 or above was saved by
26.4.1 or a newer Minecraft, and 26.4 cannot safely open it, while no world
26.4 saved is among them. A new install kept on 26.4, an install already kept
there, and a move up to it name such worlds in `saves\`, as a new install
names the worlds a newer Minecraft saved, and do not ask. 26.4.1 opens them,
so the run also says what lets the install move up to it: remove the mod
that starts only on 26.4 from `mods\`, or replace it with its build for
26.4.1, and run the installer again. A world 26.3 or an older Minecraft saved
is still one 26.4 upgrades.

**What the installer says first.** Once the launcher and the loader are
settled and before it changes anything, the installer compares the version of
the install in the game folder with the chosen one, or with the release the
other mods keep it on.

- A move to a newer Minecraft prints `Moving this install from Minecraft 26.3
  to Minecraft 26.4.1.` and what that means for worlds: Minecraft 26.4.1
  upgrades each world when it first opens it, and Minecraft 26.3 cannot safely
  open a world after that.
- A move back to an older Minecraft warns that the older game cannot safely
  open a world a newer Minecraft has saved, and names the worlds in `saves\`
  that one has, read from the data version in each world's `level.dat`. With
  at least one such world an interactive run asks **Move this install back to
  Minecraft 26.3?**, and No, the default, ends the run with nothing changed.
  An unattended run was given the version and goes on after the warning. With
  no such world there is nothing to lose, and the installer says so and does
  not ask. A move back within the release line for the other mods, from
  26.4.1 to 26.4, is the one above: it asks **Move this install back to
  Minecraft 26.4?** instead, and its No keeps the install on 26.4.1 rather
  than end the run.
- A new install into a game folder that already holds worlds from a newer
  Minecraft, as the Microsoft launcher's own folder can, names those worlds
  too, and the version of this download that opens them when it carries one.
  For a release the other mods keep, such as 26.4, that is the line's own
  release, and the run says what lets the install move up to it instead.

Install, Upgrade, and Repair never change, replace, or delete a world, in a
move or otherwise; only Uninstall's optional removal of the Prism instance or
the Prism portable deletes the worlds inside it. A world a newer Minecraft
has saved stays as it is and opens again once the install is back on that
Minecraft. Which game is newer follows the data versions in
`project-state.json`.

**Prism.** `mmc-pack.json` gets the target's Minecraft and
loader components first, and keeps every other component, apart from
another loader's component, such as the Forge or NeoForge one of NVIDIA's
1.21.1 install, and the ones Prism added itself as dependencies of the other
Minecraft, marked volatile: Intermediary Mappings and LWJGL. Prism adds those
again at the
versions the new Minecraft calls for the next time it loads the instance, and
would refuse an instance whose Intermediary Mappings require the old
Minecraft. Minecraft 26.4 and 26.4.1 name another LWJGL than 26.3,
`3.4.3-mojang` for `3.4.3`, so a move between the versions depends on this in
both directions, and a step from 26.4 to 26.4.1 has its Intermediary Mappings
resolved again. The
installer prints the Minecraft change and each component it
drops, and keeps the previous file as `mmc-pack.json.bak`. A `mmc-pack.json`
that cannot be read stops the install before the mod is touched.
`JavaVersion` in `instance.cfg` follows the target's Java (25 for 26.3 and
26.4), and
the installer prints a change. The mod JAR an earlier release installed
under a versioned `rtx-remix-renderer-*.jar` name is replaced by the target's
installed name, `rtx-remix-renderer-fabric.jar`, and Fabric API of another
version is removed from the instance's `mods` folder once the pinned one is in
place: a Fabric API made for another Minecraft version must not be left beside
the target's.

**What a move leaves alone.** An existing `options.txt` keeps the data version
it has; the game reads it and stamps its own when it saves. The Materials zip
and the Showcase World are the same files for every version, so an installed
pack stays unless RTX Remix Materials is ticked. A pack that an earlier
release installed declares one version's resource pack format alone, and the
installer warns when it leaves such a pack that the chosen Minecraft turns
off; see [RTX Remix Materials](#rtx-remix-materials).

**When a move fails.** A failure before the mod-files step, such as a Fabric
API that cannot be downloaded, puts `mmc-pack.json` or the launcher profiles
back and leaves `mods\` as it was, so the install still starts on the version
it had. A failure in the mod-files step itself does the same for the launcher
file, but `mods\` then already holds the target's Fabric API in place of the
other one: run the installer again to finish the move.

On ARM64, with a bundle that carries an ARM64 runtime, as NVIDIA's do and this
fork's does not, a Java pin on the instance has to be a native ARM64 Java of the
target's major. One that is not, such as the Java 21 JDK the 1.21.1 installer
pinned, is replaced by the managed JDK, or cleared when the installer found a
suitable Java on the PATH and installed no managed one, so that Prism chooses
its own.

**The Microsoft launcher.** The Fabric installer makes the target's version
entry, `versions\fabric-loader-<loader>-<minecraft-version>\`, and registers
its profile, `fabric-loader-<minecraft-version>`, both named for the release
the version installs: `fabric-loader-0.20.1-26.4.1` and
`fabric-loader-26.4.1` for 26.4, or `fabric-loader-0.20.1-26.4` and
`fabric-loader-26.4` for an install its other mods keep on 26.4 or move back
to it. Where the install moves
between two versions the release line builds, 26.3 and 26.4, or between 26.4
and 26.4.1 in either direction, the profile it
had would now start the other Minecraft over the target's mod, so the new
profile takes over from it: it gets the settings it lacks from the old one,
such as JVM arguments you set there, and the old one is removed. One
`NVIDIA RTX Remix for Minecraft` profile is left, for the chosen version. Only
the installer's own profile goes: one for the other version's Fabric Loader
on any release of its line, such as the `fabric-loader-26.4` of an install
its other mods kept on 26.4 that moves to 26.3, or one for another release of
the chosen version's line,
that still carries the installer's name and runs from the same game folder. A
profile you renamed is yours and stays.

A game folder you gave the installer's profile moves with the install. Where
the chosen version has no profile yet, the installer looks for the install in
the folder of the installer's profile of the other version, and moves that
install there: the move's warnings, the Fabric API, the mod, the pack, and the
world go into that folder, and the new profile, which the Fabric installer
registers without a game folder, takes that one, so one profile is left,
running from it, and `%APPDATA%\.minecraft` gets only the version entry. A
profile you renamed stays as it is in a move. Where it is the profile that
runs the install, from a game folder you gave it, and the other mods move the
install to another release of the line, as Distant Horizons 3.4.1 moves one
on 26.4.1 back to 26.4, the run checks the mods and the worlds of that
folder and installs the mod there, and the `fabric-loader-26.4` profile the
Fabric installer registers takes that folder too, beside yours, which still
starts 26.4.1. The run names your profile, the one that starts Fabric Loader
in that folder, even where another profile, such as a vanilla one, runs from
it too, and says that yours will not start while Distant Horizons 3.4.1 is
there. A profile the chosen release already had keeps the folder it runs
from. Where the installer's profiles of other versions run installs from
more than one folder, it cannot tell which install to move: it warns, names
the folders, and uses `%APPDATA%\.minecraft`. Uninstall, and a run without the
mod, find the install the same way, and so does the version question. A
profile of another version in a folder that holds no install stays.

In the shared `mods` folder, the Fabric API the catalog pins for the other built
version, `fabric-api-0.165.0+26.3.jar` or `fabric-api-0.169.5+26.4.1.jar`, is
removed once the target's is in place; any other `fabric-api-*.jar` there is
left alone, since another Fabric profile may use it. That includes an earlier
Fabric API for 26.4, such as `fabric-api-0.169.4+26.4.jar`, beside which
Fabric Loader starts the newer.

An install made for a version this release line does not build, NVIDIA's for
Minecraft 1.21.1, keeps its profile: the Microsoft launcher gets a profile
for the target's Minecraft version beside it. Both carry the display name
`NVIDIA RTX Remix for Minecraft`, so tell them apart by version in the
launcher's profile editor. A profile for the target's Minecraft version that
launches another Fabric Loader build is pointed at the pinned one, by running
the Fabric installer again. A Forge or NeoForge profile NVIDIA's installer
made is kept as well, without its mod: the shared `mods` folder now holds the
target's Fabric JAR in place of its own.

## Choosing What To Install

Install, Upgrade, and Repair install three items, and each can be left out:

| Item | What the archive holds | Flag |
|---|---|---|
| RTX Remix Renderer | A component from `components\<loader-id>\` plus the host runtime from `runtime\`. Ticking it assembles the installable JAR and also sets up Java, the launcher, the selected loader, and Fabric API when Fabric is selected | `-Mod` |
| RTX Remix Materials | The texture pack, `resourcepacks\RTX-Remix-Materials-<version>.zip` | `-ArtPack` |
| RTX Remix Showcase World | The demo world, `saves\RTX-Remix-Showcase-World-<version>.zip` | `-World` |

Once the launcher is settled, an interactive run shows them as a checklist,
all three ticked and the highlight on Continue, so Enter installs them. Enter
on an item ticks or unticks it, Continue installs the ticked ones and needs at
least one, and Esc cancels without changing anything. A flag set to `Skip`
starts its item unticked. An item the archive does not carry, as in an older
archive, shows `not in this download`, starts unticked, and cannot be ticked.

An unattended run has no checklist. It installs the mod unless given
`-Mod Skip`, and the pack and the world only when given `-ArtPack Install` or
`-World Install`, so a script written for an earlier archive installs what it
did before. An unattended Upgrade therefore leaves an installed pack at its
old version unless it is given `-ArtPack Install`. `-Mod Skip` without either
of those leaves nothing to install: the run changes nothing and exits with
code `2`.

With the mod unticked, nothing sets up a launcher, so the pack and the world go
into the game folder an earlier install made for the launcher you pick: the
RTX Remix Prism instance's `.minecraft`, or for the Microsoft launcher the
game folder of its RTX Remix profile, `%APPDATA%\.minecraft` unless you gave
the profile another. If that folder does not exist, the run installs nothing,
says to install RTX Remix Renderer first, and exits with code `1`.

A failure in the mod's steps stops the run with exit code `1`. The pack and
the world each run whatever the other returned, and one that fails makes the
run exit with code `1` once every step has finished. The closing summary then
says the install had problems and names each item that was not installed. An
item the archive does not carry, asked for with `-ArtPack Install` or
`-World Install`, only warns.

### RTX Remix Materials

The archive carries the pack as
`resourcepacks\RTX-Remix-Materials-<version>.zip`, a resource pack Minecraft
loads without unpacking. The installer copies it into the game folder's
`resourcepacks\` under the same name. The pack was made for Minecraft 1.21.1.
A pack says in its `pack.mcmeta` which resource pack formats it supports, and
Minecraft drops a pack whose formats leave its own out from `options.txt` when
it starts. One zip serves both versions of this release by declaring their
range: `min_format` 97, which is 26.3's, and `max_format` 104, which is
26.4's. A zip that declared 97 alone, as each earlier release's did, is one
26.4 turns off.

The installer copies the zip as it is and never rewrites it, and it reads the
declared formats to keep a pack the game would turn off from seeming
installed. The chosen version's own format is `minecraft.resourcePackFormat` in
`project-state.json`.

- **The archive's pack leaves the chosen Minecraft out.** The step fails with
  `declares resource pack format 97, and Minecraft 26.4.1 has 104, so the game
  would turn it off`, and installs no pack. A release's zip covers every
  version the bundle carries, so this means a faulty download.
- **An installed pack is left in place that leaves the chosen Minecraft out,**
  as when an install moves to 26.4.1 with RTX Remix Materials unticked or
  without `-ArtPack Install`. The run still succeeds and warns that the game
  turns that pack off, and that running the installer again with the pack
  ticked replaces it.
- A pack that declares no formats the installer can read, or a target whose
  catalog entry names no format, is not checked.

Whether the pack is installed, replaced, or turned on does not depend on the
Minecraft version chosen for the run:

- **A pack already installed** is replaced with the archive's, and older
  versions are removed. Its entry in `resourcePacks` is renamed in place, so a
  pack you turned off stays off, and the installer says where to turn it on.
  The exception is a pack a newer Minecraft may have turned off, as 26.4 and
  26.4.1 do with the pack an earlier release installed, made for 26.3 alone.
  `options.txt` begins with `version:`, the data version of the Minecraft
  that last wrote it, and a game that turns a pack off leaves no other trace
  of it there. Where the file lists no RTX Remix Materials pack, and that
  game is newer than every version this release builds whose resource pack
  format the installed pack declares, or, for a pack none of them accepts,
  such as NVIDIA's for 1.21.1, no older than the oldest of them, the new pack
  is turned on as for a new install: `Installed and turned on <pack>: the
  earlier pack was made for Minecraft 26.3 alone, and options.txt was last
  saved by Minecraft 26.4.1, which turns off a pack made for older resource
  pack formats.` It names the Minecraft that saved the file where the catalog
  declares its data version, and says `a newer Minecraft` otherwise. Once a
  newer Minecraft has saved `options.txt`, the installer cannot tell a pack
  you turned off from one the game turned off, so it turns the pack on in
  both cases. A pack turned off in a Minecraft that accepts it stays off as
  long as no newer one has saved the options, and so does one turned off in
  a Minecraft older than every version this release builds, such as NVIDIA's
  1.21.1, whose options begin with `version:3955`, or one whose formats or
  options do not say. A version whose catalog entry names no resource pack
  format, as 1.21.1 in NVIDIA's own catalog, counts as one that accepts every
  pack.
- **No pack installed:** the new pack is turned on just above the selected
  loader's built-in resources, which hold the mod's baseline, and below your
  own packs, so they still override it. A target whose options list names no
  loader pack, 26.3 and 26.4 among them, gets it just above vanilla: Fabric API keeps
  the baseline in a hidden pack above vanilla and below every listed pack, so
  the new pack overrides the baseline, and a leftover `fabric` entry is
  removed. With no `options.txt` yet, as in a new Prism instance, the
  installer creates one holding only the target's data version and the pack
  list, and the game fills in every other option with its default.
- **With the Microsoft launcher**, the pack is also on when you play without
  the mod, because both share one game folder and one `options.txt`. The
  checklist says so beside the item.
- **Unticked, or `-ArtPack Skip`,** the pack and its entry are left alone.
- **Uninstall** removes the pack and its `resourcePacks` entry.

Only files named `RTX-Remix-Materials-<major>.<minor>.<patch>.zip` are the
installer's; any other pack in `resourcepacks\` is yours and stays untouched.
A `resourcePacks` line that is not a JSON list is left alone, with a warning.
A running game holds its packs open, so close Minecraft before running the
installer. Moving the copied pack into place is tried for about three seconds,
since antivirus software may still be scanning it. If the new pack cannot be
placed, or an older one cannot be removed, the step warns and fails.

### RTX Remix Showcase World

The archive carries the world as
`saves\RTX-Remix-Showcase-World-<version>.zip`, holding one `NVIDIA RTX Demo`
folder. The installer unpacks it into the game folder's
`saves\NVIDIA RTX Demo\`, which Singleplayer lists as NVIDIA RTX Demo. The
world was saved in Minecraft 1.21.1, and the one zip serves both versions: the
installer leaves the world as it is, and the Minecraft it is installed for,
26.3 or 26.4.1, upgrades it the first time it is opened, after asking whether to
back it up. From then on that copy belongs to that Minecraft or a newer one.

- **A world already there** under that name is never replaced or changed,
  since it may hold your progress or your edits. The installer says it kept
  it. For a fresh copy, rename or delete that folder and run the installer
  again with the world ticked.
- **A world already there that a newer Minecraft has saved,** as after 26.4.1
  upgraded it and the install moved back to 26.3, is kept the same way, and
  the installer warns that the chosen Minecraft cannot safely open it, and
  its closing steps say not to open it in place of how to. For a copy the
  chosen Minecraft can open, rename that folder, which keeps the upgraded
  world, and run the installer again with the world ticked.
- **A zip that cannot be unpacked**, because it is damaged or the drive is
  full, leaves nothing of the world in `saves\`, and the step warns and fails.
- **A world that cannot be moved into place** after unpacking is tried for
  about three seconds, since Windows renames no folder while antivirus software
  or the search indexer holds a new file in it. If it still cannot move,
  nothing of the world is left in `saves\`, and the step warns that the files
  were still being scanned and fails. Run the installer again.
- **Uninstall** keeps the world and says where it is. Removing the RTX Remix
  Prism instance, alone or with Scorched earth, deletes it with the
  instance's other worlds, and so does removing the Prism portable the
  instance is in.

## JVM Arguments And Prism Memory

Prism refuses to launch an instance whose JVM arguments hold a heap size such
as `-Xmx` or `-Xms`: it shows a "JVM arguments warning" and stops. It gives the
game its heap from the instance's memory settings instead. The installer
therefore writes the recommended JVM arguments to the Prism instance without
their heap sizes, and sets the instance's memory to the heap they ask for: the
maximum from their `-Xmx`, and the minimum from their `-Xms`, or 512 MiB when
they set none. The Microsoft launcher profile gets the recommended arguments as
they are, `-Xmx` included.

JVM arguments an installer wrote are the installer's, not yours, so it replaces
them without asking, in the Prism instance and in the Microsoft launcher
profile. That covers every set of recommended arguments the installer has
shipped, in each form it wrote them: as they are, `-Xmx` included, or in a
Prism instance without their heap sizes. It also covers the arguments the
installer's record, described below, says it wrote to the Prism instance.
Prism refuses to launch with the sets that hold `-Xmx`. The installer prints
the arguments it replaces, and keeps the file it changes as `instance.cfg.bak`
in the Prism instance, or as `launcher_profiles.json.bak` for the Microsoft
launcher. Arguments that differ in any way, such as an earlier set you edited,
are yours and are kept unless you accept the prompt to replace them. When they
hold an option Prism refuses, the prompt, or the warning of an unattended run,
names it, because the instance cannot launch until that option is removed.

A memory choice saved in the Memory group of the instance's Java settings in
Prism is kept, whether that is the instance's own memory or, with Memory
unticked, Prism's global memory. That holds even when your choice equals what
some set of recommended arguments asks for, such as a 12 GB maximum, or 2 GB
after the recommended heap has grown. Memory stays the installer's only while
it is exactly what the installer's record says it wrote. Such memory follows
the recommended heap without asking, and `instance.cfg.bak` keeps the previous
file. Where the instance has no memory setting at all, because Memory was never
saved in Prism, the installer sets it. Accepting the prompt to replace
differing JVM arguments also sets the memory, as the prompt says. To give the
game more memory in Prism, raise the maximum in that Memory group, not with an
`-Xmx` in the instance's JVM arguments.

The installer's record is `rtx-remix-installer.json`, beside `instance.cfg` in
the instance folder. It holds the JVM arguments and memory the installer last
wrote to the instance, which is how a later run tells its own settings from
yours. No value alone can show that: Prism fills the Memory group with its
defaults, so the 512 MiB minimum the installer writes is also what you save
when you change only the maximum. Export copies the record with `instance.cfg`,
and removing the instance removes it. Without the record, or when it cannot be
read, the instance's memory counts as yours.

## Headless And CI Use

`-Unattended` turns off every prompt and returns an error where an interactive
run would have asked a question. The checklist is the exception: an unattended
run takes the defaults under Choosing What To Install. It also keeps the
installer from opening the launcher afterwards and from waiting for a running
Microsoft launcher to close.

```powershell
# Fresh install with the usual defaults, for Minecraft 26.3
install.bat -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric

# The same for Minecraft 26.4, which installs Minecraft 26.4.1
install.bat -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.4 -ModLoader Fabric

# The mod, RTX Remix Materials turned on, and the RTX Remix Showcase World
install.bat -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -ArtPack Install -World Install

# Upgrade the mod and bring an installed RTX Remix Materials pack up to date
install.bat -Mode Upgrade -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -ArtPack Install

# Move an install made for 26.3 to Minecraft 26.4.1, with the pack, or upgrade one on 26.4 or 26.4.1
install.bat -Mode Upgrade -Unattended -Launcher Prism -MinecraftVersion 26.4 -ModLoader Fabric -ArtPack Install

# Add only the world to the RTX Remix Prism instance an earlier run made
install.bat -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -Mod Skip -World Install

# Pin the Prism version, which avoids the GitHub "latest" lookup entirely
install.bat -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -PrismVersion 9.1

# Uninstall. -AcknowledgeDataLoss is mandatory here
install.bat -Mode Uninstall -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -AcknowledgeDataLoss

# Export an existing Prism instance
install.bat -Mode Export -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -OutputPath C:\artifacts\rtx-remix.zip

# Point at a Prism data directory that is not the detected one
install.bat -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.3 -ModLoader Fabric -PrismDataDir D:\PrismData
```

`-Launcher` is required in unattended mode when both Prism and the Microsoft
launcher are present. The installer refuses to pick one silently, and the run
fails with exit code `1`. `-MinecraftVersion` and `-ModLoader` must name a
target declared by the bundle's `project-state.json` for every unattended
operation, and the version has to be one the bundle carries, 26.3 or 26.4;
`26.4.1`, the release 26.4 installs, names 26.4 too.
The version named is the version installed: an Install, Upgrade, or Repair
that names another version than the game folder holds moves the install, and
prints what that means for worlds without asking; see [Moving An Install To
Another Minecraft Version](#moving-an-install-to-another-minecraft-version).
Uninstall and Export work on an install of either version whichever of the
two is named: Uninstall removes the mod and the Fabric API of either, and
Export takes the instance as it is and names its Minecraft version in the
archive's `README.txt`.

Exit codes: `0` success, `1` the operation failed, `2` the arguments were
invalid. A `2` covers `-Unattended` without `-Mode`, an unattended uninstall
without `-AcknowledgeDataLoss`, an unattended export without `-OutputPath`, an
unattended Install, Upgrade, or Repair with `-Mod Skip` and neither
`-ArtPack Install` nor `-World Install`, and `-Mode Export` on the Microsoft
launcher. Running with no `-Mode` when standard input is redirected is also a
`2`: the menu needs a real terminal.

An unattended run keeps existing JVM arguments that differ from the recommended
set, unless an installer wrote them, rather than overwriting them silently, and
still prints what it did so a CI log is readable. When Prism refuses to launch
with the arguments it keeps, it prints a warning naming the option and the run
still succeeds: the installer does not overwrite arguments it did not write,
and the instance could not launch before the run either.

## Flag Reference

| Flag | Values | Purpose |
|---|---|---|
| `-Mode` | `Install`, `Upgrade`, `Repair`, `Uninstall`, `Export` | The operation. Omit for the menu |
| `-Launcher` | `Prism`, `Microsoft`, `Both` | Skip the launcher question. Required in `-Unattended` when both launchers are present. `Both` is valid only with `-Mode Uninstall`: it removes the mod from both launchers in one run, and an unattended uninstall with it may leave out `-ModLoader` |
| `-MinecraftVersion` | A Minecraft version declared by `project-state.json` that the bundle carries (`26.3` or `26.4` for this release), or the release a version installs (`26.4.1` for 26.4) | Select the Minecraft target, and skip the version question. Naming another version than the installed one moves the install. Required for every unattended operation |
| `-ModLoader` | A loader display name declared by `project-state.json` (`Fabric` for this release's 26.3 and 26.4 targets) | Select the mod loader and packaged JAR. Required for every unattended operation except an uninstall with `-Launcher Both` |
| `-Unattended` | switch | No prompts, and the launcher is not opened afterwards. Errors instead of questions |
| `-AcknowledgeDataLoss` | switch | Required alongside `-Unattended -Mode Uninstall` |
| `-OutputPath` | path ending in `.zip` | Target archive for `-Mode Export`. Required in an unattended export |
| `-PrismVersion` | `latest` (default), or a version such as `9.1` | Pin a Prism Launcher release and skip the GitHub lookup. `9.0` is rejected: its Windows portable asset is broken upstream |
| `-PrismDataDir` | path | Prism's data directory, the folder holding `instances\` and `prismlauncher.cfg`. Takes precedence over detection, including a Prism recorded after an earlier launcher question. Needed when Prism is on the PATH but keeps its data elsewhere, or for a headless run on a Prism detection misses. It has to exist already |
| `-SkipHashCheck` | switch | Do not verify the SHA-256 of downloads. Troubleshooting only: it turns off the check described under Supply-Chain Safety |
| `-GitHubToken` | token string | Authenticate GitHub API calls, which raises the rate limit well above the anonymous one. `GITHUB_TOKEN` in the environment is honoured too. Useful where many machines share one outbound address |
| `-DevServer` | `host` or `host:port` | Add one entry to the instance's saved server list. Omit it and `servers.dat` is not touched. An existing populated `servers.dat` is never merged into |
| `-Mod` | `Install`, `Skip` | Whether to install RTX Remix Renderer, the mod, with the Java, launcher setup, and Fabric API it needs. Omitted means Install. Skip puts only the pack or the world into the game folder an earlier install made. See Choosing What To Install |
| `-ArtPack` | `Install`, `Skip` | Whether to install RTX Remix Materials, or bring an installed pack up to the archive's version. Omit it and an interactive run starts with the pack ticked, while an unattended one leaves the pack alone, installed or not. See RTX Remix Materials |
| `-World` | `Install`, `Skip` | Whether to unpack the RTX Remix Showcase World into `saves\`. A world already there is kept. Omit it and an interactive run starts with the world ticked, while an unattended one leaves it out. See RTX Remix Showcase World |
| `-Verbose` | switch | Trace-level output. `install.bat` also honours `VERBOSE=1` in the environment |

## Calling installer.ps1 Directly

Useful when you want to redirect output or call it from another script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\installer.ps1 `
  -Mode Install -Unattended -Launcher Prism -MinecraftVersion 26.3 `
  -ModLoader Fabric -Verbose 2>&1 | Tee-Object installer.log
```

The script carries comment-based help:

```powershell
Get-Help .\installer.ps1
Get-Help .\installer.ps1 -Full
Get-Help .\installer.ps1 -Examples
```

## Java Resolution Order

The installer needs Java to run the selected loader's Microsoft-launcher
installer, and the game needs one to run. Which Java it uses depends on the
architecture, launcher, and loader.

- **x64 with Prism.** No Java step at all. Prism downloads Mojang's own Java on
  the first launch of the instance.
- **x64 with the Microsoft launcher.** `java` on the PATH, then the managed JDK
  at `%LOCALAPPDATA%\RtxRemixMinecraft\jdk-<java>` (`jdk-25` for 26.3 and
  26.4), then a
  Java bundled with the Microsoft launcher, then a downloaded Adoptium Temurin
  of the target's Java. Any version 8 or newer runs the Fabric installer; the
  Forge and NeoForge installers require Java 21. No architecture match is
  required on x64. The game itself then runs on the launcher's own Java.
- **ARM64**, with a bundle that carries an ARM64 runtime, as NVIDIA's
  dual-architecture bundles do; this fork's bundle has none and stops on ARM64
  before this step. `java` on the PATH only when it is the target's Java (25 for
  26.3 and 26.4) and natively ARM64, then the managed JDK under the same test, then a
  downloaded Microsoft Build of OpenJDK of that version for ARM64. Eclipse
  Temurin publishes no Windows ARM64 build of Java 25, so the Adoptium
  download is not used here. Mojang publishes no ARM64 Windows Java, and an
  emulated x64 Java breaks the native bridge, so the managed install is
  normally used. Its SHA-256 is the checksum file Microsoft publishes beside
  the archive, which the installer reads before it downloads the archive;
  when that file cannot be fetched, an unattended run stops. A new
  Prism instance on ARM64 is pinned to that JDK so Prism cannot substitute an
  x64 one.

## Supply-Chain Safety

Downloads are checked against a SHA-256 before use, using a checksum pinned by
the installer or published by the dependency provider. This covers the JDK,
Prism portable, Fabric installer, Forge installer, NeoForge installer, and Fabric API.

If neither source yields a hash, an unattended run refuses to continue. An
interactive run asks if an offered checksum file is unreachable or malformed;
with no checksum source it only warns and continues. A mismatch always aborts.
`-SkipHashCheck` overrides all of it and exists for troubleshooting. Transport
integrity is already covered by TLS; this check detects corruption or tampering
relative to the expected hash. A compromised publisher can replace both a
download and its published checksum; an independently trusted pin provides
stronger protection.

Transient network errors are retried with a growing delay. Rate-limit errors
and stale version pins are reported separately. Supply a GitHub token through
`-GitHubToken` or `GITHUB_TOKEN` to raise the API rate limit, or pin a release
with `-PrismVersion` to skip discovery.

If the latest Prism release cannot be resolved, the installer can select a
pinned fallback and warns when it does. Pin a version yourself when the exact
release matters.

The installer-managed Prism portable does not self-update: the installer owns
its version. A Prism you installed yourself is left alone.

## Privacy Note On Export

Export copies the whole Prism instance as it is, on whichever Minecraft
version it runs, and adds a `README.txt` that names its mod JAR, that
Minecraft version, and its loader. It skips reparse points and removes these
paths:

- `.minecraft\servers.dat` and `servers.dat_old`, which hold server addresses
  and cached session data
- `.minecraft\realms_persistence.json`, `usercache.json`, `usernamecache.json`
- `.minecraft\logs`, `crash-reports`, `saves`, and `screenshots`
- `.minecraft\libraries`, `assets`, `natives`, and `.cache`, all re-downloaded
  on the first launch
- Prism's own transient files: `.mmc-auto.json`, `instance.cfg.bak`, and
  `mmc-pack.json.bak`

Everything else is copied, including launcher settings, installed mods,
resource packs, any config you added, the extracted `remix-sdk\`, the
`.rtx-remix-version` marker, `rtx.conf`, and your lighting profiles under
`rtx-remix\`. A path the mod does not own, such as `rtx-remix\logs\`, travels
too, so look inside the archive before sharing it. Because the runtime and its
marker both travel, the recipient keeps using them until a mod version change
triggers a fresh extraction.
