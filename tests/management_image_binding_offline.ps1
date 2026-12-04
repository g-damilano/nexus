#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Manager,
      [Parameter(Mandatory=$true)][string]$CoreHarness,
      [Parameter(Mandatory=$true)][string]$OwnedHarness,
      [Parameter(Mandatory=$true)][string]$Root,
      [string]$BaselineCore,
      [switch]$Baseline)
$ErrorActionPreference='Stop'
if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
    [IntPtr]::Size -ne 8) { throw 'powershell51_x64_required' }
. $Manager
$old='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$new='sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1'
function Require { param([bool]$OK,[string]$Code) if (-not $OK) { throw $Code } }
if ($Baseline) {
    $script:NexusEventBuffer=New-Object Collections.Generic.List[object]
    $a=Get-NexusLaunchPlan $old 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
    $request=@{Operation='Launch';ImageId=$new;InstanceName='nexus-unit';StateVolume='nexus-unit-state'
        StateTarget='/var/lib/nexus';Port=18772;EvidenceDirectory=(Join-Path $Root 'never-created')
        ApproveCreation=$false;NoBrowser=$true}
    $b=Invoke-NexusOwnedEntry $request
    Require ($a.outcome -ceq 'PLAN_ONLY' -and $b.outcome -ceq 'BLOCKED' -and
        $b.code -ceq 'image_not_qualified' -and $script:NexusEventBuffer.Count -eq 0 -and
        -not (Test-Path $request.EvidenceDirectory)) 'baseline_changed'
    @{outcome='PASS';cases=2;old_plan='PLAN_ONLY';new_entry='BLOCKED'
        new_code=$b.code;real_docker_calls=0;http_calls=0} | ConvertTo-Json
    exit 0
}

# AST source extents, not just function names: every unaffected core function
# must be identical. The Python driver separately proves the complete byte delta.
$errors=$null;$tokens=$null
$beforeAst=[Management.Automation.Language.Parser]::ParseFile($BaselineCore,[ref]$tokens,[ref]$errors)
Require ($errors.Count -eq 0) 'baseline_parse_failed'
$afterAst=[Management.Automation.Language.Parser]::ParseFile($script:NexusOwnedCore,[ref]$tokens,[ref]$errors)
Require ($errors.Count -eq 0) 'candidate_parse_failed'
$predicate={param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst]}
$beforeFunctions=@($beforeAst.FindAll($predicate,$true))
$afterFunctions=@($afterAst.FindAll($predicate,$true))
Require ($beforeFunctions.Count -eq $afterFunctions.Count) 'function_population_changed'
$unchanged=0
foreach($function in $beforeFunctions) {
    $match=@($afterFunctions | Where-Object {$_.Name -ceq $function.Name})
    Require ($match.Count -eq 1) 'function_identity_changed'
    if ($function.Name -cne 'Get-NexusLaunchPlan') {
        Require ($match[0].Extent.Text -ceq $function.Extent.Text) 'unaffected_function_changed'
        $unchanged++
    }
}

# Preserve actual authority functions before loading the existing offline fixtures.
$actual=@{}
foreach($name in @('Get-NexusOwnedHashes','Get-NexusOwnedHostIdentity',
                  'Read-NexusOwnedArtifact','Assert-NexusOwnedKeyAccess')) {
    $actual[$name]=(Get-Item "Function:\$name").ScriptBlock
}
$text=[IO.File]::ReadAllText($OwnedHarness)
$boundary=$text.IndexOf("Owned-Case 'status_running_observation_not_auth_or_persistence'")
Require ($boundary -gt 0) 'owned_fixture_boundary_missing'
. ([scriptblock]::Create($text.Substring(0,$boundary))) -Manager $Manager -CoreHarness $CoreHarness -Root $Root
foreach($name in $actual.Keys) { Set-Item "Function:\$name" $actual[$name] }

