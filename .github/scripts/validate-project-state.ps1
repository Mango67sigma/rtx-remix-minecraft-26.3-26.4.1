# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

[CmdletBinding()]
param(
    [string]$GitHubEnvironment,
    [string]$GitHubOutput,
    [string]$ReleaseAssetsDirectory,
    [string]$MinecraftVersion,
    [string]$ModLoader
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$manifestPath = Join-Path $projectRoot 'project-state.json'

if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw "Missing project-state.json at the repository root."
}

try {
    $state = Get-Content -LiteralPath $manifestPath -Raw -Encoding utf8 | ConvertFrom-Json
} catch {
    throw "project-state.json is not valid JSON: $($_.Exception.Message)"
}

function Require-String {
    param($Object, [string]$Name, [string]$Path)
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property -or $property.Value -isnot [string] -or -not $property.Value.Trim()) {
        throw "project-state.json $Path must be a non-empty string."
    }
    return $property.Value.Trim()
}

function Require-Object {
    param($Object, [string]$Name, [string]$Path)
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property -or $property.Value -isnot [pscustomobject]) {
        throw "project-state.json $Path must be an object."
    }
    return $property.Value
}

# Fork: the patch number of a Minecraft release in the release line a version
# key names: 0 for the key itself, N for the key followed by a dot and N, and
# $null for anything else.
function Get-PatchOfRelease {
    param($Release, [string]$VersionId)
    if ($Release -isnot [string]) { return $null }
    if ($Release -ceq $VersionId) { return 0 }
    if ($Release -cmatch ('^' + [regex]::Escape($VersionId) + '\.(\d+)$')) { return [int]$Matches[1] }
    return $null
}

$schema = Require-String $state 'schema' 'schema'
if ($schema -cne 'multi-version/v1') {
    throw "project-state.json schema must be 'multi-version/v1'."
}

$mod = Require-Object $state 'mod' 'mod'
$modId = Require-String $mod 'id' 'mod.id'
$modGroup = Require-String $mod 'group' 'mod.group'
$modVersion = Require-String $mod 'version' 'mod.version'
[void](Require-String $mod 'displayName' 'mod.displayName')
if ($modId -cnotmatch '^[a-z][a-z0-9-]*$' -or $modGroup -notmatch '^[A-Za-z0-9_.-]+$' -or
    $modVersion -notmatch '^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$') {
    throw "project-state.json mod identity or version is malformed."
}
$architecturesProperty = $state.PSObject.Properties['architectures']
if ($null -eq $architecturesProperty -or $architecturesProperty.Value -isnot [array]) {
    throw "project-state.json architectures must be an array."
}
$architectures = @($architecturesProperty.Value)
if ($architectures.Count -eq 0 -or @($architectures | Select-Object -Unique).Count -ne $architectures.Count -or
    @($architectures | Where-Object { $_ -notin @('win64', 'arm64') }).Count -ne 0) {
    throw "project-state.json architectures must contain unique win64/arm64 values."
}

$versions = Require-Object $state 'versions' 'versions'
$versionProperties = @($versions.PSObject.Properties | Where-Object { $_.MemberType -eq 'NoteProperty' })
if ($versionProperties.Count -eq 0) {
    throw "project-state.json versions must declare at least one Minecraft version."
}
$defaultMinecraftVersion = Require-String $state 'defaultMinecraftVersion' 'defaultMinecraftVersion'
if (-not $versions.PSObject.Properties[$defaultMinecraftVersion]) {
    throw "project-state.json defaultMinecraftVersion '$defaultMinecraftVersion' is not present in versions."
}
if ($ModLoader -and -not $MinecraftVersion) {
    throw "-ModLoader requires -MinecraftVersion."
}

