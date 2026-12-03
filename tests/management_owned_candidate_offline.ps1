#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Manager,
      [Parameter(Mandatory=$true)][string]$CoreHarness,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
. $Manager
$core=Join-Path (Split-Path $Manager -Parent) 'Start-NexusManagementCandidate.ps1'
$text=[IO.File]::ReadAllText($CoreHarness)
$boundary=$text.IndexOf("Run-Case 'consent_required_zero_docker_calls'")
if ($boundary -lt 0) { throw 'core_mock_definitions_missing' }
. ([scriptblock]::Create($text.Substring(0,$boundary))) -Adapter $core -Root $Root

# Core harness mocks every external Docker/network/browser/storage seam.
# Only non-secret synthetic event files below Root are real filesystem writes.
$script:CoreMock=(Get-Item Function:\Invoke-NexusDocker).ScriptBlock
function Invoke-NexusDocker {
    param([string[]]$Arguments)
    $reply=& $script:CoreMock -Arguments $Arguments
    if ($Arguments[0] -eq 'container' -and $Arguments[1] -in @('start','stop')) {
        $script:Container.State.Status=if ($script:Container.State.Running) {'running'} else {'exited'}
        if ($script:OwnedMode -in @('stop_uncertain','stop_uncertain_unknown') -and $Arguments[1] -eq 'stop') {
            $reply=Uncertain
        }
    }
    if ($script:OwnedMode -eq 'stop_uncertain_unknown' -and $Arguments[0] -eq 'container' -and
        $Arguments[1] -eq 'inspect' -and (Count-Call 'container' 'stop') -eq 1) {
        $copy=$reply.stdout | ConvertFrom-Json
        $copy.State.PSObject.Properties.Remove('Running')
        return Reply $copy
    }
    return $reply
}
function Get-NexusOwnedHostIdentity { return @{user_sid='S-1-5-21-1-2-3-1001';machine_guid='unit-machine'} }
function Get-NexusOwnedHashes {
    return @{core=$(if ($script:OwnedMode -eq 'stale_source') {'e'*64} else {'c'*64});manager=('d'*64)}
}
function Assert-NexusOwnedKeyAccess {
    param($Path)
    if ($script:OwnedMode -eq 'key_acl') { throw 'owned_key_acl_rejected' }
}
function Read-NexusOwnedArtifact {
    param($Path,$Maximum)
    $name=Split-Path $Path -Leaf
    if ($script:OwnedMode -eq 'missing_manifest') { throw 'owned_file_unreadable' }
    $bytes=if ($name -eq 'ownership.json') {$script:ManifestBytes.Clone()}
        elseif ($name -eq 'ownership.mac') {$script:Signature.Clone()}
        elseif ($name -eq 'ownership.key') {$script:TestKey.Clone()}
        elseif ($name -eq 'events-private.jsonl') {$script:LaunchBytes.Clone()}
        else { throw 'unexpected_artifact_read' }
    $links=if ($script:OwnedMode -eq 'hardlink') {2} else {1}
    $attributes=if ($script:OwnedMode -eq 'reparse') {1025} elseif ($script:OwnedMode -eq 'not_readonly') {0} else {1}
    return [pscustomobject]@{Bytes=[byte[]]$bytes;Length=$bytes.Length;Links=$links;Attributes=$attributes}
}
function Test-NexusLoopbackPort {
    param($Port)
    $script:PortChecks++
    if ($script:OwnedMode -eq 'port_busy') { throw 'loopback_port_unavailable' }
}
function Setup-Owned {
    param([bool]$Running=$true)
    $script:PortChecks=0
    $script:ManifestPath=Join-Path $Root 'instance\ownership.json'
    $nonce='1'*32
    $script:Container=New-ContainerFixture $nonce
    $script:Container.State | Add-Member NoteProperty Status $(if($Running){'running'}else{'exited'})
    foreach($flag in @('Paused','Restarting','Dead','OOMKilled')) {
        $script:Container.State | Add-Member NoteProperty $flag $false
    }
    $script:Container.State | Add-Member NoteProperty Error ''
    $script:Container.State.Running=$Running
    $mountpoint='/var/lib/docker/volumes/nexus-unit-state/_data'
    $script:Container.Mounts[0] | Add-Member NoteProperty Source $mountpoint
    $script:Volume=[pscustomobject]@{Name=$script:Plan.volume;Labels=@{'nexus.qualification.session'=$nonce}
        Driver='local';Scope='local';Options=$null;CreatedAt='2026-12-03T00:00:00Z';Mountpoint=$mountpoint}
    $script:Network=[pscustomobject]@{Name=$script:Plan.network;Id=('b'*64)
        Labels=@{'nexus.qualification.session'=$nonce};Driver='bridge';Scope='local';Internal=$false}
    $launchResult=[pscustomobject]@{outcome='MANAGEMENT_HEALTH_VERIFIED';container=$script:Plan.container
        container_id=('a'*64);nonce=$nonce;volume=$script:Plan.volume;url=$script:Plan.url}
    $launch=@{kind='consent';approved_creation=$true;nonce=$nonce} | ConvertTo-Json -Compress
    $launch+="`n"+(@{kind='result';result=$launchResult} | ConvertTo-Json -Depth 10 -Compress)+"`n"
    $script:LaunchBytes=[Text.Encoding]::UTF8.GetBytes($launch)
    $script:Data=[pscustomobject][ordered]@{
        schema=1;purpose='nexus-owned-management-v1';user_sid='S-1-5-21-1-2-3-1001';machine_guid='unit-machine'
        core_sha256=('c'*64);manager_sha256=('d'*64);evidence_directory=(Split-Path $script:ManifestPath -Parent)
        launch_log_sha256=(Get-NexusOwnedDigest $script:LaunchBytes);image=$script:QualifiedImage
        container=$script:Plan.container;container_id=('a'*64);nonce=$nonce;volume=$script:Plan.volume
        volume_created_at=$script:Volume.CreatedAt;volume_mountpoint=$mountpoint
        network=$script:Plan.network;network_id=('b'*64);port=18772;url=$script:Plan.url
    }
    $script:ManifestBytes=[Text.Encoding]::UTF8.GetBytes(($script:Data | ConvertTo-Json -Depth 10 -Compress))
    $script:TestKey=[byte[]](1..32)
    $script:Signature=Get-NexusOwnedMac $script:ManifestBytes $script:TestKey
}
function Owned {
    param($Action='Status',[bool]$Approve=$true,[bool]$Browser=$false)
    return Invoke-NexusOwnedManagement $Action $script:ManifestPath $Approve $Browser
}
function No-StateCalls {
    return ((Count-Call 'container' 'start') -eq 0 -and (Count-Call 'container' 'stop') -eq 0 -and
        (Count-Call 'container' 'create') -eq 0 -and (Count-Call 'volume' 'create') -eq 0)
}
function Owned-Case {
    param($Name,[scriptblock]$Body,$Mode='normal')
    $script:OwnedMode=$Mode
    Run-Case $Name $Body
}

