#requires -Version 5.1
# Observer for ONE unchanged -File emergency oracle, never a product launcher.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Oracle,
    [Parameter(Mandatory=$true)][string]$OracleSha256,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
foreach($path in @($Bundle,$Oracle,$Root)){
    if($path -notmatch '^G:\\'){throw 'native_g_paths_required'}
}
if(Test-Path -LiteralPath $Root){throw 'fresh_observer_root_required'}
if([IO.Path]::GetFileName($Oracle) -cne 'creation_candidate_gui_broader.ps1' -or
    $OracleSha256 -cnotmatch '^[0-9a-f]{64}$' -or
    (Get-FileHash -LiteralPath $Oracle).Hash.ToLowerInvariant() -cne $OracleSha256){
    throw 'unchanged_oracle_required'
}
. (Join-Path $Bundle 'CreationLibrary.ps1')
[void](Test-CreationBundle $Bundle)
[void](New-Item -ItemType Directory -Path $Root)
function Quote-EmergencyArgument {
    param([string]$Value)
    return '"' + ([regex]::Replace(
        ([regex]::Replace($Value, '(\\*)"', '$1$1\"')), '(\\+)$', '$1$1')) + '"'
}
$child=$null;$stdout=$null;$stderr=$null;$started=$false;$terminal=$false
try{
    $child=New-Object Diagnostics.Process
    $start=New-Object Diagnostics.ProcessStartInfo
    $start.FileName='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments=@('-NoProfile','-NonInteractive','-STA','-ExecutionPolicy','Bypass','-File',$Oracle,
        '-Bundle',$Bundle,'-Root',(Join-Path $Root 'oracle-result'),'-Cohort','Emergency')
    $start.Arguments=(($arguments|ForEach-Object {Quote-EmergencyArgument $_}) -join ' ')
    $start.UseShellExecute=$false;$start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    $child.StartInfo=$start
    if(-not $child.Start()){throw 'synthetic_host_start_unconfirmed'}
    $started=$true
    $stdout=$child.StandardOutput.ReadToEndAsync();$stderr=$child.StandardError.ReadToEndAsync()
    $identity=Get-CimInstance Win32_Process -Filter ("ProcessId = "+$child.Id)
    if(-not $identity){throw 'synthetic_host_identity_unconfirmed'}
    @{pid=$child.Id;path=$identity.ExecutablePath;command_line=$identity.CommandLine
        creation_unix_ms=([DateTimeOffset]$identity.CreationDate.ToUniversalTime()).ToUnixTimeMilliseconds()
        oracle_sha256=$OracleSha256;scope='Exact own nonsecret test host; no forced cleanup authorized'
    }|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'host-private.json')
    # Observation bound only, never a new production timeout or child cancel.
    $terminal=$child.WaitForExit(30000)
    if(-not $terminal){
        @{outcome='HOLD_RETAINED_TEST_HOST';identity_locator=(Join-Path $Root 'host-private.json')
            host_kill=0;product_release_claim=$false
        }|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'observer-result.json')
        throw 'synthetic_host_pending_parent_disposition'
    }
    if(-not $stdout.Wait(5000) -or -not $stderr.Wait(5000)){throw 'observer_stream_end_unconfirmed'}
    [IO.File]::WriteAllText((Join-Path $Root 'stdout-private.log'),$stdout.Result)
    [IO.File]::WriteAllText((Join-Path $Root 'stderr-private.log'),$stderr.Result)
    $resultPath=Join-Path $Root 'oracle-result\result.json'
    if(-not (Test-Path -LiteralPath $resultPath)){throw 'oracle_result_missing'}
    $result=Get-Content -LiteralPath $resultPath -Raw|ConvertFrom-Json
    $pass=($child.ExitCode -eq 0 -and $result.outcome -ceq 'PASS_SCOPED_SYNTHETIC_GUI' -and
        $result.results.Count -eq 1 -and $result.results[0].case -ceq 'emergency' -and $result.results[0].pass)
    @{outcome=if($pass){'PASS_SCOPED_ONE_ORIGINAL_EMERGENCY_ORACLE'}else{'HOLD_ORIGINAL_ORACLE'}
        host_exit_code=$child.ExitCode;owned_host_exit_observed=$true;observer_streams_ended=$true
        oracle_sha256=$OracleSha256;host_kill=0;production_changes=0;oracle=$result
    }|ConvertTo-Json -Depth 12|Set-Content -LiteralPath (Join-Path $Root 'observer-result.json')
    if(-not $pass){throw 'original_emergency_oracle_not_passed'}
}finally{
    # Only release our Process wrapper after known exit; never stop a child.
    if($child -and (($terminal -and $stdout -and $stderr -and $stdout.IsCompleted -and $stderr.IsCompleted) -or -not $started)){
        $child.Dispose()
    }
}
