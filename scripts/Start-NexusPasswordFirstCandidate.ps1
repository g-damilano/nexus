#requires -Version 5.1
<#
.SYNOPSIS
Password-first Docker candidate launcher; additive overlay, not a released installer.
.DESCRIPTION
Reuses scripts/Start-NexusManagementCandidate.ps1 (core) unmodified via a guarded
dot-source. This overlay pins exactly one image digest:
sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641
(reviewed password-first candidate; source commit a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb,
wheel sha256 26261d782f1891b870c647... see docs receipt). The three legacy qualified
pins, any tag and any other digest are rejected here; the core is not modified.

Container command is strictly: --container-gateway --container-first-setup --port PORT,
published on 127.0.0.1 only. Every core invariant check is preserved; the
stopped-binding overlay only requires the password-first command. No image/plan is
ever rewritten to a legacy pin.

Storage profile (2026-12-13 overlay addition): this overlay replaces
Test-NexusCandidateStorage for the password-first pin only. The legacy G: gate in
the core is NOT removed or edited; it still governs every legacy launcher. The new
profile discovers the actual Docker data location from trusted OS sources only
(SHGetFolderPathW known Roaming AppData, Docker settings-store.json selected field,
HKCU Lxss registry, observed filesystem state); requires a non-system FIXED drive
with >=10 GiB free, exactly one docker-desktop WSL2 root at <dir>\main, an observed
non-reparse root\disk\docker_data.vhdx, a clean ancestor chain, and no legacy
default-C VHD. No drive letter is hardcoded; no caller input, proof file or
environment override can select or relax the source. Docker/WSL are never moved,
reinstalled or reconfigured by this script. This profile qualifies the observed
current Docker Desktop layout only. Note: storage-phase failure recovery text is
still the core's (it names the legacy G: qualification host); the thrown failure
code carries the actual reason for this profile.

Public output is health-only: the result object's token_file and token_handling
fields are removed before any printing. No password-created or token claim is made.
Run without -ApproveCreation to review the plan. Consent applies to this fresh
volume/container/network and loopback publication only. EvidenceDirectory must
be new; a saved plan/evidence file never authorizes resume or overwrite.
#>
[CmdletBinding()]
param(
    [string]$ImageId = '',
    [string]$InstanceName = '',
    [string]$StateVolume = '',
    [string]$StateTarget = '/var/lib/nexus',
    [int]$Port = 8765,
    [string]$EvidenceDirectory = '',
    [switch]$ApproveCreation,
    [switch]$NoBrowser,
    [switch]$CheckPrerequisites,
    [string]$NetworkSubnet = ''
)

$ErrorActionPreference = 'Stop'

# Capture requested values BEFORE the guarded dot-source: the core's own
# param block rebinds its defaults into this shared scope and would otherwise
# clobber the requested values (same pattern as the compose precedent).
$script:RequestedImageId = $ImageId
$script:RequestedInstanceName = $InstanceName
$script:RequestedStateVolume = $StateVolume
$script:RequestedStateTarget = $StateTarget
$script:RequestedPort = $Port
$script:RequestedEvidenceDirectory = $EvidenceDirectory
$script:RequestedApproveCreation = [bool]$ApproveCreation
$script:RequestedNoBrowser = [bool]$NoBrowser
$script:RequestedCheckPrerequisites = [bool]$CheckPrerequisites
$script:RequestedNetworkSubnet = $NetworkSubnet

# The only qualified image for this overlay. Source identity proof (offline,
# read-only): exact digest verified via `docker image inspect`; all 108 installed
# package files matched the 108-entry package_sha256 proof population under
# CRLF normalization (container files carry CRLF; proof/worktree blobs are LF).
$script:PasswordFirstImage = 'sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641'

# Guarded dot-source: the core main block runs only when invoked directly
# ($MyInvocation.InvocationName -ne '.'), so sourcing defines primitives only.
. (Join-Path $PSScriptRoot 'Start-NexusManagementCandidate.ps1')

