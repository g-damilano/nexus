#requires -Version 5.1
# One genuine desktop gate in this new owner process. Never fake it.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_g_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. (Join-Path $Bundle 'CreateNexus.ps1')
try{Initialize-Creation}catch{
    @{outcome='NOT_RUN_DESKTOP_OR_NATIVE_GATE';actual_forms=0;creation_children=0
        canonical_gate_bypassed=$false;retry=0;exceptional_GUI_hold='RETAINED'
    }|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'result.json')
    exit 2
}
$records=New-Object Collections.Generic.List[object]
# Test-local nonsecret tiny child sources; original native custody/drain runs.
$fixture=Join-Path $Root 'fixed fixture';[void](New-Item -ItemType Directory -Path $fixture)
@'
param($Stage,$InstanceRoot,$InstanceName,$Port)
$mode=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'mode.txt'))
[IO.File]::AppendAllText((Join-Path $PSScriptRoot 'stages.txt'),$Stage+"`n")
if($mode -eq 'preflight_cancel' -and $Stage -eq 'PREFLIGHT'){Start-Sleep -Milliseconds 750}
$outcome=switch($Stage){'PREFLIGHT'{'PREFLIGHT_READY'} 'VERIFY'{'FRESH_VERIFIED'} 'HANDOFF'{'HANDOFF_CLOSED'}}
@{outcome=$outcome;url="http://127.0.0.1:$Port"}|ConvertTo-Json -Compress
'@|Set-Content -LiteralPath (Join-Path $fixture 'CreationChecks.ps1')
@'
param($BundleDirectory,$EvidenceDirectory,$InstanceName,$StateVolume,$Port,[switch]$ApproveCreation)
if(-not $ApproveCreation){exit 1}
$mode=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'mode.txt'))
[IO.File]::AppendAllText((Join-Path $PSScriptRoot 'stages.txt'),"CREATE`n")
[IO.File]::AppendAllText((Join-Path $PSScriptRoot 'events.txt'),"volume_create`nbridge_create`ncontainer_create`nstart`n")
if($mode -eq 'pending_warning'){Start-Sleep -Seconds 62}
if($mode -eq 'emergency'){Start-Sleep -Milliseconds 2200}
if($mode -eq 'failure_cleanup'){
 [IO.File]::AppendAllText((Join-Path $PSScriptRoot 'events.txt'),"exact_new_owned_stop`n")
 [Console]::Write('{"outcome":"UNKNOWN"}');exit 1
}
@{outcome='MANAGEMENT_HEALTH_VERIFIED';url="http://127.0.0.1:$Port"
 ownership_manifest=(Join-Path $EvidenceDirectory 'ownership.json');container_id=('a'*64)
 container=($InstanceName+'-management');volume=$StateVolume}|ConvertTo-Json -Compress
