#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Adapter,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference = 'Stop'
. $Adapter
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'test_root_must_be_g' }
New-Item -ItemType Directory -Path $Root -ErrorAction Stop | Out-Null
$script:QualifiedImage = 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$script:Plan = Get-NexusLaunchPlan $script:QualifiedImage 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
$script:Results = New-Object Collections.Generic.List[object]
$script:Case = 0

function Check { param([bool]$Condition, [string]$Message) if (-not $Condition) { throw $Message } }
function Reply {
    param($Value)
    return [pscustomobject]@{ exit_code=0; timed_out=$false
        stdout=(ConvertTo-Json -InputObject $Value -Depth 30 -Compress); stderr='' }
}
function Missing {
    param($Kind, $Name)
    $message=switch ($Kind) {
        'container' { "Error response from daemon: No such container: $Name" }
        'volume' { "Error response from daemon: get ${Name}: no such volume" }
        'network' { "Error response from daemon: network $Name not found" }
    }
    return [pscustomobject]@{ exit_code=1; timed_out=$false; stdout=''
        stderr=$message }
}
function Uncertain {
    return [pscustomobject]@{ exit_code=-1; timed_out=$true; stdout=''; stderr='' }
}
function New-ContainerFixture {
    param($Nonce)
    $value = @{
        Name=('/'+$script:Plan.container); Id=('a'*64); Image=$script:QualifiedImage
        State=@{Running=$false}
        Config=@{Labels=@{'nexus.qualification.session'=$Nonce}; User='10001:10001'
            Entrypoint=@('nexus-management'); Cmd=@('--container-gateway','--port','18772')
            WorkingDir='/var/lib/nexus'; Env=@('NEXUS_STATE_DIR=/var/lib/nexus')}
        HostConfig=@{ReadonlyRootfs=$true; Privileged=$false; CapDrop=@('ALL'); CapAdd=$null
            SecurityOpt=@('no-new-privileges:true'); Devices=@(); DeviceRequests=$null; Binds=$null
            Tmpfs=@{'/tmp'='rw,noexec,nosuid,size=32m'}; PidsLimit=128; Memory=536870912; NanoCpus=1000000000
            PortBindings=@{'8766/tcp'=@(@{HostIp='127.0.0.1';HostPort='18772'})}
            NetworkMode=$script:Plan.network}
        Mounts=@(@{Type='volume';Name=$script:Plan.volume;Destination='/var/lib/nexus';RW=$true})
        NetworkSettings=@{Networks=@{$script:Plan.network=@{}}}
    }
    return ($value | ConvertTo-Json -Depth 30 | ConvertFrom-Json)
}

