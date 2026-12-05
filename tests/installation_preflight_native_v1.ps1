#requires -Version 5.1
# Real core functions; explicitly fake external host/Docker/port seams.
param([string]$Core,[string]$Baseline,[string]$Root)
$ErrorActionPreference='Stop'
[void](New-Item -ItemType Directory -Path $Root -ErrorAction Stop)
function Definition {
    param($Path,$Name)
    $tokens=$null;$errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'parse_failed'}
    $node=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $Name},$true))
    if($node.Count -ne 1){throw 'definition_not_unique'}
    return $node[0]
}
foreach($name in @('Assert-NexusCandidate','Get-NexusLaunchPlan','Test-NexusCandidatePrerequisites',
    'Get-NexusPrerequisiteRecovery','Invoke-NexusManagementCandidate')){
    . ([scriptblock]::Create((Definition $Core $name).Extent.Text))
}
$results=New-Object Collections.Generic.List[object]
function Check {param($Value)if(-not $Value){throw 'oracle_failed'}}
function Case {
    param($Name,[scriptblock]$Body)
    & $Body
    $results.Add([pscustomobject]@{name=$Name;status='PASS'})
}
$image='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
$evidence=Join-Path $Root 'absent-evidence'
$script:Calls=New-Object Collections.Generic.List[string]
$script:Failure=''
$oldHost=$env:DOCKER_HOST
$env:DOCKER_HOST=$null
function Test-NexusCandidateStorage {
    param($Directory)
    $script:Calls.Add('storage')
    if($script:Failure -eq 'storage'){throw 'PRIVATE_SENTINEL_STORAGE'}
}
function Invoke-NexusCheckedDocker {
    param([string[]]$Arguments)
    $kind=$Arguments[0]
    Check ($kind -cin @('context','version','image'))
    if($kind -ne 'version'){Check ($Arguments[1] -ceq 'inspect')}
    $script:Calls.Add($kind)
    if($script:Failure -eq $kind){throw 'PRIVATE_SENTINEL_DOCKER'}
    switch($kind){
        context {if($script:Failure -eq 'remote'){'"/remote"'}else{'"npipe:////./pipe/test"'}}
        version {if($script:Failure -eq 'platform'){'{"Os":"windows","Arch":"amd64"}'}else{'{"Os":"linux","Arch":"amd64"}'}}
        image {
            $id=$image;$user='10001:10001';$entry=@('nexus-management');$work='/var/lib/nexus'
            switch($script:Failure){
                image_id {$id='wrong'}
                image_user {$user='0'}
                image_entry {$entry=@('shell')}
                image_work {$work='/wrong'}
            }
            @{Id=$id;Os='linux';Architecture='amd64';Config=@{User=$user;Entrypoint=$entry;WorkingDir=$work}}|ConvertTo-Json -Depth 8 -Compress
        }
    }
}
function Get-NexusDockerObject {
    param($Kind,$Name)
    Check ($Kind -cin @('container','volume','network'))
    $script:Calls.Add($Kind)
    if($script:Failure -eq $Kind){return [pscustomobject]@{Name=$Name}}
    if($script:Failure -eq 'inspection'){throw 'PRIVATE_SENTINEL_INSPECTION'}
    return $null
}
function Test-NexusLoopbackPort {
    param($Port)
    $script:Calls.Add('port')
    if($script:Failure -eq 'port'){throw 'PRIVATE_SENTINEL_PORT'}
}
function Invoke-NexusDocker {throw 'DOCKER_MUTATION_FORBIDDEN'}
function Open-NexusCandidateBrowser {throw 'BROWSER_FORBIDDEN'}
function Write-NexusCandidateEvent {param($Value)}
function Invoke-Review {
    param([bool]$Approve=$false,[bool]$Mode=$true)
    Invoke-NexusManagementCandidate $image 'nexus-preflight' 'nexus-preflight-state' '/var/lib/nexus' 18898 $evidence $Approve $true $Mode
}
try {
    Case 'shared_validation_body_matches_baseline' {
        $old=(Definition $Baseline 'Invoke-NexusManagementCandidate').Extent.Text
        $start=$old.IndexOf('        Test-NexusCandidateStorage $EvidenceDirectory')
        $end=$old.IndexOf('        Test-NexusLoopbackPort $Port',$start)+'        Test-NexusLoopbackPort $Port'.Length
        Check ($start -ge 0 -and $end -gt $start)
        $before=$old.Substring($start,$end-$start)
        $body=(Definition $Core 'Test-NexusCandidatePrerequisites').Body.Extent.Text
        $start=$body.IndexOf('    Test-NexusCandidateStorage $EvidenceDirectory')
        $end=$body.IndexOf('    Test-NexusLoopbackPort $Port',$start)+'    Test-NexusLoopbackPort $Port'.Length
        $after=$body.Substring($start,$end-$start)
        $after=[regex]::Replace($after,'(?m)^\s*\$script:NexusPrerequisitePhase = ''[a-z_]+''\s*\r?\n','')
        Check (([regex]::Replace($before,'\s+',' ').Trim()) -ceq ([regex]::Replace($after,'\s+',' ').Trim()))
    }
    Case 'ready_is_snapshot_without_authority_or_creation' {
        $script:Calls.Clear();$r=Invoke-Review
        Check ($r.outcome -ceq 'PREREQUISITES_VERIFIED' -and -not $r.creation_authorized -and -not $r.resources_created -and -not $r.health_verified -and -not $r.protected_first_access_verified)
        Check (($script:Calls -join '|') -ceq 'storage|context|version|image|container|volume|network|port')
        Check (-not (Test-Path -LiteralPath $evidence))
        Check ($script:NexusEventBuffer.Count -eq 0)
    }
    Case 'old_no_consent_path_stays_plan_only' {
        $script:Calls.Clear();$r=Invoke-Review $false $false
        Check ($r.outcome -ceq 'CONSENT_REQUIRED' -and $r.exit_code -eq 2 -and $script:Calls.Count -eq 0)
    }
    Case 'conflicting_modes_refuse_before_checks' {
        $script:Calls.Clear();$r=Invoke-Review $true $true
        Check ($r.code -ceq 'preflight_creation_conflict' -and $script:Calls.Count -eq 0)
    }
    foreach($pair in @(
        @('storage','storage'),@('context','context'),@('remote','context'),@('version','engine'),@('platform','engine'),
        @('image','image'),@('image_id','image'),@('image_user','image'),@('image_entry','image'),@('image_work','image'),
        @('container','resource_names'),@('volume','resource_names'),@('network','resource_names'),@('inspection','resource_names'),@('port','port'))){
        $failure,$phase=$pair
        Case ('refuse_'+$failure) {
            $script:Failure=$failure;$script:Calls.Clear();$r=Invoke-Review
            Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq ('prerequisite_'+$phase+'_failed') -and $r.phase -ceq $phase)
            Check (-not $r.creation_authorized -and -not $r.resources_created -and -not $r.health_verified)
            Check (($r|ConvertTo-Json -Depth 10) -notmatch 'PRIVATE_SENTINEL')
            Check (-not (Test-Path -LiteralPath $evidence))
        }
    }
    $script:Failure=''
    Case 'host_override_blocks_before_daemon' {
        $script:Calls.Clear();$env:DOCKER_HOST='not-a-real-daemon'
        try {$r=Invoke-Review}finally{$env:DOCKER_HOST=$null}
        Check ($r.phase -ceq 'context' -and ($script:Calls -join '|') -ceq 'storage')
    }
    Case 'existing_evidence_refuses_without_overwrite' {
        [void](New-Item -ItemType Directory -Path $evidence)
        [IO.File]::WriteAllText((Join-Path $evidence 'sentinel'),'preserve')
        $r=Invoke-Review
        Check ($r.phase -ceq 'storage' -and [IO.File]::ReadAllText((Join-Path $evidence 'sentinel')) -ceq 'preserve')
    }
    Case 'approved_launch_rechecks_not_reuses_ready' {
        $script:Failure='storage';$script:Calls.Clear();$r=Invoke-Review $true $false
        Check ($r.outcome -ceq 'BLOCKED' -and $r.cleanup -ceq 'no_container_attempt' -and ($script:Calls -join '|') -ceq 'storage')
    }
    $report=[ordered]@{status='PASS';passed=$results.Count;cases=$results;docker_calls=0;external_seams='FAKE'}
    [IO.File]::WriteAllText((Join-Path $Root 'results.json'),(($report|ConvertTo-Json -Depth 8)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $report | ConvertTo-Json -Depth 8
} finally {$env:DOCKER_HOST=$oldHost}