'@|Set-Content -LiteralPath (Join-Path $fixture 'New-FirstAccessCandidate.ps1')
$hashes=@{}
Get-ChildItem -LiteralPath $fixture -Filter '*.ps1'|ForEach-Object {$hashes[$_.Name]=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
$hashes|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'fixture-before.json')
# Copied first-access8 byte map only; no canonical authority/token operation.
$copy=Join-Path $Root 'copied8';[void](New-Item -ItemType Directory -Path $copy)
$map=@{}
foreach($name in @('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')){
    Copy-Item -LiteralPath (Join-Path $Bundle $name) -Destination $copy
    $map[$name]=(Get-FileHash -LiteralPath (Join-Path $copy $name)).Hash.ToLowerInvariant()
    if($map[$name] -cne (Get-FileHash -LiteralPath (Join-Path $Bundle $name)).Hash.ToLowerInvariant()){throw 'copied8_mismatch'}
}
$install={
    function Start-CreationChild {
        param($InputData,$Stage)
        $global:CreationGuiProbe.FactoryCalls.Add($Stage)
        switch($Stage){
            'PREFLIGHT' {return [NexusCreationV1.Child]::Preflight($global:CreationGuiProbe.Fixture,$InputData.Root,$InputData.Name,$InputData.Port)}
            'CREATE' {return [NexusCreationV1.Child]::Create($global:CreationGuiProbe.Fixture,$InputData.Root,$InputData.Name,$InputData.Port)}
            'VERIFY' {return [NexusCreationV1.Child]::Verify($global:CreationGuiProbe.Fixture,$InputData.Root,$InputData.Name,$InputData.Port)}
            'HANDOFF' {return [NexusCreationV1.Child]::Handoff($global:CreationGuiProbe.Fixture,$InputData.Root,$InputData.Name,$InputData.Port)}
            default {throw 'unexpected_fixture_stage'}
        }
    }
    function New-CreationAttempt {param($InputData) $global:CreationGuiProbe.Attempts++}
}
# Install in current scope, no production gate/source mutation.
. $install
$original=[IO.File]::ReadAllText((Join-Path $Bundle 'CreateNexus.ps1'))
$gateFailure=$false
foreach($mode in @('preconsent_cancel','preflight_cancel','failure_cleanup','pending_warning','emergency')){
    [IO.File]::WriteAllText((Join-Path $fixture 'mode.txt'),$mode)
    [IO.File]::WriteAllText((Join-Path $fixture 'stages.txt'),'')
    [IO.File]::WriteAllText((Join-Path $fixture 'events.txt'),'')
    $global:CreationGuiProbe=[pscustomobject]@{Fixture=$fixture;FactoryCalls=(New-Object Collections.Generic.List[string])
        Attempts=0;Phase=0;Ticks=0;Failure=$null;Form=$null;Emergency=$null;Watch=[Diagnostics.Stopwatch]::StartNew()
        CloseMs=$null;CloseDeferred=$false;Warning=$false;PrimaryStopped=$false;ForcedModal=$false;HandoffBeforeClick=0
        ChildAtModal=$null}
    $probe=$global:CreationGuiProbe
    $driver=New-Object Windows.Forms.Timer;$driver.Interval=50
    $driver.Add_Tick({
        try{
            $probe.Ticks++
            $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - create local candidate'})|Select-Object -First 1
            $emergency=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - UNKNOWN creation custody'})|Select-Object -First 1
            if($emergency){
                $probe.Emergency=$emergency
                if([NexusCreationV1.Child]::CustodyCount -gt 0){
                    $w=[Diagnostics.Stopwatch]::StartNew();$emergency.Close();$w.Stop()
                    if($emergency.IsDisposed -or $w.ElapsedMilliseconds -ge 500){throw 'emergency_custody_close_failed'}
                    $probe.CloseDeferred=$true
                }else{
                    if(-not $probe.PrimaryStopped -or -not $probe.CloseDeferred -or
                        ($probe.FactoryCalls -join '|') -cne 'PREFLIGHT|CREATE'){throw 'emergency_callback_or_custody_failed'}
                    $probe.Phase=9;$emergency.Close()
                }
                return
            }
            if(-not $form){return}
            $probe.Form=$form
            $c=@{};foreach($item in $form.Controls[0].Controls){if($item.Name){$c[$item.Name]=$item}}
            if($probe.Failure){
                if([NexusCreationV1.Child]::CustodyCount -eq 0){$form.Close()}
                return
            }
            switch($probe.Phase){
                0 {
                    if($mode -eq 'preconsent_cancel'){$probe.Phase=9;$form.CancelButton.PerformClick();return}
                    $c.Root.Text=Join-Path $Root ($mode+' instance');$c.Port.Text='25434'
                    $c.Check.PerformClick();$probe.Phase=1
                    if($mode -eq 'preflight_cancel'){
                        $form.CancelButton.PerformClick()
                        if($form.IsDisposed -or -not $c.Status.Text.Contains('No creation requested')){throw 'preflight_custody_abandoned'}
                        $probe.CloseDeferred=$true;$probe.Phase=9
                    }
                }
                1 {
                    if(-not $c.Consent.Enabled){return}
                    if(-not $c.Consent.Text.Contains('ONLY this exact new owned instance')){throw 'cleanup_consequence_hidden'}
                    if($c.Create.Enabled -or $c.Handoff.Enabled){throw 'consent_or_handoff_gate_failed'}
                    $c.Consent.Checked=$true;$c.Create.PerformClick();$c.Create.PerformClick()
                    if($mode -eq 'emergency'){
                        $probe.ChildAtModal=[NexusCreationV1.Child]::Snapshot()[0]
                        if($probe.ChildAtModal.Terminal){throw 'modal_fault_child_not_pending'}
                        $probe.ForcedModal=$true
                        # Dispose only the owned fixture UI, never any process.
                        # The original exceptional wrapper must retain registry.
                        $form.Dispose();$probe.Phase=2;return
                    }
                    $w=[Diagnostics.Stopwatch]::StartNew()
                    $method=[Windows.Forms.Form].GetMethod('ProcessDialogKey',[Reflection.BindingFlags]'Instance,NonPublic')
                    [void]$method.Invoke($form,[object[]]@([Windows.Forms.Keys]::Escape))
                    $w.Stop();$probe.CloseMs=$w.ElapsedMilliseconds
                    if($form.IsDisposed -or -not $c.Status.Text.Contains('cannot safely be cancelled') -or $probe.CloseMs -ge 500){throw 'pending_escape_not_responsive'}
                    $probe.CloseDeferred=$true;$probe.Phase=2
                }
                2 {
                    if($mode -eq 'failure_cleanup'){
                        if(-not $c.Status.Text.StartsWith('UNKNOWN.')){return}
                        if($c.Create.Enabled -or $c.Handoff.Enabled){throw 'unknown_retry_or_handoff'}
                        $c.Create.PerformClick();$c.Handoff.PerformClick()
                        $probe.Phase=9;$form.Close();return
                    }
                    if($mode -eq 'pending_warning' -and $c.Status.Text.Contains('observation warning')){
                        if($probe.Watch.Elapsed.TotalSeconds -lt 60 -or [NexusCreationV1.Child]::CustodyCount -ne 1){throw 'false_deadline_warning'}
                        $probe.Warning=$true
                    }
                    if(-not $c.Handoff.Enabled){return}
                    if(-not $probe.Warning -or -not $c.Status.Text.Contains('Not signed in')){throw 'pending_warning_or_success_unproved'}
                    $probe.HandoffBeforeClick=@($probe.FactoryCalls|Where-Object {$_ -eq 'HANDOFF'}).Count
                    if($probe.HandoffBeforeClick -ne 0){throw 'automatic_handoff'}
                    $c.Handoff.PerformClick();$probe.Phase=3
                }
                3 {
                    if(-not $c.Status.Text.StartsWith('Protected first access closed')){return}
                    $probe.Phase=9;$form.Close()
                }
            }
            if($probe.Watch.Elapsed.TotalSeconds -gt 95){throw 'gui_fixture_watchdog'}
        }catch{$probe.Failure='synthetic_gui_oracle_failed'}
    }.GetNewClosure())
    $driver.Start()
    try{
        if($mode -eq 'emergency'){
            # Execute original top-level exception wrapper with two observers:
            # source-root literal and timer-stop observation. No gate change.
            $entry=$original.Replace('$PSScriptRoot',("'"+$Bundle.Replace("'","''")+"'"))
            $timerMarker='if($timer){$timer.Stop();$timer.Dispose()}'
            if(($entry.Split(@($timerMarker),[StringSplitOptions]::None)).Count -ne 2){throw 'timer_observer_not_unique'}
            $entry=$entry.Replace($timerMarker,$timerMarker+'; $global:CreationGuiProbe.PrimaryStopped=$true')
            $entry=$entry.Replace('try{Show-CreationCandidate}',('. $install; try{Show-CreationCandidate}'))
            # Original entry ends exit1 after emergency closure; nested
            # PowerShell host would exit. A test-only terminal-exit observer
            # replaces that final exit AFTER full original custody wrapper.
            $tail="        exit 1`n"
            if(($entry.Split(@($tail),[StringSplitOptions]::None)).Count -ne 2){throw 'terminal_exit_observer_not_unique'}
            $entry=$entry.Replace($tail,'        $global:CreationGuiProbe.Phase=9'+"`n")
            & ([scriptblock]::Create($entry))
            # Restore original definitions and test-only factories afterward.
            . (Join-Path $Bundle 'CreateNexus.ps1');. $install
        }else{Show-CreationCandidate}
    }catch{
        # A real gate failure stops this GUI branch; never retry/bypass it.
        if($_.Exception.Message -ceq 'interactive_sta_desktop_required'){$gateFailure=$true}
        else{$probe.Failure='synthetic_gui_invocation_failed'}
    }finally{$driver.Stop();$driver.Dispose()}
    if($gateFailure){break}
    if($probe.Failure -or $probe.Phase -ne 9 -or [NexusCreationV1.Child]::CustodyCount -ne 0){throw 'gui_broader_case_failed'}
    $events=@(Get-Content -LiteralPath (Join-Path $fixture 'events.txt')|Where-Object {$_})
    $expected=if($mode -in @('preconsent_cancel','preflight_cancel')){''}elseif($mode -eq 'failure_cleanup'){
        'volume_create|bridge_create|container_create|start|exact_new_owned_stop'
    }else{'volume_create|bridge_create|container_create|start'}
    if(($events -join '|') -cne $expected){throw 'fixture_event_population_wrong'}
    $expectedAttempts=if($mode -in @('preconsent_cancel','preflight_cancel')){0}else{1}
    if($probe.Attempts -ne $expectedAttempts -or @($probe.FactoryCalls|Where-Object {$_ -eq 'CREATE'}).Count -ne $expectedAttempts){throw 'duplicate_fixture_creation'}
    $records.Add(@{case=$mode;pass=$true;fixture_stages=$probe.FactoryCalls.ToArray()
        fixture_events=$events;actual_Docker_events='NOT_RUN';fixture_attempts=$probe.Attempts
        close_deferred=$probe.CloseDeferred;escape_dispatch_ms=$probe.CloseMs;sixty_second_warning=$probe.Warning
        primary_timer_stop_observed=$probe.PrimaryStopped;forced_owned_modal=$probe.ForcedModal
        timer_deliveries=$probe.Ticks;zero_Read_login_browser_token_clipboard=$true})
}
@{outcome=if($gateFailure){'HOLD_GATE_CHANGED_STOPPED'}else{'PASS_SCOPED_SYNTHETIC_GUI'}
    results=$records.ToArray();copied8_sha256=$map;fixture_source_sha256=$hashes
    desktop_predicate_bypassed=$false;production_source_changed=$false
    WSH_entry='NOT_RUN; independent branch required before executing a modified bundle'
}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