$script:OriginalPlan = ${function:Get-NexusLaunchPlan}
$script:OriginalDocker = ${function:Invoke-NexusDocker}

# Strict plan overlay: only the exact password-first digest is qualified.
# Legacy pins, tags and any other value are rejected with image_not_qualified.
# All other validation is byte-identical to the core plan rules.
function Get-NexusLaunchPlan {
    param($ImageId, $InstanceName, $StateVolume, $StateTarget, $Port, $NetworkSubnet = '')
    $code = ''
    if ([string]::IsNullOrEmpty($StateVolume)) { $code = 'explicit_state_volume_missing' }
    elseif ($StateTarget -cne '/var/lib/nexus') { $code = 'state_destination_mismatch' }
    elseif ($StateVolume -cnotmatch '^nexus-[a-z0-9][a-z0-9_.-]{0,70}$') { $code = 'state_name_rejected' }
    elseif ($InstanceName -cnotmatch '^nexus-[a-z0-9][a-z0-9-]{0,55}$') { $code = 'instance_name_rejected' }
    elseif ($Port -lt 1024 -or $Port -gt 65535) { $code = 'port_rejected' }
    elseif ($ImageId -isnot [string] -or
        -not [string]::Equals($ImageId, $script:PasswordFirstImage, [StringComparison]::Ordinal)) {
        $code = 'image_not_qualified'
    }
    if (-not $code -and $NetworkSubnet) {
        try { $NetworkSubnet = Get-NexusCandidateSubnet $NetworkSubnet }
        catch { $code = 'network_subnet_rejected' }
    }
    if ($code) { return [pscustomobject]@{ outcome = 'BLOCKED'; code = $code; exit_code = 1
        recovery = 'Choose the explicit fresh named state, canonical target and the exact password-first digest; nothing was created.' } }
    $plan = [pscustomobject]@{
        outcome = 'PLAN_ONLY'; code = 'password_first_image_qualified'; exit_code = 0
        image = $ImageId; container = "$InstanceName-management"; volume = $StateVolume
        network = "$InstanceName-network"; state_target = '/var/lib/nexus'
        port = $Port; url = "http://127.0.0.1:$Port"
        launch_authorized = $false; health_verified = $false; persistence_verified = $false
    }
    if ($NetworkSubnet) { $plan | Add-Member NoteProperty network_subnet $NetworkSubnet }
    return $plan
}

# Strict create-argument overlay. The core container-create tail is exactly
# IMAGE --container-gateway --port PORT. Verify that exact tail with the pinned
# digest, then insert --container-first-setup between the gateway flag and the
# port flag. Anything else is refused; no legacy pin can reach create.
function Invoke-NexusDocker {
    param([string[]]$Arguments)
    if ($Arguments.Count -ge 2 -and $Arguments[0] -ceq 'container' -and $Arguments[1] -ceq 'create') {
        $count = $Arguments.Count
        Assert-NexusCandidate ($count -ge 5) 'create_command_contract_missing'
        $tail = @($Arguments[($count - 4)..($count - 1)])
        Assert-NexusCandidate ($tail[0] -ceq $script:PasswordFirstImage -and
            $tail[1] -ceq '--container-gateway' -and $tail[2] -ceq '--port' -and
            $tail[3] -cmatch '^[0-9]{4,5}$') 'create_command_contract_mismatch'
        $Arguments = @($Arguments[0..($count - 5)]) + @($script:PasswordFirstImage,
            '--container-gateway', '--container-first-setup', '--port', $tail[3])
    }
    return (& $script:OriginalDocker $Arguments)
}

