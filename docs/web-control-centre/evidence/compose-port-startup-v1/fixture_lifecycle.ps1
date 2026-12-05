#requires -Version 5.1
# Qualification-only exact fresh-lab observation/transition, NOT a product
# ownership authority, retained-instance adopter, or general management command.
param([string]$Root, [string]$Operation)
$ErrorActionPreference = 'Stop'
$requestedOperation = $Operation
try {
    if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
        [IntPtr]::Size -ne 8 -or $Root -cne 'G:\NexusQualification\compose-port-startup-private-v3' -or
        $requestedOperation -cnotin @('Observe','Start','Stop','Preflight')) { throw 'fixture_scope_rejected' }
    $core = Join-Path $Root 'derived/Start-NexusManagementCandidate.ps1'
    if ((Get-FileHash -LiteralPath $core -Algorithm SHA256).Hash.ToLowerInvariant() -cne
        '8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023') { throw 'fixture_source_rejected' }
    . $core
    $script:NexusEvidence = $null
    $script:NexusEventBuffer = New-Object Collections.Generic.List[object]
    if ($requestedOperation -ceq 'Preflight') {
        Write-NexusCandidateEvent @{kind='fixture_preflight';approved_creation=$false}
        Assert-NexusCandidate ($script:NexusEventBuffer.Count -eq 1 -and
            $script:NexusEventBuffer[0].kind -ceq 'fixture_preflight' -and
            $script:NexusEventBuffer[0].approved_creation -eq $false) 'fixture_event_sink_failed'
        '{"outcome":"FIXTURE_PREFLIGHT","exit_code":0,"buffer_event_count":1,"docker_calls":0}'
        exit 0
    }
    $resultPath = Join-Path $Root 'launch-result-private.json'
    if ((Get-Item -LiteralPath $resultPath).Length -gt 16384) { throw 'fixture_launch_result_rejected' }
    $launch = Get-Content -LiteralPath $resultPath -Raw | ConvertFrom-Json
    $eventsPath = Join-Path $Root 'creation-evidence/events-private.jsonl'
    if ((Get-Item -LiteralPath $eventsPath).Length -gt 4194304) { throw 'fixture_events_rejected' }
    $events = @(Get-Content -LiteralPath $eventsPath | ForEach-Object { $_ | ConvertFrom-Json })
    $image = 'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1'
    Assert-NexusCandidate ([string]::IsNullOrEmpty($env:DOCKER_HOST)) 'fixture_context_override'
    Assert-NexusCandidate ($launch.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and
        $launch.exit_code -eq 0 -and $launch.health_verified -eq $true -and
        $launch.state_binding_verified -eq $true -and $launch.persistence_verified -eq $false -and
        $launch.browser_handling -ceq 'suppressed' -and
        $launch.url -ceq 'http://127.0.0.1:18898' -and
        $launch.container_id -cmatch '\A[0-9a-f]{64}\z' -and
        $launch.nonce -cmatch '\A[0-9a-f]{32}\z' -and
        $launch.container -cmatch '\Anexus-portlive-[0-9a-f]{12}-management\z') 'fixture_launch_result_rejected'
    $instance = $launch.container.Substring(0, $launch.container.Length - '-management'.Length)
    Assert-NexusCandidate ($launch.volume -ceq ($instance + '-state')) 'fixture_volume_rejected'
    $plan = Get-NexusLaunchPlan $image $instance $launch.volume '/var/lib/nexus' 18898
    Assert-NexusCandidate ($plan.outcome -ceq 'PLAN_ONLY') 'fixture_plan_rejected'
    $consent = @($events | Where-Object { $_.kind -ceq 'consent' })
    $started = @($events | Where-Object { $_.kind -ceq 'stopped_binding_verified' })
    $finished = @($events | Where-Object { $_.kind -ceq 'result' })
    Assert-NexusCandidate ($consent.Count -eq 1 -and $started.Count -eq 1 -and $finished.Count -eq 1 -and
        $consent[0].approved_creation -eq $true -and $consent[0].nonce -ceq $launch.nonce -and
        $consent[0].plan.image -ceq $image -and $consent[0].plan.container -ceq $plan.container -and
        $consent[0].plan.volume -ceq $plan.volume -and $consent[0].plan.port -eq 18898 -and
        $started[0].id -ceq $launch.container_id -and
        $finished[0].result.container_id -ceq $launch.container_id -and
        $finished[0].result.nonce -ceq $launch.nonce) 'fixture_creation_provenance_rejected'
    $context = (Invoke-NexusCheckedDocker @('context','inspect','desktop-linux','--format','{{json .Endpoints.docker.Host}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($context -ceq 'npipe:////./pipe/dockerDesktopLinuxEngine') 'fixture_context_rejected'
    $info = Get-NexusDockerObject 'container' $launch.container_id
    $volume = Get-NexusDockerObject 'volume' $plan.volume
    $network = Get-NexusDockerObject 'network' $plan.network
    $expectedRunning = $requestedOperation -cne 'Start'
    Assert-NexusStoppedBinding $info $plan $launch.nonce $launch.container_id $expectedRunning
    Assert-NexusCandidate ($volume.Name -ceq $plan.volume -and $network.Name -ceq $plan.network -and
        $volume.Labels.'nexus.qualification.session' -ceq $launch.nonce -and
        $network.Labels.'nexus.qualification.session' -ceq $launch.nonce -and
        $volume.Labels.'nexus.bundle.image' -ceq $image -and
        $network.Labels.'nexus.bundle.image' -ceq $image -and
        $info.Config.Labels.'nexus.bundle.image' -ceq $image -and
        $info.Mounts[0].Source -ceq $volume.Mountpoint -and
        $info.NetworkSettings.Networks.($plan.network).NetworkID -ceq $network.Id) 'fixture_resource_binding_rejected'
    $calls = 0
    if ($requestedOperation -ceq 'Stop') {
        $calls = 1
        [void](Invoke-NexusCheckedDocker @('container','stop','--time','10',$launch.container_id))
        $info = Get-NexusDockerObject 'container' $launch.container_id
        Assert-NexusStoppedBinding $info $plan $launch.nonce $launch.container_id $false
    } elseif ($requestedOperation -ceq 'Start') {
        $calls = 1
        [void](Invoke-NexusCheckedDocker @('container','start',$launch.container_id))
        $healthy = $false
        for ($i = 0; $i -lt 40; $i++) {
            $info = Get-NexusDockerObject 'container' $launch.container_id
            Assert-NexusStoppedBinding $info $plan $launch.nonce $launch.container_id $true
            if (Test-NexusManagementHealth $plan.url) { $healthy = $true; break }
            Start-Sleep -Milliseconds 250
        }
        Assert-NexusCandidate $healthy 'fixture_restart_health_unknown'
    } else {
        Assert-NexusCandidate (Test-NexusManagementHealth $plan.url) 'fixture_health_unknown'
    }
    [pscustomobject]@{outcome='FRESH_FIXTURE_OBSERVATION';exit_code=0;operation=$requestedOperation
        container_id=$launch.container_id;running=$info.State.Running;binding_verified=$true
        state_calls=$calls;health_verified=($requestedOperation -cne 'Stop')
        product_ownership_authority=$false} | ConvertTo-Json -Depth 5
    exit 0
} catch {
    # Never serialize raw metadata/exception, launch records, state or credentials.
    '{"outcome":"HOLD","exit_code":1,"code":"fixture_guard_or_operation_failed"}'
    exit 1
}
