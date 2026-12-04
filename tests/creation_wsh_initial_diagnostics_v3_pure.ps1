# Synthetic object/serialization controls only; never load an entry script.
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Root){throw 'fresh_pure_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
$rows=New-Object 'Collections.Generic.List[object]'
function Check {param([string]$Name,[bool]$Pass)
    $rows.Add([pscustomobject]@{name=$Name;pass=$Pass})
}
function Reader {param([bool]$Ready=$true,[bool]$Fail=$false)
    $r=[pscustomobject]@{Ready=$Ready;Fail=$Fail;Waits=0;LastBound=0;Result='synthetic private stream'}
    $r|Add-Member ScriptMethod Wait {
        param($bound)
        $this.Waits++;$this.LastBound=$bound
        if($bound -ne 5000){throw 'wrong_mock_bound'}
        if($this.Fail){throw 'synthetic_reader_failure'}
        return $this.Ready
    }
    return $r
}
function State {param([bool]$Exited=$true,$Code=0)
    return [pscustomobject]@{HasExited=$Exited;ExitCode=$Code}
}
function Diagnose {param($App,$Launcher,$Out,$Err,$First=$null,$Last=$null)
    return Get-CreationInitialFailureDiagnostic -FirstView $First -LastView $Last `
        -App $App -Launcher $Launcher -OutReader $Out -ErrReader $Err -Root $Root
}
$allowed=@('MatchingWindows','Edits','EmptyEdits','InitialLabelEdits','Visible','WindowEnabled',
    'InitialStatus','CheckEnabled','CreateDisabled','HandoffDisabled','CloseEnabled',
    'ConsentDisabledUnchecked','ReadFailed','SafeEdit')
$view=[pscustomobject]@{MatchingWindows=0;Edits=3;EmptyEdits=2;InitialLabelEdits=1
    Visible=$false;WindowEnabled=$true;InitialStatus=$true;CheckEnabled=$true
    CreateDisabled=$true;HandoffDisabled=$true;CloseEnabled=$true
    ConsentDisabledUnchecked=$true;ReadFailed=$false;SafeEdit=$false
    Handle='must not copy';CLI='must not copy';Text='must not copy'}
$first=ConvertTo-CreationInitialViewDiagnostic $view
Check 'view_exact_allowlist' (($first.PSObject.Properties.Name -join '|') -ceq ($allowed -join '|'))
Check 'null_view_remains_unknown' ($null -eq (ConvertTo-CreationInitialViewDiagnostic $null))
$view.MatchingWindows=1;$view.Visible=$true
$last=ConvertTo-CreationInitialViewDiagnostic $view
$round=@{first=$first;last=$last}|ConvertTo-Json -Depth 8|ConvertFrom-Json
Check 'first_last_independent_serializable_copies' ($round.first.MatchingWindows -eq 0 -and
    $round.last.MatchingWindows -eq 1 -and $round.first.SafeEdit -is [bool] -and -not $round.first.SafeEdit)
$o=Reader;$e=Reader
$d=Diagnose (State $false) (State) $o $e
Check 'active_app_never_waits' (-not $d.both_processes_already_terminal -and $o.Waits -eq 0 -and $e.Waits -eq 0)
$o=Reader;$e=Reader
$d=Diagnose (State) (State $false) $o $e
Check 'active_launcher_never_waits' ($o.Waits -eq 0 -and $e.Waits -eq 0)
$o=Reader;$e=Reader
$d=Diagnose $null (State) $o $e
Check 'missing_app_never_waits_or_infers_exit' (-not $d.app.has_exited_readable -and
    $null -eq $d.app.exit_code -and $o.Waits -eq 0 -and $e.Waits -eq 0)
$o=Reader;$e=Reader
$d=Diagnose (State) (State) $o $e $first $last
$facts=@{outcome='HOLD_CANONICAL_WSH_INITIAL_ENTRY';initial_EDIT_diagnostic=$d}
$round=$facts|ConvertTo-Json -Depth 8|ConvertFrom-Json
Check 'terminal_zero_bounded_EOF_does_not_upgrade_HOLD' ($round.outcome -ceq 'HOLD_CANONICAL_WSH_INITIAL_ENTRY' -and
    $round.initial_EDIT_diagnostic.app.exit_code_readable -and $round.initial_EDIT_diagnostic.app.exit_code -eq 0 -and
    $d.both_existing_internal_reader_EOF -and $o.Waits -eq 1 -and $e.Waits -eq 1 -and
    $o.LastBound -eq 5000 -and $e.LastBound -eq 5000 -and -not $facts.ContainsKey('both_EOF'))
$d=Diagnose (State $true 7) (State) (Reader) (Reader)
Check 'nonzero_exit_preserved_no_success' ($d.app.exit_code -eq 7 -and $d.original_failure_still_HOLD)
$d=Diagnose (State $true $null) (State) (Reader) (Reader)
Check 'null_exit_not_coerced_zero' (-not $d.app.exit_code_readable -and $null -eq $d.app.exit_code)
$bad=[pscustomobject]@{}
$bad|Add-Member ScriptProperty HasExited {throw 'synthetic_unreadable_exit_state'}
$o=Reader;$e=Reader
$d=Diagnose $bad (State) $o $e
Check 'unreadable_HasExited_skips_waits' (-not $d.app.has_exited_readable -and $o.Waits -eq 0 -and $e.Waits -eq 0)
$bad=[pscustomobject]@{HasExited=$true}
$bad|Add-Member ScriptProperty ExitCode {throw 'synthetic_unreadable_exit_code'}
$d=Diagnose $bad (State) (Reader) (Reader)
Check 'unreadable_exit_code_retains_unknown' (-not $d.app.exit_code_readable -and $null -eq $d.app.exit_code)
$d=Diagnose (State) (State) (Reader $false) (Reader)
Check 'pending_reader_not_EOF' (-not $d.both_existing_internal_reader_EOF -and
    -not $d.streams.stdout.eof_observed -and $d.streams.stderr.eof_observed)
$d=Diagnose (State) (State) (Reader $true $true) (Reader)
Check 'faulting_reader_not_EOF' ($d.streams.stdout.observation_failed -and -not $d.both_existing_internal_reader_EOF)
$d=Diagnose (State) (State) $null (Reader)
Check 'missing_reader_not_EOF' (-not $d.streams.stdout.available -and -not $d.both_existing_internal_reader_EOF)
$failed=@($rows|Where-Object {-not $_.pass})
@{outcome=if($failed.Count){'FAIL_PURE_DIAGNOSTICS'}else{'PASS_PURE_DIAGNOSTICS'}
    controls=$rows.Count;failed=$failed.Count;results=$rows.ToArray()
    actual_processes_UI_native_calls=0;real_reader_waits=0;synthetic_only=$true
}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $Root 'result.json')
if($failed.Count){throw 'pure_diagnostic_controls_failed'}