function Plan { param($Image) Get-NexusLaunchPlan $Image 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772 }
foreach($image in @($old,$new)) {
    $script:TestImage=$image
    Run-Case ('plan_positive_'+$image.Substring(7,5)) {
        $r=Plan $script:TestImage
        Check ($r.outcome -ceq 'PLAN_ONLY' -and $r.image -ceq $script:TestImage -and
            -not $r.launch_authorized -and -not $r.persistence_verified) 'positive_plan_changed'
        $request=@{Operation='Launch';ImageId=$script:TestImage;InstanceName='nexus-unit'
            StateVolume='nexus-unit-state';StateTarget='/var/lib/nexus';Port=18772
            EvidenceDirectory=(Join-Path $Root ('never-created-'+$script:Case))
            ApproveCreation=$false;NoBrowser=$true}
        $entry=Invoke-NexusOwnedEntry $request
        Check ($entry.outcome -ceq 'CONSENT_REQUIRED' -and $script:Calls.Count -eq 0 -and
            -not (Test-Path $request.EvidenceDirectory)) 'entry_eligibility_or_consent_changed'
    }
}
$bad=@(
    @{name='unknown_sha';value=('sha256:'+('a'*64))},
    @{name='tag';value='nexus:latest'},
    @{name='repo_digest';value=('nexus@'+$new)},
    @{name='prefix';value=('x'+$new)},
    @{name='trailing_space';value=($new+' ')},
    @{name='trailing_lf';value=($new+"`n")},
    @{name='uppercase';value=$new.ToUpperInvariant()},
    @{name='short';value=$new.Substring(0,70)},
    @{name='empty';value=''},
    @{name='null';value=$null},
    @{name='number';value=1},
    @{name='boolean';value=$true},
    @{name='array_one';value=@($new)},
    @{name='array_both';value=@($old,$new)},
    @{name='array_mixed';value=@($new,'bad')},
    @{name='object';value=[pscustomobject]@{image=$new}}
)
foreach($item in $bad) {
    $script:BadImage=$item.value
    Run-Case ('plan_reject_'+$item.name) {
        $r=Plan $script:BadImage
        Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq 'image_not_qualified' -and
            $script:Calls.Count -eq 0) 'unqualified_image_accepted'
    }
}
foreach($image in @($old,$new)) {
    foreach($position in @('begin','middle','end')) {
        $script:OrdinalVariant=switch($position) {
            'begin' { [string][char]0+$image }
            'middle' { $image.Insert(20,[string][char]0) }
            'end' { $image+[char]0 }
        }
        $script:OrdinalCanonical=$image
        Run-Case ('ordinal_nul_'+$image.Substring(7,5)+'_'+$position) {
            Check (-not [string]::Equals($script:OrdinalCanonical,$script:OrdinalVariant,
                [StringComparison]::Ordinal)) 'ordinal_fixture_not_distinct'
            $r=Plan $script:OrdinalVariant
            Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq 'image_not_qualified' -and
                $script:Calls.Count -eq 0) 'ordinal_nul_variant_accepted'
        }
    }
}
foreach($item in @(
    @{name='zero_width_space';canonical=$new;value=$new.Insert(20,[string][char]0x200b)},
    @{name='soft_hyphen';canonical=$old;value=$old.Insert(20,[string][char]0x00ad)}
)) {
    $script:OrdinalVariant=$item.value
    $script:OrdinalCanonical=$item.canonical
    Run-Case ('ordinal_ignorable_'+$item.name) {
        Check (-not [string]::Equals($script:OrdinalCanonical,$script:OrdinalVariant,
            [StringComparison]::Ordinal)) 'ordinal_fixture_not_distinct'
        $r=Plan $script:OrdinalVariant
        Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq 'image_not_qualified' -and
            $script:Calls.Count -eq 0) 'ordinal_ignorable_variant_accepted'
    }
}
foreach($item in @(
    @{name='missing_state';args=@($new,'nexus-unit','','/var/lib/nexus',18772);code='explicit_state_volume_missing'},
    @{name='wrong_target';args=@($new,'nexus-unit','nexus-unit-state','/wrong',18772);code='state_destination_mismatch'},
    @{name='bad_state';args=@($new,'nexus-unit','foreign','/var/lib/nexus',18772);code='state_name_rejected'},
    @{name='bad_instance';args=@($new,'foreign','nexus-unit-state','/var/lib/nexus',18772);code='instance_name_rejected'},
    @{name='low_port';args=@($new,'nexus-unit','nexus-unit-state','/var/lib/nexus',1023);code='port_rejected'},
    @{name='high_port';args=@($new,'nexus-unit','nexus-unit-state','/var/lib/nexus',65536);code='port_rejected'}
)) {
    $script:BadPlan=$item
    Run-Case ('plan_reject_'+$item.name) {
        $args=$script:BadPlan.args
        $r=Get-NexusLaunchPlan @args
        Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq $script:BadPlan.code -and
            $script:Calls.Count -eq 0) 'plan_guard_changed'
    }
}

