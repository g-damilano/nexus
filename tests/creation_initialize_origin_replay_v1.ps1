# One directly owned cold PowerShell process; no WSH, Form or product child.
param([Parameter(Mandatory=$true)][ValidatePattern('^G:\\')][string]$EvidenceRoot)
$ErrorActionPreference='Stop'
$p=$EvidenceRoot
if(Test-Path -LiteralPath "$p\attempt-started.json"){throw 'one_origin_attempt_only'}
$f=Get-Content -LiteralPath "$p\freeze.json" -Raw|ConvertFrom-Json
foreach($prop in $f.source_tests.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path "$p\raw" $prop.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne
        $prop.Value.sha256){throw 'frozen_origin_source_changed'}
}
@{authorized_cold_attempts=1}|ConvertTo-Json|Set-Content -LiteralPath "$p\attempt-started.json"
$r=[ordered]@{classification='ORIGIN_OBSERVER_HOLD';launched=$false;host_exit0=$false
    stdout_EOF=$false;stderr_EOF=$false;host_absent=$false;direct_children_absent=$false;forced_cleanup=$false}
$process=$null
try{
    $start=New-Object Diagnostics.ProcessStartInfo
    $start.FileName='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
    $start.Arguments='-NoProfile -NonInteractive -STA -ExecutionPolicy Bypass -File "'+
        "$p\raw\tests\creation_initialize_origin_v1.ps1"+'" -Bundle "'+
        "$p\package-v1\Create Nexus"+'" -Root "'+"$p\run-v1"+'"'
    $start.UseShellExecute=$false;$start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    $process=New-Object Diagnostics.Process;$process.StartInfo=$start
    if(-not $process.Start()){throw 'origin_start_unconfirmed'}
    $r.launched=$true
    $out=$process.StandardOutput.ReadToEndAsync();$err=$process.StandardError.ReadToEndAsync()
    $identity=Get-CimInstance Win32_Process -Filter ("ProcessId = "+$process.Id)
    if(-not $identity -or $identity.ParentProcessId -ne $PID -or
        $identity.ExecutablePath -ine $start.FileName){throw 'origin_host_identity_unproved'}
    @{pid=$identity.ProcessId;parent_pid=$identity.ParentProcessId;path=$identity.ExecutablePath
        CLI=$identity.CommandLine;creation_unix_ms=([DateTimeOffset]$identity.CreationDate.ToUniversalTime()).ToUnixTimeMilliseconds()
    }|ConvertTo-Json|Set-Content -LiteralPath "$p\host-private.json"
    if(-not $process.WaitForExit(120000)){throw 'origin_pending_parent_disposition'}
    $r.host_exit0=$process.ExitCode -eq 0
    $r.stdout_EOF=$out.Wait(5000);$r.stderr_EOF=$err.Wait(5000)
    if(-not $r.stdout_EOF -or -not $r.stderr_EOF){throw 'origin_EOF_unproved'}
    [IO.File]::WriteAllText("$p\stdout-private.log",$out.Result)
    [IO.File]::WriteAllText("$p\stderr-private.log",$err.Result)
    $r.host_absent=-not [bool](Get-CimInstance Win32_Process -Filter ("ProcessId = "+$process.Id))
    $r.direct_children_absent=@(Get-CimInstance Win32_Process -Filter ("ParentProcessId = "+$process.Id)).Count -eq 0
    if(-not $r.host_exit0 -or -not $r.host_absent -or -not $r.direct_children_absent){throw 'origin_terminal_unproved'}
    $r.classification='ORIGIN_DIAGNOSTIC_TERMINAL'
}catch{
    $message=$_.Exception.Message
    $r.fixed_failure=if($message -cmatch '\A[a-zA-Z0-9_]+\z'){$message}else{'origin_observation_unverified'}
}finally{if($process -and $process.HasExited){$process.Dispose()}}
$r|ConvertTo-Json|Set-Content -LiteralPath "$p\observer-result.json"
$r|ConvertTo-Json
