# External observer diagnostics only. No process launch, UI or native calls.
function ConvertTo-CreationInitialViewDiagnostic {
    param($View)
    if($null -eq $View){return $null}
    return [pscustomobject][ordered]@{
        MatchingWindows=[int]$View.MatchingWindows;Edits=[int]$View.Edits
        EmptyEdits=[int]$View.EmptyEdits;InitialLabelEdits=[int]$View.InitialLabelEdits
        Visible=[bool]$View.Visible;WindowEnabled=[bool]$View.WindowEnabled
        InitialStatus=[bool]$View.InitialStatus;CheckEnabled=[bool]$View.CheckEnabled
        CreateDisabled=[bool]$View.CreateDisabled;HandoffDisabled=[bool]$View.HandoffDisabled
        CloseEnabled=[bool]$View.CloseEnabled;ConsentDisabledUnchecked=[bool]$View.ConsentDisabledUnchecked
        ReadFailed=[bool]$View.ReadFailed;SafeEdit=[bool]$View.SafeEdit
    }
}
function Get-CreationOwnedExitDiagnostic {
    param($Process)
    $state=[ordered]@{present=($null -ne $Process);has_exited_readable=$false
        has_exited=$null;exit_code_readable=$false;exit_code=$null}
    if($null -ne $Process){
        try{
            $value=$Process.HasExited
            if($value -is [bool]){
                $state.has_exited=$value;$state.has_exited_readable=$true
                if($value){
                    try{
                        $code=$Process.ExitCode
                        if($code -is [int]){$state.exit_code=$code;$state.exit_code_readable=$true}
                    }catch{}
                }
            }
        }catch{}
    }
    return [pscustomobject]$state
}
function Get-CreationInitialFailureDiagnostic {
    param($FirstView,$LastView,$App,$Launcher,$OutReader,$ErrReader,[string]$Root)
    $appState=Get-CreationOwnedExitDiagnostic $App
    $launcherState=Get-CreationOwnedExitDiagnostic $Launcher
    $terminal=$appState.has_exited_readable -and $appState.has_exited -eq $true -and
        $launcherState.has_exited_readable -and $launcherState.has_exited -eq $true
    $streams=[ordered]@{}
    foreach($item in @(@{name='stdout';reader=$OutReader},@{name='stderr';reader=$ErrReader})){
        $stream=[ordered]@{available=($null -ne $item.reader);wait_attempted=$false
            eof_observed=$false;private_capture_written=$false;observation_failed=$false}
        if($terminal -and $null -ne $item.reader){
            try{
                $stream.wait_attempted=$true
                if($item.reader.Wait(5000)){
                    $stream.eof_observed=$true
                    [IO.File]::WriteAllText((Join-Path $Root ('initial-failure-'+$item.name+'-private.log')),$item.reader.Result)
                    $stream.private_capture_written=$true
                }
            }catch{$stream.observation_failed=$true}
        }
        $streams[$item.name]=[pscustomobject]$stream
    }
    return [pscustomobject][ordered]@{
        first_view=$FirstView;last_view=$LastView;app=$appState;launcher=$launcherState
        both_processes_already_terminal=[bool]$terminal;streams=[pscustomobject]$streams
        both_existing_internal_reader_EOF=($streams.stdout.eof_observed -and $streams.stderr.eof_observed)
        original_failure_still_HOLD=$true
    }
}
