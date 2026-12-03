#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if(-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))){throw 'g_test_root_required'}
if(Test-Path -LiteralPath $Root){throw 'fresh_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
Initialize-NexusFirstAccess
$original=${function:Start-NexusFirstAccessWorker}.ToString()
function New-StartupOperation {
    param($Milliseconds)
    $script:Capture.Operation=[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)
    return $script:Capture.Operation
}
function New-StartupRunspace {
    $script:Capture.Runspace=[RunspaceFactory]::CreateRunspace(
        [Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())
    return $script:Capture.Runspace
}
function New-StartupPowerShell {
    $script:Capture.PowerShell=[PowerShell]::Create()
    return $script:Capture.PowerShell
}
function Set-StartupApartment {
    param($Runspace)
    if($script:Mode -eq 'apartment_property'){throw 'synthetic_apartment_failure'}
    $Runspace.ApartmentState='MTA'
}
function Set-StartupThreadOptions {
    param($Runspace)
    if($script:Mode -eq 'thread_property'){throw 'synthetic_thread_property_failure'}
    $Runspace.ThreadOptions='ReuseThread'
}
function Open-StartupRunspace {
    param($Runspace)
    if($script:Mode -eq 'open_before'){throw 'synthetic_open_before_failure'}
    $Runspace.Open()
    if($script:Mode -eq 'open_after'){throw 'synthetic_open_after_failure'}
}
function Set-StartupPowerShellRunspace {
    param($PowerShell,$Runspace)
    $PowerShell.Runspace=$Runspace
    if($script:Mode -eq 'runspace_assignment'){throw 'synthetic_assignment_failure'}
}
function Invoke-StartupBegin {
    param($PowerShell)
    # Only our nonsecret bounded fixture pipeline, not the real worker body.
    $script:Capture.Async=$PowerShell.BeginInvoke()
    throw 'synthetic_started_without_returned_handle'
}
$map=[ordered]@{
    '[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)'='(New-StartupOperation $Milliseconds)'
    '[RunspaceFactory]::CreateRunspace([Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())'='(New-StartupRunspace)'
    '[PowerShell]::Create()'='(New-StartupPowerShell)'
    '$runspace.ApartmentState=''MTA'''='Set-StartupApartment $runspace'
    '$runspace.ThreadOptions=''ReuseThread'''='Set-StartupThreadOptions $runspace'
    '$runspace.Open()'='Open-StartupRunspace $runspace'
    '$powershell.Runspace=$runspace'='Set-StartupPowerShellRunspace $powershell $runspace'
}
$base=$original
foreach($item in $map.GetEnumerator()){
    if(($base.Split(@($item.Key),[StringSplitOptions]::None)).Count -ne 2){throw 'startup_seam_not_unique'}
    $base=$base.Replace($item.Key,$item.Value)
}
$records=New-Object Collections.Generic.List[object]
foreach($mode in @('apartment_property','thread_property','open_before','open_after','runspace_assignment',
    'scheduled_then_throw','scheduled_uncooperative')){
    $script:Mode=$mode
    $script:Capture=[pscustomobject]@{Operation=$null;Runspace=$null;PowerShell=$null;Async=$null}
    $body=$base
    if($mode -like 'scheduled*'){
        $pause=if($mode -eq 'scheduled_uncooperative'){4200}else{400}
        # Preserve factory/catch/ownership control flow. Replace worker contents
        # only for these two start-after-scheduling faults: no Docker, files,
        # profile, secret reader or application work executes.
        $start=$body.IndexOf("`$work=@'")
        $end=$body.IndexOf("`n'@",$start)
        if($start -lt 0 -or $end -lt 0){throw 'startup_worker_text_boundary_missing'}
        $worker="`$work=@'`nparam(`$Helper,`$Path,`$Action,`$Operation)`ntry{[Threading.Thread]::Sleep($pause);`$Operation.Check()}catch{`$Operation.Fail()}finally{`$Operation.Finish()}`n'@"
        $body=$body.Substring(0,$start)+$worker+$body.Substring($end+3)
        $body=$body.Replace('$powershell.BeginInvoke()','(Invoke-StartupBegin $powershell)')
    }
    $factory=[scriptblock]::Create($body)
    $job=$null;$threw=$false;$returnedMs=$null
    $clock=[Diagnostics.Stopwatch]::StartNew()
    try{
        try{$job=& $factory 'synthetic-no-authority' 'Read' 60000}catch{
            if($_.Exception.Message -cne 'worker_start_unavailable'){throw 'raw_startup_exception_escaped'}
            $threw=$true
        }
        $returnedMs=$clock.ElapsedMilliseconds
        $op=$script:Capture.Operation
        $checkable=$false;try{$op.Check();$checkable=$true}catch{}
        if(-not $op.Cancelled -or $checkable){throw 'startup_permit_still_usable'}
        $scheduled=($mode -like 'scheduled*')
        $firstClose=$null
        if($scheduled){
            if($threw -or -not $job -or -not $job.StartupUncertain -or $job.Async -or
                $job.Operation -ne $op -or $job.Runspace -ne $script:Capture.Runspace -or
                $job.PowerShell -ne $script:Capture.PowerShell){throw 'partially_started_custody_lost'}
            if($returnedMs -gt 1000){throw 'factory_blocked_on_started_pipeline'}
            $firstClose=Close-NexusFirstAccessWorker $job
            if($firstClose){throw 'startup_uncertainty_relabelled_pass'}
            if($mode -eq 'scheduled_uncooperative' -and $script:Capture.Async.IsCompleted){
                throw 'unfinished_join_blocked_until_pipeline_end'
            }
            # Test alone boundedly waits for its controlled nonsecret fixture.
            if(-not $script:Capture.Async.IsCompleted -and
                -not $script:Capture.Async.AsyncWaitHandle.WaitOne(3000)){throw 'startup_fixture_not_bounded'}
            if(Close-NexusFirstAccessWorker $job){throw 'late_cleanup_cleared_historical_uncertainty'}
        }else{
            if(-not $threw -or $job -or -not $op.Finished){throw 'unstarted_ownership_not_reclaimed'}
        }
        $rs=$script:Capture.Runspace
        $ps=$script:Capture.PowerShell
        $spaceOpenable=$false
        if($rs){try{$rs.Open();$spaceOpenable=$true}catch{}}
        $psDisposed=$null
        if($ps){$psDisposed=$false;try{[void]$ps.AddScript('$null')}catch{$psDisposed=$true}}
        if($spaceOpenable -or ($ps -and -not $psDisposed)){throw 'created_startup_object_not_disposed'}
        if(-not $op.Finished -or $op.ActiveChildren -ne 0 -or $op.HasPrivateResult){throw 'startup_result_not_released'}
        $records.Add([pscustomobject]@{case=$mode;pass=$true;operation_cancelled=$op.Cancelled
            operation_finished=$op.Finished;permit_checkable=$checkable;startup_threw=$threw
            explicit_partial_custody=($null -ne $job);returned_ms=$returnedMs
            first_join_claimed_clean=$firstClose;runspace_openable_after_cleanup=$spaceOpenable
            powershell_disposed=$psDisposed;private_children_or_payload=0})
    }finally{
        # Only our captured allocations; no Stop or disposal of a live pipeline.
        $terminal=(-not $script:Capture.Async -or $script:Capture.Async.IsCompleted)
        if($terminal){
            if($script:Capture.PowerShell){$script:Capture.PowerShell.Dispose()}
            if($script:Capture.Runspace){$script:Capture.Runspace.Dispose()}
            if($script:Capture.Operation){$script:Capture.Operation.Cancel();$script:Capture.Operation.Dispose()}
        }
    }
}
$record=[pscustomobject]@{outcome='PASS';cases=$records.Count;results=$records.ToArray()
    actual_docker_private_child_token_browser_clipboard_calls=0
    scope='Real captured permit/Runspace/PowerShell; observing property/Open/start seams; two controlled nonsecret pipelines only'}
$record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json -Depth 10
