#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper)
$ErrorActionPreference='Stop'
. $Helper
Initialize-NexusFirstAccess
$original=${function:Start-NexusFirstAccessWorker}.ToString()
$operationExpression='[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)'
$runspaceExpression='[RunspaceFactory]::CreateRunspace([Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())'
$powershellExpression='[PowerShell]::Create()'
$beginExpression='$powershell.BeginInvoke()'
foreach($needle in @($operationExpression,$runspaceExpression,$powershellExpression,$beginExpression)){
    if(($original.Split(@($needle),[StringSplitOptions]::None)).Count -ne 2){throw 'frozen_factory_expression_not_unique'}
}
$observations=New-Object Collections.Generic.List[object]
function New-ReviewOperation {
    param($Milliseconds)
    $script:Capture.Operation=[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)
    return $script:Capture.Operation
}
function New-ReviewRunspace {
    if($script:Mode -eq 'runspace_create'){
        throw 'synthetic_runspace_create_failure'
    }
    $script:Capture.Runspace=[RunspaceFactory]::CreateRunspace(
        [Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())
    return $script:Capture.Runspace
}
function New-ReviewPowerShell {
    if($script:Mode -eq 'powershell_create'){throw 'synthetic_powershell_create_failure'}
    $script:Capture.PowerShell=[PowerShell]::Create()
    return $script:Capture.PowerShell
}
function Invoke-ReviewBegin {param($PowerShell) throw 'synthetic_begininvoke_failure'}
# Substitute only allocation/BeginInvoke expressions, not control flow, catches,
# cleanup, worker text, permit semantics or assertions. No pipeline is started.
$seamed=$original.Replace($operationExpression,'(New-ReviewOperation $Milliseconds)').
    Replace($runspaceExpression,'(New-ReviewRunspace)').
    Replace($powershellExpression,'(New-ReviewPowerShell)').
    Replace($beginExpression,'(Invoke-ReviewBegin $powershell)')
$factory=[scriptblock]::Create($seamed)
foreach($mode in @('runspace_create','powershell_create','begininvoke')){
    $script:Mode=$mode
    $script:Capture=[pscustomobject]@{Operation=$null;Runspace=$null;PowerShell=$null}
    $failed=$false;$returnedJob=$null
    try{
        try{$returnedJob=& $factory 'synthetic-no-authority' 'Read' 60000}catch{$failed=$true}
        $op=$script:Capture.Operation
        $permitStillUsable=$false
        try{$op.Check();$permitStillUsable=$true}catch{}
        $runspaceUsable=$false
        if($script:Capture.Runspace){
            # Opening only our previously unopened runspace proves source did not
            # dispose it. No command/pipeline/worker or external seam executes.
            try{$script:Capture.Runspace.Open();$runspaceUsable=$true}catch{}
        }
        $powershellDisposed=$null
        if($script:Capture.PowerShell){
            $powershellDisposed=$false
            try{[void]$script:Capture.PowerShell.AddScript('$null')}catch{$powershellDisposed=$true}
        }
        $observations.Add([pscustomobject]@{
            case=$mode;startup_threw=$failed;returned_job=($null -ne $returnedJob)
            operation_cancelled=$op.Cancelled;operation_finished=$op.Finished
            permit_still_checkable_after_failure=$permitStillUsable
            created_runspace_still_openable_after_failure=$runspaceUsable
            captured_powershell_disposed=$powershellDisposed
            expected_all_created_resources_cancelled_disposed=$true
            startup_cleanup_defect_reproduced=($failed -and -not $returnedJob -and
                $permitStillUsable -and -not $op.Cancelled -and
                ($mode -ne 'powershell_create' -or $runspaceUsable))
            covered_catch_positive_control=($mode -eq 'begininvoke' -and $failed -and $op.Cancelled -and $op.Finished -and -not $runspaceUsable -and $powershellDisposed)
        })
    }finally{
        # Reviewer alone releases its captured synthetic allocations after
        # observing the failure; this is not attributed to the product.
        if($script:Capture.Runspace){
            $script:Capture.Runspace.Close();$script:Capture.Runspace.Dispose()
        }
        if($script:Capture.PowerShell){$script:Capture.PowerShell.Dispose()}
        if($script:Capture.Operation){$script:Capture.Operation.Cancel();$script:Capture.Operation.Finish();$script:Capture.Operation.Dispose()}
    }
}
[pscustomobject]@{scope='Exact frozen factory control flow with only allocation-expression fault seams'
    results=$observations.ToArray();worker_pipeline_child_or_secret_reads=0
    reviewer_cleanup_after_observation=$true} | ConvertTo-Json -Depth 8
if(@($observations|Where-Object {$_.startup_cleanup_defect_reproduced}).Count -gt 0){
    throw 'startup_allocations_not_reclaimed'
}
