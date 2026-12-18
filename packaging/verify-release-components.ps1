# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

<#
.SYNOPSIS
    Checks that every Minecraft version a release carries has its pieces, built from one commit and tree.

.DESCRIPTION
    A release carries every version in builtVersions of project-state.json (the selected version alone when the
    catalog has no builtVersions): for each of those versions and each loader it declares, a self-contained JAR and a
    thin installer component. Gradle builds one version per invocation, and releaseComponents
    (gradle/release-versions.gradle) records beside each version's pieces, in the loader module's
    build/release-components.json, the commit and tracked-file state they were built from and the SHA-256 of each.

    This script fails, naming every piece that is wrong, unless each version's record is there, names the expected
    files, was made from -Commit and -TreeState, records a build version of that commit and tree (its short commit
    hash, and -dirty exactly when the tree has changes), and still matches the files beside it. With -RuntimeDirectory
    it also compares that runtime, the one an installer bundle carries, with the runtime payload (native/ and
    packaging/licenses/) of every version's self-contained JAR, and fails unless they are all the same.

.PARAMETER ProjectRoot
    The checkout whose project-state.json and build directories are read.

.PARAMETER MinecraftVersion
    The version of the Gradle invocation that assembles the release.

.PARAMETER Commit
    The commit the checkout is on.

.PARAMETER TreeState
    The state of the checkout's tracked files: clean, or the SHA-256 of their diff against the commit.

.PARAMETER RuntimeDirectory
    The runtime staged for the installer bundle, laid out as native/ and packaging/licenses/.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ProjectRoot,
    [Parameter(Mandatory = $true)][string]$MinecraftVersion,
    [Parameter(Mandatory = $true)][string]$Commit,
    [Parameter(Mandatory = $true)][string]$TreeState,
    [string]$RuntimeDirectory
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$RECORD_FILE = 'release-components.json'
$PAYLOAD_PREFIXES = @('native/', 'packaging/licenses/')

function Get-ReleaseVersionIds {
    param($State, [string]$Selected)
    $declared = @($State.versions.PSObject.Properties | ForEach-Object Name)
    if (-not $State.PSObject.Properties['builtVersions']) { return @($Selected) }
    $built = @($State.builtVersions)
    return @($declared | Where-Object { $built -ccontains $_ })
}

