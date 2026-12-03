#requires -Version 5.1
# Reuse only frozen native harness definitions; every external seam stays mocked.
$ErrorActionPreference = 'Stop'
$base = 'G:\NexusQualification\launch-adapter-review-v1'
$text = [IO.File]::ReadAllText((Join-Path $base 'frozen\management_launch_candidate_offline.ps1'))
$boundary = $text.IndexOf("Run-Case 'consent_required_zero_docker_calls'")
if ($boundary -lt 0) { throw 'frozen_harness_boundary_missing' }
. ([scriptblock]::Create($text.Substring(0, $boundary))) `
    -Adapter (Join-Path $base 'frozen\Start-NexusManagementCandidate.ps1') `
    -Root (Join-Path $base 'cleanup-canary')
$script:NativeDockerMock = (Get-Item Function:\Invoke-NexusDocker).ScriptBlock
function Invoke-NexusDocker {
    param([string[]]$Arguments)
    $reply = & $script:NativeDockerMock -Arguments $Arguments
    # The40 normal health polls see a valid running object. Only cleanup reads
    # become valid JSON with missing liveness proof, not an absence/engine error.
    if ($Arguments[0] -eq 'container' -and $Arguments[1] -eq 'inspect' -and
        $script:HealthCalls -eq 40 -and $reply.exit_code -eq 0) {
        $object = $reply.stdout | ConvertFrom-Json
        $object.State.PSObject.Properties.Remove('Running')
        $reply.stdout = $object | ConvertTo-Json -Depth 30 -Compress
    }
    return $reply
}
$script:Mode = 'health_fail'
$script:Case = 1
$script:Volume = $null; $script:Network = $null; $script:Container = $null
$script:Calls = New-Object Collections.Generic.List[object]
$script:HealthCalls = 0; $script:BrowserCalls = 0
$result = Invoke-Workflow
$observation = [pscustomobject]@{
    scope = 'Actual Windows PowerShell execution of frozen adapter; all external seams mocked'
    expected_cleanup = 'unknown_or_refused_requires_owned_resource_review'
    observed_cleanup = $result.cleanup
    outcome = $result.outcome
    code = $result.code
    simulated_container_still_running = ($script:Container.State.Running -eq $true)
    mocked_stop_calls = (Count-Call 'container' 'stop')
    real_docker_socket_browser_executions = 0
    false_nonrunning_custody_reproduced = (
        $result.cleanup -ceq 'owned_container_nonrunning_retained' -and
        $script:Container.State.Running -eq $true)
}
$observation | ConvertTo-Json -Depth 6
if (-not $observation.false_nonrunning_custody_reproduced) { throw 'counterexample_not_reproduced' }
