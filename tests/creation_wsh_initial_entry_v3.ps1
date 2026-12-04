#requires -Version 5.1
# ONE real, unmodified WSH launch. No Check/Create/consent/Read/Handoff action.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Inspector,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
foreach($value in @($Bundle,$Inspector,$Root)){if($value -notmatch '^G:\\'){throw 'native_g_paths_required'}}
if(Test-Path -LiteralPath $Root){throw 'fresh_wsh_evidence_required'}
. (Join-Path $Bundle 'CreationLibrary.ps1')
[void](Test-CreationBundle $Bundle)
[void](New-Item -ItemType Directory -Path $Root)
Add-Type -Path $Inspector
Add-Type -Path (Join-Path $PSScriptRoot 'creation_wsh_cli_guard_v2.cs')
. (Join-Path $PSScriptRoot 'creation_wsh_initial_diagnostics_v3.ps1')
$launcher=$null;$app=$null;$out=$null;$err=$null;$closeSent=$false
$facts=[ordered]@{outcome='HOLD_NOT_COMPLETED';launcher_attempts=0;normal_close_messages=0
    forced_process_or_UI_cleanup=0;no_Check_Create_Consent_Read_Handoff_actions=$true}
function Quote-WshTest {param([string]$Value)
    if($Value -match '["\r\n]'){throw 'quoted_source_path_required'}
    return '"'+$Value+'"'
}
function Save-WshIdentity {param($Info,[string]$Name)
    @{pid=$Info.ProcessId;parent_pid=$Info.ParentProcessId;path=$Info.ExecutablePath;command_line=$Info.CommandLine
        creation_unix_ms=([DateTimeOffset]$Info.CreationDate.ToUniversalTime()).ToUnixTimeMilliseconds()
        scope='Exact own WSH source-entry test only'
    }|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root $Name)
}
try{
    $launcher=New-Object Diagnostics.Process
    $start=New-Object Diagnostics.ProcessStartInfo
    $start.FileName='C:\Windows\System32\wscript.exe'
    $start.Arguments=Quote-WshTest (Join-Path $Bundle 'LaunchCreate.vbs')
    $start.UseShellExecute=$false;$start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    $launcher.StartInfo=$start
    $facts.launcher_attempts=1
    if(-not $launcher.Start()){throw 'wsh_start_unconfirmed'}
    $out=$launcher.StandardOutput.ReadToEndAsync();$err=$launcher.StandardError.ReadToEndAsync()
    $wsh=Get-CimInstance Win32_Process -Filter ("ProcessId = "+$launcher.Id)
    if($wsh){Save-WshIdentity $wsh 'launcher-private.json'}
    if(-not $wsh -or $wsh.ExecutablePath -ine $start.FileName -or
        $wsh.CommandLine -cne ((Quote-WshTest $start.FileName)+' '+$start.Arguments) -or
        $wsh.ParentProcessId -ne $PID){throw 'wsh_identity_unproved'}
    $facts.launcher_path_CLI_parent_creation_bound=$true
    $expectedPS='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
    $expectedCLI=(Quote-WshTest $expectedPS)+' -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File '+
        (Quote-WshTest (Join-Path $Bundle 'CreateNexus.ps1'))
    # Bounded discovery of this launcher's own child only; no launch retry.
    $watch=[Diagnostics.Stopwatch]::StartNew();$candidate=$null
    while($watch.ElapsedMilliseconds -lt 30000){
        $children=@(Get-CimInstance Win32_Process -Filter ("ParentProcessId = "+$launcher.Id))
        $matches=@($children|Where-Object {$_.ExecutablePath -ieq $expectedPS -and [CreationWshCliGuardV2]::Matches($_.CommandLine,$expectedCLI)})
        if($matches.Count -gt 1){throw 'multiple_source_children_refused'}
        if($matches.Count -eq 1){$candidate=$matches[0];break}
        if($launcher.HasExited){break}
        [Threading.Thread]::Sleep(25)
    }
    if(-not $candidate){throw 'source_child_missing_or_WSH_blocked_no_bypass'}
    Save-WshIdentity $candidate 'source-app-private.json'
    $facts.child_path_full_CLI_STA_parent_creation_bound=$true
    $app=[Diagnostics.Process]::GetProcessById([int]$candidate.ProcessId)
    $firstViewDiagnostic=$null;$lastViewDiagnostic=$null
    $view=$null;$watch.Restart()
    while($watch.ElapsedMilliseconds -lt 30000 -and -not $app.HasExited){
        $view=[CreationOwnedWindow]::Inspect([uint32]$app.Id)
        $snapshot=ConvertTo-CreationInitialViewDiagnostic $view
        if($null -eq $firstViewDiagnostic){$firstViewDiagnostic=$snapshot}
        $lastViewDiagnostic=$snapshot
        if($view.SafeEdit){break}
        [Threading.Thread]::Sleep(25)
    }
    if(-not $view -or -not $view.SafeEdit -or $app.HasExited){
        try{
            $facts.initial_EDIT_diagnostic=Get-CreationInitialFailureDiagnostic -FirstView $firstViewDiagnostic `
                -LastView $lastViewDiagnostic -App $app -Launcher $launcher -OutReader $out -ErrReader $err -Root $Root
        }catch{$facts.initial_EDIT_diagnostic=@{first_view=$firstViewDiagnostic
            last_view=$lastViewDiagnostic;observation_failed=$true}}
        throw 'initial_EDIT_state_unproved_no_close'
    }
    $facts.owned_primary_visible=$view.Visible
    $facts.initial_view=$view
    # Repeat exact process identity and source custody immediately before
    # the sole WM_CLOSE. No title-only adoption and no security-prompt action.
    $again=Get-CimInstance Win32_Process -Filter ("ProcessId = "+$app.Id)
    if(-not $again -or $again.ParentProcessId -ne $launcher.Id -or $again.ExecutablePath -ine $expectedPS -or
        -not [CreationWshCliGuardV2]::Matches($again.CommandLine,$expectedCLI) -or $again.CreationDate -ne $candidate.CreationDate){
        throw 'source_identity_changed_no_close'
    }
    [void](Test-CreationBundle $Bundle)
    $desc=@(Get-CimInstance Win32_Process -Filter ("ParentProcessId = "+$app.Id))
    if(@($desc|Where-Object {$_.Name -ine 'conhost.exe'}).Count){throw 'unexpected_worker_child_no_close'}
    $facts.no_worker_child_before_close=$true
    $facts.source_qualified_initial_no_job_custody0=$true
    $facts.no_job_proof='Fresh exact process/entry/source, unique initial status, enabled Check, disabled unchecked Consent/Create/Handoff, blank Root/Port; no action except normal Close. Not a private counter query.'
    $closeSent=[CreationOwnedWindow]::NormalCloseIfStillInitial([uint32]$app.Id,$view)
    if(-not $closeSent){throw 'normal_close_not_posted'}
    $facts.normal_close_messages=1
    if(-not $app.WaitForExit(15000)){throw 'source_host_pending_parent_disposition'}
    if(-not $launcher.WaitForExit(15000)){throw 'wsh_host_pending_parent_disposition'}
    if(-not $out.Wait(5000) -or -not $err.Wait(5000)){throw 'wsh_stream_EOF_unproved'}
    [IO.File]::WriteAllText((Join-Path $Root 'stdout-private.log'),$out.Result)
    [IO.File]::WriteAllText((Join-Path $Root 'stderr-private.log'),$err.Result)
    if($app.ExitCode -ne 0 -or $launcher.ExitCode -ne 0){throw 'wsh_or_source_exit_nonzero'}
    $facts.source_exit_code=$app.ExitCode;$facts.launcher_exit_code=$launcher.ExitCode;$facts.both_EOF=$true
    foreach($process in @($app,$launcher)){
        if(Get-CimInstance Win32_Process -Filter ("ProcessId = "+$process.Id)){throw 'terminal_identity_absence_unproved'}
        if(@(Get-CimInstance Win32_Process -Filter ("ParentProcessId = "+$process.Id)).Count){throw 'retained_source_descendant'}
    }
    $facts.exact_launcher_and_source_absent=$true;$facts.retained_direct_children=0
    [void](Test-CreationBundle $Bundle)
    $facts.source13_before_after_equal=$true
    $facts.actual_Docker_socket_port_token_browser_clipboard_actions=0
    $facts.outcome='PASS_SCOPED_CANONICAL_WSH_INITIAL_ENTRY_PRECONSENT_CLOSE'
}catch{
    $id=$_.Exception.Message
    $facts.fixed_failure=if($id -cmatch '\A[a-zA-Z0-9_]+\z'){$id}else{'wsh_initial_entry_unverified'}
    $facts.outcome='HOLD_CANONICAL_WSH_INITIAL_ENTRY'
    foreach($process in @($launcher,$app)){
        if($process){
            try{
                $list=@(Get-CimInstance Win32_Process -Filter ("ParentProcessId = "+$process.Id)|
                    Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine,CreationDate)
                $list|ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $Root ("retained-children-"+$process.Id+"-private.json"))
            }catch{}
        }
    }
}finally{
    foreach($process in @($app,$launcher)){
        if($process){try{if($process.HasExited){$process.Dispose()}}catch{}}
    }
}
$facts|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $Root 'result.json')
if($facts.outcome -cne 'PASS_SCOPED_CANONICAL_WSH_INITIAL_ENTRY_PRECONSENT_CLOSE'){exit 1}
