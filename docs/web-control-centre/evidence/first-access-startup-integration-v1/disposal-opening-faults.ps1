#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,[Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if(-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\')) -or (Test-Path -LiteralPath $Root)){throw 'fresh_g_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
Initialize-NexusFirstAccess
$source=${function:Start-NexusFirstAccessWorker}.ToString()
Add-Type -ReferencedAssemblies ([Management.Automation.PSObject].Assembly.Location) -TypeDefinition @'
using System.Management.Automation;
using System.Management.Automation.Provider;
using System.Threading;
public static class ReviewOpeningProbe { public static volatile bool Started; }
[CmdletProvider("ReviewSlowProvider",ProviderCapabilities.None)]
public sealed class ReviewSlowProvider : DriveCmdletProvider {
 protected override ProviderInfo Start(ProviderInfo info) {
  ReviewOpeningProbe.Started=true;
  Thread.Sleep(4200);
  return base.Start(info);
 }
}
'@
function New-ReviewPermit {
    param($Milliseconds)
    $script:Capture.Operation=[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)
    return $script:Capture.Operation
}
function New-ReviewSpace {
    $initial=[Management.Automation.Runspaces.InitialSessionState]::CreateDefault2()
    if($script:Mode -eq 'opening'){
        $initial.Providers.Add((New-Object Management.Automation.Runspaces.SessionStateProviderEntry(
            'ReviewSlowProvider',[ReviewSlowProvider],$null)))
    }
    $script:Capture.Runspace=[RunspaceFactory]::CreateRunspace($initial)
    return $script:Capture.Runspace
}
function New-ReviewShell {
    $script:Capture.PowerShell=[PowerShell]::Create()
    return $script:Capture.PowerShell
}
function Open-ReviewSpace {
    param($Runspace)
    if($script:Mode -eq 'opening'){
        $Runspace.OpenAsync()
        if($Runspace.RunspaceStateInfo.State -ne 'Opening'){throw 'fixture_opening_state_not_reached'}
        throw 'synthetic_partial_open_failure'
    }
    $Runspace.Open()
}
function Invoke-ReviewBegin {param($PowerShell) throw 'synthetic_unscheduled_start_failure'}
function Dispose-ReviewShell {
    param($PowerShell)
    if($script:Mode -eq 'powershell_dispose'){$script:DisposeFaults++;throw 'synthetic_shell_dispose_failure'}
    $PowerShell.Dispose()
}
function Dispose-ReviewSpace {
    param($Runspace)
    if($script:Mode -eq 'runspace_dispose'){$script:DisposeFaults++;throw 'synthetic_space_dispose_failure'}
    $Runspace.Dispose()
}
$map=[ordered]@{
    '[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)'='(New-ReviewPermit $Milliseconds)'
    '[RunspaceFactory]::CreateRunspace([Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())'='(New-ReviewSpace)'
    '[PowerShell]::Create()'='(New-ReviewShell)'
    '$runspace.Open()'='Open-ReviewSpace $runspace'
    '$powershell.BeginInvoke()'='(Invoke-ReviewBegin $powershell)'
    '$powershell.Dispose()'='Dispose-ReviewShell $powershell'
    '$runspace.Dispose()'='Dispose-ReviewSpace $runspace'
}
$body=$source
foreach($item in $map.GetEnumerator()){
    if(($body.Split(@($item.Key),[StringSplitOptions]::None)).Count -ne 2){throw 'factory_fault_seam_not_unique'}
    $body=$body.Replace($item.Key,$item.Value)
}
$factory=[scriptblock]::Create($body)
$results=New-Object Collections.Generic.List[object]
foreach($mode in @('powershell_dispose','runspace_dispose','opening')){
    $script:Mode=$mode;$script:DisposeFaults=0
    $script:Capture=[pscustomobject]@{Operation=$null;Runspace=$null;PowerShell=$null}
    $box=New-Object NexusFirstAccessV1.CodeBox
    try{
        $job=& $factory 'synthetic-no-authority' 'Read' 60000
        $sameObjects=($job.Operation -eq $script:Capture.Operation -and $job.Runspace -eq $script:Capture.Runspace -and $job.PowerShell -eq $script:Capture.PowerShell)
        if(-not $job -or -not $job.StartupUncertain -or -not $sameObjects -or $job.Async -or -not $job.Operation.Cancelled){throw 'startup_uncertain_custody_lost'}
        if($mode -ne 'opening' -and $script:DisposeFaults -ne 1){throw 'dispose_fault_not_exercised'}
        $clock=[Diagnostics.Stopwatch]::StartNew()
        $first=Close-NexusFirstAccessWorker $job
        $elapsed=$clock.ElapsedMilliseconds
        $firstState=$script:Capture.Runspace.RunspaceStateInfo.State.ToString()
        if($first){throw 'uncertain_cleanup_claimed_pass'}
        if($mode -eq 'opening'){
            [pscustomobject]@{phase='first_opening_join_observed';sdk_state=$firstState;join_ms=$elapsed;provider_started=[ReviewOpeningProbe]::Started}|ConvertTo-Json -Compress
            # Real SDK Opening state, not a mocked state property. Returning
            # before the4.2s initializer ends demonstrates no blocking Dispose.
            if(-not [ReviewOpeningProbe]::Started -or $firstState -ne 'Opening' -or $elapsed -lt 2800 -or $elapsed -gt 4000){throw 'partial_open_join_not_bounded'}
            $wait=[Diagnostics.Stopwatch]::StartNew()
            while($script:Capture.Runspace.RunspaceStateInfo.State -eq 'Opening' -and $wait.ElapsedMilliseconds -lt 5000){
                [Threading.Thread]::Sleep(20)
            }
            if($script:Capture.Runspace.RunspaceStateInfo.State -eq 'Opening'){throw 'own_initializer_not_terminal'}
        }
        $second=Close-NexusFirstAccessWorker $job
        if($second -or $job.Operation.CleanupConfirmed -or $job.Operation.Present($box) -or $box.Text.Length -ne 0){throw 'late_uncertainty_or_result_promoted'}
        if($job.Operation.ActiveChildren -ne 0 -or $job.Operation.HasPrivateResult){throw 'unexpected_private_resources'}
        $results.Add([pscustomobject]@{case=$mode;pass=$true;explicit_allocation_custody=$sameObjects
            cancelled=$job.Operation.Cancelled;first_close_clean=$first;second_close_clean=$second
            first_close_ms=$elapsed;first_sdk_runspace_state=$firstState
            no_late_presentation=$true;private_children_or_payload=0;injected_disposal_faults=$script:DisposeFaults})
    }finally{
        # Reviewer releases only its captured, now non-running resources. No
        # product claim of early cleanup, no pipeline Stop or process termination.
        $space=$script:Capture.Runspace
        if($space -and $space.RunspaceStateInfo.State -eq 'Opening'){
            $wait=[Diagnostics.Stopwatch]::StartNew()
            while($space.RunspaceStateInfo.State -eq 'Opening' -and $wait.ElapsedMilliseconds -lt 6000){[Threading.Thread]::Sleep(20)}
        }
        if($script:Capture.PowerShell){$script:Capture.PowerShell.Dispose()}
        if($space -and $space.RunspaceStateInfo.State -ne 'Opening'){$space.Dispose()}
        if($script:Capture.Operation){$script:Capture.Operation.Cancel();$script:Capture.Operation.Dispose()}
        $box.ClearCode();$box.Dispose()
    }
}
[pscustomobject]@{outcome='PASS_EXPECTED_UNCERTAIN';cases=3;results=$results.ToArray()
    scope='Actual owned SDK allocations; disposal expression faults and real asynchronous Opening initializer'
    worker_private_child_Docker_token_browser_clipboard_calls=0} | ConvertTo-Json -Depth 8
