#requires -Version 5.1
# Existing synthetic real-MAC harness plus the actual new creator gate statements.
param([string]$Creator,[string]$Core,[string]$Manager,[string]$Helper,[string]$Root)
$outerRoot=$Root
[void](New-Item -ItemType Directory -Path $Root -ErrorAction Stop)
. (Join-Path $PSScriptRoot 'first_access95_binding_v1.ps1') -Creator $Creator -Core $Core -Manager $Manager -Helper $Helper -Root (Join-Path $Root 'legacy') | Out-Null
$Root=$outerRoot
$script:Key=New-NexusOwnedKey
$creatorBody=@((Tree $Creator).EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.TryStatementAst]})[0].Body
$statements=@($creatorBody.Statements)
$start=@(0..($statements.Count-1)|Where-Object {$statements[$_].Extent.Text.StartsWith('$verified=Get-NexusFirstAccessAuthority ')})
Check ($start.Count -eq 1)
$script:Gate=[scriptblock]::Create(($statements[$start[0]..($start[0]+2)]|ForEach-Object {$_.Extent.Text}) -join "`n")
$script:ObservationCalls=0;$script:Running=$true;$script:FailObservation=$false
function Get-NexusOwnedObservation {
    param($Authority)
    $script:ObservationCalls++
    Check ($Authority.data.image -ceq $latest)
    if($script:FailObservation){throw 'synthetic_observation_unavailable'}
    return [pscustomobject]@{State=[pscustomobject]@{Running=$script:Running}}
}
function Run-Gate {
    $result=@{ownership_manifest=$path}
    & $script:Gate
    $script:EntryReached=$true
}
try{
    Case 'consumer_verifier_and_live_binding_before_com_and_success' {
        $text=$creatorBody.Extent.Text
        Check ($text.IndexOf(". (Join-Path "+'$request.Bundle'+" 'FirstAccess.ps1')") -lt $text.IndexOf('$verified=Get-NexusFirstAccessAuthority'))
        Check ($text.IndexOf('$verified=Get-NexusFirstAccessAuthority') -lt $text.IndexOf('$shell=New-Object -ComObject'))
        Check ($text.IndexOf('$binding=Get-NexusOwnedObservation') -lt $text.IndexOf('$shell=New-Object -ComObject'))
        Check ($text.IndexOf('$link.Save()') -lt $text.IndexOf('first_access_capsule_verified $true'))
        Check ($text -cnotmatch '(?m)^\s*(Initialize-NexusFirstAccess|Show-NexusFirstAccess|Read-NexusFirstAccessPrivate)\b')
    }
    Case 'valid95_capsule_reaches_entry_after_observation' {
        Fixture $latest
        $script:EntryReached=$false;$before=$script:ObservationCalls
        Run-Gate
        Check ($script:EntryReached -and $script:ObservationCalls -eq $before+1)
    }
    foreach($mode in @('bad_mac','stale_source','not_running','observation_unavailable')){
        Case ('gate_refuses_before_entry_'+$mode) {
            Fixture $latest
            $script:EntryReached=$false;$before=$script:ObservationCalls
            switch($mode){
                bad_mac {$script:FirstMac[0]=$script:FirstMac[0] -bxor 255}
                stale_source {$script:First.files.'NativeFirstAccess.cs'='0'*64;Sign-Capsule}
                not_running {$script:Running=$false}
                observation_unavailable {$script:FailObservation=$true}
            }
            $rejected=$false
            try{Run-Gate}catch{$rejected=$true}
            finally{$script:Running=$true;$script:FailObservation=$false}
            Check ($rejected -and -not $script:EntryReached)
            if($mode -in @('bad_mac','stale_source')){Check ($script:ObservationCalls -eq $before)}
        }
    }
    $report=[ordered]@{status='PASS_SCOPED';passed=$results.Count;legacy_cases=23;cases=$results
        docker_calls=0;desktop_calls=0;token_reads=0;com_calls=0
        scope='Real creator gate statements and consumer MAC/schema verifier over synthetic metadata/host/artifact and fake live observation. No full creator or shortcut.'}
    [IO.File]::WriteAllText((Join-Path $Root 'results.json'),(($report|ConvertTo-Json -Depth 10)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $report|ConvertTo-Json -Depth 10
}finally{[Array]::Clear($script:Key,0,$script:Key.Length)}
