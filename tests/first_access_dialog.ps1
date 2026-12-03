#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root,
    [string]$Cases='read_close,cancel,window_close,failure,timeout,busy_cancel,scaled_layout')
$ErrorActionPreference='Stop'
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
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
'@
# No production synthetic switch: external ownership/health/secret/browser
# seams are replaced only inside this test runspace. Real form/handlers/timer.
function Get-NexusFirstAccessAuthority {
    param($Path)
    return [pscustomobject]@{data=@{url='http://127.0.0.1:18998';container_id=('a'*64)}}
}
function Get-NexusFirstAccessBoot { param($Authority) return 'synthetic_boot' }
function Invoke-NexusFirstAccessRead {
    param($Path,$ExplicitConsent,$Box)
    if (-not $ExplicitConsent) { throw 'synthetic_consent_missing' }
    $script:TestCalls.Read++
    if ($script:TestCalls.Case -eq 'busy_cancel') {
        # Deterministic synthetic read latency; no token or external process.
        [Threading.Thread]::Sleep(2000)
    }
    if ($script:TestCalls.Case -eq 'failure') { throw 'synthetic_unavailable' }
    $Box.UseSystemPasswordChar=$true
    $Box.Text='S'*43 # Explicit synthetic NONAUTH fixture; never printed.
    return 'code_presented_not_authenticated'
}
function Open-NexusFirstAccessBrowser {
    param($Path)
    $script:TestCalls.Browser++
    return 'synthetic_browser_seam_no_browser'
}
$script:Records=New-Object Collections.Generic.List[object]
foreach($case in $Cases.Split(',')) {
    $script:TestCalls=[pscustomobject]@{Case=$case;Read=0;Browser=0}
    $calls=$script:TestCalls
    $state=[pscustomobject]@{Phase=0;Failure=$null;Form=$null;Box=$null;Buttons=$null;InitialFocus=$false
        PreconsentEmpty=$false;Masked=$false;Revealed=$false;ReadDisabled=$false;Dpi=0;Capture=$null
        BusyCancelDelay=$null;TransferGuards=0;KeyGuards=0;StatusVisible=$false;Scale=1}
    $busyTimer=New-Object Windows.Forms.Timer
    $busyTimer.Interval=100
    $busyWatch=New-Object Diagnostics.Stopwatch
    $busyTimer.Add_Tick({
        $busyTimer.Stop()
        $state.BusyCancelDelay=$busyWatch.ElapsedMilliseconds
        if ($state.Form) { $state.Form.CancelButton.PerformClick() }
    }.GetNewClosure())
    $driver=New-Object Windows.Forms.Timer
    $driver.Interval=150
    $tick={
        try {
            if ($state.Phase -eq 0) {
                $form=@([Windows.Forms.Application]::OpenForms | Where-Object {$_.Text -eq 'Nexus - protected first access'})[0]
                if (-not $form -or -not $form.Visible) { return }
                $state.Form=$form
                if ($case -eq 'scaled_layout') {
                    # Own-form200% layout simulation, not host DPI/registry.
                    $form.Scale((New-Object Drawing.SizeF(2,2)))
                    $state.Scale=2
                }
                $controls=@($form.Controls[0].Controls)
                $state.Box=@($controls | Where-Object {$_ -is [NexusFirstAccessV1.CodeBox]})[0]
                $state.Buttons=@($controls | Where-Object {$_ -is [Windows.Forms.Button]})
                $status=@($controls | Where-Object {$_.AccessibleName -eq 'First access status'})[0]
                $state.StatusVisible=($status -and $status.Bottom -le $form.Controls[0].ClientSize.Height)
                if (-not $state.StatusVisible) { throw 'status_below_initial_viewport' }
                $read=$state.Buttons[0];$reveal=$state.Buttons[1];$browser=$state.Buttons[2];$close=$state.Buttons[3]
                $state.InitialFocus=$read.Focused
                $state.PreconsentEmpty=($state.Box.Text.Length -eq 0 -and $calls.Read -eq 0 -and -not $reveal.Enabled)
                if (-not $state.PreconsentEmpty) { throw 'preconsent_payload_or_read' }
                foreach($button in $state.Buttons) {
                    if ($button.Height -lt (44*$state.Scale) -or [string]::IsNullOrWhiteSpace($button.AccessibilityObject.Name)) {
                        throw 'button_target_or_accessible_name'
                    }
                }
                $graphics=$form.CreateGraphics()
                try { $state.Dpi=$graphics.DpiX } finally { $graphics.Dispose() }
                if ($case -eq 'cancel') { $form.CancelButton.PerformClick();$driver.Stop();return }
                if ($case -eq 'window_close') { $form.Close();$driver.Stop();return }
                if ($case -eq 'busy_cancel') { $busyWatch.Start();$busyTimer.Start() }
                $read.PerformClick()
                if ($case -eq 'busy_cancel') { $state.Phase=1;return }
                if ($calls.Read -ne 1) { throw 'read_handler_not_bound_to_own_runspace' }
                $state.ReadDisabled=(-not $read.Enabled)
                if (-not $state.ReadDisabled) { throw 'read_not_one_shot' }
                $read.PerformClick()
                if ($calls.Read -ne 1) { throw 'duplicate_read' }
                if ($case -eq 'failure') {
                    if ($state.Box.Text.Length -ne 0 -or $reveal.Enabled) { throw 'failed_read_exposes_payload' }
                    $close.PerformClick();$driver.Stop();return
                }
                $state.Masked=($state.Box.UseSystemPasswordChar -and $state.Box.Text.Length -eq 43)
                if (-not $state.Masked) { throw 'read_not_masked' }
                $reveal.PerformClick()
                $state.Revealed=(-not $state.Box.UseSystemPasswordChar)
                if (-not $state.Revealed) { throw 'explicit_reveal_failed' }
                foreach($msg in @(0x301,0x300,0x302,0x7b)) {
                    if (-not $state.Box.IsTransfer($msg)) { throw 'transfer_guard_missing' }
                    [void][NexusOwnedDialogMessages]::SendMessage($state.Box.Handle,$msg,[IntPtr]::Zero,[IntPtr]::Zero)
                }
                $state.TransferGuards=$state.Box.BlockedTransfers
                if ($state.TransferGuards -ne 4) { throw 'integrated_transfer_reached_base' }
                $method=$state.Box.GetType().GetMethod('ProcessCmdKey',[Reflection.BindingFlags]'NonPublic,Instance')
                foreach($key in @(
                    ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::C),
                    ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::X),
                    ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::Insert),
                    ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::Insert),
                    ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::Delete),
                    [Windows.Forms.Keys]::Apps,
                    ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::F10))) {
                    $message=[Windows.Forms.Message]::Create($state.Box.Handle,0x100,[IntPtr]::Zero,[IntPtr]::Zero)
                    if (-not $method.Invoke($state.Box,[object[]]@($message,[Windows.Forms.Keys]$key))) {
                        throw 'integrated_key_transfer_reached_base'
                    }
                    $state.KeyGuards++
                }
                if (-not $form.SelectNextControl($read,$true,$true,$true,$true) -or -not $reveal.Focused) {
                    throw 'own_form_tab_focus_failed'
                }
                if ($case -in @('read_close','scaled_layout')) {
                    # Render only this owned form; synthetic code only.
                    $bitmap=New-Object Drawing.Bitmap($form.Width,$form.Height)
                    try {
                        $form.DrawToBitmap($bitmap,(New-Object Drawing.Rectangle(0,0,$form.Width,$form.Height)))
                        $filename=if($case -eq 'scaled_layout'){'synthetic-owned-form-scaled.png'}else{'synthetic-owned-form.png'}
                        $state.Capture=Join-Path $Root $filename
                        $bitmap.Save($state.Capture,[Drawing.Imaging.ImageFormat]::Png)
                    } finally { $bitmap.Dispose() }
                    $browser.PerformClick()
                    if ($calls.Browser -ne 1) { throw 'explicit_browser_seam_failed' }
                    $close.PerformClick();$driver.Stop();return
                }
                # Timeout case uses the actual shipped60-second timer, not a
                # shortened test policy or a synthetic timer-event invocation.
                $state.Phase=1
            }
        } catch {
            $state.Failure=if ($_.Exception.Message -cmatch '^[a-z_]+$') {$_.Exception.Message} else {'owned_dialog_test_failure'}
            $driver.Stop()
            if ($state.Form) { $state.Form.Close() }
        }
    }.GetNewClosure()
    $driver.Add_Tick($tick);$driver.Start()
    $watch=[Diagnostics.Stopwatch]::StartNew()
    try { Show-NexusFirstAccess 'synthetic-no-authority-file' }
    finally { $driver.Stop();$driver.Dispose();$busyTimer.Stop();$busyTimer.Dispose() }
    if ($state.Failure) { throw $state.Failure }
    if (-not $state.Form -or -not $state.Form.IsDisposed -or $state.Box.Text.Length -ne 0 -or
        -not $state.Box.UseSystemPasswordChar) { throw 'close_did_not_dispose_clear_remask' }
    if ($case -eq 'timeout' -and ($watch.Elapsed.TotalSeconds -lt 59 -or $watch.Elapsed.TotalSeconds -gt 75)) {
        throw 'actual_dialog_timeout_not_bounded'
    }
    $casePass=($case -ne 'busy_cancel' -or $state.BusyCancelDelay -lt 500)
    $script:Records.Add([pscustomobject]@{case=$case;pass=$casePass;preconsent_empty=$state.PreconsentEmpty
        read_calls=$calls.Read;browser_mock_calls=$calls.Browser
        initial_read_focus=$state.InitialFocus;masked=$state.Masked;explicit_reveal=$state.Revealed
        one_shot_read=$state.ReadDisabled;cleared_remasked_disposed=$true
        elapsed_seconds=[Math]::Round($watch.Elapsed.TotalSeconds,2);owned_form_dpi=$state.Dpi
        capture=if($state.Capture){[IO.Path]::GetFileName($state.Capture)}else{$null}
        busy_cancel_delay_ms=$state.BusyCancelDelay
        busy_responsive=if($case -eq 'busy_cancel'){$state.BusyCancelDelay -lt 500}else{$null}
        status_initially_visible=$state.StatusVisible;blocked_owned_transfer_messages=$state.TransferGuards
        blocked_key_routes=$state.KeyGuards;own_form_layout_scale=$state.Scale})
}
$outcome=if(@($script:Records | Where-Object {$_.busy_responsive -eq $false}).Count){'HOLD_BUSY_CANCEL'}else{'PASS'}
$record=[pscustomobject]@{outcome=$outcome;cases=$script:Records.Count;results=$script:Records.ToArray()
    actual_docker_token_browser_clipboard_calls=0
    scope='Actual owned Form/control/handlers/timer; authority/read/browser mocked. Synthetic non-auth code only.'}
$record | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record | ConvertTo-Json -Depth 10
