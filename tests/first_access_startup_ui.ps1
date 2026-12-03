#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if(-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))){throw 'g_test_root_required'}
if(Test-Path -LiteralPath $Root){throw 'fresh_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
Initialize-NexusFirstAccess
$body=${function:Start-NexusFirstAccessWorker}.ToString()
$start=$body.IndexOf("`$work=@'");$end=$body.IndexOf("`n'@",$start)
if($start -lt 0 -or $end -lt 0){throw 'startup_worker_text_boundary_missing'}
$worker="`$work=@'`nparam(`$Helper,`$Path,`$Action,`$Operation)`ntry{[Threading.Thread]::Sleep(400);`$Operation.Check()}catch{`$Operation.Fail()}finally{`$Operation.Finish()}`n'@"
$body=$body.Substring(0,$start)+$worker+$body.Substring($end+3)
$body=$body.Replace('$powershell.BeginInvoke()','(Invoke-UiStartThenThrow $powershell)')
$script:StartupUiFactory=[scriptblock]::Create($body)
$script:UiCalls=[pscustomobject]@{Starts=0;Job=$null;ActualAsync=$null;Browser=0}
$calls=$script:UiCalls
function Invoke-UiStartThenThrow {
    param($PowerShell)
    $script:UiCalls.ActualAsync=$PowerShell.BeginInvoke()
    throw 'synthetic_started_without_handle'
}
function Start-NexusFirstAccessWorker {
    param($Path,$Action,$Milliseconds=60000)
    $script:UiCalls.Starts++
    $script:UiCalls.Job=& $script:StartupUiFactory $Path $Action $Milliseconds
    return $script:UiCalls.Job
}
function Open-NexusCandidateBrowser {param($Url) $script:UiCalls.Browser++}
$state=[pscustomobject]@{Phase=0;Form=$null;Box=$null;VisibleUncertain=$false;Disabled=$false;Failure=$null}
$driver=New-Object Windows.Forms.Timer;$driver.Interval=150
$driver.Add_Tick({
    try{
        $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -eq 'Nexus - protected first access'})[0]
        if(-not $form){return}
        $state.Form=$form
        $controls=@($form.Controls[0].Controls)
        $state.Box=@($controls|Where-Object {$_ -is [NexusFirstAccessV1.CodeBox]})[0]
        $buttons=@($controls|Where-Object {$_ -is [Windows.Forms.Button]})
        if($state.Phase -eq 0){
            if($state.Box.Text.Length -ne 0){throw 'preconsent_value'}
            $buttons[0].PerformClick()
            $state.Disabled=(-not $buttons[0].Enabled -and -not $buttons[1].Enabled -and -not $buttons[2].Enabled)
            $status=@($controls|Where-Object {$_.AccessibleName -eq 'First access status'})[0]
            $state.VisibleUncertain=($status.Text -like 'UNCERTAIN worker startup custody*')
            if(-not $state.Disabled -or -not $state.VisibleUncertain -or -not $calls.Job.StartupUncertain){
                throw 'startup_custody_not_visible_and_blocked'
            }
            $buttons[0].PerformClick();$buttons[1].PerformClick();$buttons[2].PerformClick()
            $state.Phase=1;return
        }
        if($calls.ActualAsync.IsCompleted){
            # Completion has been queued while startup uncertainty remains:
            # completion timer may NOT present or re-enable actions.
            if($state.Box.Text.Length -ne 0 -or $buttons[0].Enabled -or $buttons[1].Enabled -or $buttons[2].Enabled){
                throw 'late_startup_completion_unblocked_controls'
            }
            $form.CancelButton.PerformClick();$driver.Stop()
        }
    }catch{
        $state.Failure=if($_.Exception.Message -cmatch '^[a-z_]+$'){$_.Exception.Message}else{'startup_ui_test_failure'}
        $driver.Stop();if($state.Form){$state.Form.Close()}
    }
}.GetNewClosure())
$driver.Start();$held=$false
try{Show-NexusFirstAccess 'synthetic-no-authority'}
catch{
    if($_.Exception.Message -ceq 'worker_cleanup_uncertain'){$held=$true}else{throw}
}finally{$driver.Stop();$driver.Dispose()}
if($state.Failure){throw $state.Failure}
if(-not $held -or $calls.Starts -ne 1 -or $calls.Browser -ne 0 -or
    -not $state.Form.IsDisposed -or $state.Box.Text.Length -ne 0 -or -not $state.Box.UseSystemPasswordChar -or
    -not $calls.ActualAsync.IsCompleted -or $calls.Job.Operation.HasPrivateResult -or
    $calls.Job.Operation.ActiveChildren -ne 0 -or $calls.Job.Operation.CleanupConfirmed){
    throw 'startup_ui_custody_or_late_result_failure'
}
$record=[pscustomobject]@{outcome='PASS_EXPECTED_UNCERTAIN';one_attempt=$true
    startup_custody_visible=$state.VisibleUncertain;pending_actions_disabled=$state.Disabled
    late_completion_never_presented_or_reenabled=$true;clear_remask_dispose=$true
    historical_uncertainty_not_cleared=$true;worker_terminal=$true
    actual_docker_private_child_token_browser_clipboard_calls=0
    scope='Actual owned Form and scheduled nonsecret400ms runspace; no secret/authority operation'}
$record|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json
