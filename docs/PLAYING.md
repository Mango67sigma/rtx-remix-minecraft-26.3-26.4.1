# Playing

This guide takes you from a downloaded archive to a path-traced world. It is
written for players. You do not need development tools, and you do not need to
install Java, Fabric, or the RTX Remix runtime yourself.

## What You Need

- Windows 10 or 11 on x64. This port carries no runtime for Windows on ARM,
  and its installer stops there before changing anything.
- Minecraft Java Edition 26.3, 26.4, or 26.4.1, on a Microsoft account that
  owns the game. The installer sets up the one you choose, 26.3 or 26.4.1;
  see [Which Minecraft Version](#which-minecraft-version).
- A GeForce RTX 30-series or newer GPU with NVIDIA driver 616.92 or newer.
- About 5 GB of free disk space while installing, for the downloaded archive,
  the game, Java, and the unpacked runtime. About 3 GB stays in use afterwards.
- An internet connection while the installer runs.
- 16 GB of system memory is recommended.

Java 25, Fabric Loader, Fabric API, and the RTX Remix runtime are installed
for you.

## Before You Start

This is a beta. The mod began as a technology showcase and was tuned against
one showcase world, built for this project by
[BlockWorks](https://www.blockworks.uk/), so the places that world visits are
where it looks and runs best. It ships with
[known issues](https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/issues),
and there are bugs yet to be found. Two things to know before a long session:

- **Other mods.** It has had limited testing alongside other mods, and mods
  that change rendering or chunk loading are likely to conflict with it.
  Distant Horizons is supported experimentally, 3.3.4 on Minecraft 26.3 and
  3.4.1 on Minecraft 26.4: install it like any Fabric mod and its distant
  terrain is path traced beyond your render distance, up to a sixteenth of the
  graphics card's memory, nearest first. Those are the only versions this
  release path traces. Distant Horizons 3.5.0, released on 2026-12-24, has
  builds for 26.3 and for 26.4 and 26.4.1, but with it installed and path
  tracing on no distant terrain shows, the clouds are gone, and Distant
  Horizons still takes its share of each frame: keep 3.3.4 on 26.3 or 3.4.1
  on 26.4 until a release of this mod path traces 3.5.0. Distant Horizons
  3.4.1 for 26.4 starts only on Minecraft 26.4. To use it with the
  installer, put its JAR in the install's `mods\` folder, in place of
  Distant Horizons 3.3.4 if the install is on 26.3, and run `install.bat`
  again, choosing Minecraft 26.4.1. The installer sets up 26.4.1, unless that
  folder holds such a mod: it then keeps an install already on 26.4 there,
  moves one from 26.3 to 26.4 or back from 26.4.1, or sets a new one up for
  26.4, and says so, and a later run moves it on once `mods\` holds only
  mods that start on 26.4.1. The installer goes by the Minecraft a mod starts
  on, not by whether this mod path traces it: with Distant Horizons 3.5.0 for
  26.4.1 in `mods\` it sets up 26.4.1 and says nothing. With 3.3.4 still in
  `mods\` beside 3.4.1, no Minecraft starts both, so the installer warns and
  sets up 26.4.1. A move back leaves the worlds
  26.4.1 has saved, which 26.4 cannot safely open: where there are any, the
  installer names them and asks first, and No keeps the install on 26.4.1. In a
  Fabric instance of your own on 26.4, add the mod by hand, as
  [Installing Without The Installer](#installing-without-the-installer)
  describes. On 26.4 it builds its distant terrain from whole blocks while
  path tracing is on, as 3.3.4 does. While path tracing is on, its settings show
  LOD shading and transparency as set by RTX Remix; turning path tracing off
  gives them back. It needs more
  memory than the mod alone: give the game a 6 GB heap in place of the 2 GB
  the installer sets, or its terrain generation stalls the game in garbage
  collection. In Prism, raise the maximum in the Memory group of the
  instance's Java settings to 6144 MiB; Prism refuses to launch with `-Xmx` in
  the JVM arguments. In the Microsoft launcher, change `-Xmx2G` to `-Xmx6G` in
  the profile's JVM arguments. With Entity Culling installed, 1.11.3 on 26.3
  or 1.12.3 on 26.4 and 26.4.1, what it hides from view
  still casts shadows and shows in reflections, held in the pose it was last seen
  in; a hidden Copper Beacon keeps only its light and its mount. When the
  installer moves an install between versions, it leaves Entity Culling in
  `mods\` and does not warn about it, so replace it with the other version's
  build yourself.
- **Scope.** It targets Minecraft 26.3, 26.4, and 26.4.1 only. Blocks, mobs,
  dimensions, and situations the showcase never reaches have had less care,
  and some will look wrong or run slowly.

When something breaks, [report it](#reporting-a-bug); that is how it gets
fixed.

## Download

Download the installer bundle,
`rtx-remix-renderer-mc26.3-mc26.4.1-<version>-installer.zip`, where
`<version>` is the mod version followed by a build timestamp and short commit
hash, from the
[Releases page](https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/releases/latest)
and extract it. It holds the mod for both Minecraft versions, the RTX Remix
Materials texture pack, the RTX Remix Showcase World, and the installer that
sets them up. The release also lists the mod, one file for each Minecraft
version, the pack, and the world as separate files, for
[installing without the installer](#installing-without-the-installer).

## Which Minecraft Version

The mod runs on Minecraft 26.3 and on Minecraft 26.4, including its hotfix
26.4.1, and the installer asks which to set up: **Minecraft 26.3** or
**Minecraft 26.4.1**. Take the version your worlds, your other mods, and the
servers you play on are made for: a mod made for one Minecraft version does
not load in the other, and a server takes players on its own version only.

A world that Minecraft 26.4 or 26.4.1 has opened cannot be opened by 26.3
again: 26.4 upgrades a world the first time it opens it, the showcase world
included. With no reason to pick, take 26.3, where the installer's cursor
starts; you can move the install to 26.4.1 later and lose nothing, while the
way back leaves the worlds 26.4.1 has saved behind. The installer moves an
install between the versions in place, keeping your settings and worlds, and
before a move back to 26.3 it names the worlds a newer Minecraft has saved and
asks whether to go on. An install made for 26.4 goes on to 26.4.1 at its next
upgrade without a question, unless a mod in its `mods\` folder starts only on
26.4, such as Distant Horizons 3.4.1: the installer then keeps it on 26.4, or
moves an install on 26.4.1 back to 26.4, asking first in the same way where
26.4.1 has saved worlds, and says so.
[packaging/INSTALL.md](../packaging/INSTALL.md#minecraft-263-or-264) has the
details.

## Which Launcher

The installer asks which Minecraft launcher to use, unless it finds Prism and
no Microsoft launcher, when it uses Prism without asking. Both work. The
difference is where the game lives.

**Prism Launcher** is a free launcher built for modded Minecraft. The installer
uses your existing Prism, or downloads its own portable copy if you have none,
and creates a separate instance for the mod, so your existing game, worlds, and
settings are untouched. Worlds you create in that instance are separate from
the worlds in your normal launcher. If the installer does not find your Prism,
such as a portable copy, choose **Use a Prism I already have** and enter the
folder holding `prismlauncher.exe`; later runs remember it.

**The Microsoft launcher** is the official launcher you already use. The
installer adds a profile to it, and the mod shares the same game folder and the
same worlds as your normal play.

Prism is the recommended choice. Either way, you sign in with the same
Microsoft account.

## Install

1. Extract the whole archive to a folder. Running the installer from inside the
   zip file does not work.
2. Double-click `install.bat`. Do not right-click and run it as administrator.
   The installer writes to your own user folders, so it refuses to run as
   administrator under another account.
3. The installer first asks which Minecraft version to set up, as
   [Which Minecraft Version](#which-minecraft-version) describes. The cursor
   starts on the version RTX Remix is already installed for, or on Minecraft
   26.3. It then opens a menu and preselects the right action for what is
   already on your machine: Install, Upgrade, or Repair. Press Enter to accept
   it. Answer the launcher question described above. Fabric is the only mod
   loader this port offers, so the installer does not ask for one. Upgrade and
   Repair keep the launcher that already has the mod and do not ask; to use the
   other launcher, choose Install instead.
4. Keep all three items ticked in the list that follows: RTX Remix Renderer,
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
5. Open the launcher. A Prism the installer downloaded has no Start menu
   entry: run `prismlauncher.exe` in
   `%LOCALAPPDATA%\RtxRemixMinecraft\PrismLauncher\`, the path the installer
   prints when it finishes. Sign in to your Microsoft account if you have not
   already. In Prism this is Accounts, then Manage Accounts, then Add
   Microsoft.
6. Start the game. In Prism, select the **NVIDIA RTX Remix for Minecraft**
   instance and press Launch. In the Microsoft launcher, select the **NVIDIA
   RTX Remix for Minecraft** profile and press Play.
7. Open Singleplayer and choose **NVIDIA RTX Demo**, the showcase world. It
   was saved in Minecraft 1.21.1, so the first time, Minecraft upgrades it:
   choose **Create Backup and Load** to keep a copy of the original, or
   **I Know What I'm Doing!** to skip the copy, then **Yes** to join it.

### Installing Without The Installer

If you already run a Fabric instance for Minecraft 26.3, 26.4, or 26.4.1 in a
launcher of your choice, you can install by hand from the release's standalone
files on the
[Releases page](https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/releases/latest).
The installer bundle's internal component JARs are not directly installable;
use the installer when downloading that bundle. The instance needs Java 25,
Fabric Loader 0.20.1 or newer, and Fabric API 0.165.0+26.3 or newer on
Minecraft 26.3, or 0.169.4+26.4 or newer on 26.4 and 26.4.1.

1. Copy the mod's self-contained JAR for the instance's Minecraft version from
   the release into the instance's `mods\` folder:
   `rtx-remix-renderer-<mod-version>-mc26.3-fabric.jar` for 26.3, or
   `rtx-remix-renderer-<mod-version>-mc26.4.1-fabric.jar`, which runs on 26.4
   and 26.4.1 alike. `<mod-version>` is the release's version alone, such as
   0.1.6, without a build stamp. It carries the x64 native runtime plus the
   runtime textures and unpacks them into the game folder on first launch.
2. Copy RTX Remix Materials, `RTX-Remix-Materials-<version>.zip`, into the
   instance's `resourcepacks\` folder without extracting it, start the game,
   and turn it on in Options, Resource Packs.
3. Extract RTX Remix Showcase World, `RTX-Remix-Showcase-World-<version>.zip`,
   into the instance's `saves\` folder, so that `saves\` holds the
   `NVIDIA RTX Demo` folder.
4. Optionally give the instance the JVM arguments the installer would set:
   a 2 GB heap with G1GC, listed as `RECOMMENDED_JVM_ARGS` in
   [`packaging/installer.ps1`](../packaging/installer.ps1). In Prism, set the
   heap as the maximum in the Memory group of the instance's Java settings,
   2048 MiB, and put only the other arguments in the JVM arguments, because
   Prism refuses to launch with `-Xmx` there.

Upgrade, Repair, and Uninstall do not know about a manual install. To update,
replace the JAR and the pack, the pack even when its file name has not
changed: the name carries the pack's own version, and a release can change
which Minecraft versions the pack declares. A copy an earlier release shipped
may declare 26.3's resource pack format alone, which 26.4 and 26.4.1 turn
off. To remove the mod, delete the JAR and the files it unpacked, which
[packaging/INSTALL.md](../packaging/INSTALL.md#uninstall) lists.

## First Launch

The first launch of a new version is slower than usual. The mod unpacks the
runtime into the game folder before the game window appears, which can look
like the game has frozen, especially on a hard drive. It happens once per
version.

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
enabled. For a direct comparison, press `F8` to toggle path tracing, or type
`/rtx off`, look around, then `/rtx on`.

## Settings

The mod's own settings screen is in **Options**, then **RTX Remix Settings...**.
Its pages cover distance and framerate, sky and clouds, lighting, and
materials. The renderer's quality tier lives in Remix's own Graphics Settings
menu, which the **RTX Remix Graphics Settings** button on that screen opens.
See [Settings](SETTINGS.md) for how personal changes and map lighting fit
together.

**Left Alt+X** opens something different: the RTX Remix runtime's own developer
menu, aimed at people tuning the renderer itself. Anything you change there is
saved by Remix and overrides the mod's settings until you undo it. The
**RTX Remix Graphics Settings** button opens the runtime's simpler menu the
same way. While either is open the game receives no keyboard or mouse input,
Escape included; close the menu with its own close button, or press Left Alt+X
again, to carry on playing. The runtime's First Use Guide opens at each launch
until you choose **Never Show This Again** in it. It holds input the same way,
so the title screen ignores clicks until you close the guide or press Left Alt+X.

## Multiplayer

Path tracing runs entirely on your own machine, and the `/rtx` commands and
keys change only what you see. The Copper Beacon is a real block, though: to
place one on a server, the server needs the mod installed as well. On a server:

- Zones you define with `/rtx zone` apply to your own client for that session
  only. In single-player they are saved into the world.
- The chunk pacing that keeps single-player frames steady while the world loads
  applies only to single-player, so frame times on a server can be less even.
- Multiplayer has had less testing than single-player.

## Crash Reports And Privacy

The mod itself collects no data. The RTX Remix runtime it carries can send
diagnostic data to NVIDIA, and its First Use Guide asks about it with two
checkboxes, both on by default:

- **Basic session and system information**, collected each time RTX Remix
  launches: the mod's name, version, and build, the Minecraft version and mod
  loader, the Remix version, your GPU model and driver, the Windows version,
  the amount of memory, and session configuration flags. The name is this
  port's, `rtx-remix-minecraft-26.3`, on either Minecraft version, so that
  NVIDIA can tell its reports from those of its own mod.
- **Technical crash information**, sent when RTX Remix crashes: the same system
  information plus the crash type and the GPU's diagnostic state. A crash report
  carries a memory snapshot of the crashed process and the runtime's
  `remix-dxvk.log`.

Closing the guide keeps the boxes as they are, so uncheck either one there to
turn it off. You can change both at any time in the Permissions tab of the
**RTX Remix Graphics Settings** menu.

Crash data waits under `rtx-remix\logs\.sentry-native\` in the game folder
until it is sent, and is deleted after a successful upload. With technical crash
information unchecked, RTX Remix still records a crash there but sends nothing:
the next launch asks whether to send that report, and deletes it if you decline.
NVIDIA uses the data
to find and fix problems and to decide what to work on, under the
[NVIDIA Privacy Policy](https://www.nvidia.com/en-us/about-nvidia/privacy-policy/).
The runtime's
[crash reporting documentation](https://github.com/NVIDIAGameWorks/dxvk-remix/blob/main/documentation/SentryCrashReporting.md)
has the details.

## Troubleshooting

| Symptom | What to do |
|---|---|
| The scene is dark, flat, or half-built on first entering a world | Wait for shader compilation to settle before judging the picture. |
| The first launch looks frozen before the window appears | The runtime may be unpacking after an install, update, or runtime restore. Hard drives take longer than SSDs. |
| Blocks look flat or plastic, like paper cutouts | Check that RTX Remix Materials is on in Options, Resource Packs; run `install.bat` again with it ticked to add it. Then disable other resource packs to check whether one overrides its textures or sidecars. |
| The game closes during startup, and `latest.log` says `NVIDIA driver is below the minimum supported by RTX Remix; closing Minecraft` | Update your NVIDIA driver from the NVIDIA app or <https://www.nvidia.com/en-us/drivers/>, then relaunch. The mod closes Minecraft when the driver is too old for the runtime. |
| `/rtx status` reports `Renderer Initialized: false` | Look for `Failed to initialize RTX Remix renderer` in `logs\latest.log` and read the error that follows. If it names a conf file, check that file; an existing file that fails to load is not automatically replaced. Include the logs when reporting the failure. |
| The game looks like ordinary Minecraft, and `latest.log` says `RTX Remix needs the OpenGL graphics backend, but Minecraft is running on Vulkan` | The game started on Vulkan. The mod picks OpenGL by itself unless the launcher profile adds `--graphicsBackend` to the game arguments; remove that argument and relaunch. If there is none, OpenGL failed to start; report it with the log. The line `RTX Remix needs the OpenGL graphics backend; forcing it` is normal: the mod logs it whenever the launcher names no graphics backend. |
| On a laptop: the game runs but looks like ordinary Minecraft, or is extremely slow | The display is being driven by the built-in graphics chip. In Windows Settings, Display, Graphics, add `javaw.exe` and set it to High performance, then relaunch. |
| Windows SmartScreen warns about the Prism Launcher download | Prism Launcher is open-source and is not signed by Microsoft. Choose More info, then Run anyway. You can also install it yourself from <https://prismlauncher.org>, start Prism once, then re-run `install.bat`, which detects it. |
| The installer does not find your Prism Launcher, such as a portable copy | At the launcher question, choose Use a Prism I already have and enter the folder holding `prismlauncher.exe`. Later runs remember that Prism. |
| Very choppy at a high render distance | Lower Minecraft's render distance, or pick a lower tier in Options, RTX Remix Settings, RTX Remix Graphics Settings. |
| The game will not start at all | Launch the **NVIDIA RTX Remix for Minecraft** profile rather than a plain Minecraft one, and confirm the launcher is set to Java 25. |
| A crash, a black screen, or wrong rendering with other mods installed | Remove the other mods and try again. Mods that change rendering or chunk loading are the likely conflict. If one mod turns out to be the cause, say which in your report. |
| Fabric Loader will not start Minecraft and says that a mod, such as Entity Culling, needs another Minecraft version | That mod's build in `mods\` is for another Minecraft version, such as the one the install was on before you moved it: the installer leaves the mods you added as they are. Replace it with its build for this version, such as Entity Culling 1.11.3 on 26.3 or 1.12.3 on 26.4 and 26.4.1, or remove it. |
| Distant terrain and the clouds are missing with Distant Horizons installed | The installed Distant Horizons is not a version this release path traces, 3.3.4 on Minecraft 26.3 and 3.4.1 on 26.4, and `latest.log` says `Distant Horizons <version> found, but this build supports <version> only`. Distant Horizons 3.5.0 is such a version. Install the supported one, or turn path tracing off to see Distant Horizons draw its own terrain. |
| Fabric Loader will not start Minecraft 26.4.1 and names Distant Horizons | Distant Horizons 3.4.1 for 26.4 starts only on Minecraft 26.4, and this release path traces no newer Distant Horizons yet. With it in the install's `mods\` folder, run `install.bat` again: the installer moves the install back to 26.4, which the mod runs on too, and asks first where 26.4.1 has saved worlds there, which 26.4 cannot safely open. If you keep the install on 26.4.1, remove Distant Horizons from `mods\`. |
| Minecraft 26.3 warns that a world was saved by a newer version | Minecraft 26.4 or 26.4.1 has opened that world, and 26.3 cannot safely open it again. Do not open it in 26.3; move the install back to 26.4.1 with the installer to play it. |
| Minecraft 26.4 warns that a world was saved by a newer version | Minecraft 26.4.1 has opened that world, and 26.4 cannot safely open it. That happens where a mod that starts only on 26.4, such as Distant Horizons 3.4.1, keeps the install on 26.4 beside worlds 26.4.1 has saved, such as those of a vanilla 26.4.1 in the Microsoft launcher's shared game folder; the installer names them when it sets the install up. Do not open it in 26.4. To play it, move the install on to 26.4.1: take that mod out of `mods\`, or replace it with a build for 26.4.1, and run `install.bat` again. Distant Horizons 3.5.0 has such a build, but this release does not path trace it yet. |

If none of that helps, the log is the next thing to look at. It is at
`logs\latest.log` inside the game folder:

- Prism, when the installer downloaded a portable copy:
  `%LOCALAPPDATA%\RtxRemixMinecraft\PrismLauncher\instances\NVIDIA RTX Remix for Minecraft\.minecraft\logs\latest.log`
- Prism, when you already had it: under your own Prism data folder, usually
  `%APPDATA%\PrismLauncher\instances\NVIDIA RTX Remix for Minecraft\.minecraft\logs\latest.log`,
  or the same path under the folder of a portable copy
- Microsoft launcher: `%APPDATA%\.minecraft\logs\latest.log`

Paste either path into the File Explorer address bar to open the folder.

## Reporting a Bug

Open an issue on the project's
[issue tracker](https://github.com/Mango67sigma/rtx-remix-minecraft-26.3-26.4.1/issues)
for anything about the mod: what
is in the world and how it looks, the settings screen, `/rtx` commands and
keys, lighting profiles, the installer, and crashes. Denoiser, DLSS, or
frame-generation artifacts, Remix's own menus (Left Alt+X and RTX Remix Graphics
Settings), and anything that also happens in another RTX Remix game belong to
the runtime. Report those on the
[RTX Remix tracker](https://github.com/NVIDIAGameWorks/rtx-remix/issues/new?template=runtime_bug_report.yml),
say you are playing RTX Remix for Minecraft, and give the `DXVK_Remix:` line
from the top of `rtx-remix\logs\remix-dxvk.log` as the version. If you are not
sure which it is, report it here and it will be moved.

Rendering problems are hard to act on without specifics, so include all of the
following:

| What to include | Where to find it |
|---|---|
| The mod's build | The `RTX Remix Renderer v<version> initializing` line near the top of `latest.log`; the version ends in a build stamp, which identifies the exact build. The installer names the mod `rtx-remix-renderer-fabric.jar`, so the file name alone does not; a JAR installed by hand keeps the release's name, which gives only the mod version, Minecraft version and loader, so the `latest.log` line is the only way to identify the build. |
| Which launcher you used | Prism or Microsoft. |
| Your Minecraft version | 26.3, 26.4, or 26.4.1, as the title screen shows it in its bottom left corner. |
| Your GPU and driver version | The NVIDIA app, or `nvidia-smi` in a Command Prompt. |
| Whether a laptop display is driven by the built-in graphics chip | Windows Settings, Display, Graphics. |
| Your Windows architecture | Run `systeminfo \| findstr "System Type"`. It reports `x64-based PC` or `ARM64-based PC`. |
| Which resource packs are on | Options, Resource Packs. Material bugs depend on this. |
| The output of `/rtx status` | Type it in chat and copy the lines. |
| `latest.log` and `remix-dxvk.log` | `latest.log` is at the paths above, and `remix-dxvk.log` is in `rtx-remix\logs\` in the same game folder. Attach the files rather than pasting part of them. |
| For a crash, the crash files | Copy `rtx-remix\logs\remix-dxvk.log` before you start the game again, because the next launch replaces it. Its `Sentry session id` line finds the report RTX Remix sent, if crash reporting is on. Then zip whatever the game folder has of `crash-reports\`, `hs_err_pid*.log`, and `crash\crash_report_*.txt`, and attach the zip with the logs. Leave out the `.dmp` files in `crash\`. Those from version 0.1.2 and earlier can contain your Minecraft sign-in token, and so can full-detail dumps, which are opt-in for testing. |
| A screenshot of the problem | F2 saves one to the `screenshots\` folder. |
| For a visual bug, a matching pair | Take the shot, type `/rtx off`, take a second shot from the same spot, then `/rtx on`. The pair shows what changed. |

## Updating

Download the new installer bundle, extract it, and run `install.bat` again.
Press Enter at the version question to stay on your Minecraft version, where
the cursor starts; an install made for Minecraft 26.4 is brought up to 26.4.1
unless a mod in its `mods\` folder starts only on 26.4.
The installer then preselects Upgrade, which updates the launcher that already
has the mod; choose Install to use the other launcher. Your worlds, settings, and any lighting
profiles you have edited are kept, profiles you never changed take the new
release's defaults, and profiles added by the new release are placed beside
them. With RTX Remix Materials ticked, an installed copy is replaced with the
release's and stays on or off as you left it, unless an earlier release made
it for 26.3 alone and a newer Minecraft, which turns such a pack off, has
saved the options since it was off: the installer then turns the release's
on again. Minecraft leaves no trace of the packs it turns off, so the
installer cannot tell that from a pack you turned off yourself; turn it off
again in Options, Resource Packs if you had. The showcase world is never
replaced, since it may hold your progress: for a fresh copy, rename or delete
`saves\NVIDIA RTX Demo` and run the installer again with the world ticked.
To restore a shipped profile's default, delete that profile file and relaunch.
Missing shipped files under `rtx-remix\` and a missing `rtx.conf` return on
the next launch even when `.rtx-remix-version` matches. Edited profiles are
never overwritten. Deleting `remix-sdk\` or its
`d3d9.dll` also triggers recovery on the next launch. Deleting
`.rtx-remix-version` forces full re-extraction of the runtime and `rtx.conf`,
but still preserves existing profiles.

## Uninstalling

Run `install.bat` and choose Uninstall. It removes the mod files, such as the
mod, Fabric API, the runtime, RTX Remix Materials, and `rtx.conf`. It then
offers to remove the Java, the Prism portable, and the Prism instance it
installed for you. Basic uninstall leaves your worlds alone, the showcase
world included, along with any lighting profiles you authored under
`rtx-remix\`. The optional Prism instance or portable cleanup deletes
everything inside those directories, including worlds and authored profiles.
The full manual file list is in
[packaging/INSTALL.md](../packaging/INSTALL.md).

## Going Further

| You want to | Read |
|---|---|
| Configure the renderer | [Settings](SETTINGS.md) |
| Look up a command, a key, or a mod-added block | [In-Game Guide](IN_GAME_GUIDE.md) |
| Record and replay a camera flythrough | [Camera Paths](CAMERA_PATHS.md) |
| Give your own map its own lighting | [Gameplay-driven profiles](../packaging/rtx-remix/mods/minecraft-logic/README.md) |
| Make a texture pack that this renderer understands | [Resource Packs](RESOURCE_PACKS.md) |