# All external seams are replaced before any candidate workflow invocation.
# These tests never invoke Docker, bind/connect, compile native code or open a
# browser. They do write their synthetic event files below the explicit G: root.
function Test-NexusCandidateStorage { param($Directory)
    if ($script:Mode -eq 'storage_fail') { throw 'g_storage_unverified' }
}
function Test-NexusLoopbackPort { param($Port)
    if ($script:Mode -eq 'port_busy' -or ($script:Container -and $script:Container.State.Running)) {
        throw 'loopback_port_unavailable'
    }
}
function Start-Sleep { param($Milliseconds) }
function Test-NexusManagementHealth {
    param($Url)
    $script:HealthCalls++
    Check ($Url -ceq $script:Plan.url) 'health_target_changed'
    return ($script:Mode -ne 'health_fail' -and $script:Mode -notlike 'cleanup_*')
}
function Open-NexusCandidateBrowser {
    param($Url)
    Check ($script:HealthCalls -gt 0) 'browser_before_health'
    Check ($Url -ceq $script:Plan.url -and -not $Url.Contains('?')) 'browser_url_contains_unqualified_data'
    $script:BrowserCalls++
    if ($script:Mode -eq 'browser_fail') { throw 'synthetic_browser_failure' }
}
function Invoke-NexusDocker {
    param([string[]]$Arguments)
    $script:Calls.Add(@($Arguments))
    $kind, $verb = $Arguments[0], $Arguments[1]
    if ($kind -eq 'context') {
        if ($script:Mode -eq 'remote_context') { return Reply 'tcp://remote.invalid:2375' }
        return Reply 'npipe:////./pipe/dockerDesktopLinuxEngine'
    }
    if ($kind -eq 'version') {
        if ($script:Mode -eq 'wrong_server') { return Reply @{Os='windows';Arch='amd64'} }
        return Reply @{Os='linux';Arch='amd64'}
    }
    if ($kind -eq 'image') {
        if ($script:Mode -eq 'wrong_arch') { return Reply @{Id=$script:QualifiedImage;Os='linux';Architecture='arm64'} }
        if ($script:Mode -eq 'wrong_image') { return Reply @{Id='sha256:foreign';Os='linux';Architecture='amd64'} }
        return Reply @{Id=$script:QualifiedImage;Os='linux';Architecture='amd64'
            Config=@{User='10001:10001';Entrypoint=@('nexus-management');WorkingDir='/var/lib/nexus'}}
    }
    if ($verb -eq 'inspect') {
        $value = switch ($kind) {
            'volume' { $script:Volume }
            'network' { $script:Network }
            'container' { $script:Container }
            default { throw 'unexpected_mock_kind' }
        }
        if ($kind -eq 'container' -and $script:Container -and $script:Mode -eq 'inspect_unknown') {
            return [pscustomobject]@{exit_code=1;timed_out=$false;stdout='';stderr='engine query failed'}
        }
        if ($script:Mode -eq 'network_inspect_unknown' -and $kind -eq 'network') {
            return [pscustomobject]@{exit_code=1;timed_out=$false;stdout='';stderr='engine query failed'}
        }
        if ($null -eq $value -and $script:Mode -eq 'inexact_absence') { return Missing $kind 'nexus-other-name' }
        if ($null -eq $value -and $script:Mode -eq 'absence_uncertain') {
            $r=Missing $kind $Arguments[2]; $r.timed_out=$true; return $r
        }
        if ($null -eq $value) { return Missing $kind $Arguments[2] }
        # LAUNCH-IR-01: normal40 polls see real boolean running state. Poison
        # ONLY cleanup JSON, preserving exact identity/image/nonce and keeping
        # the simulated daemon state separate from incomplete observations.
        if ($kind -eq 'container' -and $script:HealthCalls -eq 40 -and $script:Mode -like 'cleanup_*') {
            if ($script:Mode -eq 'cleanup_current_false') { $script:Container.State.Running=$false }
            $copy=$value | ConvertTo-Json -Depth 30 | ConvertFrom-Json
            $prefix=if ((Count-Call 'container' 'stop') -eq 0) { 'cleanup_current_' } else { 'cleanup_after_' }
            if ($script:Mode.StartsWith($prefix)) {
                switch ($script:Mode.Substring($prefix.Length)) {
                    'missing' { $copy.State.PSObject.Properties.Remove('Running') }
                    'null' { $copy.State.Running=$null }
                    'string_false' { $copy.State.Running='false' }
                    'string_true' { $copy.State.Running='true' }
                    'numeric_zero' { $copy.State.Running=0 }
                    'numeric_one' { $copy.State.Running=1 }
                    'object' { $copy.State.Running=[pscustomobject]@{unknown=$true} }
                }
            }
            return Reply $copy
        }
        return Reply $value
    }
    if ($verb -eq 'create') {
        $index = [Array]::IndexOf($Arguments, '--label')
        $nonce = $Arguments[$index+1].Split('=', 2)[1]
        if ($kind -eq 'volume') {
            $script:Volume = [pscustomobject]@{Name=$script:Plan.volume;Labels=@{'nexus.qualification.session'=$nonce}}
            if ($script:Mode -eq 'volume_uncertain') { return Uncertain }
        } elseif ($kind -eq 'network') {
            $script:Network = [pscustomobject]@{Name=$script:Plan.network;Labels=@{'nexus.qualification.session'=$nonce}}
            if ($script:Mode -eq 'network_uncertain') { return Uncertain }
        } elseif ($kind -eq 'container') {
            $script:Container = New-ContainerFixture $nonce
            switch ($script:Mode) {
                'wrong_binding' { $script:Container.Mounts[0].Name='foreign-state' }
                'wrong_target' { $script:Container.Mounts[0].Destination='/wrong' }
                'root' { $script:Container.Config.User='0:0' }
                'foreign' { $script:Container.Config.Labels.'nexus.qualification.session'='foreign' }
                'readonly_state' { $script:Container.Mounts[0].RW=$false }
                'state_env' { $script:Container.Config.Env=@('NEXUS_STATE_DIR=/other') }
                'container_uncertain' { return Uncertain }
            }
        } else { throw 'unexpected_create' }
        return Reply 'created'
    }
    if ($kind -eq 'container' -and $verb -eq 'start') {
        Check ($Arguments[2] -ceq $script:Container.Id) 'start_not_exact_id'
        $script:Container.State.Running=$true
        if ($script:Mode -eq 'start_uncertain') { return Uncertain }
        return Reply 'started'
    }
    if ($kind -eq 'container' -and $verb -eq 'stop') {
        Check ($Arguments[-1] -ceq $script:Container.Id) 'cleanup_not_exact_id'
        Check ($script:Mode -ne 'foreign') 'unowned_stop_attempt'
        $script:Container.State.Running=$false
        return Reply 'stopped'
    }
    throw ('unexpected_mock_operation_'+$kind+'_'+$verb)
}
function Count-Call {
    param($Kind, $Verb)
    return @($script:Calls | Where-Object { $_[0] -eq $Kind -and $_[1] -eq $Verb }).Count
}
function Invoke-Workflow {
    param([bool]$Approved=$true, [bool]$SuppressBrowser=$true, [string]$Volume='nexus-unit-state',
          [string]$Target='/var/lib/nexus', [string]$Evidence='')
    if (-not $Evidence) { $Evidence=Join-Path $Root ("case-"+$script:Case) }
    return Invoke-NexusManagementCandidate $script:QualifiedImage 'nexus-unit' $Volume $Target 18772 `
        $Evidence $Approved $SuppressBrowser
}
function Run-Case {
    param([string]$Name, [scriptblock]$Body, [string]$Mode='normal')
    $script:Case++
    $script:Mode=$Mode
    $script:Volume=$null; $script:Network=$null; $script:Container=$null
    $script:Calls=New-Object Collections.Generic.List[object]
    $script:HealthCalls=0; $script:BrowserCalls=0
    & $Body
    $script:Results.Add([pscustomobject]@{case=$Name;outcome='PASS'
        volume_creates=(Count-Call 'volume' 'create');container_creates=(Count-Call 'container' 'create')
        starts=(Count-Call 'container' 'start');stops=(Count-Call 'container' 'stop')
        health_checks=$script:HealthCalls;browser_requests=$script:BrowserCalls})
}

Run-Case 'consent_required_zero_docker_calls' {
    $r=Invoke-Workflow -Approved $false
    Check ($r.outcome -ceq 'CONSENT_REQUIRED' -and $script:Calls.Count -eq 0) 'consent_did_not_gate_creation'
}
Run-Case 'absent_declaration_zero_docker_calls' {
    $r=Invoke-Workflow -Volume ''
    Check ($r.code -ceq 'explicit_state_volume_missing' -and $script:Calls.Count -eq 0) 'missing_declaration_not_blocked'
}
Run-Case 'wrong_target_zero_docker_calls' {
    $r=Invoke-Workflow -Target '/wrong'
    Check ($r.code -ceq 'state_destination_mismatch' -and $script:Calls.Count -eq 0) 'wrong_target_not_blocked'
}
foreach ($mode in @('storage_fail','remote_context','wrong_server','wrong_arch','wrong_image',
                    'port_busy','network_inspect_unknown','inexact_absence','absence_uncertain')) {
    Run-Case ("prerequisite_refusal_"+$mode) {
        $r=Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED' -and (Count-Call 'volume' 'create') -eq 0 -and
            (Count-Call 'container' 'create') -eq 0 -and (Count-Call 'container' 'start') -eq 0) 'prerequisite_created_resources'
    } $mode
}
Run-Case 'fresh_success_binding_before_start_health_after_start' {
    $r=Invoke-Workflow
    Check ($r.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and $r.state_binding_verified -and $r.health_verified) 'success_control_failed'
    Check (-not $r.persistence_verified -and $r.browser_handling -ceq 'suppressed') 'false_persistence_or_browser_claim'
    Check ((Count-Call 'volume' 'create') -eq 1 -and (Count-Call 'container' 'start') -eq 1) 'success_command_counts'
    $events=Get-Content (Join-Path $Root ("case-"+$script:Case+"\events-private.jsonl")) | ForEach-Object { $_ | ConvertFrom-Json }
    Check (($events.kind -join '|') -ceq 'consent|stopped_binding_verified|management_health_verified|result') 'binding_health_order'
}
foreach ($mode in @('wrong_binding','wrong_target','root','readonly_state','state_env','foreign','inspect_unknown')) {
    Run-Case ("refuse_before_start_"+$mode) {
        $r=Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED' -and -not $r.health_verified -and (Count-Call 'container' 'start') -eq 0) 'unsafe_start_or_false_health'
        if ($script:Mode -eq 'foreign' -or $script:Mode -eq 'inspect_unknown') {
            Check ((Count-Call 'container' 'stop') -eq 0 -and $r.cleanup -ceq 'unknown_or_refused_requires_owned_resource_review') 'unsafe_cleanup'
        }
    } $mode
}
foreach ($mode in @('volume_uncertain','network_uncertain','container_uncertain')) {
    Run-Case ("uncertain_create_no_retry_"+$mode) {
        $r=Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED' -and (Count-Call 'volume' 'create') -eq 1 -and (Count-Call 'container' 'start') -eq 0) 'create_uncertainty_retried_or_started'
        Check ($r.partial_custody.volume -ceq 'owned_retained') 'partial_volume_not_inspected'
    } $mode
}
Run-Case 'uncertain_start_inspect_and_stop_exact_owned_id_once' {
    $r=Invoke-Workflow
    Check ($r.outcome -ceq 'BLOCKED' -and (Count-Call 'container' 'start') -eq 1 -and
        (Count-Call 'container' 'stop') -eq 1 -and -not $script:Container.State.Running) 'start_uncertainty_not_safe'
    Check ($r.cleanup -ceq 'owned_container_nonrunning_retained' -and -not $r.health_verified) 'uncertain_start_false_success'
} 'start_uncertain'
Run-Case 'unhealthy_never_opens_browser_and_stops_owned' {
    $r=Invoke-Workflow -SuppressBrowser $false
    Check ($r.outcome -ceq 'BLOCKED' -and $script:HealthCalls -eq 40 -and
        $script:BrowserCalls -eq 0 -and (Count-Call 'container' 'stop') -eq 1) 'unhealthy_false_ready'
} 'health_fail'
Run-Case 'browser_request_only_after_health_with_token_free_url' {
    $r=Invoke-Workflow -SuppressBrowser $false
    Check ($r.browser_handling -ceq 'request_sent' -and $script:BrowserCalls -eq 1) 'browser_request_missing'
}
Run-Case 'browser_failure_preserves_truthful_verified_url' {
    $r=Invoke-Workflow -SuppressBrowser $false
    Check ($r.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and $r.browser_handling -ceq 'open_failed_use_verified_url' -and
        $r.url -ceq $script:Plan.url -and (Count-Call 'container' 'stop') -eq 0) 'browser_failure_hid_management'
} 'browser_fail'
Run-Case 'repeat_refuses_existing_without_adoption_or_new_state' {
    $first=Invoke-Workflow
    $second=Invoke-Workflow -Evidence (Join-Path $Root 'repeat-new-evidence')
    Check ($first.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and $second.code -ceq 'existing_resource_refuse_adoption') 'repeat_not_refused'
    Check ((Count-Call 'volume' 'create') -eq 1 -and (Count-Call 'container' 'create') -eq 1 -and
        (Count-Call 'container' 'start') -eq 1) 'repeat_created_new_state'
}
Run-Case 'existing_evidence_is_not_resume_authority' {
    $path=Join-Path $Root ("case-"+$script:Case)
    New-Item -ItemType Directory -Path $path | Out-Null
    $r=Invoke-Workflow
    Check ($r.code -ceq 'evidence_exists_refuse_resume' -and $script:Calls.Count -eq 0) 'evidence_adopted'
}
foreach ($kind in @('container','volume','network')) {
    $script:ExistingKind=$kind
    Run-Case ("preexisting_foreign_"+$kind+"_never_adopted_or_stopped") {
        switch ($script:ExistingKind) {
            'container' { $script:Container=New-ContainerFixture 'foreign'; $script:Container.State.Running=$true }
            'volume' { $script:Volume=[pscustomobject]@{Name=$script:Plan.volume;Labels=@{'nexus.qualification.session'='foreign'}} }
            'network' { $script:Network=[pscustomobject]@{Name=$script:Plan.network;Labels=@{'nexus.qualification.session'='foreign'}} }
        }
        $r=Invoke-Workflow
        Check ($r.code -ceq 'existing_resource_refuse_adoption' -and
            (Count-Call 'volume' 'create') -eq 0 -and (Count-Call 'network' 'create') -eq 0 -and
            (Count-Call 'container' 'create') -eq 0 -and (Count-Call 'container' 'start') -eq 0 -and
            (Count-Call 'container' 'stop') -eq 0) 'preexisting_resource_adopted_or_modified'
    }
}

# Direct validator falsification, independent of workflow mode fixtures.
$mutations=@(
    @{name='id';apply={param($v)$v.Id='bad'}},
    @{name='image';apply={param($v)$v.Image='foreign'}},
    @{name='running';apply={param($v)$v.State.Running=$true}},
    @{name='running_type';apply={param($v)$v.State.Running=$null}},
    @{name='cap_add';apply={param($v)$v.HostConfig.CapAdd=@('NET_ADMIN')}},
    @{name='cap_drop';apply={param($v)$v.HostConfig.CapDrop=@()}},
    @{name='privileged';apply={param($v)$v.HostConfig.Privileged=$true}},
    @{name='privileged_type';apply={param($v)$v.HostConfig.Privileged=$null}},
    @{name='readonly_root';apply={param($v)$v.HostConfig.ReadonlyRootfs=$false}},
    @{name='rw_type';apply={param($v)$v.Mounts[0].RW='true'}},
    @{name='shadow_mount';apply={param($v)$v.Mounts+=@([pscustomobject]@{Type='volume';Name='shadow';Destination='/var/lib/nexus/profiles';RW=$true})}},
    @{name='host_exposure';apply={param($v)$v.HostConfig.PortBindings.'8766/tcp'[0].HostIp='0.0.0.0'}},
    @{name='wrong_port';apply={param($v)$v.HostConfig.PortBindings.'8766/tcp'[0].HostPort='18773'}},
    @{name='extra_port';apply={param($v)$v.HostConfig.PortBindings | Add-Member NoteProperty '19080/tcp' @([pscustomobject]@{HostIp='127.0.0.1';HostPort='19080'})}},
    @{name='tun';apply={param($v)$v.HostConfig.Devices=@('/dev/net/tun')}},
    @{name='socket';apply={param($v)$v.HostConfig.Binds=@('/var/run/docker.sock:/var/run/docker.sock')}},
    @{name='custom_arg';apply={param($v)$v.Config.Cmd+=@('--state-dir','/other')}},
    @{name='custom_entrypoint';apply={param($v)$v.Config.Entrypoint=@('/bin/sh')}},
    @{name='duplicate_state_env';apply={param($v)$v.Config.Env+=@('NEXUS_STATE_DIR=/other')}},
    @{name='tmpfs_shadow';apply={param($v)$v.HostConfig.Tmpfs | Add-Member NoteProperty '/var/lib/nexus' 'rw'}},
    @{name='unbounded_pids';apply={param($v)$v.HostConfig.PidsLimit=0}},
    @{name='extra_network';apply={param($v)$v.NetworkSettings.Networks | Add-Member NoteProperty 'foreign' ([pscustomobject]@{})}}
)
foreach ($mutation in $mutations) {
    $script:Mutation=$mutation
    Run-Case ("validator_rejects_"+$mutation.name) {
        $v=New-ContainerFixture 'nonce'
        & $script:Mutation.apply $v
        $rejected=$false
        try { Assert-NexusStoppedBinding $v $script:Plan 'nonce' } catch { $rejected=$true }
        Check $rejected 'validator_false_acceptance'
        Check ($script:Calls.Count -eq 0) 'validator_had_external_effect'
    }
}
# Original54 Run-Case bodies above are retained verbatim. The exact review
# canary is first: missing current liveness skips no safety proof and must NOT
# claim nonrunning custody while the simulated daemon remains running.
foreach ($value in @('missing','null','string_false','string_true','numeric_zero','numeric_one','object')) {
    Run-Case ("cleanup_current_liveness_requires_boolean_"+$value) {
        $r=Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq 'management_health_unverified' -and
            $r.cleanup -ceq 'unknown_or_refused_requires_owned_resource_review' -and
            $script:HealthCalls -eq 40 -and $script:Container.State.Running -eq $true -and
            (Count-Call 'container' 'stop') -eq 0) 'LAUNCH_IR_01_false_nonrunning_custody_or_blind_stop'
    } ("cleanup_current_"+$value)
}
foreach ($value in @('missing','null','string_false','string_true','numeric_zero','numeric_one','object')) {
    Run-Case ("cleanup_after_stop_requires_strict_false_"+$value) {
        $r=Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED' -and $r.cleanup -ceq 'unknown_or_refused_requires_owned_resource_review' -and
            $script:HealthCalls -eq 40 -and (Count-Call 'container' 'stop') -eq 1 -and
            $script:Container.State.Running -eq $false) 'post_stop_missing_proof_falsely_accepted_or_retried'
    } ("cleanup_after_"+$value)
}
Run-Case 'cleanup_boolean_false_current_is_positive_nonrunning_control' {
    $r=Invoke-Workflow
    Check ($r.cleanup -ceq 'owned_container_nonrunning_retained' -and
        (Count-Call 'container' 'stop') -eq 0 -and $script:Container.State.Running -eq $false) 'strict_current_false_positive_control_failed'
} 'cleanup_current_false'
Run-Case 'cleanup_boolean_false_after_exact_single_stop_is_positive_control' {
    $r=Invoke-Workflow
    Check ($r.cleanup -ceq 'owned_container_nonrunning_retained' -and
        (Count-Call 'container' 'stop') -eq 1 -and $script:Container.State.Running -eq $false) 'strict_after_false_positive_control_failed'
} 'health_fail'
$summary=[pscustomobject]@{outcome='PASS';cases=$script:Results.Count;results=$script:Results.ToArray()
    docker_or_network_or_browser_executions=0;scope='Pure PowerShell mocks; not an OS sandbox'}
$summary | ConvertTo-Json -Depth 12