function Fresh-Authority {
    param([string]$Image)
    $script:QualifiedImage=$Image
    $script:Plan=Plan $Image
    Setup-Owned
    $directory=Join-Path $Root ('authority-'+$script:Case)
    New-Item -ItemType Directory $directory -ErrorAction Stop | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $directory 'events-private.jsonl'),$script:LaunchBytes)
    $result=[pscustomobject]@{outcome='MANAGEMENT_HEALTH_VERIFIED';volume=$script:Plan.volume
        container=$script:Plan.container;container_id=$script:Container.Id;nonce=('1'*32)}
    $script:ManifestPath=New-NexusOwnedManifest $result $script:Plan $directory
}
function Authority-Bytes {
    $directory=Split-Path $script:ManifestPath -Parent
    return (@('ownership.json','ownership.mac','ownership.key','events-private.jsonl') | ForEach-Object {
        [Convert]::ToBase64String([IO.File]::ReadAllBytes((Join-Path $directory $_)))
    }) -join '|'
}
foreach($image in @($old,$new)) {
    $script:TestImage=$image
    Owned-Case ('fresh_actual_authority_restart_'+$image.Substring(7,5)) {
        Fresh-Authority $script:TestImage
        $before=Authority-Bytes
        $read=Read-NexusOwnedManifest $script:ManifestPath
        Check ($read.plan.image -ceq $script:TestImage -and
            $read.data.core_sha256 -ceq (Get-NexusOwnedHashes).core) 'fresh_source_readback_failed'
        $stop=Owned 'Stop'
        $start=Owned 'Start'
        Check ($stop.outcome -ceq 'OWNED_OBSERVATION' -and -not $stop.running_observed -and
            $start.outcome -ceq 'OWNED_OBSERVATION' -and $start.running_observed -and $start.health_verified -and
            -not $start.auth_verified -and -not $start.persistence_verified -and
            (Count-Call 'container' 'start') -eq 1 -and (Count-Call 'container' 'stop') -eq 1 -and
            (Authority-Bytes) -ceq $before) 'owned_restart_or_immutable_authority_failed'
    }
}
foreach($mode in @('mac','edited_image','signed_unknown','source_stale','wrong_host','launch_changed')) {
    $script:FailureMode=$mode
    Owned-Case ('fresh_authority_refusal_'+$mode) {
        Fresh-Authority $new
        # Never edit the actual writer's read-only authority. Construct a separate
        # negative synthetic fixture before its first write, with its own fresh key.
        $issuedPath=$script:ManifestPath
        $issuedBefore=Authority-Bytes
        $data=[IO.File]::ReadAllText($issuedPath) | ConvertFrom-Json
        $launch=[IO.File]::ReadAllBytes((Join-Path (Split-Path $issuedPath -Parent) 'events-private.jsonl'))
        $directory=Join-Path $Root ('negative-'+$script:Case)
        New-Item -ItemType Directory $directory -ErrorAction Stop | Out-Null
        $path=Join-Path $directory 'ownership.json'
        $data.evidence_directory=$directory
        $key=New-NexusOwnedKey
        $originalBytes=[Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Depth 10 -Compress))
        $originalMac=Get-NexusOwnedMac $originalBytes $key
        switch($script:FailureMode) {
            'edited_image' {$data.image=$old}
            'signed_unknown' {$data.image='sha256:'+('a'*64)}
            'source_stale' {$data.core_sha256='f8ca6b5406d3c32d845239b8dadcbe14cef757bf0b0aac698b6f452e1f898846'}
            'wrong_host' {$data.machine_guid='synthetic-other-host'}
        }
        if ($script:FailureMode -eq 'launch_changed') {
            $launch=[Text.Encoding]::UTF8.GetBytes('{"kind":"changed"}')
        }
        $bytes=[Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Depth 10 -Compress))
        try {
            if ($script:FailureMode -eq 'mac') {
                $mac=New-Object byte[] 32
            } elseif ($script:FailureMode -ne 'edited_image') {
                $mac=Get-NexusOwnedMac $bytes $key
            } else { $mac=$originalMac }
            Write-NexusOwnedArtifact (Join-Path $directory 'ownership.key') $key
            Write-NexusOwnedArtifact (Join-Path $directory 'ownership.mac') $mac
            Write-NexusOwnedArtifact (Join-Path $directory 'events-private.jsonl') $launch
            Write-NexusOwnedArtifact $path $bytes
        } finally { [Array]::Clear($key,0,$key.Length) }
        $script:ManifestPath=$path
        $before=Authority-Bytes
        $r=Owned 'Stop'
        $expected=switch($script:FailureMode) {
            'mac' {'owned_attestation_mismatch'}
            'edited_image' {'owned_attestation_mismatch'}
            'signed_unknown' {'owned_manifest_contract_mismatch'}
            'source_stale' {'owned_source_authority_stale'}
            'wrong_host' {'owned_host_or_user_mismatch'}
            'launch_changed' {'owned_launch_evidence_mismatch'}
        }
        Check ($r.outcome -ceq 'UNKNOWN' -and $r.code -ceq $expected -and (No-StateCalls) -and
            (Authority-Bytes) -ceq $before) 'authority_refusal_or_no_refresh_failed'
        $script:ManifestPath=$issuedPath
        Check ((Authority-Bytes) -ceq $issuedBefore) 'issued_authority_changed'
    }
}
[pscustomobject]@{outcome='PASS';cases=$script:Results.Count;results=$script:Results.ToArray()
    actual_host_source_hmac_file_security_reader=$true;real_docker_calls=0;http_calls=0
    unchanged_core_function_ast_extents=$unchanged
    scope='Existing Docker/network/storage mocks; actual native private fixture authority only'} |
    ConvertTo-Json -Depth 12
