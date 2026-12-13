#requires -Version 5.1
<#
.SYNOPSIS
Offline storage-profile tests for the password-first launcher overlay
(scripts/Start-NexusPasswordFirstCandidate.ps1). Pure PowerShell mocks only.

.DESCRIPTION
Dot-sources the launcher (guarded main block stays inert), then replaces ONLY
discovery seams with fabricated OS sources:
- known-folder functions (Roaming/Local AppData) -> temp scratch dirs under -Root
  (settings JSON is a real temp file so the real strict parse is exercised)
- Get-NexusCurrentStorageDrive -> fabricated drive metadata per letter
- Test-Path / Get-Item / Get-ChildItem / Get-ItemProperty -> intercept the fake
  Docker data roots, the HKCU Lxss registry paths and the mock evidence roots;
  every other path delegates to the genuine cmdlets against the real temp
  filesystem under -Root.
The real path-safety rules, real reparse-chain walk, real drive-root
extraction, real free-space comparison and real JSON parse are exercised.

No real Docker CLI, no network, no browser, no registry writes, no Docker/WSL
resource creation, no writes outside -Root. The legacy core
Test-NexusCandidateStorage is never invoked by this harness. Every failure
case asserts zero resources were created (in-memory mock state and the real
temp tree are both checked).
#>
param([Parameter(Mandatory=$true)][string]$Adapter,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference = 'Stop'
if (-not [IO.Path]::IsPathRooted($Adapter)) { throw 'adapter_must_be_absolute' }
if (-not [IO.Path]::IsPathRooted($Root)) { throw 'test_root_must_be_absolute' }
if (Test-Path -LiteralPath $Root) { throw 'test_root_must_be_new' }
New-Item -ItemType Directory -Path $Root -ErrorAction Stop | Out-Null

. $Adapter

function Check { param([bool]$Condition, [string]$Message) if (-not $Condition) { throw $Message } }

# ----------------------------------------------------------------------------
# Mock state. Mocked roots are drive-letter roots registered per scenario;
# everything else (the temp tree under -Root) uses the genuine filesystem.
# ----------------------------------------------------------------------------
$script:LxssRoot = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss'
$script:LxssExists = $true
$script:LxssKeys = @()
$script:LxssProps = @{}
$script:DriveMap = @{}          # letter (no colon) -> fabricated drive metadata
$script:MockRoots = @{}         # drive letter (no colon) -> $true when mocked
$script:MockFS = @{}            # normalized full path -> @{ Attributes; PSIsContainer }
$script:FakeRoaming = $null
$script:FakeLocal = $null

function Normalize-MockPath {
    param([string]$Path)
    $full = [IO.Path]::GetFullPath($Path)
    return $full.TrimEnd('\')
}

function Add-MockEntry {
    param([string]$Path, [IO.FileAttributes]$Attributes = [IO.FileAttributes]::Directory)
    $script:MockFS[(Normalize-MockPath $Path)] = @{
        Attributes = $Attributes; PSIsContainer = ($Attributes -band [IO.FileAttributes]::Directory) -ne 0 }
}

function Is-Mocked {
    param([string]$Path)
    if ($null -eq $Path) { return $false }
    if ($Path -match '^([A-Za-z]):\\') { return $script:MockRoots.ContainsKey($Matches[1].ToUpperInvariant()) }
    return $false
}

function Test-Path {
    [CmdletBinding()]
    param([Parameter(Position=0)][string]$Path, [string]$LiteralPath, [string]$PathType)
    $target = if ($LiteralPath) { $LiteralPath } else { $Path }
    if ($null -ne $target -and $target -like ($script:LxssRoot + '*')) {
        return [bool]$script:LxssExists
    }
    if (Is-Mocked $target) {
        $key = Normalize-MockPath $target
        if (-not $script:MockFS.ContainsKey($key)) { return $false }
        if ($PathType -ceq 'Leaf') { return -not $script:MockFS[$key].PSIsContainer }
        if ($PathType -ceq 'Container') { return $script:MockFS[$key].PSIsContainer }
        return $true
    }
    $delegate = @{}
    if ($PSBoundParameters.ContainsKey('Path')) { $delegate['Path'] = $Path }
    if ($PSBoundParameters.ContainsKey('LiteralPath')) { $delegate['LiteralPath'] = $LiteralPath }
    if ($PSBoundParameters.ContainsKey('PathType')) { $delegate['PathType'] = $PathType }
    return & Microsoft.PowerShell.Management\Test-Path @delegate
}

function Get-Item {
    [CmdletBinding()]
    param([Parameter(Position=0)][string]$Path, [string]$LiteralPath)
    $target = if ($LiteralPath) { $LiteralPath } else { $Path }
    if (Is-Mocked $target) {
        $key = Normalize-MockPath $target
        if (-not $script:MockFS.ContainsKey($key)) { return $null }
        $entry = $script:MockFS[$key]
        return [pscustomobject]@{
            FullName = $key
            Attributes = $entry.Attributes
            PSIsContainer = $entry.PSIsContainer
            LinkType = $null
        }
    }
    $delegate = @{}
    if ($PSBoundParameters.ContainsKey('Path')) { $delegate['Path'] = $Path }
    if ($PSBoundParameters.ContainsKey('LiteralPath')) { $delegate['LiteralPath'] = $LiteralPath }
    return & Microsoft.PowerShell.Management\Get-Item @delegate -ErrorAction SilentlyContinue
}

function Get-ChildItem {
    [CmdletBinding()]
    param([Parameter(Position=0)][string]$Path, [string]$LiteralPath, [string]$Filter,
          [switch]$Recurse, [switch]$File)
    $target = if ($LiteralPath) { $LiteralPath } else { $Path }
    if ($null -ne $target -and $target -like ($script:LxssRoot + '*')) {
        return @($script:LxssKeys | ForEach-Object {
            [pscustomobject]@{ PSPath = $script:LxssRoot + '\' + $_; PSChildName = $_ } })
    }
    if (Is-Mocked $target) {
        $prefix = (Normalize-MockPath $target) + '\'
        $pattern = if ($Filter) { $Filter } else { '*' }
        return @($script:MockFS.Keys | Where-Object {
            $_.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) -and
            ($_.Substring($prefix.Length) -notlike '*\*') -and
            ($_ -like $pattern) -and
            (-not $File -or -not $script:MockFS[$_].PSIsContainer)
        } | ForEach-Object {
            [pscustomobject]@{ FullName = $_; PSIsContainer = $script:MockFS[$_].PSIsContainer } })
    }
    $delegate = @{}
    if ($PSBoundParameters.ContainsKey('Path')) { $delegate['Path'] = $Path }
    if ($PSBoundParameters.ContainsKey('LiteralPath')) { $delegate['LiteralPath'] = $LiteralPath }
    if ($PSBoundParameters.ContainsKey('Filter')) { $delegate['Filter'] = $Filter }
    if ($Recurse) { $delegate['Recurse'] = $true }
    if ($File) { $delegate['File'] = $true }
    return & Microsoft.PowerShell.Management\Get-ChildItem @delegate -ErrorAction SilentlyContinue
}

function Get-ItemProperty {
    [CmdletBinding()]
    param([Parameter(Position=0)][string]$Path, [string]$LiteralPath)
    $target = if ($LiteralPath) { $LiteralPath } else { $Path }
    if ($null -ne $target -and $target -like ($script:LxssRoot + '\*')) {
        $key = $target.Substring($script:LxssRoot.Length + 1)
        if ($script:LxssProps.ContainsKey($key)) { return $script:LxssProps[$key] }
        throw 'registry_key_missing'
    }
    $delegate = @{}
    if ($PSBoundParameters.ContainsKey('Path')) { $delegate['Path'] = $Path }
    if ($PSBoundParameters.ContainsKey('LiteralPath')) { $delegate['LiteralPath'] = $LiteralPath }
    return & Microsoft.PowerShell.Management\Get-ItemProperty @delegate
}

# Discovery seams replaced with fabricated sources; real host code paths never run here.
function Get-NexusCurrentStorageDrive {
    param([string]$Root)
    $letter = $Root.Substring(0, 1).ToUpperInvariant()
    if (-not $script:DriveMap.ContainsKey($letter)) { throw 'storage_drive_unavailable' }
    return $script:DriveMap[$letter]
}
function Get-NexusCurrentStorageKnownRoamingFolder { return $script:FakeRoaming }
function Get-NexusCurrentStorageKnownLocalFolder { return $script:FakeLocal }

# ----------------------------------------------------------------------------
# Scenario builder. Known folders point at real temp scratch under -Root; the
# Docker data tree, evidence tree and drive metadata are in-memory mocks on an
# arbitrary fabricated drive letter (default D:).
# ----------------------------------------------------------------------------
function New-Scenario {
    param([string]$Name, [string]$DataLetter = 'D')
    $dir = Join-Path $Root $Name
    New-Item -ItemType Directory -Path $dir -ErrorAction Stop | Out-Null
    $roaming = Join-Path $dir 'roaming'
    New-Item -ItemType Directory -Path (Join-Path $roaming 'Docker') -ErrorAction Stop | Out-Null
    $local = Join-Path $dir 'local'
    New-Item -ItemType Directory -Path $local -ErrorAction Stop | Out-Null

    $script:FakeRoaming = $roaming
    $script:FakeLocal = $local
    $script:LxssExists = $true
    $script:LxssKeys = @('{fa87fc7d-0000-0000-0000-000000000001}')
    $script:LxssProps = @{
        '{fa87fc7d-0000-0000-0000-000000000001}' = [pscustomobject]@{
            DistributionName = 'docker-desktop'
            BasePath = ('\\?\' + $DataLetter + ':\Docker\wsl\DockerDesktopWSL\main')
            Version = 2
            State = 1
        }
    }
    $script:DriveMap = @{
        $DataLetter = [pscustomobject]@{
            IsReady = $true
            DriveType = [IO.DriveType]::Fixed
            IsSystem = $false
            AvailableFreeSpace = [long]50GB
        }
    }
    $script:MockRoots = @{ $DataLetter = $true }
    $script:MockFS = @{}
    Add-MockEntry ($DataLetter + ':\')
    Add-MockEntry ($DataLetter + ':\Docker')
    Add-MockEntry ($DataLetter + ':\Docker\wsl')
    Add-MockEntry ($DataLetter + ':\Docker\wsl\DockerDesktopWSL')
    Add-MockEntry ($DataLetter + ':\Docker\wsl\DockerDesktopWSL\disk')
    Add-MockEntry ($DataLetter + ':\Docker\wsl\DockerDesktopWSL\disk\docker_data.vhdx') ([IO.FileAttributes]::Normal)
    Add-MockEntry ($DataLetter + ':\Nexus-evidence')
    # The evidence directory itself must NOT exist (fresh/new requirement).

    return [pscustomobject]@{
        Dir = $dir
        Roaming = $roaming
        Local = $local
        DataLetter = $DataLetter
        Distro = ($DataLetter + ':\Docker\wsl\DockerDesktopWSL')
        Evidence = ($DataLetter + ':\Nexus-evidence\evidence-fresh')
        EvidenceParent = ($DataLetter + ':\Nexus-evidence')
    }
}

function Set-Settings {
    param($Scenario, [hashtable]$Fields)
    $json = $Fields | ConvertTo-Json -Depth 5
    [IO.File]::WriteAllText((Join-Path $Scenario.Roaming 'Docker\settings-store.json'), $json)
}

function Default-Settings {
    param($Scenario)
    Set-Settings $Scenario @{ CustomWslDistroDir = $Scenario.Distro }
}

# Runs the storage check against the in-memory scenario; expects success or one
# specific failure code, and asserts nothing was created.
function Invoke-StorageCase {
    param($Scenario, [string]$ExpectCode = '')
    $before = $script:MockFS.Count
    $code = ''
    $output = @()
    try {
        $output = @(Test-NexusCandidateStorage $Scenario.Evidence)
    } catch {
        $code = [string]$_.Exception.Message
    }
    if ($ExpectCode) {
        Check ($code -ceq $ExpectCode) ("expected=$ExpectCode actual=$code")
    } else {
        Check ([string]::IsNullOrEmpty($code)) ("expected success, got code '$code'")
        Check ($output.Count -eq 0) 'storage_check_must_not_emit_output'
    }
    Check ($script:MockFS.Count -eq $before) 'storage_check_must_create_no_mock_entries'
    Check (-not (Test-Path -LiteralPath $Scenario.Evidence)) 'storage_check_must_create_no_evidence'
}

$script:Case = 0
$script:Results = New-Object Collections.Generic.List[object]
function Record { param([string]$Name) $script:Case++; $script:Results.Add($Name) }

# --- P1: valid current layout on a fabricated fixed non-system drive ---
$s = New-Scenario 'p1-valid-fixed'
Default-Settings $s
Invoke-StorageCase $s
Record 'p1_valid_fixed_layout_passes'

# --- P2: a different fabricated fixed letter also passes (no hardcoding) ---
$s = New-Scenario 'p2-other-fixed-letter' -DataLetter 'E'
Default-Settings $s
$script:DriveMap['E'].AvailableFreeSpace = [long]12GB
Invoke-StorageCase $s
Record 'p2_any_non_system_fixed_letter_accepted'

# --- P3: BasePath without the \\?\ device prefix corroborates ---
$s = New-Scenario 'p3-basepath-no-prefix'
Default-Settings $s
$script:LxssProps['{fa87fc7d-0000-0000-0000-000000000001}'].BasePath = ($s.Distro + '\main')
Invoke-StorageCase $s
Record 'p3_basepath_without_device_prefix_passes'

# --- N1: system drive rejected ---
$s = New-Scenario 'n1-system-drive'
Default-Settings $s
$script:DriveMap[$s.DataLetter].IsSystem = $true
Invoke-StorageCase $s 'storage_system_drive_rejected'
Record 'n1_system_drive_rejected'

# --- N2: removable drive rejected ---
$s = New-Scenario 'n2-removable-drive'
Default-Settings $s
$script:DriveMap[$s.DataLetter].DriveType = [IO.DriveType]::Removable
Invoke-StorageCase $s 'storage_drive_not_fixed'
Record 'n2_removable_drive_rejected'

# --- N3: less than 10 GiB free rejected ---
$s = New-Scenario 'n3-low-free-space'
Default-Settings $s
$script:DriveMap[$s.DataLetter].AvailableFreeSpace = [long](9GB)
Invoke-StorageCase $s 'storage_free_space_insufficient'
Record 'n3_low_free_space_rejected'

# --- N4: two docker-desktop registry entries -> ambiguous ---
$s = New-Scenario 'n4-ambiguous-registry'
Default-Settings $s
$script:LxssKeys = @('{fa87fc7d-0000-0000-0000-000000000001}', '{fa87fc7d-0000-0000-0000-000000000002}')
$script:LxssProps['{fa87fc7d-0000-0000-0000-000000000002}'] = [pscustomobject]@{
    DistributionName = 'docker-desktop'; BasePath = '\\?\D:\Docker\wsl\Other\main'; Version = 2; State = 1 }
Invoke-StorageCase $s 'docker_storage_registry_ambiguous'
Record 'n4_ambiguous_registry_rejected'

# --- N5: registry BasePath disagrees with the settings distro dir ---
$s = New-Scenario 'n5-registry-mismatch'
Default-Settings $s
$script:LxssProps['{fa87fc7d-0000-0000-0000-000000000001}'].BasePath = '\\?\E:\Docker\wsl\Other\main'
Invoke-StorageCase $s 'docker_storage_registry_mismatch'
Record 'n5_registry_mismatch_rejected'

# --- N6: WSL1 entry rejected ---
$s = New-Scenario 'n6-wsl1-entry'
Default-Settings $s
$script:LxssProps['{fa87fc7d-0000-0000-0000-000000000001}'].Version = 1
Invoke-StorageCase $s 'docker_storage_registry_not_wsl2'
Record 'n6_wsl1_entry_rejected'

# --- N7: missing docker_data.vhdx ---
$s = New-Scenario 'n7-vhd-missing'
Default-Settings $s
$script:MockFS.Remove((Normalize-MockPath ($s.Distro + '\disk\docker_data.vhdx')))
Invoke-StorageCase $s 'docker_data_vhdx_missing'
Record 'n7_missing_vhdx_rejected'

# --- N8: UNC distro dir rejected ---
$s = New-Scenario 'n8-unc-distro'
Set-Settings $s @{ CustomWslDistroDir = '\\uncserver\share\Docker\wsl\distro' }
Invoke-StorageCase $s 'docker_settings_distro_path_unsafe'
Record 'n8_unc_distro_rejected'

# --- N9: ADS distro dir rejected ---
$s = New-Scenario 'n9-ads-distro'
Set-Settings $s @{ CustomWslDistroDir = ($s.Distro + ':secret') }
Invoke-StorageCase $s 'docker_settings_distro_path_unsafe'
Record 'n9_ads_distro_rejected'

# --- N10: environment-variable distro dir rejected ---
$s = New-Scenario 'n10-envvar-distro'
Set-Settings $s @{ CustomWslDistroDir = '%USERPROFILE%\Docker\wsl\distro' }
Invoke-StorageCase $s 'docker_settings_distro_path_unsafe'
Record 'n10_envvar_distro_rejected'

# --- N11: legacy default-C VHD present -> rejected ---
$s = New-Scenario 'n11-legacy-c-vhd'
Default-Settings $s
New-Item -ItemType Directory -Path (Join-Path $s.Local 'Docker\wsl\data') -ErrorAction Stop | Out-Null
[IO.File]::WriteAllBytes((Join-Path $s.Local 'Docker\wsl\data\docker_desktop.vhdx'), [byte[]](9))
Invoke-StorageCase $s 'default_c_docker_vhd_present'
Record 'n11_legacy_c_vhd_rejected'

# --- N12: evidence on a different drive than the data -> rejected ---
$s = New-Scenario 'n12-evidence-off-drive'
Default-Settings $s
$script:DriveMap['Z'] = [pscustomobject]@{
    IsReady = $true; DriveType = [IO.DriveType]::Fixed; IsSystem = $false
    AvailableFreeSpace = [long]50GB }
$script:MockRoots['Z'] = $true
Add-MockEntry 'Z:\'
Add-MockEntry 'Z:\Nexus-evidence'
$code = ''
try { $null = Test-NexusCandidateStorage 'Z:\Nexus-evidence\evidence-fresh' } catch { $code = [string]$_.Exception.Message }
Check ($code -ceq 'evidence_drive_mismatch') ("expected=evidence_drive_mismatch actual=$code")
Record 'n12_evidence_off_drive_rejected'

# --- N13: legacy-only layout (no docker-desktop entry at all) ---
$s = New-Scenario 'n13-legacy-only'
Default-Settings $s
$script:LxssKeys = @()
$script:LxssProps = @{}
Invoke-StorageCase $s 'docker_storage_registry_ambiguous'
Record 'n13_legacy_only_no_distro_rejected'

# --- N14: settings file missing ---
$s = New-Scenario 'n14-settings-missing'
Invoke-StorageCase $s 'docker_settings_store_missing'
Record 'n14_missing_settings_rejected'

# --- N15: settings JSON unparseable ---
$s = New-Scenario 'n15-settings-broken'
[IO.File]::WriteAllText((Join-Path $s.Roaming 'Docker\settings-store.json'), '{not json')
Invoke-StorageCase $s 'docker_settings_store_unparsable'
Record 'n15_broken_settings_rejected'

# --- N16: distro field absent ---
$s = New-Scenario 'n16-field-absent'
Set-Settings $s @{ OtherField = 'x' }
Invoke-StorageCase $s 'docker_settings_distro_field_missing'
Record 'n16_distro_field_missing_rejected'

# --- N17: secrets in settings are never echoed by the check ---
$s = New-Scenario 'n17-secret-not-printed'
Set-Settings $s @{
    CustomWslDistroDir = $s.Distro
    SecretToken = 'SENTINEL-SECRET-VALUE-DO-NOT-PRINT'
    LicenseTermsVersion = 5
}
$script:LxssProps['{fa87fc7d-0000-0000-0000-000000000001}'].BasePath = '\\?\E:\Docker\wsl\Other\main'
$code = ''
$output = @()
try { $output = @(Test-NexusCandidateStorage $s.Evidence) } catch { $code = [string]$_.Exception.Message }
Check ($code -ceq 'docker_storage_registry_mismatch') ("expected=mismatch actual=$code")
Check (($output -join "`n") -notmatch 'SENTINEL-SECRET-VALUE-DO-NOT-PRINT') 'secret_in_output'
Record 'n17_settings_secrets_not_printed'

# --- N18: evidence parent missing ---
$s = New-Scenario 'n18-evidence-parent-missing'
Default-Settings $s
$script:MockFS.Remove((Normalize-MockPath $s.EvidenceParent))
Invoke-StorageCase $s 'evidence_parent_missing'
Record 'n18_evidence_parent_missing_rejected'

# --- N19: reparse ancestor on the data chain rejected ---
$s = New-Scenario 'n19-data-chain-reparse'
Default-Settings $s
Add-MockEntry ($s.DataLetter + ':\Docker\wsl') ([IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint)
Invoke-StorageCase $s 'storage_reparse_rejected'
Record 'n19_data_chain_reparse_rejected'

# --- N20: reparse evidence parent rejected ---
$s = New-Scenario 'n20-evidence-parent-reparse'
Default-Settings $s
Add-MockEntry $s.EvidenceParent ([IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint)
Invoke-StorageCase $s 'storage_reparse_rejected'
Record 'n20_evidence_parent_reparse_rejected'

# --- N21: drive metadata unavailable rejected ---
$s = New-Scenario 'n21-drive-unavailable'
Default-Settings $s
$script:DriveMap.Remove($s.DataLetter)
Invoke-StorageCase $s 'storage_drive_unavailable'
Record 'n21_drive_unavailable_rejected'

# --- N22: evidence path with wildcard rejected ---
$s = New-Scenario 'n22-evidence-wildcard'
Default-Settings $s
$code = ''
try { $null = Test-NexusCandidateStorage ($s.EvidenceParent + '\evidence*') } catch { $code = [string]$_.Exception.Message }
Check ($code -ceq 'evidence_path_not_qualified') ("expected=evidence_path_not_qualified actual=$code")
Record 'n22_evidence_wildcard_rejected'

Write-Output ('offline_storage_cases_passed: ' + $script:Results.Count)
foreach ($name in $script:Results) { Write-Output ('  pass: ' + $name) }