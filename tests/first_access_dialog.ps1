#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root,
    [string]$Cases='read_close,cancel,window_close,failure,timeout,busy_cancel,scaled_layout')
$ErrorActionPreference='Stop'
if(-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))){throw 'g_test_root_required'}
if(Test-Path -LiteralPath $Root){throw 'fresh_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
Initialize-NexusFirstAccess
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class NexusOwnedDialogMessages {
 [DllImport("user32.dll",CharSet=CharSet.Unicode)]
 public static extern IntPtr SendMessage(IntPtr h,int msg,IntPtr a,IntPtr b);
}
public static class NexusDialogProbe {
 public static string Mode;
 public static int Reads;
 public static object PrivateResult;
}
'@
$fixture=@'
using System;
using System.Threading;
public static class DialogChild {
 public static void Main(string[] args) {
  Console.Write(new String('S',43)+"\n"+DateTimeOffset.UtcNow.AddMinutes(5).ToUnixTimeMilliseconds()+"\n");
  if(args[0]=="busy_cancel"){Console.Out.Flush();Thread.Sleep(2000);}
 }
}
'@
$exe=Join-Path $Root 'synthetic-nonauth-child.exe'
Add-Type -TypeDefinition $fixture -OutputAssembly $exe -OutputType ConsoleApplication
# Clone the exact factory, injecting only external seams inside its worker
# text. No shipped synthetic mode and no worker/UI control mutation.
$setup=@'

function global:Invoke-NexusDocker {throw 'test_docker_forbidden'}
function Get-NexusFirstAccessAuthority {
 param($Path)
 return [pscustomobject]@{data=@{url='http://127.0.0.1:18998';container_id=('a'*64)}}
}
function Get-NexusFirstAccessBoot {param($Authority) return 'synthetic_boot'}
function Read-NexusFirstAccessPrivate {
 param($Authority)
 $global:NexusFirstAccessOperation.Check()
 [NexusDialogProbe]::Reads++
 if([NexusDialogProbe]::Mode -eq 'failure'){throw 'synthetic_unavailable'}
 $result=[NexusFirstAccessV1.PrivatePipe]::Run('FIXTURE_EXE',[NexusDialogProbe]::Mode,10000,$global:NexusFirstAccessOperation)
 [NexusDialogProbe]::PrivateResult=$result
 return $result
}
'@
$setup=$setup.Replace('FIXTURE_EXE',$exe.Replace("'","''"))
$factory=${function:Start-NexusFirstAccessWorker}.ToString()
$boundary=' Install-NexusFirstAccessWorkerBoundary $Operation'
if(-not $factory.Contains($boundary)){throw 'worker_injection_boundary_missing'}
$script:DialogFactory=[scriptblock]::Create($factory.Replace($boundary,$boundary+$setup))
function Start-NexusFirstAccessWorker {
    param($Path,$Action,$Milliseconds=60000)
    $job=& $script:DialogFactory $Path $Action $Milliseconds
    $script:DialogCalls.Job=$job
    $script:DialogCalls.Jobs.Add($job)
    return $job
}
function Open-NexusCandidateBrowser {
    param($Url)
    if($Url -cne 'http://127.0.0.1:18998'){throw 'unverified_browser_address'}
    $script:DialogCalls.Browser++
}
function Save-OwnedDialogCapture {
    param($Form,$Path)
    $bitmap=New-Object Drawing.Bitmap($Form.Width,$Form.Height)
    try{
        $Form.DrawToBitmap($bitmap,(New-Object Drawing.Rectangle(0,0,$Form.Width,$Form.Height)))
        $bitmap.Save($Path,[Drawing.Imaging.ImageFormat]::Png)
    }finally{$bitmap.Dispose()}
}
$records=New-Object Collections.Generic.List[object]
foreach($case in $Cases.Split(',')){
    [NexusDialogProbe]::Mode=$case;[NexusDialogProbe]::Reads=0;[NexusDialogProbe]::PrivateResult=$null
    $script:DialogCalls=[pscustomobject]@{Job=$null;Jobs=(New-Object Collections.Generic.List[object]);Browser=0}
    $calls=$script:DialogCalls
    $state=[pscustomobject]@{Phase=0;Failure=$null;Form=$null;Box=$null;Buttons=$null;InitialFocus=$false
        PreconsentEmpty=$false;Masked=$false;Revealed=$false;ReadDisabled=$false;Dpi=0;Capture=$null
        BusyCancelDelay=$null;BusyJoinWatch=$null;TransferGuards=0;KeyGuards=0;StatusVisible=$false;Scale=1
        PendingDisabled=$false;PendingCapture=$null;FailureFocus=$false}
    $busyTimer=New-Object Windows.Forms.Timer;$busyTimer.Interval=100
    $busyWatch=New-Object Diagnostics.Stopwatch
    $busyTimer.Add_Tick({
        $busyTimer.Stop();$state.BusyCancelDelay=$busyWatch.ElapsedMilliseconds
        $state.BusyJoinWatch=[Diagnostics.Stopwatch]::StartNew()
        if($state.Form){$state.Form.CancelButton.PerformClick()}
    }.GetNewClosure())
    $driver=New-Object Windows.Forms.Timer;$driver.Interval=150
    $driver.Add_Tick({
        try{
            if($state.Phase -eq 0){
                $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -eq 'Nexus - protected first access'})[0]
                if(-not $form -or -not $form.Visible){return}
                $state.Form=$form
                if($case -eq 'scaled_layout'){$form.Scale((New-Object Drawing.SizeF(2,2)));$state.Scale=2}
                $controls=@($form.Controls[0].Controls)
                $state.Box=@($controls|Where-Object {$_ -is [NexusFirstAccessV1.CodeBox]})[0]
                $state.Buttons=@($controls|Where-Object {$_ -is [Windows.Forms.Button]})
                $status=@($controls|Where-Object {$_.AccessibleName -eq 'First access status'})[0]
                $state.StatusVisible=($status -and $status.Bottom -le $form.Controls[0].ClientSize.Height)
                if(-not $state.StatusVisible){throw 'status_below_initial_viewport'}
                $read=$state.Buttons[0];$reveal=$state.Buttons[1]
                $state.InitialFocus=$read.Focused
                if(-not $state.InitialFocus){throw 'initial_read_focus_missing'}
                $state.PreconsentEmpty=($state.Box.Text.Length -eq 0 -and [NexusDialogProbe]::Reads -eq 0 -and $calls.Jobs.Count -eq 0 -and -not $reveal.Enabled)
                if(-not $state.PreconsentEmpty){throw 'preconsent_payload_or_read'}
                foreach($button in $state.Buttons){
                    if($button.Height -lt (44*$state.Scale) -or [string]::IsNullOrWhiteSpace($button.AccessibilityObject.Name)){throw 'button_target_or_accessible_name'}
                }
                $graphics=$form.CreateGraphics()
                try{$state.Dpi=$graphics.DpiX}finally{$graphics.Dispose()}
                if($case -eq 'cancel'){$form.CancelButton.PerformClick();$driver.Stop();return}
                if($case -eq 'window_close'){$form.Close();$driver.Stop();return}
                $read.PerformClick()
                $state.ReadDisabled=(-not $read.Enabled)
                $state.PendingDisabled=($state.ReadDisabled -and -not $reveal.Enabled -and -not $state.Buttons[2].Enabled)
                if(-not $state.PendingDisabled -or $calls.Jobs.Count -ne 1){throw 'pending_actions_or_job_count'}
                $read.PerformClick();$reveal.PerformClick();$state.Buttons[2].PerformClick()
                if($calls.Jobs.Count -ne 1 -or $state.Box.Text.Length -ne 0){throw 'pending_duplicate_or_presentation'}
                if($case -eq 'busy_cancel'){
                    $state.PendingCapture=Join-Path $Root 'synthetic-pending-form.png'
                    Save-OwnedDialogCapture $form $state.PendingCapture
                }
                $state.Phase=1;return
            }
            if($state.Phase -eq 1){
                if($case -eq 'busy_cancel'){
                    # Same100ms/500ms oracle, now scheduled only after the actual
                    # synthetic private child is active (not during startup).
                    if($calls.Job.Operation.ActiveChildren -gt 0){
                        $busyWatch.Start();$busyTimer.Start();$state.Phase=3
                    }
                    return
                }
                # Wait for the real completion handler, not only worker finish.
                if(-not $calls.Job.Async.IsCompleted -or -not $state.Buttons[2].Enabled){return}
                if([NexusDialogProbe]::Reads -ne 1){throw 'read_handler_not_bound_to_worker'}
                $read=$state.Buttons[0];$reveal=$state.Buttons[1];$browser=$state.Buttons[2];$close=$state.Buttons[3]
                if($read.Enabled){throw 'read_not_one_shot'}
                $read.PerformClick()
                if($calls.Jobs.Count -ne 1 -or [NexusDialogProbe]::Reads -ne 1){throw 'duplicate_read'}
                if($case -eq 'failure'){
                    if($state.Box.Text.Length -ne 0 -or $reveal.Enabled){throw 'failed_read_exposes_payload'}
                    $state.FailureFocus=$state.Form.SelectNextControl($browser,$true,$true,$true,$true) -and $close.Focused
                    if(-not $state.FailureFocus){throw 'failure_close_focus_missing'}
                    $state.Capture=Join-Path $Root 'synthetic-failure-form.png'
                    Save-OwnedDialogCapture $state.Form $state.Capture
                    $close.PerformClick();$driver.Stop();return
                }
                $state.Masked=($state.Box.UseSystemPasswordChar -and $state.Box.Text.Length -eq 43)
                if(-not $state.Masked){throw 'read_not_masked'}
                $reveal.PerformClick();$state.Revealed=(-not $state.Box.UseSystemPasswordChar)
                if(-not $state.Revealed){throw 'explicit_reveal_failed'}
                foreach($msg in @(0x301,0x300,0x302,0x7b)){
                    if(-not $state.Box.IsTransfer($msg)){throw 'transfer_guard_missing'}
                    [void][NexusOwnedDialogMessages]::SendMessage($state.Box.Handle,$msg,[IntPtr]::Zero,[IntPtr]::Zero)
                }
                $state.TransferGuards=$state.Box.BlockedTransfers
                if($state.TransferGuards -ne 4){throw 'integrated_transfer_reached_base'}
                $method=$state.Box.GetType().GetMethod('ProcessCmdKey',[Reflection.BindingFlags]'NonPublic,Instance')
                foreach($key in @(
                    ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::C),
                    ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::X),
                    ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::Insert),
                    ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::Insert),
                    ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::Delete),
                    [Windows.Forms.Keys]::Apps,([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::F10))){
                    $message=[Windows.Forms.Message]::Create($state.Box.Handle,0x100,[IntPtr]::Zero,[IntPtr]::Zero)
                    if(-not $method.Invoke($state.Box,[object[]]@($message,[Windows.Forms.Keys]$key))){throw 'integrated_key_transfer_reached_base'}
                    $state.KeyGuards++
                }
                if(-not $state.Form.SelectNextControl($read,$true,$true,$true,$true) -or -not $reveal.Focused){throw 'own_form_tab_focus_failed'}
                if($case -in @('read_close','scaled_layout')){
                    $filename=if($case -eq 'scaled_layout'){'synthetic-owned-form-scaled.png'}else{'synthetic-owned-form.png'}
                    $state.Capture=Join-Path $Root $filename
                    Save-OwnedDialogCapture $state.Form $state.Capture
                    $browser.PerformClick();$state.Phase=2;return
                }
                # Distinct idle-after-presentation path: retain the actual
                # shipped60-second timer and original59..75s oracle.
                $state.Phase=3;return
            }
            if($state.Phase -eq 2 -and $calls.Browser -eq 1){
                if([NexusDialogProbe]::Reads -ne 1 -or $calls.Jobs.Count -ne 2){throw 'browser_reread_or_duplicate_job'}
                $state.Buttons[3].PerformClick();$driver.Stop()
            }
        }catch{
            $state.Failure=if($_.Exception.Message -cmatch '^[a-z_]+$'){$_.Exception.Message}else{'owned_dialog_test_failure'}
            $driver.Stop();if($state.Form){$state.Form.Close()}
        }
    }.GetNewClosure())
    $driver.Start();$watch=[Diagnostics.Stopwatch]::StartNew()
    try{Show-NexusFirstAccess 'synthetic-no-authority-file'}
    finally{$driver.Stop();$driver.Dispose();$busyTimer.Stop();$busyTimer.Dispose()}
    if($state.Failure){throw $state.Failure}
    if(-not $state.Form -or -not $state.Form.IsDisposed -or $state.Box.Text.Length -ne 0 -or -not $state.Box.UseSystemPasswordChar){throw 'close_did_not_dispose_clear_remask'}
    foreach($job in $calls.Jobs){
        if(-not $job.Async.IsCompleted -or -not $job.Operation.CleanupConfirmed -or
            $job.Operation.ActiveChildren -ne 0 -or $job.Operation.HasPrivateResult){throw 'worker_or_payload_not_drained'}
    }
    if([NexusDialogProbe]::PrivateResult){
        $field=[NexusDialogProbe]::PrivateResult.GetType().GetField('token',[Reflection.BindingFlags]'NonPublic,Instance')
        if($null -ne $field.GetValue([NexusDialogProbe]::PrivateResult)){throw 'private_fixture_buffer_not_disposed'}
    }
    if($case -eq 'timeout' -and ($watch.Elapsed.TotalSeconds -lt 59 -or $watch.Elapsed.TotalSeconds -gt 75)){throw 'actual_dialog_timeout_not_bounded'}
    $casePass=($case -ne 'busy_cancel' -or ($state.BusyCancelDelay -ne $null -and $state.BusyCancelDelay -lt 500))
    $records.Add([pscustomobject]@{case=$case;pass=$casePass;preconsent_empty=$state.PreconsentEmpty
        read_calls=[NexusDialogProbe]::Reads;browser_mock_calls=$calls.Browser;worker_jobs=$calls.Jobs.Count
        initial_read_focus=$state.InitialFocus;masked=$state.Masked;explicit_reveal=$state.Revealed
        one_shot_read=$state.ReadDisabled;pending_actions_disabled=$state.PendingDisabled;failure_close_focus=$state.FailureFocus
        cleared_remasked_disposed=$true;all_workers_children_and_private_results_drained=$true
        elapsed_seconds=[Math]::Round($watch.Elapsed.TotalSeconds,2);owned_form_dpi=$state.Dpi
        capture=if($state.Capture){[IO.Path]::GetFileName($state.Capture)}else{$null}
        pending_capture=if($state.PendingCapture){[IO.Path]::GetFileName($state.PendingCapture)}else{$null}
        busy_cancel_delay_ms=$state.BusyCancelDelay
        busy_close_and_join_ms=if($state.BusyJoinWatch){$state.BusyJoinWatch.ElapsedMilliseconds}else{$null}
        busy_responsive=if($case -eq 'busy_cancel'){$casePass}else{$null}
        status_initially_visible=$state.StatusVisible;blocked_owned_transfer_messages=$state.TransferGuards
        blocked_key_routes=$state.KeyGuards;own_form_layout_scale=$state.Scale})
}
$outcome=if(@($records|Where-Object {-not $_.pass}).Count){'HOLD_BUSY_CANCEL'}else{'PASS'}
$record=[pscustomobject]@{outcome=$outcome;cases=$records.Count;results=$records.ToArray()
    actual_docker_token_browser_clipboard_calls=0
    scope='Actual owned Form/async completion path; cloned exact runspace factory with authority/health/private synthetic seams. NONAUTH code only.'}
$record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json -Depth 10
