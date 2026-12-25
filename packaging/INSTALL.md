# RTX Remix for Minecraft

This archive installs a Fabric mod that renders Minecraft Java Edition 26.3
or 26.4 through NVIDIA RTX Remix, with the RTX Remix Materials texture pack
and the RTX Remix Showcase World it was made with. It sets up a launcher,
Java, Fabric, the mod, and the RTX Remix runtime for you, for the one of the
two Minecraft versions you choose: Minecraft 26.3, or Minecraft 26.4.1, the
hotfix of 26.4.

The mod in this archive is built from an unofficial community fork of NVIDIA's
RTX Remix for Minecraft
(<https://github.com/NVIDIAGameWorks/rtx-remix-minecraft>), ported to Minecraft
26.3 and 26.4. The fork is not affiliated with, endorsed by, or supported by NVIDIA.
Report problems with this port at
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/issues>, not to
NVIDIA.

## What You Need

- Windows 10 or 11 on x64. This release carries no runtime for Windows on
  ARM: there the installer stops before it changes anything.
- Minecraft Java Edition, on a Microsoft account that owns the game. The
  installer sets up Minecraft 26.3 or 26.4.1, whichever you choose; see
  [Minecraft 26.3 Or 26.4](#minecraft-263-or-264).
- A GeForce RTX 30-series or newer GPU with NVIDIA driver 616.92 or newer.
- About 5 GB of free disk space while installing; about 3 GB stays in use.
- An internet connection while the installer runs.
- 16 GB of system memory is recommended.

## Install for **Prism Launcher** (Recommended)

1. (Optional) Install the [Prism Launcher (link)](https://prismlauncher.org/download/windows/)

2. Unzip the archive and **run** `install.bat`
    * Choose the Minecraft version: 'Minecraft 26.3' or 'Minecraft 26.4.1'
    * Choose 'Install' -> 'Prism Launcher' (this will set up the mod automatically)
    * Keep all three items **ticked**: 'RTX Remix Renderer', 'RTX Remix Materials' and 'RTX Remix Showcase World', then press Enter on 'Continue'

3. **Sign in** to your Microsoft account in Prism Launcher

4. Play
    * In Prism Launcher, double-click the 'NVIDIA RTX Remix for Minecraft' instance
    * In Minecraft, open 'Singleplayer' and **choose** 'NVIDIA RTX Demo'
    * *Note: the first time, Minecraft upgrades that world from 1.21.1, the version it was saved in. Answer its backup question, then choose 'Yes' to join it.*
    * *Note: if the instance is missing, press F5 to refresh*
    * *Note: on the very first launch, RTX Remix compiles its shaders before showing the world (one time only). See First Launch.*

## Install for **Microsoft Launcher** (Official)

1. Install the official [Microsoft's Minecraft Launcher (link)](https://www.minecraft.net/en-us/download)

2. Open the launcher, **sign in** to your Microsoft account

3. **Close** the launcher

4. Unzip the archive and **run** `install.bat`
    * Choose the Minecraft version: 'Minecraft 26.3' or 'Minecraft 26.4.1'
    * Choose 'Install' -> 'Microsoft Launcher' (this will set up the mod automatically)
    * Keep all three items **ticked**: 'RTX Remix Renderer', 'RTX Remix Materials' and 'RTX Remix Showcase World', then press Enter on 'Continue'
    * *Note: this launcher shares one game folder with your normal Minecraft, so 'RTX Remix Materials' also changes how your normal game looks. Untick it to keep your normal look.*

5. Play
    * In Minecraft Launcher, on the 'Minecraft: Java Edition' tab: **choose** 'NVIDIA RTX Remix for Minecraft' from the installation list, and hit 'Play'
    * In Minecraft, open 'Singleplayer' and **choose** 'NVIDIA RTX Demo'
    * *Note: the first time, Minecraft upgrades that world from 1.21.1, the version it was saved in. Answer its backup question, then choose 'Yes' to join it.*
    * *Note: on the very first launch, RTX Remix compiles its shaders before showing the world (one time only). See First Launch.*

---

## Notice

This is a beta. The mod began as a technology showcase and was tuned against
one showcase world, built for this project by BlockWorks
(<https://www.blockworks.uk/>), so the places that world visits are where it
looks and runs best. It ships with known issues, tracked at
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/issues>, and there are
bugs yet to be found. It has had limited testing alongside other
mods, it targets Minecraft 26.3, 26.4, and 26.4.1 only, and blocks, mobs, dimensions, and
situations the showcase never reaches have had less care. When something
breaks, report it (see below); that is how it gets fixed.

## What Is In This Archive

| File or folder | What it is |
|---|---|
| `install.bat` | The installer. This is the one to run |
| `installer.ps1` | The installer itself. `install.bat` is a thin wrapper around it |
| `project-state.json` | The release's loader, version, and artifact catalog, consumed by the installer |
| `README.md` | This file |
| `INSTALLER_REFERENCE.md` | The installer modes, every flag, headless and CI use, and what the installer verifies before it downloads anything. |
| `components\fabric\` | The mod, RTX Remix Renderer, as two verified Fabric components without the runtime, one for Minecraft 26.3 and one for 26.4, each named for the Minecraft it installs (`-mc26.3-`, `-mc26.4.1-`); the installer consumes them, so do not copy either directly into `mods\` |
| `runtime\` | The shared Windows x64 runtime components, which the installer embeds in the mod JAR, the same for both versions |
| `resourcepacks\` | RTX Remix Materials, the texture pack, one ZIP for both versions. The installer copies it as it is, and Minecraft loads it without unpacking |
| `saves\` | RTX Remix Showcase World, one ZIP for both versions. The installer unpacks it into the game's `saves\NVIDIA RTX Demo\` |
| `migrate_resource_packs.ps1` | Migrates legacy baseline packs and resource-pack ordering |
| `LICENSE`, `NOTICE` | The project's Apache License 2.0 and its attribution notices |
| `THIRD_PARTY_NOTICES.md`, `packaging\licenses\` | The third-party components the mod JAR carries, chiefly the RTX Remix runtime, and their license texts |

The two standalone mod JARs published beside this archive, one for Minecraft
26.3 and one, named `-mc26.4.1-`, for Minecraft 26.4 and 26.4.1, carry the x64
runtime too. The installer instead assembles
one JAR from the chosen version's Fabric component and the
runtime under `runtime\`, then puts it
in the launcher's `mods` folder under the stable loader-specific name declared
by `project-state.json`, `mods\rtx-remix-renderer-fabric.jar`, and removes the
versioned `rtx-remix-renderer-*.jar` an earlier release installed. The file
has that one name for either Minecraft version and for every build. The
`RTX Remix Renderer v<version> initializing` line near the top of
`logs\latest.log` identifies the running build for bug reports.

The installer reads `project-state.json` beside itself in a release bundle (or
at the repository root when run from `packaging\`). It requires schema
`multi-version/v1`; its keyed `versions` catalog owns Minecraft targets and
each target's keyed `loaders` catalog owns display names, versions, artifacts,
installed names, built-in resource packs, Gradle metadata, and Prism
components. Loader-specific Microsoft setup and companion handling remain
provider code in `installer.ps1`. A missing or invalid manifest, target, or
provider declaration is a packaging error and stops before installation. The
catalog also declares targets this archive does not carry, such as NVIDIA's
Minecraft 1.21.1 editions; the installer offers only the versions whose
component is under `components\`, here 26.3 and 26.4.

## Detailed installation

1. Extract the whole archive to a folder. Running the installer from inside the
   zip file does not work.
2. Double-click `install.bat`. Do not right-click and run it as administrator.
   The installer writes to your own user folders, so it refuses to run as
   administrator under another account.
3. Choose the Minecraft version, Minecraft 26.3 or Minecraft 26.4.1. The
   cursor starts on the version RTX Remix is already installed for, or on 26.3
   when it is not installed, so Enter accepts that.
   [Minecraft 26.3 Or 26.4](#minecraft-263-or-264) says how to choose.
4. The installer opens a menu and preselects the right action for what is
   already on your machine: Install, Upgrade, or Repair. Press Enter to accept
   it. Upgrade and Repair keep the launcher that already has the mod and skip
   the launcher question; to use the other launcher, choose Install instead.
5. Answer the launcher question. With Prism and no Microsoft launcher on the
   machine, the installer uses Prism without asking. **Prism Launcher** is the
   recommended choice: the installer uses the Prism you already have, or
   downloads a portable copy if you have none, and creates a separate instance
   either way, so your existing game, worlds, and settings are untouched. If
   the installer does not find your Prism, such as a portable copy, choose
   **Use a Prism I already have** and enter the folder holding
   `prismlauncher.exe`; later runs remember it. The **Microsoft launcher** is
   the official one you already use, and the mod then shares the same game
   folder and the same worlds as your normal play.
6. Keep all three items ticked in the list that follows: RTX Remix Renderer,
   the mod; RTX Remix Materials, the texture pack the renderer was made with;
   and RTX Remix Showcase World, the world it was tuned against. The highlight
   starts on Continue: press Enter on it to install the ticked items. Enter on
   an item ticks or unticks it instead. The pack goes in turned on, and you
   can turn it off later in Options, Resource Packs. With the Microsoft
   launcher it is also on when you play without the mod, because both share
   one game folder, and the list says so beside it; untick it to leave your
   normal game's look alone. The world goes into `saves\NVIDIA RTX Demo`. A
   world already there under that name is kept as it is, and the installer
   says so.
7. The installer opens the launcher when it finishes. If it cannot, open it
   yourself. A Prism the installer downloaded has no Start menu entry: run
   `prismlauncher.exe` in `%LOCALAPPDATA%\RtxRemixMinecraft\PrismLauncher\`,
   the path the installer prints when it finishes. Sign in to your Microsoft
   account if you have not already. In Prism this is Accounts, then Manage
   Accounts, then Add Microsoft.
8. Start the game. Select the **NVIDIA RTX Remix for Minecraft** instance in
   Prism, or the profile of the same name in the Microsoft launcher.
9. Open Singleplayer and choose **NVIDIA RTX Demo**, the showcase world. It
   was saved in Minecraft 1.21.1, so the first time, Minecraft upgrades it:
   choose **Create Backup and Load** to keep a copy of the original, or
   **I Know What I'm Doing!** to skip the copy, then **Yes** to join it.

`INSTALLER_REFERENCE.md` covers the rest: the modes, every flag, headless and
CI use, and what the installer verifies before it downloads anything. To add
the mod, the pack, or the world to a Fabric instance you already have instead,
see
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/blob/main/docs/PLAYING.md#installing-without-the-installer>.

## Minecraft 26.3 Or 26.4

The archive holds the mod for both versions, and one RTX Remix runtime, one
RTX Remix Materials pack, and one RTX Remix Showcase World that serve both.
The installer asks which version to install for before anything else, and
sets up that Minecraft, its Fabric Loader, and its Fabric API. An install is
for one version at a time: the Prism instance or launcher profile named
**NVIDIA RTX Remix for Minecraft** starts the version you chose.

For 26.4 the installer sets up Minecraft 26.4.1, the hotfix Mojang released
for 26.4, and the question names it **Minecraft 26.4.1**. The mod for 26.4
runs on 26.4 and 26.4.1 alike. An install made for 26.4 is the same install:
the version question starts on it, the menu offers Upgrade, and the installer
moves it on to 26.4.1 without a warning or a question, since nothing is lost
that way. In the Microsoft launcher the profile for 26.4 hands its settings to
the one for 26.4.1 and is removed. The exception is an install whose `mods\`
folder holds a mod that starts only on 26.4, such as Distant Horizons 3.4.1:
see below.

- **Which to choose.** Take the version your worlds, your other mods, and the
  servers you play on are for: a mod made for one Minecraft version alone does
  not load in the other, and a server takes players on its own version only. With
  no such reason, take 26.3, where the cursor starts. It is the version this
  port has been released for longest, and it keeps the other choice open: you
  can move an install from 26.3 to 26.4.1 later and lose nothing, but not
  every world comes back from 26.4.1.
- **With RTX Remix already installed,** the cursor starts on the version it is
  installed for, and the menu says where it is installed. Press Enter to stay
  on that version.
- **To move an install to the other version,** run `install.bat`, choose the
  other version, and take the menu's first action, Upgrade. The installer
  points the same instance or profile at the other Minecraft, replaces the mod
  and Fabric API with the other version's, and keeps your settings, your
  resource packs, and your worlds where they are. Other mods you added stay in
  `mods\` too, and one made for the first version alone can keep the game from
  starting until you replace or remove it. The installer warns about such a
  mod where it names exact Minecraft releases, as Distant Horizons does, but
  not where it declares a range of them, as Entity Culling does. RTX Remix
  works with Entity Culling's build for each version, 1.11.3 on Minecraft
  26.3 and 1.12.3 on 26.4 and 26.4.1, so when you move an install between
  26.3 and 26.4.1, replace the one in `mods\` with the other before you play.
- **With Distant Horizons 3.4.1,** whose build for Minecraft 26.4 starts only
  on 26.4, Fabric Loader refuses to start 26.4.1. It is the newest Distant
  Horizons this release path traces: 3.5.0, released on 2026-12-24, starts on
  26.4.1 too, but with it no distant terrain shows while path tracing is on,
  and the clouds are gone. To use 3.4.1 with the installer, put its JAR in the
  `mods\` folder of the install, in the Prism instance or in the Microsoft
  launcher's game folder, in place of Distant Horizons 3.3.4 on an install for
  26.3, and run `install.bat` again, choosing Minecraft 26.4.1. Before it
  changes anything, the installer reads every mod directly in that folder.
  Where one starts only on releases that leave 26.4.1 out, it sets the install
  up for 26.4 instead, which the mod for 26.4 and its Fabric API run on too,
  and says so. For a new install, or one that moves from 26.3, that is
  `Installing for Minecraft 26.4, not 26.4.1: Distant Horizons 3.4.1 in
  <folder> starts only on Minecraft 26.4.`; for one already on 26.4 the line
  begins `Keeping this install on Minecraft 26.4` instead. An install already
  on 26.4.1 moves back to 26.4 the way a move back to 26.3 does, and the run
  says `Moving this install back to Minecraft 26.4`. With no world in `saves\`
  that 26.4.1 or a newer Minecraft has saved, nothing is lost and nothing is
  asked. Where there are such worlds, which 26.4 cannot safely open, the
  installer names them and asks **Move this install back to Minecraft 26.4?**
  No keeps the install on 26.4.1, warns that Fabric Loader will not start
  26.4.1 with that mod, and installs the rest as asked; an unattended run does
  the same without asking. The worlds stay as they are either way. Run the
  installer again once `mods\` holds only mods that start on 26.4.1, and it
  moves the install on; for Distant Horizons, wait for a release of this mod
  that path traces 3.5.0. Distant Horizons 3.3.4, made for 26.3 alone, is
  named in the same kind of warning when it is left in an install you move to
  26.4.1; with it still beside 3.4.1, no Minecraft starts both, and the
  installer warns and sets up 26.4.1. A Fabric instance of your own that you
  keep on 26.4 can still take the mod by hand, as
  <https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/blob/main/docs/PLAYING.md#installing-without-the-installer>
  describes; the mod's standalone JAR for 26.4 runs on 26.4.

**Worlds and a move.** A world belongs to the newest Minecraft that has saved
it. Minecraft 26.4 and 26.4.1 upgrade a world the first time they open it,
the showcase world included, and Minecraft 26.3 cannot safely open that world
afterwards: it marks it as made by a newer version, warns that downgrading a
world is not supported, and can damage the world if you go on. So:

- Moving from 26.3 to 26.4.1 loses nothing. Your worlds open in 26.4.1, which
  upgrades each one once.
- Moving from 26.4 or 26.4.1 back to 26.3 leaves every world that either has
  saved out of reach while the install is on 26.3. A move never changes or
  deletes a world: those worlds stay in `saves\` as they are, and they open
  again when you move the install to 26.4.1 once more. Before it moves an
  install back, the installer lists the worlds in `saves\` that a newer
  Minecraft has saved and, when there are any, asks whether to go on. Worlds
  that only 26.3, or an older Minecraft, has saved are not affected.
- The showcase world is one of them once 26.4 or 26.4.1 has opened it. The
  installer keeps it like any other world and tells you that 26.3 cannot open
  it. For a copy 26.3 can open, rename `saves\NVIDIA RTX Demo`, which keeps the
  upgraded world, and run the installer again with RTX Remix Showcase World
  ticked.
- Back up a world you care about before you open it in a newer Minecraft.
  Minecraft offers to when it upgrades the showcase world from 1.21.1.

With the Microsoft launcher the mod shares your everyday game folder, so its
`saves\` are the worlds of all your profiles. If you play another profile on a
newer Minecraft than the one you install RTX Remix for, a new install names
the worlds that Minecraft has saved, and they stay that profile's.

## First Launch

The first launch of a new version is slower than usual. The mod unpacks the
runtime into the game folder before the game window appears, which can look
like the game has frozen, especially on a hard drive. It happens once per
version.

The RTX Remix runtime also opens its First Use Guide over the title screen at
each launch, until you choose **Never Show This Again** in it. While the guide
is open, Minecraft receives no keyboard or mouse input, so the title screen
ignores clicks. Close the guide, or press Left Alt+X, to continue.

The guide also asks whether RTX Remix may send NVIDIA basic session information
and crash reports. Both boxes start checked, and closing the guide keeps them as
they are. The mod itself collects no data. You can change both later in the
Permissions tab of the RTX Remix Graphics Settings menu. What is sent is listed
at
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/blob/main/docs/PLAYING.md#crash-reports-and-privacy>.

Once you are in a world, the renderer compiles shaders and draws nothing until
it finishes. A dark, flat, or half-built scene right after is expected. Let it
settle before judging the picture.

RTX Remix Materials is the look the renderer was made for. Without it, the
baseline PBR textures inside the mod JAR give vanilla's textures simpler
materials. Packs you turn on above RTX Remix Materials override it, and every
pack overrides the built-in baseline.

## Check It Worked

Type `/rtx status` in chat. Check these two lines:

```text
  Renderer Initialized: true
  SDK Available: true
```

Both `true` means the renderer is initialized and the SDK was found. The same
status output reports `Enabled (master)`, which says whether RTX rendering is
enabled. For a direct comparison, type `/rtx off`, look around, then `/rtx on`.

## Updating

Download the new installer bundle, the release file whose name ends in
`-installer.zip`, from
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/releases/latest>,
extract it into an empty folder, and run `install.bat` again. Press Enter at
the version question: the cursor is on the Minecraft version the install is
for, and an update stays on it. The menu then
preselects Upgrade when the installed mod is another build than the archive's,
which it reads from inside the two JARs because the installed file keeps one
name, and replaces the mod and its supporting files in the
launcher that already has them. When the installed mod is already the
archive's build, it preselects Repair, which reinstalls the same files.
Upgrade and Repair keep the install in its launcher, with its other mods, its
worlds, and your settings, apart from JVM arguments you agree to replace; in
Prism, replacing them also sets the instance's memory to the recommended
2048 MiB. They set Fabric Loader to the release's version, 0.20.1, and in
Prism the instance's Fabric API to the release's, removing any other Fabric
API version from its `mods` folder. To install into the other launcher
instead, choose Install.

An install made by an earlier release of this port is for Minecraft 26.3 and
stays on it that way. Choosing Minecraft 26.4.1 at the version question
instead moves it, as [Minecraft 26.3 Or 26.4](#minecraft-263-or-264)
describes. An install for Minecraft 26.4 goes on to 26.4.1, unless a mod in
its `mods\` folder starts only on 26.4. An install made
by NVIDIA's Minecraft 1.21.1 installer moves to the version you choose, 26.3
unless you pick 26.4.1. The earlier versioned
`rtx-remix-renderer-*.jar` is replaced by `rtx-remix-renderer-fabric.jar`. In
Prism, the instance's Minecraft and Fabric Loader become the chosen version's, Fabric
Loader replacing a Forge or NeoForge one, the
components Prism added for the old Minecraft (Intermediary Mappings, LWJGL)
are dropped so Prism adds them again for the new one, and its Java version becomes
25.
`INSTALLER_REFERENCE.md` gives the details.

Installing the mod also removes an old generated `RtxRemix-LabPBR` pack
identified by its metadata and texture inventory, leaving other packs alone.
In an existing `options.txt`, it changes only `resourcePacks`: vanilla first,
then user packs in their existing order, without the retired baseline entry or
a leftover `fabric` entry. Missing options files are not created for that.

With RTX Remix Materials ticked, an installed copy,
`resourcepacks\RTX-Remix-Materials-<version>.zip`, is replaced with the
archive's, and its `resourcePacks` entry is renamed in place, so it stays on or
off as you left it. A new pack is turned on just above vanilla, below your own
packs. That is the one case where the installer creates a missing
`options.txt`, holding only the chosen Minecraft's data version and the pack
list. Keep the pack ticked when you move an install to 26.4.1: the pack an
earlier release installed was made for 26.3 alone, and 26.4 and 26.4.1 turn
it off, while this archive's pack is made for both versions. The installer
warns when it leaves such a pack in place. Where 26.4 or 26.4.1 has saved
the options while such a pack was off, as when the Microsoft launcher's game
folder is shared with them, the installer turns this archive's pack on again
in its place: Minecraft turns such a pack off without a trace in
`options.txt`, so once a newer Minecraft has saved that file, the installer
cannot tell a pack you turned off from one the game turned off. Turn it off
again in Options, Resource Packs if you had. A pack you turned off in a
Minecraft that accepts it stays off as long as no newer Minecraft has saved
the options.

The installer never replaces or changes `saves\NVIDIA RTX Demo`, since it may
hold your progress. For a fresh copy of the showcase world, rename or delete
that folder and run the installer again with the world ticked.

The runtime under `remix-sdk\` and the baseline `rtx.conf` belong to the mod
and are replaced on the first launch after an upgrade, so edits to either do
not survive it. A missing `remix-sdk\` or `remix-sdk\d3d9.dll` triggers full
re-extraction on the next launch, even with a matching version marker.
A missing `rtx.conf` is also restored on the next launch.

The lighting profiles under `rtx-remix\mods\minecraft-logic\` belong to you.
An upgrade adds profiles you do not have and updates a profile you never
changed to the new default, but never writes over one you edited, so tuning
survives. To take the shipped version of an edited profile, delete that file
and relaunch. Missing shipped files are restored even when
`.rtx-remix-version` matches. Deleting the marker forces full re-extraction of
the runtime and `rtx.conf`, but still never overwrites edited profiles.

## Uninstall

Run `install.bat`, press Enter at the version question, and choose
**Uninstall**. It removes the mod files, for whichever of the two Minecraft
versions they were installed, and then
offers to remove the Java, the Prism portable, and the Prism instance it
installed for you, listing only the ones that are actually on disk.

Everything is under the game folder, which is:

- Prism, when the installer downloaded a portable copy:
  `%LOCALAPPDATA%\RtxRemixMinecraft\PrismLauncher\instances\NVIDIA RTX Remix for Minecraft\.minecraft\`
- Prism, when you already had it: the same
  `instances\NVIDIA RTX Remix for Minecraft\.minecraft\` path under your own
  Prism data folder, usually `%APPDATA%\PrismLauncher\`, or the folder of a
  portable copy
- Microsoft launcher: `%APPDATA%\.minecraft\`

The automated uninstall removes these:

- `mods\rtx-remix-renderer-*.jar`
- `mods\fabric-api-*.jar`, all of them in a Prism instance, and only the
  versions this release pins, `fabric-api-0.165.0+26.3.jar` and
  `fabric-api-0.169.5+26.4.1.jar`, in the Microsoft launcher's shared `mods\`
  folder
- `remix-sdk\`
- `rtx.conf`
- `.rtx-remix-version`
- the legacy `textures\water_normals_flipbook.dds`, if an earlier release left
  it behind, and `textures\overcast_thunderstorm_bc6u.dds`
- `resourcepacks\RTX-Remix-Materials-<version>.zip`, RTX Remix Materials, and
  its entry in the `resourcePacks:` line of `options.txt`
- `resourcepacks\RtxRemix-LabPBR\`, if left by an earlier version

Basic uninstall leaves these behind, because they are yours or they are part
of a world. Delete them by hand if you want the folder clean:

- `saves\NVIDIA RTX Demo\`, the showcase world, which may hold your progress.
  The uninstall says where it is
- `rtx-remix\`, which holds the lighting profiles and anything you edited
- `config\rtxremix.json`, the settings you changed in the mod's settings screen
- `camera-paths\`, your camera recordings
- `benchmark\`, results from `/rtx benchmark`
- `remix-sdk.old-*\`, a previous runtime that was still locked when it was
  replaced. The mod deletes these itself on a later launch
- `saves\<world>\rtx-remix\` and `saves\<world>\data\rtx-remix-renderer\zones.dat`,
  which are lighting content belonging to that world. A world saved by an
  earlier release may also hold `data\rtx_remix_zones.dat`, which the mod
  imports once and leaves in place

The optional Prism instance or portable cleanup deletes everything inside
those directories, including worlds and the files listed above.

If an earlier installer enabled `RtxRemix-LabPBR` in Prism, remove its entry
from the `resourcePacks:` line in `options.txt`, or delete the whole instance
if you are wiping it anyway.

## Troubleshooting The Installer

| Symptom | What to do |
|---|---|
| The installer says it is running as another account, not as the one signed in to this desktop | It was started with another account's rights, such as an administrator's through Run as administrator, and would install into that account's folders. Close that window and start `install.bat` by double-clicking it |
| `The installer is running as administrator and cannot tell which account is signed in to this desktop.` | Start `install.bat` by double-clicking it. If Windows starts every program as administrator, run the `runas /trustlevel:0x20000` command the installer prints, in Command Prompt |
| `More than one component JAR is in` the `components` folder, and Install is greyed out (a run started with `-Mode` says `More than one mod JAR is in` the `components\fabric` folder instead) | A newer download was extracted over an older one, so the folder holds two components for one Minecraft version. Extract the download into an empty folder and run `install.bat` from there |
| The installer does not ask for the Minecraft version, or offers one version only | The folder holds one version's component. Download the release's installer bundle again and extract all of it into an empty folder |
| `Move this install back to Minecraft 26.3?` | The install is for Minecraft 26.4 or 26.4.1 and you chose 26.3. The worlds the installer lists were saved by a newer Minecraft, and 26.3 cannot safely open them. Answer No to keep the install where it is, or Yes to move it: the worlds stay in `saves\` untouched either way. See Minecraft 26.3 Or 26.4 |
| `Move this install back to Minecraft 26.4?` | The install is on Minecraft 26.4.1, and a mod in `mods\`, such as Distant Horizons 3.4.1, starts only on 26.4. The worlds the installer lists were saved by 26.4.1 or a newer Minecraft, and 26.4 cannot safely open them. Answer Yes to move the install back to 26.4 for that mod, or No to keep it on 26.4.1, where Fabric Loader does not start with that mod: the worlds stay in `saves\` untouched either way, and the rest of the run goes on |
| Minecraft 26.4.1 does not start, and Fabric Loader names Distant Horizons | Distant Horizons 3.4.1 starts only on Minecraft 26.4. With it in `mods\`, run `install.bat` again: the installer sets the install up for 26.4, and moves one on 26.4.1 back to it, asking first where 26.4.1 has saved worlds there. It sees only the mods in `mods\` when it runs. If you answered No, or ran it unattended beside such worlds, remove Distant Horizons from `mods\` to play on 26.4.1 |
| `Fabric Loader will not start Minecraft` ... `with it while it stays in` | A mod in that `mods\` folder names only other Minecraft releases than the one the installer set up, and the game does not start while it is there. Remove it, or replace it with its build for that Minecraft |
| `Installing for Minecraft 26.4, not 26.4.1`, `Keeping this install on Minecraft 26.4`, or `Moving this install back to Minecraft 26.4` | A mod in `mods\` starts only on 26.4, so the install is set up for 26.4, stays on it, or goes back to it, rather than run 26.4.1. The mod for 26.4 runs on 26.4 too. Run the installer again once those mods have a build for 26.4.1 that you want to use: Distant Horizons 3.5.0 starts on 26.4.1, but this release does not path trace it yet |
| `so the game turns it off`, about an installed RTX Remix Materials pack | The pack was installed by an earlier release, for one Minecraft version alone. Run the installer again with RTX Remix Materials ticked, or with `-ArtPack Install`, to replace it with this archive's, which it turns on again where a newer Minecraft has saved the options since the old one was turned off, whether the game or you turned it off |
| `this download's pack is not made for Minecraft` | The archive's RTX Remix Materials pack does not declare the chosen version's resource pack format, so the game would turn it off. The mod is installed without the pack. Download the release's installer bundle again; if the message stays, report it |
| Windows SmartScreen warns about the Prism Launcher download | Prism Launcher is open-source and is not signed by Microsoft. Choose More info, then Run anyway. You can also install it yourself from <https://prismlauncher.org>, start it once, then re-run `install.bat`, which detects it |
| The installer does not find your Prism Launcher, such as a portable copy | At the launcher question, choose Use a Prism I already have and enter the folder holding `prismlauncher.exe`. Later runs remember that Prism. A headless run takes `-PrismDataDir` instead |
| The Prism download fails | Check the firewall and retry. The installer asks GitHub for the newest Prism release, and a shared network address can hit GitHub's anonymous rate limit. If GitHub reports a rate limit, wait before retrying |
| `This release supports Windows x64 only.` | This computer runs Windows on ARM (ARM64), and this release carries no runtime for it. Nothing was installed or changed |
| `Download failed after 3 attempts from` followed by an Adoptium URL and the error details | The Adoptium API at `api.adoptium.net` has to be reachable. Check the firewall and re-run |
| `Failed to extract JDK 25 archive:` followed by the error details | Check free disk space and the permissions on your temporary folder, then re-run the installer to download and extract a fresh archive |
| The Fabric API download fails | `maven.fabricmc.net` has to be reachable. Check the firewall and re-run |
| The installer refuses to choose a launcher | Both Prism and the Microsoft launcher are installed and the run was headless. Pass `-Launcher Prism` or `-Launcher Microsoft` |
| An unattended run says that `-MinecraftVersion` is required | Pass one of the versions the bundle carries: `-MinecraftVersion 26.3` or `-MinecraftVersion 26.4`, which installs 26.4.1 and may also be written `26.4.1`. Name the version the install is for unless you mean to move it |
| `Install RTX Remix Renderer first` | RTX Remix Renderer was unticked, and the launcher has no RTX Remix game folder for the pack and the world to go into. Run the installer again with the mod ticked |
| The RTX Remix Materials step says `Could not place` or `Could not remove the older` | Minecraft holds its resource packs open while it runs. Close it and run the installer again |
| `Could not unpack the RTX Remix Showcase World` | Nothing of the world was left in `saves\`. Check the free space on that drive, or download the installer bundle again if the zip is damaged |
| `Could not move the RTX Remix Showcase World` | Windows or antivirus software was still scanning the unpacked files. Nothing of the world was left in `saves\`. Run the installer again |
| An unattended run says that `-ModLoader` is required | Pass the loader explicitly: `-ModLoader Fabric` |

Problems inside the game rather than inside the installer, such as a black
screen or a flat-looking world, are covered by the player guide at
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/blob/main/docs/PLAYING.md#troubleshooting>.
One case worth checking first: with other mods installed, a crash,
a black screen, or wrong rendering is most often a conflict with a mod that
changes rendering or chunk loading. Remove the other mods and try again, and
say which mod was involved in your report.

## Reporting A Bug

Open an issue at <https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/issues>
for anything about the mod: what
is in the world and how it looks, the settings screen, `/rtx` commands and
keys, lighting profiles, the installer, and crashes. Denoiser, DLSS, or
frame-generation artifacts, Remix's own menus (Left Alt+X and RTX Remix Graphics
Settings), and anything that also happens in another RTX Remix game belong to
the runtime. Report those at
<https://github.com/NVIDIAGameWorks/rtx-remix/issues/new?template=runtime_bug_report.yml>,
say you are playing RTX Remix for Minecraft, and give the `DXVK_Remix:` line
from the top of `rtx-remix\logs\remix-dxvk.log` as the version. If you are not
sure which it is, report it on this project and it will be moved.

Rendering problems are hard to act on without specifics, so include all of
the following:

1. The mod's build: the `RTX Remix Renderer v<version> initializing` line near
   the top of `logs\latest.log`. The installed file name no longer carries it.
2. Which launcher you used, Prism or Microsoft, and which Minecraft version
   you play, 26.3, 26.4, or 26.4.1, as the title screen shows it in its bottom
   left corner.
3. Your GPU and driver version, from the NVIDIA app or `nvidia-smi`.
4. Whether a laptop display is driven by the built-in graphics chip, from
   Windows Settings, Display, Graphics.
5. Your Windows architecture. Run `systeminfo | findstr "System Type"`, which
   reports `x64-based PC` or `ARM64-based PC`.
6. Which resource packs are on, from Options, Resource Packs.
7. The output of `/rtx status`.
8. `logs\latest.log` and `rtx-remix\logs\remix-dxvk.log` from the game
   folder, attached rather than pasted.
9. For a crash, a zip of whatever the game folder has of `crash-reports\`,
   `crash\crash_report_*.txt`, and `hs_err_pid*.log`. Leave out the `.dmp`
   files in `crash\`. Those from version 0.1.2 and earlier can contain your
   Minecraft sign-in token, and so can full-detail dumps, which are opt-in for
   testing.
10. A screenshot of the problem. `F2` saves one to the `screenshots\` folder.
11. For a visual bug, a matching pair: take the shot, type `/rtx off`, take a
    second shot from the same spot, then `/rtx on`.

The full guides, covering the settings screen, the commands, camera paths, and
how to give a map its own lighting, live with the project's source at
<https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1>.

## License

The mod is licensed under the Apache License, Version 2.0; see `LICENSE` and
`NOTICE`. The mod JAR also carries the RTX Remix runtime, whose third-party and
NVIDIA components are listed, with their license terms, in
`THIRD_PARTY_NOTICES.md`.

NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR
MICROSOFT. Minecraft is a trademark of Mojang Synergies AB.

NVIDIA, GeForce, and RTX are trademarks and/or registered trademarks of NVIDIA
Corporation in the U.S. and other countries.