# Strict stopped-binding overlay: every core invariant check is preserved; only
# the command check differs and additionally requires --container-first-setup.
function Assert-NexusStoppedBinding {
    param($Info, $Plan, [string]$Nonce, [string]$ExpectedId = '', [bool]$ExpectedRunning = $false)
    Assert-NexusCandidate ($null -ne $Info) 'container_absent'
    Assert-NexusCandidate ($Info.Name -ceq ('/' + $Plan.container) -and $Info.Id -cmatch '^[0-9a-f]{64}$') 'container_identity_mismatch'
    if ($ExpectedId) { Assert-NexusCandidate ($Info.Id -ceq $ExpectedId) 'container_replaced' }
    Assert-NexusCandidate ($Info.Image -ceq $Plan.image -and $Info.Config.Labels.'nexus.qualification.session' -ceq $Nonce) 'container_ownership_mismatch'
    Assert-NexusCandidate ($Info.State.Running -is [bool] -and $Info.State.Running -eq $ExpectedRunning) 'container_running_state_mismatch'
    Assert-NexusCandidate ($Info.Config.User -ceq '10001:10001') 'container_user_mismatch'
    Assert-NexusCandidate (($Info.Config.Entrypoint -join '|') -ceq 'nexus-management') 'entrypoint_mismatch'
    Assert-NexusCandidate (($Info.Config.Cmd -join '|') -ceq "--container-gateway|--container-first-setup|--port|$($Plan.port)") 'command_mismatch'
    Assert-NexusCandidate ($Info.Config.WorkingDir -ceq '/var/lib/nexus') 'workdir_mismatch'
    $state = @($Info.Config.Env | Where-Object { $_ -clike 'NEXUS_STATE_DIR=*' })
    Assert-NexusCandidate ($state.Count -eq 1 -and $state[0] -ceq 'NEXUS_STATE_DIR=/var/lib/nexus') 'effective_state_mismatch'
    $hostConfig = $Info.HostConfig
    Assert-NexusCandidate ($hostConfig.ReadonlyRootfs -is [bool] -and $hostConfig.ReadonlyRootfs -eq $true -and
        $hostConfig.Privileged -is [bool] -and $hostConfig.Privileged -eq $false) 'root_security_mismatch'
    Assert-NexusCandidate (($hostConfig.CapDrop -join '|') -ceq 'ALL' -and
        @($hostConfig.CapAdd | Where-Object { $null -ne $_ }).Count -eq 0) 'capability_mismatch'
    Assert-NexusCandidate (@($hostConfig.SecurityOpt).Count -eq 1 -and
        $hostConfig.SecurityOpt[0] -ceq 'no-new-privileges:true') 'privilege_escalation_mismatch'
    Assert-NexusCandidate (@($hostConfig.Devices | Where-Object { $null -ne $_ }).Count -eq 0 -and
        @($hostConfig.DeviceRequests | Where-Object { $null -ne $_ }).Count -eq 0) 'device_or_bind_rejected'
    $binds = @()
    if ($null -ne $hostConfig.Binds) { $binds = @($hostConfig.Binds) }
    # Core rule preserved: named-volume bind only, never a host bind or shadow.
    Assert-NexusCandidate ($binds.Count -eq 0 -or (
        $hostConfig.Binds -is [Array] -and $binds.Count -eq 1 -and
        $Plan.volume -cmatch '\Anexus-[a-z0-9][a-z0-9_.-]{0,70}\z' -and
        $binds[0] -is [string] -and $binds[0] -ceq "$($Plan.volume):/var/lib/nexus:rw" -and
        @($hostConfig.Mounts | Where-Object { $null -ne $_ }).Count -eq 0
    )) 'device_or_bind_rejected'
    $tmpfs = @($hostConfig.Tmpfs.PSObject.Properties)
    Assert-NexusCandidate ($tmpfs.Count -eq 1 -and $tmpfs[0].Name -ceq '/tmp' -and
        $tmpfs[0].Value -ceq 'rw,noexec,nosuid,size=32m') 'tmpfs_mismatch'
    Assert-NexusCandidate ($hostConfig.PidsLimit -eq 128 -and $hostConfig.Memory -eq 536870912 -and
        $hostConfig.NanoCpus -eq 1000000000) 'resource_limit_mismatch'
    $ports = @($hostConfig.PortBindings.PSObject.Properties)
    $binding = @($hostConfig.PortBindings.'8766/tcp')
    Assert-NexusCandidate ($ports.Count -eq 1 -and $ports[0].Name -ceq '8766/tcp' -and $binding.Count -eq 1 -and
        $binding[0].HostIp -ceq '127.0.0.1' -and $binding[0].HostPort -ceq [string]$Plan.port) 'publication_mismatch'
    $mounts = @($Info.Mounts)
    Assert-NexusCandidate ($mounts.Count -eq 1 -and $mounts[0].Type -ceq 'volume' -and
        $mounts[0].Name -ceq $Plan.volume -and $mounts[0].Destination -ceq '/var/lib/nexus' -and
        $mounts[0].RW -is [bool] -and $mounts[0].RW -eq $true) 'observed_state_volume_mismatch'
    Assert-NexusCandidate ($hostConfig.NetworkMode -ceq $Plan.network) 'network_mismatch'
    $networks = @($Info.NetworkSettings.Networks.PSObject.Properties)
    Assert-NexusCandidate ($networks.Count -eq 1 -and $networks[0].Name -ceq $Plan.network) 'network_membership_mismatch'
}

