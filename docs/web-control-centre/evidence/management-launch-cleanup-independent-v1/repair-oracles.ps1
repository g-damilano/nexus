#requires -Version 5.1
$ErrorActionPreference = 'Stop'
$base = 'G:\NexusQualification\launch-cleanup-independent-v1'
$text = [IO.File]::ReadAllText((Join-Path $base 'frozen\management_launch_candidate_offline.ps1'))
$boundary = $text.IndexOf("Run-Case 'consent_required_zero_docker_calls'")
if ($boundary -lt 0) { throw 'frozen_harness_boundary_missing' }
# Definitions only: no repeat of54/70; all external seams are the frozen mocks.
. ([scriptblock]::Create($text.Substring(0, $boundary))) `
    -Adapter (Join-Path $base 'frozen\Start-NexusManagementCandidate.ps1') `
    -Root (Join-Path $base 'repair-oracle-cases')
$observed = New-Object Collections.Generic.List[object]
foreach ($item in @(
    @{ mode='cleanup_current_missing'; cleanup='unknown_or_refused_requires_owned_resource_review'; stops=0; running=$true },
    @{ mode='cleanup_after_missing'; cleanup='unknown_or_refused_requires_owned_resource_review'; stops=1; running=$false },
    @{ mode='cleanup_after_string_false'; cleanup='unknown_or_refused_requires_owned_resource_review'; stops=1; running=$false },
    @{ mode='cleanup_current_false'; cleanup='owned_container_nonrunning_retained'; stops=0; running=$false },
    @{ mode='health_fail'; cleanup='owned_container_nonrunning_retained'; stops=1; running=$false }
)) {
    $script:Case++
    $script:Mode = $item.mode
    $script:Volume=$null; $script:Network=$null; $script:Container=$null
    $script:Calls=New-Object Collections.Generic.List[object]
    $script:HealthCalls=0; $script:BrowserCalls=0
    $r = Invoke-Workflow
    $stops = Count-Call 'container' 'stop'
    $pass = ($r.outcome -ceq 'BLOCKED' -and $r.code -ceq 'management_health_unverified' -and
        $r.cleanup -ceq $item.cleanup -and $stops -eq $item.stops -and
        $script:Container.State.Running -is [bool] -and
        $script:Container.State.Running -eq $item.running -and
        $script:HealthCalls -eq 40 -and $script:BrowserCalls -eq 0 -and
        (Count-Call 'container' 'start') -eq 1)
    $observed.Add([pscustomobject]@{
        case=$item.mode; expected_cleanup=$item.cleanup; observed_cleanup=$r.cleanup
        expected_stops=$item.stops; observed_stops=$stops
        expected_simulated_running=$item.running; observed_simulated_running=$script:Container.State.Running
        outcome=$r.outcome; health_verified=$r.health_verified
        result=$(if($pass){'PASS'}else{'FAIL'})
    })
}
$summary = [pscustomobject]@{
    scope='Independent actual native PowerShell assertions, frozen repaired adapter; all external seams mocked'
    cases=$observed.Count; results=$observed.ToArray()
    real_Docker_socket_browser_clipboard_nativecompile_executions=0
}
$summary | ConvertTo-Json -Depth 8
if (@($observed | Where-Object {$_.result -cne 'PASS'}).Count -ne 0) {
    throw 'repaired_cleanup_oracle_failed'
}
