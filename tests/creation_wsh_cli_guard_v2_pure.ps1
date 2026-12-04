#requires -Version 5.1
# Pure string/native-argv controls only: never dot-source an entry script.
param([Parameter(Mandatory=$true)][string]$Guard,
    [Parameter(Mandatory=$true)][string]$Result)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Result){throw 'fresh_pure_result_required'}
Add-Type -Path $Guard
$exe='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$source='G:\WSH Guard Pure\Create Nexus\CreateNexus.ps1'
$expected='"'+$exe+'" -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File "'+$source+'"'
$separator=$expected.IndexOf('"',1)+1
$allowed=$expected.Insert($separator,' ')
$want=@($exe,'-NoProfile','-STA','-ExecutionPolicy','Bypass','-WindowStyle','Hidden','-File',$source)
$rows=New-Object 'Collections.Generic.List[object]'
function Check-Guard {param([string]$Name,[AllowNull()][string]$Actual,[bool]$Accept,[string]$Expected=$expected)
    $got=[CreationWshCliGuardV2]::Matches($Actual,$Expected)
    $pass=$got -eq $Accept
    $rows.Add([pscustomobject]@{control=$Name;expected_accept=$Accept;actual_accept=$got;pass=$pass})
}
function Check-Vector {param([string]$Name,[string]$Body)
    $tokens=[CreationWshCliGuardV2]::Parse($Body)
    $ok=$tokens.Count -eq 9
    if($ok){for($j=0;$j -lt 9;$j++){
        if(-not [string]::Equals($tokens[$j],$want[$j],[StringComparison]::Ordinal)){$ok=$false}
    }}
    $rows.Add([pscustomobject]@{control=$Name;tokens=9;ordinal_order_values_pass=$ok;pass=$ok})
}
Check-Guard 'exact_expected' $expected $true
Check-Guard 'exact_one_extra_separator_ASCII32' $allowed $true
Check-Vector 'exact_expected_native_nine_tokens' $expected
Check-Vector 'extra_separator_native_nine_tokens' $allowed
Check-Guard 'additional_flag' ($expected+' -NoLogo') $false
Check-Guard 'missing_flag' ($expected.Replace(' -NoProfile','')) $false
Check-Guard 'reordered_flags' ($expected.Replace('-NoProfile -STA','-STA -NoProfile')) $false
Check-Guard 'wrong_STA' ($expected.Replace('-STA','-MTA')) $false
Check-Guard 'STA_case_mutation' ($expected.Replace('-STA','-sta')) $false
Check-Guard 'wrong_File' ($expected.Replace('-File','-Command')) $false
Check-Guard 'exe_mutation' ($expected.Replace('powershell.exe','pwsh.exe')) $false
Check-Guard 'exe_case_mutation' ($expected.Replace('powershell.exe','PowerShell.exe')) $false
Check-Guard 'source_mutation' ($expected.Replace('CreateNexus.ps1','Other.ps1')) $false
Check-Guard 'source_case_mutation' ($expected.Replace('CreateNexus.ps1','createnexus.ps1')) $false
Check-Guard 'source_interior_extra_space' ($expected.Replace('Create Nexus','Create  Nexus')) $false
Check-Guard 'path_separator_mutation' ($expected.Replace('G:\WSH','G:/WSH')) $false
Check-Guard 'extra_trailing_token' ($expected+' payload') $false
Check-Guard 'trailing_space' ($expected+' ') $false
Check-Guard 'leading_space' (' '+$expected) $false
Check-Guard 'two_extra_separator_spaces' ($expected.Insert($separator,'  ')) $false
Check-Guard 'space_inside_exe_quote' ($expected.Insert($separator-1,' ')) $false
Check-Guard 'unquoted_exe' ($exe+$expected.Substring($separator)) $false
Check-Guard 'quoted_flag_same_argv' ($expected.Replace('-STA','"-STA"')) $false
Check-Guard 'empty_quotes_in_flag_same_argv' ($expected.Replace('-STA','-S""TA')) $false
Check-Guard 'doubled_source_quotes' ($expected.Substring(0,$expected.Length-1)+'""') $false
Check-Guard 'embedded_NUL' ($expected+[char]0+'payload') $false
Check-Guard 'null_body' $null $false
Check-Guard 'empty_body' '' $false
Check-Guard 'expected_eight_tokens' ($expected.Replace(' -STA','')) $false ($expected.Replace(' -STA',''))
Check-Guard 'expected_ten_tokens' ($expected+' payload') $false ($expected+' payload')
# Exhaust every insertion offset, not just a few hand-picked separators.
# The two offsets adjacent to the existing separator produce the same allowed
# body; all other extra spaces, including within quoted paths, must reject.
for($i=0;$i -le $expected.Length;$i++){
    $body=$expected.Insert($i,' ')
    if(-not [string]::Equals($body,$allowed,[StringComparison]::Ordinal)){
        Check-Guard ('reject_ASCII32_insertion_'+$i) $body $false
    }
    foreach($code in @(9,10,13)){
        Check-Guard ('reject_control_insertion_'+$code+'_'+$i) ($expected.Insert($i,[string][char]$code)) $false
    }
}
for($i=0;$i -lt $expected.Length;$i++){
    if($expected[$i] -eq [char]32){
        foreach($code in @(9,10,13)){
            Check-Guard ('reject_space_replacement_'+$code+'_'+$i) ($expected.Remove($i,1).Insert($i,[string][char]$code)) $false
        }
    }
}
$failed=@($rows|Where-Object {-not $_.pass})
$summary=[ordered]@{outcome=if($failed.Count){'FAIL_PURE_GUARD_CONTROLS'}else{'PASS_PURE_GUARD_CONTROLS'}
    controls=$rows.Count;passed=$rows.Count-$failed.Count;failed=$failed.Count
    allowed_body_forms=2;positive_guard_controls=2;positive_native_vector_controls=2
    negative_controls=$rows.Count-4;WSH_GUI_product_launches=0;controls_detail=$rows.ToArray()}
$summary|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $Result
if($failed.Count){throw 'pure_guard_control_failed'}
[pscustomobject]@{outcome=$summary.outcome;controls=$summary.controls;passed=$summary.passed
    failed=0;WSH_GUI_product_launches=0}|ConvertTo-Json
