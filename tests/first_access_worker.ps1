#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root,
    [string]$Cases='success,preauthority,health,private,postread,browser,late')
$ErrorActionPreference='Stop'
if(-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))){throw 'g_test_root_required'}
if(Test-Path -LiteralPath $Root){throw 'fresh_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
Initialize-NexusFirstAccess
Add-Type -TypeDefinition @'
using System;
using System.Diagnostics;
using System.Threading;
public static class NexusWorkerProbe {
 public static volatile string Mode,Stage;
 public static int Reads,Authorities,Boots;
 public static bool Mta,EnvironmentUnchanged,WorkerUiPermitRejected;
 public static object PrivateResult;
 public static void Wait(string stage,object operation) {
  Stage=stage;
  Stopwatch watch=Stopwatch.StartNew();
  while(watch.ElapsedMilliseconds<90000) {operation.GetType().GetMethod("Check").Invoke(operation,null);Thread.Sleep(10);}
 }
}
'@
$fixture=@'
using System;
using System.Threading;
public static class Child {
 public static void Main(string[] args) {
  Console.Write(new String('S',43)+"\n"+DateTimeOffset.UtcNow.AddMinutes(5).ToUnixTimeMilliseconds()+"\n");
  if(args[0]=="private") {Console.Out.Flush();Thread.Sleep(30000);}
 }
}
'@
$exe=Join-Path $Root 'synthetic-private-child.exe'
Add-Type -TypeDefinition $fixture -OutputAssembly $exe -OutputType ConsoleApplication
# No shipped synthetic mode/injection parameter. This test clones the exact
# production runspace factory and injects seams ONLY into its local work text.
$setup=@'

function global:Invoke-NexusDocker { throw 'test_docker_forbidden' }
function Get-NexusFirstAccessAuthority {
 param($Path)
 [NexusWorkerProbe]::Mta=([Threading.Thread]::CurrentThread.ApartmentState -eq 'MTA')
 try { [void][NexusFirstAccessV1.Operation]::FromUi(100);[NexusWorkerProbe]::WorkerUiPermitRejected=$false }
 catch { [NexusWorkerProbe]::WorkerUiPermitRejected=$true }
 [NexusWorkerProbe]::Authorities++
 [NexusWorkerProbe]::EnvironmentUnchanged=($env:NEXUS_STATE_DIR -ceq 'SYNTHETIC_DO_NOT_USE_OPERATOR_STATE')
 if([NexusWorkerProbe]::Mode -eq 'join_uncertain') {
  [NexusWorkerProbe]::Stage='preauthority'
  [Threading.Thread]::Sleep(4200)
 }
 if([NexusWorkerProbe]::Mode -eq 'preauthority' -and [NexusWorkerProbe]::Authorities -eq 1) {
  [NexusWorkerProbe]::Wait('preauthority',$global:NexusFirstAccessOperation)
 }
 if([NexusWorkerProbe]::Mode -eq 'postread' -and [NexusWorkerProbe]::Authorities -eq 3) {
  [NexusWorkerProbe]::Wait('postread',$global:NexusFirstAccessOperation)
 }
 return [pscustomobject]@{data=@{url='http://127.0.0.1:18998'}}
}
function Get-NexusFirstAccessBoot {
 param($Authority)
 [NexusWorkerProbe]::Boots++
 if([NexusWorkerProbe]::Mode -in @('health','browser','deadline')) {
  [NexusWorkerProbe]::Wait('health',$global:NexusFirstAccessOperation)
 }
 return 'same_boot'
}
function Read-NexusFirstAccessPrivate {
 param($Authority)
 $global:NexusFirstAccessOperation.Check()
 [NexusWorkerProbe]::Reads++;[NexusWorkerProbe]::Stage='private'
 $private=[NexusFirstAccessV1.PrivatePipe]::Run('FIXTURE_EXE',[NexusWorkerProbe]::Mode,10000,$global:NexusFirstAccessOperation)
 [NexusWorkerProbe]::PrivateResult=$private
 return $private
}
'@
$setup=$setup.Replace('FIXTURE_EXE',$exe.Replace("'","''"))
$factory=${function:Start-NexusFirstAccessWorker}.ToString()
$factory=$factory.Replace(' Install-NexusFirstAccessWorkerBoundary $Operation',
    (' Install-NexusFirstAccessWorkerBoundary $Operation'+$setup))
$script:WorkerFactory=[scriptblock]::Create($factory)
function Start-NexusFirstAccessWorker {
    param($Path,$Action,$Milliseconds=60000)
    $script:WorkerCapture.Job=& $script:WorkerFactory $Path $Action $Milliseconds
    return $script:WorkerCapture.Job
}
$script:BrowserCalls=0
$env:NEXUS_STATE_DIR='SYNTHETIC_DO_NOT_USE_OPERATOR_STATE'
function Open-NexusCandidateBrowser {param($Url) $script:BrowserCalls++}
$results=New-Object Collections.Generic.List[object]
foreach($case in $Cases.Split(',')){
    [NexusWorkerProbe]::Mode=$case;[NexusWorkerProbe]::Stage=''
    [NexusWorkerProbe]::Reads=0;[NexusWorkerProbe]::Authorities=0;[NexusWorkerProbe]::Boots=0
    [NexusWorkerProbe]::Mta=$false
    [NexusWorkerProbe]::EnvironmentUnchanged=$false;[NexusWorkerProbe]::PrivateResult=$null
    [NexusWorkerProbe]::WorkerUiPermitRejected=$false
    $script:WorkerCapture=[pscustomobject]@{Job=$null}
    $capture=$script:WorkerCapture
    $state=[pscustomobject]@{Phase=0;Form=$null;Box=$null;Failure=$null;CloseWatch=$null;PendingDisabled=$false;Presented=$false}
    $driver=New-Object Windows.Forms.Timer;$driver.Interval=30
    $driver.Add_Tick({
        try {
            $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -eq 'Nexus - protected first access'})[0]
            if(-not $form){return}
            $state.Form=$form
            $controls=@($form.Controls[0].Controls)
            $box=@($controls|Where-Object {$_ -is [NexusFirstAccessV1.CodeBox]})[0]
            $state.Box=$box
            $buttons=@($controls|Where-Object {$_ -is [Windows.Forms.Button]})
            $read=$buttons[0];$reveal=$buttons[1];$browser=$buttons[2]
            if($state.Phase -eq 0){
                if($box.Text.Length -ne 0 -or [NexusWorkerProbe]::Reads -ne 0){throw 'preconsent_secret'}
                if($case -eq 'browser'){$browser.PerformClick()}else{$read.PerformClick()}
                $state.PendingDisabled=(-not $read.Enabled -and -not $reveal.Enabled -and -not $browser.Enabled)
                if(-not $state.PendingDisabled){throw 'pending_actions_enabled'}
                $read.PerformClick();$reveal.PerformClick();$browser.PerformClick()
                if($case -eq 'late'){
                    # Own UI intentionally occupied until completion is queued;
                    # no message pumping. Close BEFORE the completion timer.
                    if(-not $capture.Job.Async.AsyncWaitHandle.WaitOne(5000)){throw 'worker_never_completed'}
                    $state.CloseWatch=[Diagnostics.Stopwatch]::StartNew()
                    $form.Close();$driver.Stop();return
                }
                $state.Phase=1;return
            }
            if($case -eq 'success'){
                if($box.Text.Length -eq 43){
                    $state.Presented=$true
                    if(-not $box.UseSystemPasswordChar){throw 'unmasked_background_presentation'}
                    $reveal.PerformClick()
                    if($box.UseSystemPasswordChar){throw 'explicit_reveal_failed'}
                    $state.CloseWatch=[Diagnostics.Stopwatch]::StartNew()
                    $form.Close();$driver.Stop()
                }
            } elseif($case -eq 'deadline'){
                # Actual shipped60-second dialog timer and operation deadline.
            } elseif([NexusWorkerProbe]::Stage -in @('preauthority','health','private','postread')){
                if($case -eq 'private' -and $capture.Job.Operation.ActiveChildren -eq 0){return}
                $state.CloseWatch=[Diagnostics.Stopwatch]::StartNew()
                $form.CancelButton.PerformClick();$driver.Stop()
            }
        } catch {
            $state.Failure=if($_.Exception.Message -cmatch '^[a-z_]+$'){$_.Exception.Message}else{'worker_ui_test_failure'}
            $driver.Stop();if($state.Form){$state.Form.Close()}
        }
    }.GetNewClosure())
    $driver.Start();$clock=[Diagnostics.Stopwatch]::StartNew()
    $cleanupHold=$false
    try{Show-NexusFirstAccess 'synthetic-no-authority-file'}
    catch{
        if($case -eq 'join_uncertain' -and $_.Exception.Message -ceq 'worker_cleanup_uncertain'){$cleanupHold=$true}
        else{throw}
    }
    finally{$driver.Stop();$driver.Dispose()}
    if($state.Failure){throw $state.Failure}
    $job=$capture.Job
    if($case -eq 'join_uncertain'){
        if(-not $cleanupHold -or -not $job.Async.AsyncWaitHandle.WaitOne(3000)){throw 'unproven_join_claimed_pass_or_unbounded_fixture'}
        $stillUncertain= -not (Close-NexusFirstAccessWorker $job)
        if(-not $stillUncertain){throw 'uncertain_cleanup_relabelled_pass'}
    }
    [pscustomobject]@{case=$case;job_present=($null -ne $job);phase=$state.Phase
        reads=[NexusWorkerProbe]::Reads;authorities=[NexusWorkerProbe]::Authorities;stage=[NexusWorkerProbe]::Stage
        finished=if($job){$job.Operation.Finished}else{$null}
        completed=if($job){$job.Async.IsCompleted}else{$null}
        cleanup=if($job){$job.Operation.CleanupConfirmed}else{$null}
        children=if($job){$job.Operation.ActiveChildren}else{$null}
        private_result=if($job){$job.Operation.HasPrivateResult}else{$null}} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Root ('diagnostic-'+$case+'.json'))
    if(-not $job -or -not $job.Async.IsCompleted -or
        ($case -ne 'join_uncertain' -and -not $job.Operation.CleanupConfirmed) -or
        $job.Operation.ActiveChildren -ne 0 -or $job.Operation.HasPrivateResult){throw 'worker_or_private_result_not_drained'}
    if($state.Box.Text.Length -ne 0 -or -not $state.Box.UseSystemPasswordChar -or -not $state.Form.IsDisposed){throw 'late_or_uncleared_presentation'}
    if(-not [NexusWorkerProbe]::Mta -or -not [NexusWorkerProbe]::WorkerUiPermitRejected){throw 'worker_context_or_ui_permit_boundary_failed'}
    if(-not [NexusWorkerProbe]::EnvironmentUnchanged -or $env:NEXUS_STATE_DIR -cne 'SYNTHETIC_DO_NOT_USE_OPERATOR_STATE'){
        throw 'nested_runspace_changed_or_used_operator_environment'
    }
    if([NexusWorkerProbe]::PrivateResult){
        $field=[NexusWorkerProbe]::PrivateResult.GetType().GetField('token',[Reflection.BindingFlags]'NonPublic,Instance')
        if($null -ne $field.GetValue([NexusWorkerProbe]::PrivateResult)){throw 'synthetic_private_buffer_not_released'}
    }
    if($case -in @('preauthority','health','browser','deadline','join_uncertain') -and [NexusWorkerProbe]::Reads -ne 0){throw 'cancelled_before_read_read_anyway'}
    if([NexusWorkerProbe]::Reads -gt 1 -or $script:BrowserCalls -ne 0){throw 'duplicate_read_or_browser'}
    $latency=if($state.CloseWatch){$state.CloseWatch.ElapsedMilliseconds}else{$null}
    if($case -ne 'join_uncertain' -and $latency -ne $null -and $latency -gt 1000){throw 'busy_ui_or_join_not_responsive'}
    if($case -eq 'success' -and -not $state.Presented){throw 'worker_result_not_presented'}
    $results.Add([pscustomobject]@{case=$case;pass=$true;worker_mta=$true;private_reads=[NexusWorkerProbe]::Reads
        pending_controls_disabled=$state.PendingDisabled;presented=$state.Presented;closed_clear_remasked=$true
        exact_child_and_worker_drained=($case -ne 'join_uncertain');cleanup_uncertain_truthfully_reported=$cleanupHold
        no_private_result_remaining=$true;synthetic_private_buffer_disposed=$true
        nested_runspace_environment_unchanged=$true;close_and_join_ms=$latency
        elapsed_seconds=[Math]::Round($clock.Elapsed.TotalSeconds,2)})
}
$record=[pscustomobject]@{outcome='PASS';cases=$results.Count;results=$results.ToArray()
    actual_docker_token_browser_clipboard_calls=0
    scope='Actual own Form, nested MTA runspace, opaque handoff and synthetic bounded private child; authority/health seams synthetic'}
$record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json -Depth 10
