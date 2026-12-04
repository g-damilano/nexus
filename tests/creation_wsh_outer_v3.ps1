param([Parameter(Mandatory=$true)][ValidatePattern('^G:\\')][string]$EvidenceRoot)
$ErrorActionPreference='Stop'
$p=$EvidenceRoot
. (Join-Path $PSScriptRoot 'creation_wsh_outer_self_v2.ps1')
if(Test-Path -LiteralPath "$p\attempt-started.json"){throw 'one_attempt_only'}
$record=[ordered]@{outcome='HOLD_OUTER_OBSERVER';observer_launches=0;forced_cleanup=0}
$proc=$null
function Identity {param($i)
    return @{pid=$i.ProcessId;parent_pid=$i.ParentProcessId;path=$i.ExecutablePath;CLI=$i.CommandLine
        creation_unix_ms=([DateTimeOffset]$i.CreationDate.ToUniversalTime()).ToUnixTimeMilliseconds()}
}
try{
    $freeze=Get-Content -LiteralPath "$p\freeze.json" -Raw|ConvertFrom-Json
    foreach($prop in $freeze.source_tests.PSObject.Properties){
        if((Get-FileHash -LiteralPath (Join-Path "$p\raw" $prop.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $prop.Value.sha256){
            throw 'frozen_source_mismatch_no_launch'
        }
    }
    $self=@(Get-CimInstance Win32_Process -Filter ("ProcessId = "+$PID))
    $chain=@($self|ForEach-Object {Identity $_})
    if(-not (Test-CreationOuterSelfV2 -OwnPid $PID -Samples $chain)){throw 'self_identity_unavailable_no_launch'}
    $chain|ConvertTo-Json -Depth 6|Set-Content -LiteralPath "$p\observer-parents-private.json"
    @{scope='Exact outer self only';full_ancestry=$false}|ConvertTo-Json|
        Set-Content -LiteralPath "$p\observer-parents-scope.json"
    @{one_attempt_authorized=$true;frozen_before_launch=$true}|ConvertTo-Json|
        Set-Content -LiteralPath "$p\attempt-started.json"
    $start=New-Object Diagnostics.ProcessStartInfo
    $start.FileName='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
    $start.Arguments='-NoProfile -NonInteractive -STA -ExecutionPolicy Bypass -File "'+
        "$p\raw\tests\creation_wsh_initial_entry_v3.ps1"+'" -Bundle "'+
        "$p\package-v1\Create Nexus"+'" -Inspector "'+
        "$p\raw\tests\creation_wsh_initial_entry.cs"+'" -Root "'+"$p\run-v1"+'"'
    $start.UseShellExecute=$false;$start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    $proc=New-Object Diagnostics.Process;$proc.StartInfo=$start
    $record.observer_launches=1
    if(-not $proc.Start()){throw 'observer_start_unconfirmed'}
    $out=$proc.StandardOutput.ReadToEndAsync();$err=$proc.StandardError.ReadToEndAsync()
    $i=Get-CimInstance Win32_Process -Filter ("ProcessId = "+$proc.Id)
    if(-not $i){throw 'observer_identity_unavailable'}
    Identity $i|ConvertTo-Json|Set-Content -LiteralPath "$p\observer-private.json"
    if($i.ParentProcessId -ne $PID -or $i.ExecutablePath -ine $start.FileName){throw 'observer_parent_path_mismatch'}
    if(-not $proc.WaitForExit(180000)){throw 'observer_nonreturn_parent_disposition_no_cleanup'}
    $record.observer_exit=$proc.ExitCode
    if(-not $out.Wait(5000) -or -not $err.Wait(5000)){throw 'outer_streams_unconfirmed'}
    [IO.File]::WriteAllText("$p\observer-stdout-private.log",$out.Result)
    [IO.File]::WriteAllText("$p\observer-stderr-private.log",$err.Result)
    $record.outer_both_EOF=$true
    $record.outcome=if($proc.ExitCode -eq 0){'OUTER_TERMINAL_EXIT0'}else{'OUTER_TERMINAL_NONZERO_HOLD'}
}catch{
    $msg=$_.Exception.Message
    $record.fixed_failure=if($msg -cmatch '\A[a-zA-Z0-9_]+\z'){$msg}else{'outer_observation_unverified'}
}finally{
    if($proc -and $proc.HasExited){$proc.Dispose()}
}
$record|ConvertTo-Json|Set-Content -LiteralPath "$p\outer-result.json"
$record|ConvertTo-Json