# builtVersions (optional) names the declared versions this checkout builds,
# tests and releases; absent means every declared version. A declared version
# left out is catalog data only, with the sources upstream carries for it or
# before its port is finished: the CI matrix and the release target come only
# from built versions, and the default version must be built.
$builtVersionIds = @($versionProperties | ForEach-Object Name)
if ($state.PSObject.Properties['builtVersions']) {
    $builtVersions = $state.builtVersions
    if ($builtVersions -isnot [array] -or $builtVersions.Count -eq 0) {
        throw "project-state.json builtVersions must be a non-empty array of declared version keys."
    }
    $builtVersionIds = @()
    foreach ($builtVersion in $builtVersions) {
        if ($builtVersion -isnot [string] -or -not $versions.PSObject.Properties[$builtVersion]) {
            throw "project-state.json builtVersions entry '$builtVersion' is not a declared version."
        }
        if ($builtVersionIds -ccontains $builtVersion) {
            throw "project-state.json builtVersions lists '$builtVersion' twice."
        }
        $builtVersionIds += $builtVersion
    }
    if ($builtVersionIds -cnotcontains $defaultMinecraftVersion) {
        throw "project-state.json defaultMinecraftVersion '$defaultMinecraftVersion' must be listed in builtVersions."
    }
}

$targets = @()
$packageTargets = @()
$validatedVersions = [ordered]@{}
foreach ($versionProperty in $versionProperties) {
    $versionId = $versionProperty.Name
    $version = $versionProperty.Value
    $versionPath = "versions.$versionId"
    if ($versionId -cnotmatch '^\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?$' -or
        $version -isnot [pscustomobject]) {
        throw "Every project-state.json version key must be a Minecraft version string with an object value."
    }
    $supportTier = Require-String $version 'supportTier' "$versionPath.supportTier"
    if ($supportTier -notin @('primary', 'active', 'maintenance', 'archived')) {
        throw "project-state.json $versionPath.supportTier must be primary, active, maintenance, or archived."
    }
    $minecraft = Require-Object $version 'minecraft' "$versionPath.minecraft"
    # Fork: minecraft.version is the release the version builds and tests
    # against: its key, or a patch release of it, the key, a dot and a number.
    # The key keeps naming the version, its modules and -PmcVersion.
    $declaredMinecraftVersion = Require-String $minecraft 'version' "$versionPath.minecraft.version"
    if ($null -eq (Get-PatchOfRelease -Release $declaredMinecraftVersion -VersionId $versionId)) {
        throw "project-state.json $versionPath.minecraft.version must be its version key or a patch release of it."
    }
    # Fork: acceptedVersions (optional) lists the Minecraft releases the
    # version's JAR runs on, oldest first: each the key or a patch release of
    # it, minecraft.version among them. The loader metadata depends on exactly
    # these; absent means minecraft.version alone.
    if ($minecraft.PSObject.Properties['acceptedVersions']) {
        $acceptedVersions = $minecraft.acceptedVersions
        $patches = @($acceptedVersions | ForEach-Object { Get-PatchOfRelease -Release $_ -VersionId $versionId })
        $ascending = $true
        for ($index = 1; $index -lt $patches.Count; $index++) {
            if ($null -ne $patches[$index] -and $null -ne $patches[$index - 1] -and
                $patches[$index] -le $patches[$index - 1]) { $ascending = $false }
        }
        if ($acceptedVersions -isnot [array] -or $patches.Count -eq 0 -or $patches -contains $null -or
            -not $ascending -or @($acceptedVersions) -cnotcontains $declaredMinecraftVersion) {
            throw "project-state.json $versionPath.minecraft.acceptedVersions must list, oldest first and each once, releases that are its version key or patch releases of it, minecraft.version among them."
        }
    }
    $minecraftModule = Require-String $minecraft 'module' "$versionPath.minecraft.module"
    if ($minecraftModule -cne "versions/$versionId/minecraft") {
        throw "project-state.json $versionPath.minecraft.module must be 'versions/$versionId/minecraft'."
    }
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot $minecraftModule) -PathType Container)) {
        throw "Declared Minecraft module '$minecraftModule' does not exist."
    }
    [void](Require-String $minecraft 'versionRange' "$versionPath.minecraft.versionRange")
    if (($minecraft.javaTarget -isnot [int] -and $minecraft.javaTarget -isnot [long]) -or
        $minecraft.javaTarget -lt 8) {
        throw "project-state.json $versionPath.minecraft.javaTarget must be an integer Java release."
    }
    if (($minecraft.dataVersion -isnot [int] -and $minecraft.dataVersion -isnot [long]) -or
        $minecraft.dataVersion -le 0) {
        throw "project-state.json $versionPath.minecraft.dataVersion must be a positive integer."
    }
    [void](Require-String $minecraft 'hostGraphicsBackend' "$versionPath.minecraft.hostGraphicsBackend")
    if ($minecraft.PSObject.Properties['resourcePackFormat'] -and
        (($minecraft.resourcePackFormat -isnot [int] -and $minecraft.resourcePackFormat -isnot [long]) -or
         $minecraft.resourcePackFormat -le 0)) {
        throw "project-state.json $versionPath.minecraft.resourcePackFormat must be a positive integer."
    }
    # sourceBase (optional): the declared version whose Minecraft module,
    # loader modules and renderer core this version compiles beneath its own,
    # which override them file by file (gradle/loader-module.gradle). It is
    # another version, has no sourceBase itself, and declares every loader id
    # this version declares.
    $sourceBase = $null
    $sourceBaseState = $null
    if ($version.PSObject.Properties['sourceBase']) {
        $sourceBase = Require-String $version 'sourceBase' "$versionPath.sourceBase"
        $sourceBaseProperty = $versions.PSObject.Properties[$sourceBase]
        if ($sourceBase -ceq $versionId -or $null -eq $sourceBaseProperty -or
            $sourceBaseProperty.Value -isnot [pscustomobject]) {
            throw "project-state.json $versionPath.sourceBase must name another declared version."
        }
        $sourceBaseState = $sourceBaseProperty.Value
        if ($sourceBaseState.PSObject.Properties['sourceBase']) {
            throw "project-state.json $versionPath.sourceBase '$sourceBase' has a sourceBase of its own."
        }
    }
    # rendererCore (optional): the repository-relative directory whose src,
    # main/resources and test the version compiles as its renderer core. A
    # version with a sourceBase compiles its base's unless it names one.
    $rendererCore = 'renderer-core'
    $rendererCoreOwner = $version
    $rendererCorePath = "$versionPath.rendererCore"
    if (-not $version.PSObject.Properties['rendererCore'] -and $sourceBaseState) {
        $rendererCoreOwner = $sourceBaseState
        $rendererCorePath = "versions.$sourceBase.rendererCore"
    }
    if ($rendererCoreOwner.PSObject.Properties['rendererCore']) {
        $rendererCore = Require-String $rendererCoreOwner 'rendererCore' $rendererCorePath
        if ([IO.Path]::IsPathRooted($rendererCore) -or $rendererCore.Contains('\') -or
            ($rendererCore -split '/') -contains '..') {
            throw "project-state.json $rendererCorePath must be a repository-relative path with forward slashes."
        }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot $rendererCore) -PathType Container)) {
        throw "Renderer core '$rendererCore' of Minecraft $versionId does not exist."
    }

    $loaders = Require-Object $version 'loaders' "$versionPath.loaders"
    $loaderProperties = @($loaders.PSObject.Properties | Where-Object { $_.MemberType -eq 'NoteProperty' })
    if ($loaderProperties.Count -eq 0) {
        throw "project-state.json $versionPath.loaders must declare at least one loader."
    }
    $defaultLoader = Require-String $version 'defaultLoader' "$versionPath.defaultLoader"
    $normalizedLoaders = @()
    foreach ($loaderProperty in $loaderProperties) {
        $loaderId = $loaderProperty.Name
        $loader = $loaderProperty.Value
        $loaderPath = "$versionPath.loaders.$loaderId"
        if ($loaderId -cnotmatch '^[a-z][a-z0-9-]*$' -or $loader -isnot [pscustomobject]) {
            throw "Every project-state.json loader key must be a lowercase slug with an object value."
        }
        if ($loader.PSObject.Properties['id'] -and $loader.id -cne $loaderId) {
            throw "project-state.json loader key '$loaderId' disagrees with entry id '$($loader.id)'."
        }
        [void](Require-String $loader 'displayName' "$loaderPath.displayName")
        $module = Require-String $loader 'module' "$loaderPath.module"
        if ($module -cne "versions/$versionId/$loaderId") {
            throw "project-state.json $loaderPath.module must be 'versions/$versionId/$loaderId'."
        }
        $provider = Require-String $loader 'provider' "$loaderPath.provider"
        $projectPath = Require-String $loader 'projectPath' "$loaderPath.projectPath"
        $loaderSupportTier = Require-String $loader 'supportTier' "$loaderPath.supportTier"
        if ($loaderSupportTier -notin @('active', 'maintenance', 'experimental', 'archived')) {
            throw "project-state.json $loaderPath.supportTier is invalid."
        }
        if ($provider -cnotmatch '^[a-z][a-z0-9-]*$') {
            throw "project-state.json $loaderPath.provider must be a lowercase slug."
        }
        $expectedProjectPath = ':' + (($module.Replace('\', '/').Trim('/')) -replace '/', ':')
        if ($projectPath -cne $expectedProjectPath) {
            throw "project-state.json $loaderPath.projectPath must match module '$module'."
        }
        $gradle = Require-Object $loader 'gradle' "$loaderPath.gradle"
        foreach ($taskName in @('build', 'test', 'package')) {
            $task = Require-String $gradle $taskName "$loaderPath.gradle.$taskName"
            if (-not $task.StartsWith("${projectPath}:")) {
                throw "project-state.json Gradle task '$task' does not belong to '$projectPath'."
            }
        }
        $gradlePlugin = Require-Object $loader 'gradlePlugin' "$loaderPath.gradlePlugin"
        [void](Require-String $gradlePlugin 'id' "$loaderPath.gradlePlugin.id")
        [void](Require-String $gradlePlugin 'version' "$loaderPath.gradlePlugin.version")
        $loaderPin = Require-Object $loader 'loader' "$loaderPath.loader"
        [void](Require-String $loaderPin 'coordinate' "$loaderPath.loader.coordinate")
        $loaderVersion = Require-String $loaderPin 'version' "$loaderPath.loader.version"
        [void](Require-String $loaderPin 'versionRange' "$loaderPath.loader.versionRange")
        if ($loader.PSObject.Properties['api']) {
            $apiPin = Require-Object $loader 'api' "$loaderPath.api"
            [void](Require-String $apiPin 'coordinate' "$loaderPath.api.coordinate")
            [void](Require-String $apiPin 'version' "$loaderPath.api.version")
            [void](Require-String $apiPin 'versionRange' "$loaderPath.api.versionRange")
        }
        $developmentArtifact = Require-Object $loader 'developmentArtifact' "$loaderPath.developmentArtifact"
        $developmentDirectory = Require-String $developmentArtifact 'directory' "$loaderPath.developmentArtifact.directory"
        [void](Require-String $developmentArtifact 'pattern' "$loaderPath.developmentArtifact.pattern")
        if (-not ($developmentDirectory.Replace('\', '/')).StartsWith("$module/")) {
            throw "project-state.json $loaderPath.developmentArtifact.directory must be under module '$module'."
        }
        $packagedArtifact = Require-Object $loader 'packagedArtifact' "$loaderPath.packagedArtifact"
        $packagedDirectory = Require-String $packagedArtifact 'directory' "$loaderPath.packagedArtifact.directory"
        $packagedPattern = Require-String $packagedArtifact 'pattern' "$loaderPath.packagedArtifact.pattern"
        if (-not ($packagedDirectory.Replace('\', '/')).StartsWith("$module/")) {
            throw "project-state.json $loaderPath.packagedArtifact.directory must be under module '$module'."
        }
        $expectedPackagedPattern =
            "$modId-{modVersion}-mc{minecraftVersion}-$loaderId-{architecture}.jar"
        if ($packagedPattern -cne $expectedPackagedPattern) {
            throw "project-state.json $loaderPath.packagedArtifact.pattern must be '$expectedPackagedPattern'."
        }
        [void](Require-String $loader 'installedJar' "$loaderPath.installedJar")
        [void](Require-String $loader 'builtinResourcePack' "$loaderPath.builtinResourcePack")
        if ($loader.PSObject.Properties['builtinResourcePackListed'] -and $loader.builtinResourcePackListed -isnot [bool]) {
            throw "project-state.json $loaderPath.builtinResourcePackListed must be a boolean."
        }
        $prism = Require-Object $loader 'prism' "$loaderPath.prism"
        [void](Require-String $prism 'uid' "$loaderPath.prism.uid")
        [void](Require-String $prism 'name' "$loaderPath.prism.name")
        $prismVersion = Require-String $prism 'version' "$loaderPath.prism.version"
        if ($prismVersion -cne $loaderVersion) {
            throw "project-state.json $loaderPath.prism.version must match loader.version."
        }
        [void](Require-String $loader 'metadataFile' "$loaderPath.metadataFile")
        [void](Require-String $loader 'archiveBaseName' "$loaderPath.archiveBaseName")
        [void](Require-String $loader 'packageSourceTask' "$loaderPath.packageSourceTask")
        if (-not (Test-Path -LiteralPath (Join-Path $projectRoot "$module\build.gradle") -PathType Leaf)) {
            throw "Declared target '$versionId/$loaderId' has no build.gradle under module '$module'."
        }
        $normalizedLoaders += $loaderId
        if ($builtVersionIds -cnotcontains $versionId) { continue }
        $target = [ordered]@{
            minecraftVersion = $versionId
            loader = $loaderId
            javaTarget = [int]$minecraft.javaTarget
            supportTier = $supportTier
            loaderSupportTier = $loaderSupportTier
            buildTask = [string]$gradle.build
            testTask = [string]$gradle.test
            packageTask = [string]$gradle.package
        }
        $targets += $target
        $packageTarget = [ordered]@{}
        foreach ($key in $target.Keys) {
            $packageTarget[$key] = $target[$key]
        }
        $packageTarget['architecture'] = 'universal'
        $packageTarget['packageVerifyTask'] = "${projectPath}:verifyPackageJarUniversal"
        $packageTargets += $packageTarget
    }
    if ($normalizedLoaders -cnotcontains $defaultLoader) {
        throw "project-state.json $versionPath.defaultLoader '$defaultLoader' is not present in loaders."
    }
    if ($sourceBaseState) {
        $baseLoaderIds = @()
        if ($sourceBaseState.PSObject.Properties['loaders'] -and $sourceBaseState.loaders -is [pscustomobject]) {
            $baseLoaderIds = @($sourceBaseState.loaders.PSObject.Properties |
                Where-Object { $_.MemberType -eq 'NoteProperty' } | ForEach-Object Name)
        }
        $loadersMissingFromBase = @($normalizedLoaders | Where-Object { $baseLoaderIds -cnotcontains $_ })
        if ($loadersMissingFromBase.Count -ne 0) {
            throw "project-state.json $versionPath.sourceBase '$sourceBase' does not declare the loaders $($loadersMissingFromBase -join ', ')."
        }
    }
    $validatedVersions[$versionId] = [pscustomobject]@{
        State = $version
        Minecraft = $minecraft
        SupportTier = $supportTier
        DefaultLoader = $defaultLoader
        LoaderIds = $normalizedLoaders
        LoaderProperties = $loaderProperties
        SourceBase = $sourceBase
    }
}

$targetVersionId = if ($MinecraftVersion) { $MinecraftVersion } else { $defaultMinecraftVersion }
if (-not $validatedVersions.Contains($targetVersionId)) {
    throw "Unknown Minecraft version '$targetVersionId'. Declared versions: $($validatedVersions.Keys -join ', ')."
}
if ($builtVersionIds -cnotcontains $targetVersionId) {
    throw "Minecraft $targetVersionId is declared in project-state.json but not built in this checkout. Built versions: $($builtVersionIds -join ', ')."
}
$targetVersion = $validatedVersions[$targetVersionId]
$selectedLoaderProperties = $targetVersion.LoaderProperties
if ($ModLoader) {
    $selectedLoaderProperties = @($selectedLoaderProperties | Where-Object Name -ceq $ModLoader)
    if ($selectedLoaderProperties.Count -ne 1) {
        throw "Unknown loader '$ModLoader' for Minecraft $targetVersionId. Declared loaders: $($targetVersion.LoaderIds -join ', ')."
    }
}
$selectedLoaderIds = @($selectedLoaderProperties | ForEach-Object Name)
$selectedTasks = foreach ($loaderProperty in $selectedLoaderProperties) {
    $loaderProperty.Value.gradle.build
    $loaderProperty.Value.gradle.test
    $loaderProperty.Value.gradle.package
}
$matrix = @{ include = @($targets) } | ConvertTo-Json -Compress -Depth 5
$packageMatrix = @{ include = @($packageTargets) } | ConvertTo-Json -Compress -Depth 5
$versionSummary = @($validatedVersions.Keys | ForEach-Object {
    "$($_):$($validatedVersions[$_].LoaderIds -join ',')"
}) -join ';'
$gradleProperties = "-PmcVersion=$targetVersionId"
if ($ModLoader) { $gradleProperties += " -Ploader=$ModLoader" }

if ($GitHubEnvironment) {
    @(
        "PROJECT_MINECRAFT_VERSION=$targetVersionId"
        "PROJECT_DEFAULT_MINECRAFT_VERSION=$defaultMinecraftVersion"
        "PROJECT_JAVA_TARGET=$($targetVersion.Minecraft.javaTarget)"
        "PROJECT_MOD_VERSION=$modVersion"
        "PROJECT_SUPPORT_TIER=$($targetVersion.SupportTier)"
        "PROJECT_DEFAULT_LOADER=$($targetVersion.DefaultLoader)"
        "PROJECT_LOADERS=$($selectedLoaderIds -join ',')"
        "PROJECT_LOADER=$ModLoader"
        "PROJECT_LOADER_COUNT=$($selectedLoaderIds.Count)"
        "PROJECT_ARCHITECTURES=$($architectures -join ',')"
        # Fork: every version this checkout builds, for a workflow that must
        # know whether the selected version is all of them.
        "PROJECT_BUILT_VERSIONS=$($builtVersionIds -join ',')"
        "PROJECT_GRADLE_TASKS=$($selectedTasks -join ' ')"
        "PROJECT_GRADLE_PROPERTIES=$gradleProperties"
        "PROJECT_VERSION_MATRIX=$versionSummary"
    ) | Out-File -FilePath $GitHubEnvironment -Append -Encoding utf8
}
if ($GitHubOutput) {
    @(
        "matrix=$matrix"
        "packageMatrix=$packageMatrix"
        "versionMatrix=$versionSummary"
        "builtVersions=$($builtVersionIds -join ',')"
        "javaTarget=$($targetVersion.Minecraft.javaTarget)"
        "minecraftVersion=$targetVersionId"
        "defaultMinecraftVersion=$defaultMinecraftVersion"
        "mcVersionGradleProperty=-PmcVersion=$targetVersionId"
        "loader=$ModLoader"
        "loaderGradleProperty=$(if ($ModLoader) { "-Ploader=$ModLoader" } else { '' })"
        "modVersion=$modVersion"
        "supportTier=$($targetVersion.SupportTier)"
    ) | Out-File -FilePath $GitHubOutput -Append -Encoding utf8
}

if ($ReleaseAssetsDirectory) {
    # Fork: a release carries every built version (the selected version alone
    # for a catalog without builtVersions, as NVIDIA's): the self-contained JAR
    # of each of its loaders, one installer bundle named for those versions
    # that holds each one's thin component and the runtime once, and one
    # Materials zip whose pack declares the range of their resource pack
    # formats, beside the Showcase World. Nothing else is staged.
    $releaseVersionIds = if ($state.PSObject.Properties['builtVersions']) {
        @($validatedVersions.Keys | Where-Object { $builtVersionIds -ccontains $_ })
    } else {
        @($targetVersionId)
    }
    $assetDirectory = (Resolve-Path -LiteralPath $ReleaseAssetsDirectory).Path
    $expectedJars = @()
    $expectedComponents = @()
    $packFormats = @()
    foreach ($releaseVersionId in $releaseVersionIds) {
        $releaseVersion = $validatedVersions[$releaseVersionId]
        $releaseMinecraft = [string]$releaseVersion.Minecraft.version
        if ($releaseVersion.Minecraft.PSObject.Properties['resourcePackFormat']) {
            $packFormats += [int]$releaseVersion.Minecraft.resourcePackFormat
        }
        foreach ($loaderProperty in $releaseVersion.LoaderProperties) {
            $loaderId = $loaderProperty.Name
            $loader = $loaderProperty.Value
            $moduleBuild = Join-Path $projectRoot "$($loader.module)\build"
            $name = "$modId-$modVersion-mc$releaseMinecraft-$loaderId.jar"
            $moduleJar = Join-Path $moduleBuild "distributions\$name"
            $releaseJar = Join-Path $assetDirectory $name
            if (-not (Test-Path -LiteralPath $moduleJar -PathType Leaf)) {
                throw "No universal packaged JAR exists for target '$releaseVersionId/$loaderId'."
            }
            if (-not (Test-Path -LiteralPath $releaseJar -PathType Leaf)) {
                throw "The staged release assets do not contain '$name'."
            }
            if ((Get-FileHash -LiteralPath $moduleJar -Algorithm SHA256).Hash -ne
                (Get-FileHash -LiteralPath $releaseJar -Algorithm SHA256).Hash) {
                throw "The staged '$name' does not match its packaged module artifact."
            }
            $expectedJars += $name
            $component = "$modId-$modVersion-mc$releaseMinecraft-$loaderId-thin.jar"
            $expectedComponents += [pscustomobject]@{
                Entry = "components/$loaderId/$component"
                Module = Join-Path $moduleBuild "installer-components\$component"
            }
        }
    }
    $releaseJars = @(Get-ChildItem -LiteralPath $assetDirectory -File -Filter '*.jar' | ForEach-Object Name | Sort-Object)
    $unexpectedJars = @($releaseJars | Where-Object { $expectedJars -cnotcontains $_ })
    if ($releaseJars.Count -ne $expectedJars.Count -or $unexpectedJars.Count -ne 0) {
        throw "Expected the universal release JARs $($expectedJars -join ', ') for Minecraft $($releaseVersionIds -join ', '); found $($releaseJars -join ', ')."
    }
    $bundleName = "$modId-$(($releaseVersionIds | ForEach-Object { "mc$($validatedVersions[$_].Minecraft.version)" }) -join '-')-*-installer.zip"
    $staged = [ordered]@{}
    @(
        @{ Key = 'materials'; Pattern = 'RTX-Remix-Materials-*.zip'; Name = 'materials archive' }
        @{ Key = 'world'; Pattern = 'RTX-Remix-Showcase-World-*.zip'; Name = 'showcase world archive' }
        @{ Key = 'bundle'; Pattern = $bundleName; Name = "installer archive named $bundleName" }
    ) | ForEach-Object {
        $matches = @(Get-ChildItem -LiteralPath $assetDirectory -File -Filter $_.Pattern)
        if ($matches.Count -ne 1) {
            throw "Expected one staged $($_.Name); found $($matches.Count)."
        }
        $staged[$_.Key] = $matches[0]
    }
    $otherFiles = @(Get-ChildItem -LiteralPath $assetDirectory -Force | Where-Object {
        $expectedJars -cnotcontains $_.Name -and @($staged.Values | ForEach-Object Name) -cnotcontains $_.Name
    } | ForEach-Object Name)
    if ($otherFiles.Count -ne 0) {
        throw "The staged release assets also hold $($otherFiles -join ', ')."
    }

    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $bundle = [IO.Compression.ZipFile]::OpenRead($staged['bundle'].FullName)
    try {
        $entries = @($bundle.Entries | ForEach-Object FullName)
        foreach ($component in $expectedComponents) {
            $entry = $bundle.GetEntry($component.Entry)
            if ($null -eq $entry) {
                throw "The installer archive does not contain $($component.Entry)."
            }
            if (-not (Test-Path -LiteralPath $component.Module -PathType Leaf)) {
                throw "No installer component exists at $($component.Module)."
            }
            $sha = [Security.Cryptography.SHA256]::Create()
            $stream = $entry.Open()
            try {
                $entryHash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '')
            } finally {
                $stream.Dispose()
                $sha.Dispose()
            }
            if ($entryHash -ne (Get-FileHash -LiteralPath $component.Module -Algorithm SHA256).Hash) {
                throw "The installer archive's $($component.Entry) does not match its module's installer component."
            }
        }
        $componentJars = @($entries | Where-Object { $_ -like 'components/*.jar' })
        $unexpectedComponents = @($componentJars | Where-Object { @($expectedComponents.Entry) -cnotcontains $_ })
        if ($unexpectedComponents.Count -ne 0) {
            throw "The installer archive also carries the components $($unexpectedComponents -join ', ')."
        }
        foreach ($architecture in $architectures) {
            if ($entries -cnotcontains "runtime/native/remix-sdk-$architecture/d3d9.dll") {
                throw "The installer archive carries no runtime for $architecture."
            }
        }
        $runtimeFolders = @($entries | Where-Object { $_ -like 'runtime/native/remix-sdk-*/d3d9.dll' })
        if ($runtimeFolders.Count -ne $architectures.Count) {
            throw "The installer archive carries the runtimes $($runtimeFolders -join ', '), not one for each of $($architectures -join ', ')."
        }
        foreach ($required in @('project-state.json', 'installer.ps1', 'install.bat',
                "resourcepacks/$($staged['materials'].Name)", "saves/$($staged['world'].Name)")) {
            if ($entries -cnotcontains $required) {
                throw "The installer archive does not contain $required."
            }
        }
    } finally {
        $bundle.Dispose()
    }

    if ($packFormats.Count -ne 0) {
        $materials = [IO.Compression.ZipFile]::OpenRead($staged['materials'].FullName)
        try {
            $metaEntry = $materials.GetEntry('pack.mcmeta')
            if ($null -eq $metaEntry) {
                throw "The materials archive has no pack.mcmeta."
            }
            $reader = [IO.StreamReader]::new($metaEntry.Open())
            try {
                $pack = ($reader.ReadToEnd() | ConvertFrom-Json).pack
            } finally {
                $reader.Dispose()
            }
        } finally {
            $materials.Dispose()
        }
        $lowest = ($packFormats | Measure-Object -Minimum).Minimum
        $highest = ($packFormats | Measure-Object -Maximum).Maximum
        if ($pack.min_format -ne $lowest -or $pack.max_format -ne $highest) {
            throw "The materials archive declares resource pack formats $($pack.min_format) to $($pack.max_format); Minecraft $($releaseVersionIds -join ', ') need $lowest to $highest."
        }
    }
}

# Which declared versions are built here, and which compile another's sources.
$versionNotes = @("Built versions: $($builtVersionIds -join ', ').")
foreach ($versionId in $validatedVersions.Keys) {
    if ($validatedVersions[$versionId].SourceBase) {
        $versionNotes += "Minecraft $versionId inherits the sources of Minecraft $($validatedVersions[$versionId].SourceBase)."
    }
}
Write-Host "Project state is valid: $versionSummary. $($versionNotes -join ' ') Selected Minecraft $targetVersionId; loaders $($selectedLoaderIds -join ', ')."
