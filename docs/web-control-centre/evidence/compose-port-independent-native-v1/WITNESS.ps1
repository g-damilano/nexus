#requires -Version 5.1
# Frozen independent pre-repair witness. Replay permits only relocation of Root.
[CmdletBinding()]
param([string]$Root = 'G:\NexusQualification\compose-port-independent-native-v1')
$ErrorActionPreference = 'Stop'
$inputBundle = 'G:\NexusQualification\compose-port-native-v1\input-bundle'
$names = @('candidate.json','compose.json','README.txt',
    'Prepare-NexusComposePortCandidate.ps1','Start-NexusComposeCandidate.ps1',
    'Start-NexusManagementCandidate.ps1')
$expectedHelper = '93f7b09d927d4a4ca10a7cf8553feef61ba9667c5d417c35c2f50f3c14c38325'
$expectedCore = 'c7037772dbcebab5c134ced5a5caa9550c788aec8191d83ecb16689c2ef8e507'
$utf8 = New-Object Text.UTF8Encoding($false)
function Save-Json {
    param([string]$Path,$Value)
    [IO.File]::WriteAllText($Path, (($Value | ConvertTo-Json -Depth 60) + "`n"), $utf8)
}
function Get-Tree {
    param([string]$Directory)
    return @(Get-ChildItem -LiteralPath $Directory -Force -Recurse |
        Sort-Object FullName | ForEach-Object {
            [ordered]@{ relative = $_.FullName.Substring($Directory.Length).TrimStart('\')
                directory = [bool]$_.PSIsContainer
                sha256 = $(if ($_.PSIsContainer) { $null } else {
                    (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
                }) }
        })
}
function New-Fixture {
    param([string]$Name)
    $case = Join-Path $Root $Name
    [void](New-Item -Path $case -ItemType Directory -ErrorAction Stop)
    $source = Join-Path $case 'source'
    [void](New-Item -Path $source -ItemType Directory -ErrorAction Stop)
    foreach ($name in $names) {
        [IO.File]::Copy((Join-Path $inputBundle $name),(Join-Path $source $name),$false)
    }
    if ((Get-FileHash -LiteralPath (Join-Path $source 'Prepare-NexusComposePortCandidate.ps1')).Hash.ToLowerInvariant() -cne $expectedHelper) {
        throw 'helper_hash_mismatch'
    }
    if ((Get-FileHash -LiteralPath (Join-Path $source 'Start-NexusManagementCandidate.ps1')).Hash.ToLowerInvariant() -cne $expectedCore) {
        throw 'core_hash_mismatch'
    }
    return $source
}
function Get-FreePort {
    param([int]$DifferentFrom)
    $listener = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback,0)
    $listener.Server.ExclusiveAddressUse = $true
    $stopped = $false
    try {
        $listener.Start()
        $selected = [int]$listener.LocalEndpoint.Port
        if ($selected -eq $DifferentFrom -or $selected -lt 1024) {
            throw 'explicit_port_selection_not_usable_no_retry'
        }
    } finally { $listener.Stop(); $stopped = $true }
    $global:WitnessReservations.Add([pscustomobject]@{
        address='127.0.0.1'; requested_port=0; selected_port=$selected; stopped=$stopped
    })
    return $selected
}
function Run-Case {
    param([string]$Name,[string]$AliasSuffix,[bool]$AlterImage=$false)
    $source = New-Fixture $Name
    $manifestPath = Join-Path $source 'candidate.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $imageControl = $null
    if ($AlterImage) {
        $newImage = 'sha256:' + ('a' * 64)
        $composePath = Join-Path $source 'compose.json'
        $compose = Get-Content -LiteralPath $composePath -Raw | ConvertFrom-Json
        $compose.services.management.image = $newImage
        $compose.services.management.labels.'nexus.bundle.image' = $newImage
        Save-Json $composePath $compose
        $manifest.image_id = $newImage
        $manifest.files.'compose.json' = (Get-FileHash -LiteralPath $composePath).Hash.ToLowerInvariant()
        Save-Json $manifestPath $manifest
        $imageControl = [ordered]@{ immutable_image = $newImage
            compose_manifest_hash_binding = ((Get-FileHash -LiteralPath $composePath).Hash.ToLowerInvariant() -ceq $manifest.files.'compose.json')
            compose_manifest_image_binding = ($compose.services.management.image -ceq $manifest.image_id)
            label_image_binding = ($compose.services.management.labels.'nexus.bundle.image' -ceq $manifest.image_id)
            policy_control_kind = 'same core call and image substitution as Compose planner; not full launcher execution' }
    }
    $selected = Get-FreePort ([int]$manifest.port)
    if ($AliasSuffix -eq '') { $destination = Join-Path (Split-Path $source -Parent) 'output' }
    else { $destination = $source + $AliasSuffix + '\derived' }
    $before = @(Get-Tree $source)
    $beforeJson = ConvertTo-Json -InputObject $before -Depth 20 -Compress
    $literalBefore = Test-Path -LiteralPath $destination
    $actualBefore = Test-Path -LiteralPath (Join-Path $source 'derived')
    Save-Json (Join-Path (Split-Path $source -Parent) 'before.json') $before
    . (Join-Path $source 'Prepare-NexusComposePortCandidate.ps1')
    $result = New-NexusComposePortCandidate $source $selected $destination
    if ($AlterImage) {
        # Preparation has loaded the exact core definitions; no startup function
        # is invoked. Reproduce only the launcher's planner call/substitution.
        $rawPlan = Get-NexusLaunchPlan $manifest.image_id $manifest.instance $manifest.state_volume '/var/lib/nexus' $selected
        $composePlan = Get-NexusLaunchPlan 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f' $manifest.instance $manifest.state_volume '/var/lib/nexus' $selected
        if ($composePlan.outcome -ne 'BLOCKED') { $composePlan.image = $manifest.image_id }
        $imageControl.raw_core_plan = $rawPlan
        $imageControl.compose_policy_control_plan = $composePlan
    }
    $after = @(Get-Tree $source)
    $afterJson = ConvertTo-Json -InputObject $after -Depth 20 -Compress
    Save-Json (Join-Path (Split-Path $source -Parent) 'after.json') $after
    $value = [ordered]@{
        name=$Name; source=$source; destination=$destination; alias_suffix=$AliasSuffix
        selected_port=$selected; fullpath=[IO.Path]::GetFullPath($destination)
        lexical_child=$destination.StartsWith($source + '\',[StringComparison]::OrdinalIgnoreCase)
        destination_existed_before=[bool]$literalBefore
        source_child_existed_before=[bool]$actualBefore
        result=$result
        destination_exists_after=[bool](Test-Path -LiteralPath $destination)
        source_child_exists_after=[bool](Test-Path -LiteralPath (Join-Path $source 'derived'))
        source_changed=($beforeJson -cne $afterJson)
        image_control=$imageControl
    }
    Save-Json (Join-Path (Split-Path $source -Parent) 'result.json') $value
    return [pscustomobject]$value
}

if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
    [Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) { throw 'windows_powershell_51_required' }
if ($Root -notmatch '^G:\\NexusQualification\\compose-port-independent-native-v1(?:-[A-Za-z0-9-]+)?$') { throw 'witness_root_scope_rejected' }
if (-not (Test-Path -LiteralPath $Root -PathType Container)) {
    [void](New-Item -Path $Root -ItemType Directory -ErrorAction Stop)
}
$temp = Join-Path $Root 'temp'
[void](New-Item -Path $temp -ItemType Directory -ErrorAction Stop)
$env:TEMP=$temp; $env:TMP=$temp
$global:WitnessReservations = New-Object 'Collections.Generic.List[object]'
$global:WitnessForbidden = New-Object 'Collections.Generic.List[string]'
# Process-local command breakpoints, NOT an OS sandbox or OS-wide proof.
$guards = @(Set-PSBreakpoint -Command @('Invoke-NexusDocker','Invoke-NexusManagementCandidate',
    'Open-NexusCandidateBrowser','Start-Process','Invoke-WebRequest','Invoke-RestMethod',
    'Test-NexusManagementHealth','Test-NexusCandidateStorage','docker','docker.exe') -Action {
        $global:WitnessForbidden.Add('forbidden_command_reached')
        throw 'witness_forbidden_command'
    })
$rows = New-Object 'Collections.Generic.List[object]'
$failure = $null
try {
    $rows.Add((Run-Case 'normal-control' ''))
    $rows.Add((Run-Case 'trailing-dot' '.'))
    $rows.Add((Run-Case 'trailing-space' ' '))
    $rows.Add((Run-Case 'outside-image-control' '' $true))
} catch {
    $failure = $_.Exception.Message
} finally {
    foreach ($guard in $guards) { Remove-PSBreakpoint -Breakpoint $guard }
    $summary = [ordered]@{
        powershell=$PSVersionTable.PSVersion.ToString()
        clr=[Environment]::Version.ToString()
        process_bits=([IntPtr]::Size*8)
        helper_sha256=$expectedHelper; core_sha256=$expectedCore
        witness_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()
        cases=@($rows.ToArray()); reservations=@($global:WitnessReservations.ToArray())
        all_owned_reservations_stopped=(@($global:WitnessReservations | Where-Object { -not $_.stopped }).Count -eq 0)
        forbidden_commands=@($global:WitnessForbidden.ToArray())
        isolation='Process-local guards and fixed source paths, not OS sandbox or OS-wide proof'
        failure=$failure
    }
    Save-Json (Join-Path $Root 'RESULTS.json') $summary
}
if ($failure) { throw 'witness_failed_see_own_results' }
$summary | ConvertTo-Json -Depth 60