Owned-Case 'status_running_observation_not_auth_or_persistence' {
    Setup-Owned
    $r=Owned
    Check ($r.outcome -ceq 'OWNED_OBSERVATION' -and $r.running_observed -and $r.health_verified -and
        -not $r.auth_verified -and -not $r.persistence_verified -and (No-StateCalls)) 'status_false_authority'
}
Owned-Case 'status_stopped_never_probes_other_listener' {
    Setup-Owned $false
    $r=Owned
    Check ($r.outcome -ceq 'OWNED_OBSERVATION' -and -not $r.running_observed -and
        $script:HealthCalls -eq 0 -and (No-StateCalls)) 'stopped_status_contacted_port'
}
foreach($action in @('Stop','Start')) {
    $script:Action=$action
    Owned-Case ("explicit_consent_"+$action) {
        Setup-Owned
        $r=Owned $script:Action $false
        Check ($r.outcome -ceq 'CONSENT_REQUIRED' -and (No-StateCalls)) 'unapproved_management_action'
    }
}
Owned-Case 'stop_once_exact_id_and_strict_confirmed_false' {
    Setup-Owned
    $r=Owned 'Stop'
    Check ($r.outcome -ceq 'OWNED_OBSERVATION' -and -not $r.running_observed -and
        $r.state_calls -eq 1 -and (Count-Call 'container' 'stop') -eq 1) 'stop_not_confirmed'
}
Owned-Case 'stop_already_stopped_no_duplicate' {
    Setup-Owned $false
    $r=Owned 'Stop'
    Check ($r.outcome -ceq 'OWNED_OBSERVATION' -and -not $r.state_changed -and (No-StateCalls)) 'duplicate_stop'
}
Owned-Case 'start_once_exact_id_and_health_after_start' {
    Setup-Owned $false
    $r=Owned 'Start'
    Check ($r.outcome -ceq 'OWNED_OBSERVATION' -and $r.running_observed -and $r.health_verified -and
        $r.state_calls -eq 1 -and $script:PortChecks -eq 1 -and (Count-Call 'container' 'start') -eq 1) 'start_not_confirmed'
}
Owned-Case 'start_already_running_no_port_probe_or_duplicate' {
    Setup-Owned
    $r=Owned 'Start'
    Check ($r.outcome -ceq 'OWNED_OBSERVATION' -and $script:PortChecks -eq 0 -and (No-StateCalls)) 'duplicate_start'
}
Owned-Case 'port_collision_no_substitution_or_start' {
    Setup-Owned $false
    $r=Owned 'Start'
    Check ($r.outcome -ceq 'UNKNOWN' -and $r.code -ceq 'loopback_port_unavailable' -and (No-StateCalls)) 'port_fallback'
} 'port_busy'
foreach($mode in @('missing_manifest','hardlink','reparse','not_readonly','key_acl','stale_source')) {
    Owned-Case ("authority_refusal_"+$mode) {
        Setup-Owned
        $r=Owned 'Stop'
        Check ($r.outcome -ceq 'UNKNOWN' -and (No-StateCalls)) 'unqualified_authority_accepted'
    } $mode
}
foreach($field in @('container','container_id','nonce','image','volume','network','launch_log_sha256')) {
    $script:Field=$field
    Owned-Case ("edited_manifest_and_digest_not_authority_"+$field) {
        Setup-Owned
        $script:Data.($script:Field)='foreign-edited'
        $script:ManifestBytes=[Text.Encoding]::UTF8.GetBytes(($script:Data | ConvertTo-Json -Depth 10 -Compress))
        $r=Owned 'Stop'
        Check ($r.outcome -ceq 'UNKNOWN' -and $r.code -ceq 'owned_attestation_mismatch' -and (No-StateCalls)) 'edited_manifest_trusted'
    }
}
Owned-Case 'modified_launch_evidence_rejected' {
    Setup-Owned
    $script:LaunchBytes=[Text.Encoding]::UTF8.GetBytes('{"kind":"forged"}')
    $r=Owned 'Stop'
    Check ($r.outcome -ceq 'UNKNOWN' -and $r.code -ceq 'owned_launch_evidence_mismatch' -and (No-StateCalls)) 'edited_evidence_trusted'
}
foreach($field in @('Id','Name','Image','Nonce','MountName','MountSource','MountRW','User','Privileged',
                     'NetworkId','VolumeCreatedAt','VolumeNonce','StateNull','StateString','StateNumber','Paused')) {
    $script:Field=$field
    Owned-Case ("live_exact_identity_refusal_"+$field) {
        Setup-Owned
        switch($script:Field) {
            'Id' {$script:Container.Id='f'*64}
            'Name' {$script:Container.Name='/foreign'}
            'Image' {$script:Container.Image='sha256:foreign'}
            'Nonce' {$script:Container.Config.Labels.'nexus.qualification.session'='foreign'}
            'MountName' {$script:Container.Mounts[0].Name='foreign'}
            'MountSource' {$script:Container.Mounts[0].Source='/foreign'}
            'MountRW' {$script:Container.Mounts[0].RW=$false}
            'User' {$script:Container.Config.User='0:0'}
            'Privileged' {$script:Container.HostConfig.Privileged=$true}
            'NetworkId' {$script:Network.Id='f'*64}
            'VolumeCreatedAt' {$script:Volume.CreatedAt='replaced'}
            'VolumeNonce' {$script:Volume.Labels.'nexus.qualification.session'='foreign'}
            'StateNull' {$script:Container.State.Running=$null}
            'StateString' {$script:Container.State.Running='false'}
            'StateNumber' {$script:Container.State.Running=0}
            'Paused' {$script:Container.State.Paused=$true}
        }
        $r=Owned 'Stop'
        Check ($r.outcome -ceq 'UNKNOWN' -and (No-StateCalls)) 'foreign_or_unknown_live_proof_accepted'
    }
}
foreach($mode in @('stop_uncertain','stop_uncertain_unknown','start_uncertain')) {
    Owned-Case ("uncertain_response_no_retry_or_cleanup_"+$mode) {
        Setup-Owned ($script:OwnedMode -ne 'start_uncertain')
        if ($script:OwnedMode -eq 'start_uncertain') { $script:Mode='start_uncertain';$r=Owned 'Start' }
        else { $r=Owned 'Stop' }
        Check ($r.outcome -ceq 'UNKNOWN' -and $r.state_calls -eq 1 -and
            ((Count-Call 'container' 'start')+(Count-Call 'container' 'stop')) -eq 1 -and
            (Count-Call 'container' 'create') -eq 0) 'uncertain_action_retried'
    } $mode
}
Owned-Case 'browser_only_explicit_after_owned_start_health' {
    Setup-Owned $false
    $r=Owned 'Start' $true $true
    Check ($r.browser_handling -ceq 'request_sent' -and $script:BrowserCalls -eq 1 -and $r.health_verified) 'browser_before_health'
}
Owned-Case 'no_browser_for_status_or_stop' {
    Setup-Owned
    $r=Owned 'Status' $true $true
    Check ($r.outcome -ceq 'UNKNOWN' -and $script:BrowserCalls -eq 0 -and (No-StateCalls)) 'unrequested_browser'
}
$summary=[pscustomobject]@{outcome='PASS';cases=$script:Results.Count;results=$script:Results.ToArray()
    real_docker_network_browser_native_compilation_calls=0
    scope='Mocks and non-secret G: test events only; not an OS sandbox'}
$summary | ConvertTo-Json -Depth 12