# ============================================================================
# NEW storage profile (2026-12-13): current-profile Docker data storage check
# for the password-first pin only. The legacy G: gate in the core is untouched
# and still governs legacy launchers; this overlay replaces Test-NexusCandidateStorage
# for this launcher only. All OS sources are discovered at run time from trusted
# Windows APIs; no drive letter is hardcoded and no caller-supplied value can
# select or relax the source. Docker/WSL are never moved or reconfigured here.
# ============================================================================

function Get-NexusCurrentStorageKnownRoamingFolder {
    # OS-known Roaming AppData via SHGetFolderPathW (CSIDL_APPDATA 0x1A). The
    # caller-overridable APPDATA environment variable is never read here.
    if (-not ('NexusCandidateKnownFolder' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class NexusCandidateKnownFolder {
    [DllImport("shell32.dll", CharSet=CharSet.Unicode)]
    public static extern int SHGetFolderPathW(IntPtr a, int b, IntPtr c, int d, StringBuilder e);
}
'@
    }
    $folder = New-Object Text.StringBuilder(32768)
    Assert-NexusCandidate ([NexusCandidateKnownFolder]::SHGetFolderPathW(
        [IntPtr]::Zero, 0x1A, [IntPtr]::Zero, 0, $folder) -eq 0) 'known_folder_unknown'
    return $folder.ToString()
}

function Get-NexusCurrentStorageKnownLocalFolder {
    # OS-known LocalAppData via SHGetFolderPathW (CSIDL_LOCAL_APPDATA 0x1C).
    # The caller-overridable LOCALAPPDATA environment variable is never read.
    if (-not ('NexusCandidateKnownFolder' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class NexusCandidateKnownFolder {
    [DllImport("shell32.dll", CharSet=CharSet.Unicode)]
    public static extern int SHGetFolderPathW(IntPtr a, int b, IntPtr c, int d, StringBuilder e);
}
'@
    }
    $folder = New-Object Text.StringBuilder(32768)
    Assert-NexusCandidate ([NexusCandidateKnownFolder]::SHGetFolderPathW(
        [IntPtr]::Zero, 0x1C, [IntPtr]::Zero, 0, $folder) -eq 0) 'known_folder_unknown'
    return $folder.ToString()
}

function Get-NexusCurrentStorageDrive {
    # Single drive-metadata seam: builds the real OS DriveInfo for a drive root.
    # PowerShell 5.1 runs on .NET Framework, whose DriveInfo does not expose the
    # IsSystem property, so IsSystem is computed from the OS-provided Windows
    # directory location instead (trusted API; never caller input). If the system
    # location cannot be observed, the check fails closed as a rejection.
    # Offline storage tests replace this function with fabricated drive metadata;
    # on a real host this always returns the OS source, never caller input.
    param([string]$Root)
    $drive = $null
    try { $drive = New-Object IO.DriveInfo($Root) } catch { throw 'storage_drive_unavailable' }
    $systemFolder = $null
    try { $systemFolder = [Environment]::GetFolderPath([Environment+SpecialFolder]::Windows) }
    catch { throw 'storage_system_drive_rejected' }
    if ($systemFolder -notmatch '^([A-Za-z]):\\') { throw 'storage_system_drive_rejected' }
    $systemRoot = $Matches[1] + ':\'
    return [pscustomobject]@{
        IsReady = $drive.IsReady
        DriveType = $drive.DriveType
        AvailableFreeSpace = $drive.AvailableFreeSpace
        IsSystem = ($Root.TrimEnd('\') -ceq $systemRoot.TrimEnd('\'))
    }
}

function Get-NexusCurrentStorageSettingsDistroDir {
    # Reads only the selected CustomWslDistroDir field of Docker's
    # settings-store.json under the OS-known Roaming folder. The full file is
    # never printed, logged or returned; other fields (potentially sensitive)
    # are not read. Strict JSON: missing file, unparseable JSON, missing field
    # or wrong type all fail closed.
    $folder = Get-NexusCurrentStorageKnownRoamingFolder
    $settings = Join-Path $folder 'Docker\settings-store.json'
    Assert-NexusCandidate (Test-Path -LiteralPath $settings -PathType Leaf) 'docker_settings_store_missing'
    $json = $null
    try { $json = [IO.File]::ReadAllText($settings) | ConvertFrom-Json }
    catch { throw 'docker_settings_store_unparsable' }
    Assert-NexusCandidate ($null -ne $json -and $json.PSObject.Properties.Name -ccontains 'CustomWslDistroDir') 'docker_settings_distro_field_missing'
    $value = $json.CustomWslDistroDir
    Assert-NexusCandidate ($value -is [string] -and $value.Length -gt 0) 'docker_settings_distro_field_invalid'
    return $value
}

function Get-NexusCurrentStorageLxssDockerDesktop {
    # HKCU Lxss registry: exactly one docker-desktop WSL2 distro entry.
    # Returns a single object; zero, multiple or malformed entries fail closed.
    Assert-NexusCandidate (Test-Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss') 'docker_storage_registry_missing'
    $entries = @(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss' -ErrorAction Stop |
        ForEach-Object { Get-ItemProperty $_.PSPath } |
        Where-Object { $_.DistributionName -ceq 'docker-desktop' })
    Assert-NexusCandidate ($entries.Count -eq 1) 'docker_storage_registry_ambiguous'
    $entry = $entries[0]
    Assert-NexusCandidate ($entry.BasePath -is [string] -and $entry.BasePath.Length -gt 0) 'docker_storage_registry_basepath_invalid'
    Assert-NexusCandidate ($entry.Version -eq 2) 'docker_storage_registry_not_wsl2'
    return $entry
}

function Test-NexusCurrentStoragePathSafety {
    # Strict lexical safety for a discovered path: absolute, local fixed-drive
    # form only. Rejects UNC, relative, wildcard, ADS, alternate data streams,
    # environment-variable forms, device/\\?\ prefixes and non-fixed drives.
    param([string]$Path, [string]$FailureCode)
    Assert-NexusCandidate (-not [string]::IsNullOrWhiteSpace($Path)) $FailureCode
    if ($Path -match '[*?\[\]]') { throw $FailureCode }
    if ($Path -match '%') { throw $FailureCode }
    if ($Path -match '^\\\\') { throw $FailureCode }          # UNC / device prefix
    if ($Path -match '^[A-Za-z]:.*:') { throw $FailureCode }  # ADS (colon after drive root)
    $full = $null
    try { $full = [IO.Path]::GetFullPath($Path) } catch { throw $FailureCode }
    if (-not [IO.Path]::IsPathRooted($full)) { throw $FailureCode }
    if ($full -notmatch '^[A-Za-z]:\\') { throw $FailureCode }
    if ($full -match '[*?\[\]]') { throw $FailureCode }
    return $full
}

function Get-NexusCurrentStorageDriveRoot {
    # Returns the drive root (e.g. 'D:\') of an absolute local path, verifying
    # the drive exists and is a non-system FIXED drive. System drive (the drive
    # Windows is installed on) and non-fixed drives (removable/network) are
    # rejected. No drive letter is ever assumed.
    param([string]$FullPath)
    Assert-NexusCandidate ($FullPath -match '^([A-Za-z]):\\') 'storage_drive_root_invalid'
    $root = $Matches[1] + ':\'
    $drive = Get-NexusCurrentStorageDrive $root
    Assert-NexusCandidate ($drive.IsReady -or $drive.DriveType -ne [IO.DriveType]::NoRootDirectory) 'storage_drive_unavailable'
    Assert-NexusCandidate ($drive.DriveType -eq [IO.DriveType]::Fixed) 'storage_drive_not_fixed'
    Assert-NexusCandidate (-not $drive.IsSystem) 'storage_system_drive_rejected'
    return $root
}

function Assert-NexusCurrentStorageNoReparseChain {
    # Every ancestor of the given existing path (inclusive) must be a real
    # directory/file with no reparse point (junction/symlink/one drive).
    param([string]$Path)
    $current = $Path
    while ($true) {
        $item = Get-Item -LiteralPath $current -ErrorAction SilentlyContinue
        Assert-NexusCandidate ($null -ne $item) 'storage_path_not_observed'
        Assert-NexusCandidate (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'storage_reparse_rejected'
        $parent = [IO.Directory]::GetParent($current)
        if ($null -eq $parent -or $parent.FullName -eq $current) { break }
        $current = $parent.FullName
    }
}

function Test-NexusCandidateStorage {
    param([string]$Directory, [bool]$RequireFreeSpace = $true)
    Assert-NexusCandidate ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) 'windows_host_required'
    Assert-NexusCandidate ([IntPtr]::Size -eq 8) 'host_arch_not_qualified'

    # Evidence directory: new, existing non-reparse parent, same drive as the
    # observed Docker data (checked after the data root is discovered).
    Assert-NexusCandidate (-not [string]::IsNullOrWhiteSpace($Directory)) 'evidence_path_not_qualified'
    $full = $null
    try { $full = [IO.Path]::GetFullPath($Directory) } catch { throw 'evidence_path_not_qualified' }
    Assert-NexusCandidate ($full -notmatch '[*?\[\]]') 'evidence_path_not_qualified'
    $parent = [IO.Directory]::GetParent($full)
    Assert-NexusCandidate ($null -ne $parent -and (Test-Path -LiteralPath $parent.FullName -PathType Container)) 'evidence_parent_missing'
    Assert-NexusCurrentStorageNoReparseChain $parent.FullName

    # Trusted OS sources only. The caller's Directory/EvidenceDirectory value is
    # never used to locate Docker data; it is only the evidence location.
    $distroDirRaw = Get-NexusCurrentStorageSettingsDistroDir
    $distroDir = Test-NexusCurrentStoragePathSafety $distroDirRaw 'docker_settings_distro_path_unsafe'
    $dataRoot = Get-NexusCurrentStorageDriveRoot $distroDir
    Assert-NexusCandidate (Test-Path -LiteralPath $distroDir -PathType Container) 'docker_data_root_missing'
    Assert-NexusCurrentStorageNoReparseChain $distroDir

    # Registry corroboration: exactly one docker-desktop WSL2 distro whose
    # BasePath is <distroDir>\main (allowing the documented \\?\ local prefix).
    $lxss = Get-NexusCurrentStorageLxssDockerDesktop
    $basePath = $lxss.BasePath
    if ($basePath -match '^\\\\\?\\(?=[A-Za-z]:\\)') { $basePath = $basePath.Substring(4) }
    Assert-NexusCandidate ($basePath -notmatch '^\\\\') 'docker_storage_registry_basepath_unsafe'
    $expectedMain = $distroDir.TrimEnd('\') + '\main'
    Assert-NexusCandidate ($basePath.TrimEnd('\') -ceq $expectedMain) 'docker_storage_registry_mismatch'

    # Observed data disk: root\disk\docker_data.vhdx must exist as a regular
    # file with no reparse point, and its whole ancestor chain must be clean.
    $vhdx = Join-Path $distroDir 'disk\docker_data.vhdx'
    Assert-NexusCandidate (Test-Path -LiteralPath $vhdx -PathType Leaf) 'docker_data_vhdx_missing'
    $vhdxItem = Get-Item -LiteralPath $vhdx
    Assert-NexusCandidate (($vhdxItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'docker_data_vhdx_reparse_rejected'
    Assert-NexusCurrentStorageNoReparseChain (Join-Path $distroDir 'disk')

    # Legacy default-C VHD must remain absent (preserve original no-C fill).
    # Uses the OS-known LocalAppData folder (CSIDL 0x1C), never an environment
    # override; same boundary as the legacy guard, which stays in the core.
    $legacy = Join-Path (Get-NexusCurrentStorageKnownLocalFolder) 'Docker\wsl'
    if (Test-Path -LiteralPath $legacy) {
        Assert-NexusCandidate (@(Get-ChildItem -LiteralPath $legacy -Filter '*.vhdx' -Recurse -File -ErrorAction Stop).Count -eq 0) 'default_c_docker_vhd_present'
    }

    # Evidence must live on the same non-system FIXED drive as the observed data.
    $evidenceRoot = Get-NexusCurrentStorageDriveRoot $full
    Assert-NexusCandidate ($evidenceRoot -ieq $dataRoot) 'evidence_drive_mismatch'

    if ($RequireFreeSpace) {
        $drive = Get-NexusCurrentStorageDrive $dataRoot
        Assert-NexusCandidate ($drive.AvailableFreeSpace -ge 10GB) 'storage_free_space_insufficient'
    }
}


function Invoke-NexusPasswordFirstCandidate {
    param($ImageId, $InstanceName, $StateVolume, $StateTarget, $Port, $EvidenceDirectory,
          [bool]$ApproveCreation, [bool]$NoBrowser, [bool]$CheckPrerequisites = $false,
          $NetworkSubnet = '')
    $result = Invoke-NexusManagementCandidate $ImageId $InstanceName $StateVolume $StateTarget $Port `
        $EvidenceDirectory $ApproveCreation $NoBrowser $CheckPrerequisites $NetworkSubnet
    # Health-only public result: strip token fields before anything is printed.
    # No password-created, token or bootstrap disclosure is made by this overlay.
    if ($null -ne $result) {
        foreach ($name in @('token_file', 'token_handling')) {
            if ($result.PSObject.Properties.Name -ccontains $name) {
                $result.PSObject.Properties.Remove($name)
            }
        }
    }
    return $result
}

if ($MyInvocation.InvocationName -ne '.') {
    # Use the pre-dot-source captured values: the core's param block may have
    # rebound same-named variables in this shared scope.
    $result = Invoke-NexusPasswordFirstCandidate $script:RequestedImageId $script:RequestedInstanceName `
        $script:RequestedStateVolume $script:RequestedStateTarget $script:RequestedPort `
        $script:RequestedEvidenceDirectory $script:RequestedApproveCreation $script:RequestedNoBrowser `
        $script:RequestedCheckPrerequisites $script:RequestedNetworkSubnet
    $result | ConvertTo-Json -Depth 12
    if ($null -ne $result) { exit $result.exit_code }
    exit 1
}
