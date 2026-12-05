# Offline reviewer witnesses: AST function loading only; external seams are fake.
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
function Ast($path) {
    $tokens=$null;$errors=$null
    $a=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'parse_error'}
    return $a
}
$core=Ast "$root/source/Start-NexusManagementCandidate.ps1"
$base=Ast "$root/baseline-core.ps1"
$compose=Ast "$root/source/Start-NexusComposeCandidate.ps1"
function Def($a,$name) {
    $nodes=@($a.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
    if($nodes.Count -ne 1){throw 'definition_count'}
    return $nodes[0].Extent.Text
}
foreach($name in @('Assert-NexusCandidate','Get-NexusLaunchPlan','Write-NexusCandidateEvent',
    'Test-NexusCandidatePrerequisites','Get-NexusPrerequisiteRecovery','Invoke-NexusManagementCandidate')){
    . ([scriptblock]::Create((Def $core $name)))
}
$rows=New-Object Collections.Generic.List[object]
function Check($condition){if(-not $condition){throw 'independent_oracle_failed'}}
function Case($name,[scriptblock]$body){
    try{& $body;$rows.Add(@{name=$name;status='PASS'})}
    catch{
        @{name=$name;status='FAIL';error='independent_oracle_failed'}|ConvertTo-Json|Add-Content -LiteralPath "$root/independent-native-failures.jsonl"
        throw ("witness_failed_"+$name)
    }
}
$script:Calls=New-Object Collections.Generic.List[string]
$script:Fault=''
$script:Qualified='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
function Test-NexusCandidateStorage($Directory){
    $script:Calls.Add('storage')
    if($script:Fault -eq 'storage'){throw 'private-sentinel-storage'}
}
function Invoke-NexusCheckedDocker([string[]]$Arguments){
    $kind=$Arguments[0]
    Check ($kind -cin @('context','version','image'))
    $script:Calls.Add($kind)
    Write-NexusCandidateEvent @{private='private-sentinel-daemon';kind=$kind}
    if($script:Fault -eq ('throw_'+$kind)){throw 'private-sentinel-daemon'}
    switch($kind){
        context {
            if($script:Fault -eq 'context_json'){return 'private-sentinel-not-json'}
            if($script:Fault -eq 'context_null'){return 'null'}
            return '"npipe:////./pipe/fake"'
        }
        version {
            if($script:Fault -eq 'engine_arch'){return '{"Os":"linux","Arch":"arm64"}'}
            if($script:Fault -eq 'engine_null'){return 'null'}
            return '{"Os":"linux","Arch":"amd64"}'
        }
        image {
            if($script:Fault -eq 'image_json'){return 'private-sentinel-not-json'}
            $os='linux';$arch='amd64'
            if($script:Fault -eq 'image_os'){$os='windows'}
            if($script:Fault -eq 'image_arch'){$arch='arm64'}
            return (@{Id=$script:Qualified;Os=$os;Architecture=$arch;Config=@{
                User='10001:10001';Entrypoint=@('nexus-management');WorkingDir='/var/lib/nexus'
            }}|ConvertTo-Json -Depth 6)
        }
    }
}
function Get-NexusDockerObject($Kind,$Name){
    $script:Calls.Add($Kind)
    Write-NexusCandidateEvent @{private='private-sentinel-object'}
    if($script:Fault -eq 'network_json' -and $Kind -eq 'network'){throw 'private-sentinel-object'}
    return $null
}
function Test-NexusLoopbackPort($Port){$script:Calls.Add('port')}
function Invoke-NexusDocker {throw 'REAL_DOCKER_FORBIDDEN'}
function Open-NexusCandidateBrowser {throw 'BROWSER_FORBIDDEN'}
function Invoke-Review {
    Invoke-NexusManagementCandidate $script:Qualified 'nexus-independent' 'nexus-independent-state' '/var/lib/nexus' 18898 "$root/not-created" $false $false $true
}
$oldHost=$env:DOCKER_HOST
$env:DOCKER_HOST=$null
try{
    Case 'creation_tail_newline_normalized_identity_after_extraction' {
        $old=Def $base 'Invoke-NexusManagementCandidate'
        $new=Def $core 'Invoke-NexusManagementCandidate'
        $marker='        New-Item -ItemType Directory -Path $EvidenceDirectory'
        Check ($old.Substring($old.IndexOf($marker)).Replace("`r`n","`n") -ceq $new.Substring($new.IndexOf($marker)).Replace("`r`n","`n"))
    }
    Case 'snapshot_discards_actual_event_buffer_and_previous_sink' {
        $script:NexusEvidence="$root/forbidden-prior-sink"
        $r=Invoke-Review
        Check ($r.outcome -ceq 'PREREQUISITES_VERIFIED')
        Check ($script:NexusEventBuffer.Count -eq 0 -and $null -eq $script:NexusEvidence)
        Check (-not (Test-Path -LiteralPath "$root/forbidden-prior-sink"))
        Check (-not (Test-Path -LiteralPath "$root/not-created"))
        Check (($r|ConvertTo-Json -Depth 12) -notmatch 'private-sentinel|nonce|ownership|token')
        Check ($r.creation_authorized -is [bool] -and $r.creation_authorized -eq $false)
        Check ($r.resources_created -is [bool] -and $r.resources_created -eq $false)
        Check ($r.health_verified -is [bool] -and $r.health_verified -eq $false)
        Check ($r.protected_first_access_verified -is [bool] -and $r.protected_first_access_verified -eq $false)
    }
    foreach($pair in @(
        @('context_json','context'),@('context_null','context'),@('throw_context','context'),
        @('engine_arch','engine'),@('engine_null','engine'),@('throw_version','engine'),
        @('image_json','image'),@('image_os','image'),@('image_arch','image'),
        @('throw_image','image'),@('network_json','resource_names'))){
        $fault,$phase=$pair
        Case ("sanitized_"+$fault) {
            $script:Fault=$fault
            $r=Invoke-Review
            Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq ('prerequisite_'+$phase+'_failed'))
            Check ($script:NexusEventBuffer.Count -eq 0)
            Check (($r|ConvertTo-Json -Depth 12) -notmatch 'private-sentinel')
            Check (-not (Test-Path -LiteralPath "$root/not-created"))
        }
    }
    $script:Fault=''
    Case 'omitted_ninth_argument_is_legacy_plan_only' {
        $script:Calls.Clear()
        $r=Invoke-NexusManagementCandidate $script:Qualified 'nexus-independent' 'nexus-independent-state' '/var/lib/nexus' 18898 "$root/not-created" $false $true
        Check ($r.outcome -ceq 'CONSENT_REQUIRED' -and $script:Calls.Count -eq 0)
    }
    Case 'invalid_plan_precedes_any_host_checks' {
        $script:Calls.Clear()
        $r=Invoke-NexusManagementCandidate 'unknown' 'nexus-independent' 'nexus-state' '/var/lib/nexus' 18898 "$root/not-created" $false $true $true
        Check ($r.code -ceq 'image_not_qualified' -and $script:Calls.Count -eq 0)
    }
    Case 'conflict_precedes_even_plan_validation' {
        $original=${function:Get-NexusLaunchPlan}
        function Get-NexusLaunchPlan {throw 'PLAN_MUST_NOT_RUN'}
        try{
            $r=Invoke-NexusManagementCandidate '' '' '' '' 0 '' $true $false $true
            Check ($r.code -ceq 'preflight_creation_conflict')
        }finally{${function:Get-NexusLaunchPlan}=$original}
    }
    Case 'approved_after_snapshot_reexecutes_and_refuses_changed_storage' {
        $r=Invoke-Review
        Check ($r.outcome -ceq 'PREREQUISITES_VERIFIED')
        $script:Fault='storage';$script:Calls.Clear()
        $r=Invoke-NexusManagementCandidate $script:Qualified 'nexus-independent' 'nexus-independent-state' '/var/lib/nexus' 18898 "$root/not-created" $true $true
        Check ($r.outcome -ceq 'BLOCKED' -and $r.cleanup -ceq 'no_container_attempt')
        Check (($script:Calls -join '|') -ceq 'storage')
        Check (-not (Test-Path -LiteralPath "$root/not-created"))
    }
    Case 'compose_captures_new_switch_before_dot_source_and_forwards_snapshot' {
        $text=$compose.Extent.Text
        Check ($text.IndexOf('$requestedCheckPrerequisites = [bool]$CheckPrerequisites') -lt $text.IndexOf(". (Join-Path"))
        Check ($text.Contains('$requestedConsent $requestedNoBrowser $requestedCheckPrerequisites'))
        Check ($text.Contains("'compose', 'version', '--short'"))
    }
    Case 'real_port_probe_still_exclusive_loopback_finally_release_source_only' {
        $text=Def $core 'Test-NexusLoopbackPort'
        Check ($text.Contains('[Net.IPAddress]::Loopback'))
        Check ($text.Contains('$probe.Server.ExclusiveAddressUse = $true'))
        Check ($text.Contains('finally { $probe.Stop() }'))
    }
    $report=@{status='PASS';passed=$rows.Count;cases=$rows;real_external_checks=0;external_seams='FAKE';scope='SOURCE_OFFLINE'}
    $report|ConvertTo-Json -Depth 8|Set-Content -LiteralPath "$root/independent-native-results.json" -Encoding UTF8
    $report|ConvertTo-Json -Depth 8
}finally{$env:DOCKER_HOST=$oldHost}
