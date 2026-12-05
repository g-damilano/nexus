#requires -Version 5.1
# Real creator helpers and source-path checks; fake storage/core readiness seams.
param([string]$Creator,[string]$Manager,[string]$Root)
$ErrorActionPreference='Stop'
$saved=@{creator=[IO.Path]::GetFullPath($Creator);manager=[IO.Path]::GetFullPath($Manager);root=$Root}
. $saved.manager
[void](New-Item -ItemType Directory -Path $saved.root -ErrorAction Stop)
$tokens=$null;$errors=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($saved.creator,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'creator_parse_failed'}
foreach($name in @('Get-NexusFirstAccessPlan','Get-NexusFirstAccessSources','Test-NexusFirstAccessBundleDestination','Invoke-NexusFirstAccessPreflight')){
    $node=@($tree.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
    if($node.Count -ne 1){throw 'definition_not_unique'}
    . ([scriptblock]::Create($node[0].Extent.Text))
}
$source=Split-Path $saved.creator -Parent
$repository=Split-Path (Split-Path $source -Parent) -Parent
$latest='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
$legacy='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$names=@('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
$results=New-Object Collections.Generic.List[object]
function Check {param($Value)if(-not $Value){throw 'oracle_failed'}}
function Case {
    param($Name,[scriptblock]$Body)
    & $Body|Out-Null
    $results.Add([pscustomobject]@{name=$Name;status='PASS'})
}
$script:Calls=0;$script:StorageCalls=0
function Test-NexusCandidateStorage {param($Path)$script:StorageCalls++;if($script:StorageBlocked){throw 'synthetic_storage_blocked'}}
function Invoke-NexusManagementCandidate {
    param($ImageId,$InstanceName,$StateVolume,$StateTarget,$Port,$EvidenceDirectory,$ApproveCreation,$NoBrowser,$CheckPrerequisites,$NetworkSubnet)
    $script:Calls++
    Check (-not $ApproveCreation -and $NoBrowser -and $CheckPrerequisites -and $StateTarget -ceq '/var/lib/nexus')
    if($script:CoreBlocked){
        return [pscustomobject]@{outcome='BLOCKED';code='prerequisite_port_failed';exit_code=1
            creation_authorized=$false;resources_created=$false;health_verified=$false}
    }
    $script:Seen=@{Image=$ImageId;Name=$InstanceName;Volume=$StateVolume;Port=$Port;Evidence=$EvidenceDirectory;Subnet=$NetworkSubnet}
    return [pscustomobject]@{outcome='PREREQUISITES_VERIFIED';code='snapshot_only_review_then_approve'
        exit_code=0;creation_authorized=$false;resources_created=$false;health_verified=$false;protected_first_access_verified=$false}
}
function Request {
    return @{Image=$latest;Name='nexus-preflight';Volume='nexus-preflight-state';Port=18908
        Evidence=(Join-Path $saved.root 'absent-evidence');Bundle=(Join-Path $saved.root 'absent-bundle')
        Approved=$false;Subnet='10.254.253.64/28';Check=$true}
}
function Preflight {param($R)Invoke-NexusFirstAccessPreflight $R $source $saved.manager $repository}
Case 'request_check_captured_before_dot_manager' {
    Check ($tree.Extent.Text.IndexOf('Check=[bool]$CheckPrerequisites') -lt $tree.Extent.Text.IndexOf('. $manager'))
}
Case 'both_modes_share_source_and_destination_checks_before_writes' {
    $body=@($tree.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.TryStatementAst]})[0].Body.Extent.Text
    Check ($body.IndexOf('Invoke-NexusFirstAccessPreflight') -lt $body.IndexOf('fresh_creation_consent_required'))
    Check ($body.IndexOf('Get-NexusFirstAccessSources') -lt $body.IndexOf('New-Item'))
    Check ($body.Contains('Test-NexusFirstAccessBundleDestination $request.Bundle'))
}
foreach($image in @($legacy,$latest)){
    Case ('exact_image_forward_'+$results.Count) {
        $r=Request;$r.Image=$image
        $a=Preflight $r
        Check ($a.outcome -ceq 'PREREQUISITES_VERIFIED' -and -not $a.creation_authorized -and -not $a.resources_created)
        Check ($script:Seen.Image -ceq $image -and $script:Seen.Subnet -ceq $r.Subnet -and
            $script:Seen.Port -eq $r.Port -and $script:Seen.Name -ceq $r.Name -and
            $script:Seen.Volume -ceq $r.Volume -and $script:Seen.Evidence -ceq $r.Evidence)
    }
}
Case 'approve_conflict_no_storage_or_core_calls' {
    $before=$script:Calls;$storage=$script:StorageCalls;$r=Request;$r.Approved=$true
    $a=Preflight $r
    Check ($a.code -ceq 'preflight_creation_conflict' -and $script:Calls -eq $before -and $script:StorageCalls -eq $storage)
}
Case 'canonical_phase_refusal_is_not_relabelled_success' {
    $script:CoreBlocked=$true
    try{$a=Preflight (Request)}finally{$script:CoreBlocked=$false}
    Check ($a.outcome -ceq 'BLOCKED' -and $a.code -ceq 'prerequisite_port_failed' -and -not $a.resources_created)
}
foreach($kind in @('image','descriptor','subnet')){
    Case ('plan_refusal_'+$kind) {
        $before=$script:Calls;$r=Request
        switch($kind){image{$r.Image=$latest.ToUpperInvariant()}descriptor{$r.Name='../bad'}subnet{$r.Subnet='8.8.8.0/28'}}
        $a=Preflight $r
        Check ($a.code -ceq 'first_access_prerequisite_plan_failed' -and $a.exit_code -eq 1 -and $script:Calls -eq $before)
    }
}
Case 'existing_bundle_refuses_before_core' {
    $before=$script:Calls;$r=Request;$r.Bundle=$saved.root
    $a=Preflight $r
    Check ($a.code -ceq 'first_access_prerequisite_bundle_failed' -and $script:Calls -eq $before)
}
Case 'storage_failure_refuses_without_raw_error' {
    $before=$script:Calls;$script:StorageBlocked=$true
    try{$a=Preflight (Request)}finally{$script:StorageBlocked=$false}
    Check ($a.code -ceq 'first_access_prerequisite_bundle_failed' -and $script:Calls -eq $before -and
        ($a|ConvertTo-Json -Compress) -cnotmatch 'synthetic_storage_blocked')
}
Case 'source_checkout_exact_eight_map' {
    $map=Get-NexusFirstAccessSources $source $saved.manager $repository
    Check ($map.Count -eq 8 -and (($map.Keys -join '|') -ceq ($names -join '|')))
}
$flat=Join-Path $saved.root 'flat'
[void](New-Item -ItemType Directory -Path $flat)
$map=Get-NexusFirstAccessSources $source $saved.manager $repository
foreach($n in $names){[IO.File]::Copy($map[$n],(Join-Path $flat $n),$false)}
Case 'flat_distribution_exact_eight_map' {
    $map=Get-NexusFirstAccessSources $flat (Join-Path $flat 'Manage-NexusManagementCandidate.ps1') (Join-Path $flat 'no-repository')
    Check ($map.Count -eq 8)
    foreach($n in $names){Check ($map[$n] -ceq (Join-Path $flat $n))}
}
foreach($n in $names){
    Case ('missing_source_refuses_'+$n) {
        $from=Join-Path $flat $n;$hidden=$from+'.held'
        [IO.File]::Move($from,$hidden)
        try{
            $accepted=$true
            try{[void](Get-NexusFirstAccessSources $flat (Join-Path $flat 'Manage-NexusManagementCandidate.ps1') (Join-Path $flat 'no-repository'))}
            catch{$accepted=$false}
            Check (-not $accepted)
        }finally{[IO.File]::Move($hidden,$from)}
    }
}
Case 'directory_is_not_source_file' {
    $from=Join-Path $flat 'NativeFirstAccess.cs';$hidden=$from+'.held';[IO.File]::Move($from,$hidden)
    [void](New-Item -ItemType Directory -Path $from)
    try{
        $accepted=$true
        try{[void](Get-NexusFirstAccessSources $flat (Join-Path $flat 'Manage-NexusManagementCandidate.ps1') (Join-Path $flat 'no-repository'))}
        catch{$accepted=$false}
        Check (-not $accepted)
    }finally{[IO.Directory]::Delete($from);[IO.File]::Move($hidden,$from)}
}
Case 'preflight_source_failure_does_not_reach_core' {
    $before=$script:Calls
    $r=Request
    $a=Invoke-NexusFirstAccessPreflight $r (Join-Path $saved.root 'missing-source') $saved.manager $repository
    Check ($a.code -ceq 'first_access_prerequisite_sources_failed' -and $script:Calls -eq $before)
}
Check (-not (Test-Path (Join-Path $saved.root 'absent-bundle')) -and -not (Test-Path (Join-Path $saved.root 'absent-evidence')))
$report=[ordered]@{status='PASS_SCOPED';passed=$results.Count;cases=$results;external_calls=0
    scope='Real source/path/creator-plan helpers; canonical storage/readiness seams mocked. No full creator, Docker, COM, desktop or token execution.'}
[IO.File]::WriteAllText((Join-Path $saved.root 'results.json'),(($report|ConvertTo-Json -Depth 10)+"`n"),(New-Object Text.UTF8Encoding($false)))
$report|ConvertTo-Json -Depth 10
