#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Adapter,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference = 'Stop'
if (-not [IO.Path]::IsPathRooted($Root)) { throw 'test_root_must_be_absolute' }
if (Test-Path -LiteralPath $Root) { throw 'test_root_must_be_new' }
New-Item -ItemType Directory -Path $Root -ErrorAction Stop | Out-Null

# Dot-source the launcher overlay. Its main block is guarded by
# $MyInvocation.InvocationName -ne '.' so sourcing only defines functions.
. $Adapter

$script:PasswordFirstImage = 'sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641'
$script:LegacyPins = @(
    'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f',
    'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1',
    'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14')
$script:Plan = Get-NexusLaunchPlan $script:PasswordFirstImage 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772

function Check { param([bool]$Condition, [string]$Message) if (-not $Condition) { throw $Message } }

# Mock sink: replaces the launcher's captured $script:OriginalDocker so the
# strict create-argument overlay runs for real, and only the final docker call
# is mocked. No real Docker CLI, no network, no browser is ever invoked.
function Invoke-NexusMockDocker {
    param([string[]]$Arguments)
    $script:Calls.Add(@($Arguments))
    $kind, $verb = $Arguments[0], $Arguments[1]
    if ($kind -eq 'context') {
        if ($script:Mode -eq 'remote_context') { return Mock-Reply 'tcp://remote.invalid:2375' }
        return Mock-Reply 'npipe:////./pipe/dockerDesktopLinuxEngine'
    }
    if ($kind -eq 'version') {
        if ($script:Mode -eq 'wrong_server') { return Mock-Reply @{Os='windows';Arch='amd64'} }
        return Mock-Reply @{Os='linux';Arch='amd64'}
    }
    if ($kind -eq 'image') {
        if ($script:Mode -eq 'wrong_arch') { return Mock-Reply @{Id=$script:PasswordFirstImage;Os='linux';Architecture='arm64'} }
        if ($script:Mode -eq 'wrong_image') { return Mock-Reply @{Id='sha256:foreign';Os='linux';Architecture='amd64'} }
        return Mock-Reply @{Id=$script:PasswordFirstImage;Os='linux';Architecture='amd64'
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
        if ($null -eq $value -and $script:Mode -eq 'inexact_absence') { return Mock-Missing $kind 'nexus-other-name' }
        if ($null -eq $value -and $script:Mode -eq 'absence_uncertain') {
            $r = Mock-Missing $kind $Arguments[2]; $r.timed_out = $true; return $r
        }
        if ($null -eq $value) { return Mock-Missing $kind $Arguments[2] }
        return Mock-Reply $value
    }
    if ($verb -eq 'create') {
        $index = [Array]::IndexOf($Arguments, '--label')
        $nonce = $Arguments[$index+1].Split('=', 2)[1]
        if ($kind -eq 'volume') {
            $script:Volume = [pscustomobject]@{Name=$script:Plan.volume;Labels=@{'nexus.qualification.session'=$nonce}}
            if ($script:Mode -eq 'volume_uncertain') { return Mock-Uncertain }
        } elseif ($kind -eq 'network') {
            $script:Network = [pscustomobject]@{Name=$script:Plan.network;Labels=@{'nexus.qualification.session'=$nonce}}
            if ($script:Mode -eq 'network_uncertain') { return Mock-Uncertain }
        } elseif ($kind -eq 'container') {
            # The overlay must have rewritten the tail to the exact password-first
            # command; anything else is a harness defect, not a product behavior.
            $count = $Arguments.Count
            $tail = @($Arguments[($count - 5)..($count - 1)])
            Check ($tail[0] -ceq $script:PasswordFirstImage -and $tail[1] -ceq '--container-gateway' -and
                $tail[2] -ceq '--container-first-setup' -and $tail[3] -ceq '--port' -and
                $tail[4] -ceq '18772') 'create_tail_not_password_first_command'
            $script:Container = New-ContainerFixture $nonce
            switch ($script:Mode) {
                'wrong_binding' { $script:Container.Mounts[0].Name='foreign-state' }
                'wrong_target' { $script:Container.Mounts[0].Destination='/wrong' }
                'root_user' { $script:Container.Config.User='0:0' }
                'foreign' { $script:Container.Config.Labels.'nexus.qualification.session'='foreign' }
                'readonly_state' { $script:Container.Mounts[0].RW=$false }
                'state_env' { $script:Container.Config.Env=@('NEXUS_STATE_DIR=/other') }
                'container_uncertain' { return Mock-Uncertain }
            }
        } else { throw 'unexpected_mock_create' }
        return Mock-Reply 'created'
    }
    if ($kind -eq 'container' -and $verb -eq 'start') {
        Check ($Arguments[-1] -ceq $script:Container.Id) 'start_not_exact_id'
        $script:Container.State.Running = $true
        return Mock-Reply 'started'
    }
    if ($kind -eq 'container' -and $verb -eq 'stop') {
        Check ($Arguments[-1] -ceq $script:Container.Id) 'cleanup_not_exact_id'
        Check ($script:Mode -ne 'foreign') 'unowned_stop_attempt'
        $script:Container.State.Running = $false
        return Mock-Reply 'stopped'
    }
    throw ('unexpected_mock_operation_'+$kind+'_'+$verb)
}
function Mock-Reply { param($Value)
    return [pscustomobject]@{exit_code=0;timed_out=$false
        stdout=(ConvertTo-Json -InputObject $Value -Depth 30 -Compress);stderr=''} }
function Mock-Missing { param($Kind, $Name)
    $message = switch ($Kind) {
        'container' { "Error response from daemon: No such container: $Name" }
        'volume' { "Error response from daemon: get ${Name}: no such volume" }
        'network' { "Error response from daemon: network $Name not found" }
        default { throw 'unexpected_mock_missing' }
    }
    return [pscustomobject]@{exit_code=1;timed_out=$false;stdout='';stderr=$message} }
function Mock-Uncertain {
    return [pscustomobject]@{exit_code=1;timed_out=$true;stdout='';stderr=''} }
function New-ContainerFixture {
    param($Nonce)
    $value = @{
        Name=('/'+$script:Plan.container); Id=('a'*64); Image=$script:PasswordFirstImage
        State=@{Running=$false}
        Config=@{Labels=@{'nexus.qualification.session'=$Nonce};User='10001:10001'
            Entrypoint=@('nexus-management')
            Cmd=@('--container-gateway','--container-first-setup','--port','18772')
            WorkingDir='/var/lib/nexus';Env=@('NEXUS_STATE_DIR=/var/lib/nexus')}
        HostConfig=@{ReadonlyRootfs=$true;Privileged=$false;CapDrop=@('ALL');CapAdd=$null
            SecurityOpt=@('no-new-privileges:true');Devices=@();DeviceRequests=$null;Binds=$null
            Tmpfs=@{'/tmp'='rw,noexec,nosuid,size=32m'};PidsLimit=128;Memory=536870912
            NanoCPUs=1000000000
            PortBindings=@{'8766/tcp'=@(@{HostIp='127.0.0.1';HostPort='18772'})}
            NetworkMode=$script:Plan.network}
        Mounts=@(@{Type='volume';Name=$script:Plan.volume;Destination='/var/lib/nexus';RW=$true})
        NetworkSettings=@{Networks=@{$script:Plan.network=@{}}}
    }
    return ($value | ConvertTo-Json -Depth 30 | ConvertFrom-Json)
}

# Harness seams (same replacement points as the committed template).
function Test-NexusCandidateStorage { param($Directory)
    if ($script:Mode -eq 'storage_fail') { throw 'g_storage_unverified' } }
function Test-NexusLoopbackPort { param($Port)
    if ($script:Mode -eq 'port_busy') { throw 'loopback_port_unavailable' } }
function Start-Sleep { param($Milliseconds) }
function Test-NexusManagementHealth { param($Url)
    Check ($Url -ceq $script:Plan.url) 'health_target_changed'
    if ($script:Mode -eq 'health_fail') { return $false }
    $script:HealthCalls++
    return $true }
function Open-NexusCandidateBrowser { param($Url)
    Check ($script:HealthCalls -gt 0) 'browser_before_health'
    Check ($Url -ceq $script:Plan.url) 'browser_url_not_verified'
    if ($script:Mode -eq 'browser_fail') { throw 'synthetic_browser_failure' }
    $script:BrowserCalls++ }

# Route the launcher's captured original to the mock so the strict overlay runs.
$script:OriginalDocker = ${function:Invoke-NexusMockDocker}

function Invoke-Workflow {
    param([bool]$Approved=$true, [bool]$SuppressBrowser=$true, [string]$Image=$script:PasswordFirstImage,
          [string]$Volume='nexus-unit-state', [string]$Target='/var/lib/nexus',
          [string]$Evidence='', [string]$Subnet='')
    if (-not $Evidence) { $Evidence = Join-Path $Root ('case-'+$script:Case) }
    return Invoke-NexusPasswordFirstCandidate $Image 'nexus-unit' $Volume $Target 18772 `
        $Evidence $Approved $SuppressBrowser $false $Subnet
}
function Run-Case {
    param([string]$Name, [scriptblock]$Body, [string]$Mode='normal')
    $script:Case++
    $script:Mode = $Mode
    $script:Volume=$null; $script:Network=$null; $script:Container=$null
    $script:Calls = New-Object Collections.Generic.List[object]
    $script:HealthCalls = 0; $script:BrowserCalls = 0
    $result = & $Body
    $script:Results.Add([pscustomobject]@{case=$Name;outcome=$result.outcome;code=$result.code
        volume_creates=@($script:Calls | Where-Object { $_[0] -eq 'volume' -and $_[1] -eq 'create' }).Count
        container_creates=@($script:Calls | Where-Object { $_[0] -eq 'container' -and $_[1] -eq 'create' }).Count
        starts=@($script:Calls | Where-Object { $_[0] -eq 'container' -and $_[1] -eq 'start' }).Count
        stops=@($script:Calls | Where-Object { $_[0] -eq 'container' -and $_[1] -eq 'stop' }).Count
        health_checks=$script:HealthCalls;browser_requests=$script:BrowserCalls})
    return $result
}
function Count-Call { param($Kind, $Verb)
    return @($script:Calls | Where-Object { $_[0] -eq $Kind -and $_[1] -eq $Verb }).Count }

$script:Results = New-Object Collections.Generic.List[object]
$script:Case = 0
$script:Mode = 'normal'

# --- Plan overlay: only the exact password-first digest qualifies ---
Run-Case 'plan_accepts_exact_pin' {
    $plan = Get-NexusLaunchPlan $script:PasswordFirstImage 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
    Check ($plan.outcome -ceq 'PLAN_ONLY' -and $plan.image -ceq $script:PasswordFirstImage) 'pin_not_qualified'
    Check ($script:Calls.Count -eq 0) 'plan_had_docker_calls'
}
foreach ($legacy in $script:LegacyPins) {
    Run-Case ("plan_rejects_legacy_pin_"+$legacy.Substring(7,12)) {
        $plan = Get-NexusLaunchPlan $legacy 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
        Check ($plan.outcome -ceq 'BLOCKED' -and $plan.code -ceq 'image_not_qualified') 'legacy_pin_qualified'
        Check ($script:Calls.Count -eq 0) 'legacy_pin_had_docker_calls'
    }
}
foreach ($tag in @('nexus:latest','nexus-router:0.1.0','nexus-audit:password-first-20261213','58c9d72d4935')) {
    Run-Case ("plan_rejects_tag_"+$tag.Replace(':','_')) {
        $plan = Get-NexusLaunchPlan $tag 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
        Check ($plan.outcome -ceq 'BLOCKED' -and $plan.code -ceq 'image_not_qualified') 'tag_qualified'
    }
}
Run-Case 'plan_rejects_foreign_digest' {
    $plan = Get-NexusLaunchPlan ('sha256:' + ('b'*64)) 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
    Check ($plan.outcome -ceq 'BLOCKED' -and $plan.code -ceq 'image_not_qualified') 'foreign_digest_qualified'
}
Run-Case 'plan_rejects_empty_image' {
    $plan = Get-NexusLaunchPlan '' 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
    Check ($plan.outcome -ceq 'BLOCKED' -and $plan.code -ceq 'image_not_qualified') 'empty_image_qualified'
}
Run-Case 'plan_preserves_core_declaration_rules' {
    $plan = Get-NexusLaunchPlan $script:PasswordFirstImage 'nexus-unit' '' '/var/lib/nexus' 18772
    Check ($plan.code -ceq 'explicit_state_volume_missing') 'volume_rule_diverged'
    $plan = Get-NexusLaunchPlan $script:PasswordFirstImage 'nexus-unit' 'nexus-unit-state' '/wrong' 18772
    Check ($plan.code -ceq 'state_destination_mismatch') 'target_rule_diverged'
    $plan = Get-NexusLaunchPlan $script:PasswordFirstImage 'Nexus_Unit' 'nexus-unit-state' '/var/lib/nexus' 18772
    Check ($plan.code -ceq 'instance_name_rejected') 'instance_rule_diverged'
    $plan = Get-NexusLaunchPlan $script:PasswordFirstImage 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 80
    Check ($plan.code -ceq 'port_rejected') 'port_rule_diverged'
}

# --- Consent gate ---
Run-Case 'consent_required_zero_docker_calls' {
    $r = Invoke-Workflow -Approved $false
    Check ($r.outcome -ceq 'CONSENT_REQUIRED' -and $script:Calls.Count -eq 0) 'consent_not_gated'
}

# --- Positive path: exact flagged command, health-only result, no token fields ---
Run-Case 'positive_first_setup_command_health_only_result' {
    $r = Invoke-Workflow -SuppressBrowser $false
    Check ($r.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and $r.health_verified) 'positive_not_verified'
    Check ($r.state_binding_verified -and -not $r.persistence_verified) 'false_persistence_claim'
    Check ((Count-Call 'container' 'create') -eq 1 -and (Count-Call 'container' 'start') -eq 1) 'positive_counts'
    Check ($script:BrowserCalls -eq 1) 'browser_not_requested_after_health'
    $names = @($r.PSObject.Properties.Name)
    Check (-not ($names -ccontains 'token_file')) 'token_file_leaked'
    Check (-not ($names -ccontains 'token_handling')) 'token_handling_leaked'
    $json = $r | ConvertTo-Json -Depth 12
    Check (-not $json.Contains('token')) 'token_string_leaked_in_json'
    Check (-not $json.Contains('password')) 'password_claim_leaked_in_json'
    $events = Get-Content (Join-Path $Root ('case-'+$script:Case+'\events-private.jsonl')) |
        ForEach-Object { $_ | ConvertFrom-Json }
    Check (($events.kind -join '|') -ceq 'consent|stopped_binding_verified|management_health_verified|result') 'event_order'
}

# --- Stopped-binding validator falsification (direct, no docker calls) ---
$mutations = @(
    @{name='missing_first_setup';apply={param($v)$v.Config.Cmd=@('--container-gateway','--port','18772')}},
    @{name='legacy_order';apply={param($v)$v.Config.Cmd=@('--container-first-setup','--container-gateway','--port','18772')}},
    @{name='extra_cmd_arg';apply={param($v)$v.Config.Cmd=@('--container-gateway','--container-first-setup','--port','18772','--extra')}},
    @{name='wrong_port_cmd';apply={param($v)$v.Config.Cmd=@('--container-gateway','--container-first-setup','--port','18773')}},
    @{name='id';apply={param($v)$v.Id='bad'}},
    @{name='image';apply={param($v)$v.Image='sha256:foreign'}},
    @{name='running';apply={param($v)$v.State.Running=$true}},
    @{name='running_type';apply={param($v)$v.State.Running=$null}},
    @{name='cap_add';apply={param($v)$v.HostConfig.CapAdd=@('NET_ADMIN')}},
    @{name='cap_drop';apply={param($v)$v.HostConfig.CapDrop=@()}},
    @{name='privileged';apply={param($v)$v.HostConfig.Privileged=$true}},
    @{name='readonly_root';apply={param($v)$v.HostConfig.ReadonlyRootfs=$false}},
    @{name='rw_type';apply={param($v)$v.Mounts[0].RW='true'}},
    @{name='shadow_mount';apply={param($v)$v.Mounts+=@([pscustomobject]@{Type='volume';Name='shadow';Destination='/var/lib/nexus/x';RW=$true})}},
    @{name='host_exposure';apply={param($v)$v.HostConfig.PortBindings.'8766/tcp'[0].HostIp='0.0.0.0'}},
    @{name='wrong_host_port';apply={param($v)$v.HostConfig.PortBindings.'8766/tcp'[0].HostPort='18773'}},
    @{name='extra_port';apply={param($v)$v.HostConfig.PortBindings | Add-Member NoteProperty '19080/tcp' @([pscustomobject]@{HostIp='127.0.0.1';HostPort='19080'})}},
    @{name='tun_device';apply={param($v)$v.HostConfig.Devices=@('/dev/net/tun')}},
    @{name='docker_socket_bind';apply={param($v)$v.HostConfig.Binds=@('/var/run/docker.sock:/var/run/docker.sock')}},
    @{name='state_env';apply={param($v)$v.Config.Env=@('NEXUS_STATE_DIR=/other')}},
    @{name='duplicate_state_env';apply={param($v)$v.Config.Env+=@('NEXUS_STATE_DIR=/other')}},
    @{name='tmpfs_shadow';apply={param($v)$v.HostConfig.Tmpfs | Add-Member NoteProperty '/var/lib/nexus' 'rw'}},
    @{name='unbounded_pids';apply={param($v)$v.HostConfig.PidsLimit=0}},
    @{name='extra_network';apply={param($v)$v.NetworkSettings.Networks | Add-Member NoteProperty 'foreign' ([pscustomobject]@{})}},
    @{name='wrong_network_mode';apply={param($v)$v.HostConfig.NetworkMode='bridge'}},
    @{name='root_user';apply={param($v)$v.Config.User='0:0'}},
    @{name='entrypoint';apply={param($v)$v.Config.Entrypoint=@('/bin/sh')}},
    @{name='workdir';apply={param($v)$v.Config.WorkingDir='/work'}}
)
foreach ($mutation in $mutations) {
    Run-Case ("validator_rejects_"+$mutation.name) {
        $v = New-ContainerFixture 'nonce'
        & $mutation.apply $v
        $rejected = $false
        try { Assert-NexusStoppedBinding $v $script:Plan 'nonce' } catch { $rejected = $true }
        Check $rejected 'validator_false_acceptance'
        Check ($script:Calls.Count -eq 0) 'validator_had_docker_calls'
    }
}
Run-Case 'validator_accepts_exact_password_first_binding' {
    $v = New-ContainerFixture 'nonce'
    Assert-NexusStoppedBinding $v $script:Plan 'nonce'
    Check ($script:Calls.Count -eq 0) 'acceptance_had_docker_calls'
}

# --- Refusals before start ---
foreach ($mode in @('wrong_binding','wrong_target','root_user','readonly_state','state_env','foreign','inspect_unknown')) {
    Run-Case ("refuse_before_start_"+$mode) {
        $r = Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED' -and -not $r.health_verified) 'refusal_false_health'
        Check ((Count-Call 'container' 'start') -eq 0) 'refusal_started_container'
        if ($mode -eq 'foreign' -or $mode -eq 'inspect_unknown') {
            Check ((Count-Call 'container' 'stop') -eq 0) 'unowned_stop_attempt'
        }
    } $mode
}

# --- No blind retry on create uncertainty ---
foreach ($mode in @('volume_uncertain','network_uncertain','container_uncertain')) {
    Run-Case ("uncertain_create_no_retry_"+$mode) {
        $r = Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED') 'uncertainty_not_blocked'
        Check ((Count-Call 'container' 'start') -eq 0) 'uncertainty_started'
        if ($mode -eq 'volume_uncertain') { Check ((Count-Call 'volume' 'create') -eq 1) 'volume_retried' }
        if ($mode -eq 'network_uncertain') { Check ((Count-Call 'network' 'create') -eq 1) 'network_retried' }
        if ($mode -eq 'container_uncertain') { Check ((Count-Call 'container' 'create') -eq 1) 'container_retried' }
    } $mode
}

# --- No adoption of pre-existing resources ---
foreach ($kind in @('container','volume','network')) {
    Run-Case ("no_adoption_existing_"+$kind) {
        switch ($kind) {
            'container' { $script:Container = New-ContainerFixture 'foreign'; $script:Container.State.Running = $true }
            'volume' { $script:Volume = [pscustomobject]@{Name=$script:Plan.volume;Labels=@{'nexus.qualification.session'='foreign'}} }
            'network' { $script:Network = [pscustomobject]@{Name=$script:Plan.network;Labels=@{'nexus.qualification.session'='foreign'}} }
        }
        $r = Invoke-Workflow
        Check ($r.code -ceq 'existing_resource_refuse_adoption') 'adoption_not_refused'
        Check ((Count-Call 'volume' 'create') -eq 0 -and (Count-Call 'network' 'create') -eq 0 -and
            (Count-Call 'container' 'create') -eq 0 -and (Count-Call 'container' 'start') -eq 0 -and
            (Count-Call 'container' 'stop') -eq 0) 'existing_resource_modified'
    }
}

# --- Prerequisite failures create nothing ---
foreach ($mode in @('storage_fail','remote_context','wrong_server','wrong_arch','wrong_image','port_busy',
                    'network_inspect_unknown','inexact_absence','absence_uncertain')) {
    Run-Case ("prerequisite_blocks_"+$mode) {
        $r = Invoke-Workflow
        Check ($r.outcome -ceq 'BLOCKED') 'prerequisite_not_blocked'
        Check ((Count-Call 'volume' 'create') -eq 0 -and (Count-Call 'container' 'create') -eq 0 -and
            (Count-Call 'container' 'start') -eq 0) 'prerequisite_created_resources'
    } $mode
}

# --- Evidence resume refusal ---
Run-Case 'existing_evidence_is_not_resume_authority' {
    $path = Join-Path $Root ('case-'+$script:Case)
    New-Item -ItemType Directory -Path $path | Out-Null
    $r = Invoke-Workflow
    Check ($r.code -ceq 'evidence_exists_refuse_resume') 'evidence_resume_accepted'
    Check ($script:Calls.Count -eq 0) 'evidence_resume_had_docker_calls'
}

# --- Browser failure keeps verified management reachable ---
Run-Case 'browser_failure_preserves_verified_url' {
    $r = Invoke-Workflow -SuppressBrowser $false
    Check ($r.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and $r.browser_handling -ceq 'open_failed_use_verified_url') 'browser_failure_hid_management'
    Check ($r.url -ceq $script:Plan.url) 'browser_url_diverged'
} 'browser_fail'

# --- Health failure never claims readiness ---
Run-Case 'health_failure_blocks_without_browser' {
    $r = Invoke-Workflow -SuppressBrowser $false
    Check ($r.outcome -ceq 'BLOCKED' -and -not $r.health_verified) 'health_false_ready'
    Check ($script:BrowserCalls -eq 0) 'browser_on_unhealthy'
} 'health_fail'

# --- Summary ---
$summary = [pscustomobject]@{
    adapter = $Adapter; root = $Root
    total_cases = $script:Results.Count
    status = 'ALL_CASES_PASSED'
    results = $script:Results.ToArray()
}
$summary | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $Root 'offline-summary.json') -Encoding UTF8

# Every case above asserts its own expectation via Check; any divergence throws
# and aborts the run. Reaching this point means every case passed.
Write-Output ('offline_cases_passed: '+$script:Results.Count)