function Get-BuildCommand {
    param([string]$VersionId)
    return ".\gradlew.bat releaseComponents `"-PmcVersion=$VersionId`""
}

# The SHA-256 of a file. Not Get-FileHash: Windows PowerShell has it as a script function of its own
# Microsoft.PowerShell.Utility, and started from PowerShell 7, with that one's modules on the inherited module path, it
# finds it nowhere.
function Get-Sha256 {
    param([string]$Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($Path)
    try {
        return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant()
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
}

function Test-PayloadEntry {
    param([string]$Name)
    foreach ($prefix in $PAYLOAD_PREFIXES) {
        if ($Name.StartsWith($prefix, [StringComparison]::Ordinal)) { return $true }
    }
    return $false
}

# The runtime payload of a self-contained JAR: each file under native/ and packaging/licenses/ and its SHA-256.
function Get-JarPayload {
    param([string]$Path)
    $payload = @{}
    $sha = [Security.Cryptography.SHA256]::Create()
    $archive = [IO.Compression.ZipFile]::OpenRead($Path)
    try {
        foreach ($entry in $archive.Entries) {
            if ($entry.FullName.EndsWith('/') -or -not (Test-PayloadEntry $entry.FullName)) { continue }
            $stream = $entry.Open()
            try {
                $payload[$entry.FullName] = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant()
            } finally {
                $stream.Dispose()
            }
        }
    } finally {
        $archive.Dispose()
        $sha.Dispose()
    }
    return $payload
}

# The same for a runtime directory: each file under it, by its path relative to it with forward slashes.
function Get-DirectoryPayload {
    param([string]$Path)
    $root = (Resolve-Path -LiteralPath $Path).Path.TrimEnd('\') + '\'
    $payload = @{}
    foreach ($file in Get-ChildItem -LiteralPath $root -File -Recurse -Force) {
        $name = $file.FullName.Substring($root.Length).Replace('\', '/')
        $payload[$name] = Get-Sha256 $file.FullName
    }
    return $payload
}

# How two payloads differ, at most a few entries of each kind.
function Compare-Payload {
    param([hashtable]$Expected, [hashtable]$Actual)
    $missing = @($Expected.Keys | Where-Object { -not $Actual.ContainsKey($_) } | Sort-Object)
    $extra = @($Actual.Keys | Where-Object { -not $Expected.ContainsKey($_) } | Sort-Object)
    $changed = @($Expected.Keys | Where-Object { $Actual.ContainsKey($_) -and $Actual[$_] -ne $Expected[$_] } | Sort-Object)
    $differences = @()
    foreach ($kind in @(@('lacks', $missing), @('also holds', $extra), @('holds another', $changed))) {
        $names = @($kind[1])
        if ($names.Count -eq 0) { continue }
        $shown = ($names | Select-Object -First 3) -join ', '
        if ($names.Count -gt 3) { $shown += " and $($names.Count - 3) more" }
        $differences += "$($kind[0]) $shown"
    }
    return $differences
}

$stateRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
$state = Get-Content -LiteralPath (Join-Path $stateRoot 'project-state.json') -Raw -Encoding utf8 | ConvertFrom-Json
$releaseVersionIds = Get-ReleaseVersionIds -State $state -Selected $MinecraftVersion
if ($releaseVersionIds -cnotcontains $MinecraftVersion) {
    [Console]::Error.WriteLine(
        "A release carries Minecraft $($releaseVersionIds -join ', '), the versions project-state.json builds, " +
        "and is assembled by a build of one of them, not of Minecraft $MinecraftVersion.")
    exit 1
}

$modId = $state.mod.id
$modVersion = $state.mod.version
$problems = [Collections.Generic.List[string]]::new()
$staleVersions = [Collections.Generic.List[string]]::new()
$packagedJars = [Collections.Generic.List[object]]::new()

foreach ($versionId in $releaseVersionIds) {
    $version = $state.versions.$versionId
    $minecraft = $version.minecraft.version
    foreach ($loaderProperty in $version.loaders.PSObject.Properties) {
        $loaderId = $loaderProperty.Name
        $loader = $loaderProperty.Value
        $piece = "Minecraft $minecraft ($loaderId)"
        $module = Join-Path $stateRoot $loader.module
        $recordPath = Join-Path $module "build\$RECORD_FILE"
        $thinName = "$modId-$modVersion-mc$minecraft-$loaderId-thin.jar"
        $packagedName = $loader.packagedArtifact.pattern.Replace('{modVersion}', $modVersion).
            Replace('{minecraftVersion}', $minecraft).Replace('-{architecture}', '')
        $files = [ordered]@{
            thinJar = @{ Name = $thinName; Path = Join-Path $module "build\installer-components\$thinName"; What = 'installer component' }
            packagedJar = @{ Name = $packagedName; Path = Join-Path $module "build\distributions\$packagedName"; What = 'self-contained JAR' }
        }
        $versionProblems = @()
        if (-not (Test-Path -LiteralPath $recordPath -PathType Leaf)) {
            $versionProblems += "$piece has not been built for a release: $($loader.module)/build/$RECORD_FILE is missing."
        } else {
            $record = Get-Content -LiteralPath $recordPath -Raw -Encoding utf8 | ConvertFrom-Json
            # The build version ends in the short commit hash, and -dirty for a tree with changes; the mod version
            # before it may hold dashes of its own.
            $build = [regex]::Match([string]$record.buildVersion, '-(?<hash>[0-9a-f]{7,})(?<dirty>-dirty)?$')
            $buildOfSource = $build.Success -and $Commit.StartsWith($build.Groups['hash'].Value, [StringComparison]::Ordinal) -and
                $build.Groups['dirty'].Success -eq ($TreeState -cne 'clean')
            if ($record.minecraftVersion -cne $minecraft -or $record.loader -cne $loaderId -or $record.modVersion -cne $modVersion) {
                $versionProblems += "${piece}: $($loader.module)/build/$RECORD_FILE records Minecraft $($record.minecraftVersion) " +
                    "($($record.loader)) of mod version $($record.modVersion), not Minecraft $minecraft ($loaderId) of $modVersion."
            } elseif ($record.commit -cne $Commit) {
                $versionProblems += "$piece was built from commit $($record.commit) (build $($record.buildVersion)), " +
                    "and the checkout is on $Commit."
            } elseif ($record.tree -cne $TreeState) {
                $versionProblems += "$piece was built from other changes to the tracked files than the checkout holds now " +
                    "(build $($record.buildVersion))."
            } elseif (-not $buildOfSource) {
                $versionProblems += "$piece records build $($record.buildVersion), which is not a build of commit $Commit " +
                    "with $(if ($TreeState -ceq 'clean') { 'a clean tree' } else { 'changes to the tracked files' })."
            } else {
                foreach ($key in $files.Keys) {
                    $file = $files[$key]
                    $recorded = $record.$key
                    if ($null -eq $recorded -or $recorded.name -cne $file.Name) {
                        $versionProblems += "${piece}: $($loader.module)/build/$RECORD_FILE names no $($file.What) $($file.Name)."
                    } elseif (-not (Test-Path -LiteralPath $file.Path -PathType Leaf)) {
                        $versionProblems += "${piece}: the $($file.What) $($file.Name) is missing."
                    } elseif ((Get-Sha256 $file.Path) -cne $recorded.sha256) {
                        $versionProblems += "${piece}: the $($file.What) $($file.Name) has changed since its release build " +
                            "$($record.buildVersion) recorded it."
                    }
                }
            }
        }
        if ($versionProblems.Count -gt 0) {
            $problems.AddRange([string[]]$versionProblems)
            if (-not $staleVersions.Contains($versionId)) { $staleVersions.Add($versionId) }
        } else {
            $packagedJars.Add([pscustomobject]@{ Piece = $piece; Name = $packagedName; Path = $files.packagedJar.Path })
        }
    }
}

if ($problems.Count -gt 0) {
    $commands = @($staleVersions | ForEach-Object { "  $(Get-BuildCommand $_)" })
    [Console]::Error.WriteLine((@(
        "The release carries Minecraft $($releaseVersionIds -join ' and '), and not every version's pieces are ready:"
        $problems | ForEach-Object { "  $_" }
        "Build them from this commit and tree with:"
        $commands
        "and assemble the release again, or run .\tools\rtx.bat release, which builds every version and assembles it."
    )) -join [Environment]::NewLine)
    exit 1
}

if ($RuntimeDirectory) {
    $runtime = Get-DirectoryPayload $RuntimeDirectory
    $mismatches = @()
    foreach ($jar in $packagedJars) {
        $differences = @(Compare-Payload -Expected $runtime -Actual (Get-JarPayload $jar.Path))
        if ($differences.Count -gt 0) {
            $mismatches += "  $($jar.Piece): $($jar.Name) $($differences -join '; ')."
        }
    }
    if ($mismatches.Count -gt 0) {
        [Console]::Error.WriteLine((@(
            "The installer bundle carries one runtime for every Minecraft version, and the self-contained JARs do not " +
                "all carry the runtime staged at ${RuntimeDirectory}:"
            $mismatches
            "Every version's pieces have to be built from the same remix-runtime and bridge; build them again."
        )) -join [Environment]::NewLine)
        exit 1
    }
    Write-Host "The runtime of the installer bundle is the payload of every self-contained JAR ($($packagedJars.Count))."
}
Write-Host ("Release pieces of Minecraft $($releaseVersionIds -join ' and ') are built from commit $Commit " +
    "($(if ($TreeState -ceq 'clean') { 'clean tree' } else { 'tree with changes' })).")
exit 0
