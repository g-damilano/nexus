#requires -Version 5.1
# Separate continuation. WITNESS.ps1 and its first-run fixtures remain untouched.
[CmdletBinding()]
param([string]$Root='G:\NexusQualification\compose-port-independent-native-v1')
$ErrorActionPreference='Stop'
if ($Root -notmatch '^G:\\NexusQualification\\compose-port-independent-native-v1(?:-[A-Za-z0-9-]+)?$') { throw 'root_scope' }
if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) { throw 'ps51_required' }
$case=Join-Path $Root 'r2-control-complete'
[void](New-Item -Path $case -ItemType Directory -ErrorAction Stop)
$temp=Join-Path $case 'temp'
[void](New-Item -Path $temp -ItemType Directory -ErrorAction Stop)
$env:TEMP=$temp; $env:TMP=$temp
$source=Join-Path $case 'source'
[void](New-Item -Path $source -ItemType Directory -ErrorAction Stop)
$names=@('candidate.json','compose.json','README.txt','Prepare-NexusComposePortCandidate.ps1',
    'Start-NexusComposeCandidate.ps1','Start-NexusManagementCandidate.ps1')
foreach($name in $names) {
    [IO.File]::Copy((Join-Path 'G:\NexusQualification\compose-port-native-v1\input-bundle' $name),
        (Join-Path $source $name),$false)
}
function Snapshot {
    return @(Get-ChildItem -LiteralPath $source -Force -Recurse | Sort-Object FullName |
        ForEach-Object {
            [ordered]@{relative=$_.FullName.Substring($source.Length).TrimStart('\')
                directory=[bool]$_.PSIsContainer
                sha256=$(if($_.PSIsContainer){$null}else{(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()})}
        })
}
$encoding=New-Object Text.UTF8Encoding($false)
function Save {
    param([string]$Path,$Value)
    [IO.File]::WriteAllText($Path,(($Value|ConvertTo-Json -Depth 60)+"`n"),$encoding)
}
$helperHash=(Get-FileHash -LiteralPath (Join-Path $source 'Prepare-NexusComposePortCandidate.ps1')).Hash.ToLowerInvariant()
$coreHash=(Get-FileHash -LiteralPath (Join-Path $source 'Start-NexusManagementCandidate.ps1')).Hash.ToLowerInvariant()
if($helperHash -cne '93f7b09d927d4a4ca10a7cf8553feef61ba9667c5d417c35c2f50f3c14c38325' -or
   $coreHash -cne 'c7037772dbcebab5c134ced5a5caa9550c788aec8191d83ecb16689c2ef8e507') {throw 'source_hash_mismatch'}
$manifestPath=Join-Path $source 'candidate.json'
$composePath=Join-Path $source 'compose.json'
$manifest=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
$compose=Get-Content -LiteralPath $composePath -Raw|ConvertFrom-Json
$image='sha256:'+('a'*64)
$compose.services.management.image=$image
$compose.services.management.labels.'nexus.bundle.image'=$image
Save $composePath $compose
$manifest.image_id=$image
$manifest.files.'compose.json'=(Get-FileHash -LiteralPath $composePath).Hash.ToLowerInvariant()
Save $manifestPath $manifest
$before=@(Snapshot)
Save (Join-Path $case 'before.json') $before
$beforeText=ConvertTo-Json -InputObject $before -Depth 20 -Compress
$global:R2Forbidden=New-Object 'Collections.Generic.List[string]'
$guards=@(Set-PSBreakpoint -Command @('Invoke-NexusDocker','Invoke-NexusManagementCandidate',
    'Open-NexusCandidateBrowser','Start-Process','Invoke-WebRequest','Invoke-RestMethod',
    'Test-NexusManagementHealth','Test-NexusCandidateStorage','docker','docker.exe') -Action {
        $global:R2Forbidden.Add('forbidden_command_reached'); throw 'forbidden_command'
    })
$listener=New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback,0)
$listener.Server.ExclusiveAddressUse=$true
$stopped=$false
try {
    $listener.Start()
    $selected=[int]$listener.LocalEndpoint.Port
    if($selected -eq $manifest.port -or $selected -lt 1024) {throw 'selected_port_unusable_no_retry'}
} finally {$listener.Stop();$stopped=$true}
$failure=$null
$prep=$null; $rawPlan=$null; $policyPlan=$null
try {
    # Core definitions only. Do not source or invoke the Compose entry script.
    . (Join-Path $source 'Start-NexusManagementCandidate.ps1')
    . (Join-Path $source 'Prepare-NexusComposePortCandidate.ps1')
    $rawPlan=Get-NexusLaunchPlan $image $manifest.instance $manifest.state_volume '/var/lib/nexus' $selected
    # Exact planner call/substitution used by current Compose wrapper; this is
    # deliberately not evidence of executing its whole launcher.
    $policyPlan=Get-NexusLaunchPlan 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f' $manifest.instance $manifest.state_volume '/var/lib/nexus' $selected
    if($policyPlan.outcome -ne 'BLOCKED') {$policyPlan.image=$image}
    $prep=New-NexusComposePortCandidate $source $selected (Join-Path $case 'output')
} catch {$failure=$_.Exception.Message}
finally {
    foreach($guard in $guards){Remove-PSBreakpoint -Breakpoint $guard}
    $after=@(Snapshot)
    Save (Join-Path $case 'after.json') $after
    $afterText=ConvertTo-Json -InputObject $after -Depth 20 -Compress
    $value=[ordered]@{powershell=$PSVersionTable.PSVersion.ToString();clr=[Environment]::Version.ToString()
        helper_sha256=$helperHash;core_sha256=$coreHash
        witness_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()
        selected_port=$selected;owned_reservation_stopped=$stopped
        all_manifest_artifact_checksums_valid=(@($manifest.files.PSObject.Properties|Where-Object{
            (Get-FileHash -LiteralPath (Join-Path $source $_.Name)).Hash.ToLowerInvariant() -cne $_.Value
        }).Count -eq 0)
        immutable_image_syntax_valid=($image -cmatch '^sha256:[0-9a-f]{64}$')
        compose_manifest_image_binding=($compose.services.management.image -ceq $manifest.image_id)
        label_image_binding=($compose.services.management.labels.'nexus.bundle.image' -ceq $manifest.image_id)
        raw_core_plan=$rawPlan;compose_policy_control=$policyPlan;preparation=$prep
        policy_control_kind='same core call/substitution as Compose planner; full launcher NOT executed'
        output_exists=[bool](Test-Path -LiteralPath (Join-Path $case 'output'))
        source_changed=($beforeText -cne $afterText)
        forbidden_commands=@($global:R2Forbidden.ToArray());failure=$failure
        isolation='process-local guards and fixed source paths, not OS sandbox or OS-wide proof'}
    Save (Join-Path $case 'RESULTS.json') $value
}
if($failure){throw 'r2_failed_see_own_results'}
$value|ConvertTo-Json -Depth 60
