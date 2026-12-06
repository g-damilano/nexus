#requires -Version 5.1
# Early producer-only cohort: no production preflight/creator/handoff invoked.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_g_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. (Join-Path $Bundle 'CreateNexus.ps1')
Initialize-Creation
$results=New-Object Collections.Generic.List[object]
function Check-Early {param($Condition,$Code) if(-not $Condition){throw $Code}}
# Pure input test: file-system reads only; never bind/probe any port.
$data=Get-CreationInput 'Synthetic Nexus' (Join-Path $Root 'new instance') '25431'
Check-Early ($data.Name -cmatch '^nexus-[0-9a-f]{32}$') 'generated_name_failed'
Check-Early ($data.ImageId -ceq $script:CreationImage -and $data.NetworkSubnet -ceq '') 'legacy_defaults_changed'
$selected=Get-CreationInput 'Synthetic Nexus' (Join-Path $Root 'selected instance') '25431' $true '10.254.253.80/28'
Check-Early ($selected.ImageId -ceq $script:CreationCurrentImage -and $selected.NetworkSubnet -ceq '10.254.253.80/28') 'advanced_selection_not_captured'
$blocked=0
foreach($row in @(@('Unsafe;label',(Join-Path $Root 'fresh'),'25431'),
    @('Valid','C:\not-g','25431'),@('Valid',$Root,'25431'),
    @('Valid',(Join-Path $Root 'fresh'),'18792'),@('Valid',(Join-Path $Root 'fresh'),'02543'))){
    try{[void](Get-CreationInput $row[0] $row[1] $row[2])}catch{$blocked++}
}
Check-Early ($blocked -eq 5) 'input_negative_control_failed'
$results.Add(@{case='input';pass=$true;negative_controls=5})
# Independently mutate a NEW test copy. This cannot execute any copied file.
$bad=Join-Path $Root 'bad bundle';[void](New-Item -ItemType Directory -Path $bad)
Get-ChildItem -LiteralPath $Bundle -File|ForEach-Object {Copy-Item -LiteralPath $_.FullName -Destination $bad}
[IO.File]::AppendAllText((Join-Path $bad 'CreationNative.cs'),'// mismatch')
$rejected=$false
try{[void](Test-CreationBundle $bad)}catch{$rejected=$true}
Check-Early $rejected 'manifest_negative_control_failed'
$results.Add(@{case='manifest_mismatch';pass=$true})
# Test-only native child script under a NEW G: source fixture; fixed native
# executable/quoting, REAL simultaneous stdout/stderr draining. Never Docker.
$fixture=Join-Path $Root 'native fixture';[void](New-Item -ItemType Directory -Path $fixture)
@'
param($Stage,$InstanceRoot,$InstanceName,$Port)
[Console]::OutputEncoding=[Text.Encoding]::UTF8
if($InstanceName -eq 'nexus-overflow'){[Console]::Write(('x'*70000));[Console]::Error.Write(('y'*70000));exit 1}
[Console]::Write('{"outcome":"PREFLIGHT_READY"}')
'@|Set-Content -LiteralPath (Join-Path $fixture 'CreationChecks.ps1')
foreach($name in @('nexus-valid','nexus-overflow')){
    $job=[NexusCreationV1.Child]::Preflight($fixture,$Root,$name,25431)
    $watch=[Diagnostics.Stopwatch]::StartNew()
    while(-not $job.Terminal -and $watch.ElapsedMilliseconds -lt 15000){Start-Sleep -Milliseconds 10}
    Check-Early $job.Terminal 'native_child_not_terminal'
    $job.Evaluate()
    if($name -eq 'nexus-valid'){Check-Early $job.Verified 'native_nominal_rejected'}
    else{Check-Early ($job.Outcome -ceq 'UNKNOWN' -and -not $job.Verified -and $job.Truncated) 'overflow_not_unknown'}
    Check-Early ($job.Release()) 'native_child_release_failed'
}
$results.Add(@{case='native_valid_and_dual_pipe_overflow_negative';pass=$true;actual_owned_fixture_children=2})
# Actual original Form, test-only fixed projections instead of any native
# prerequisite/creation/verification. Fixture counts are NOT Docker counts.
$script:Early=[pscustomobject]@{Stages=(New-Object Collections.Generic.List[string]);AttemptWrites=0
    Step=0;Ticks=0;CloseDeferred=$false;Failure=$null;Form=$null;CloseTiming=$null;Selected=$null
    OriginalInput=$null;ClosedTick=0;RecoveryCount=0}
$script:FakeChild=$null
function Start-CreationChild {
    param($InputData,$Stage)
    $script:Early.Selected=$InputData
    $script:Early.Stages.Add($Stage)
    if($script:Early.OriginalInput){
        Check-Early ([object]::ReferenceEquals($InputData,$script:Early.OriginalInput)) 'recovery_input_changed'
    }else{$script:Early.OriginalInput=$InputData}
    $outcome=switch($Stage){'PREFLIGHT'{'PREFLIGHT_READY'} 'CREATE'{'CREATOR_REPORTED_HEALTHY'} 'VERIFY'{'FRESH_VERIFIED'}
        'HANDOFF'{
            if(@($script:Early.Stages|Where-Object {$_ -ceq 'HANDOFF'}).Count -le 2){'HANDOFF_CLOSED'}else{'UNKNOWN'}
        }
        default{throw 'unexpected_stage'}}
    $child=[pscustomobject]@{Terminal=($Stage -ne 'CREATE');StartupUncertain=$false;Seconds=0;Verified=$true;Outcome=$outcome;Released=$false}
    $child|Add-Member ScriptMethod Evaluate {}
    $child|Add-Member ScriptMethod Release {$this.Released=$true;return $true}
    $script:FakeChild=$child
    return $child
}
function New-CreationAttempt {param($InputData) $script:Early.AttemptWrites++}
$driver=New-Object Windows.Forms.Timer;$driver.Interval=50
$driver.Add_Tick({
    try{
        $script:Early.Ticks++
        $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - create local candidate'})[0]
        if(-not $form){return}
        $script:Early.Form=$form
        if($script:Early.Failure){
            if($script:FakeChild){$script:FakeChild.Terminal=$true}
            $form.Close();return
        }
        $c=@{};foreach($item in $form.Controls[0].Controls){if($item.Name){$c[$item.Name]=$item}}
        switch($script:Early.Step){
            0 {
                Check-Early ($form.ActiveControl.Name -ceq 'Label') 'initial_focus_failed'
                $c.Root.Text=Join-Path $Root 'gui instance';$c.Port.Text='25431'
                $advanced=$form.Controls.Find('Advanced',$true)[0]
                $current=$form.Controls.Find('CurrentImage',$true)[0]
                $subnet=$form.Controls.Find('NetworkSubnet',$true)[0]
                Check-Early (-not $advanced.Checked -and -not $current.Checked -and -not $current.Visible) 'advanced_defaults_changed'
                $advanced.Checked=$true;$current.Checked=$true;$subnet.Text='10.254.253.80/28'
                Check-Early ($c.Create.Height -ge 44 -and $c.Close.Height -ge 44) 'target_height_failed'
                $c.Check.PerformClick();$script:Early.Step=1
            }
            1 {
                if(-not $c.Consent.Enabled){return}
                Check-Early ($script:Early.Selected.ImageId -ceq $script:CreationCurrentImage -and
                    $script:Early.Selected.NetworkSubnet -ceq '10.254.253.80/28') 'gui_selection_not_forwarded'
                Check-Early ($c.Review.Text.Contains('current95') -and $c.Review.Text.Contains('10.254.253.80/28')) 'advanced_review_missing'
                Check-Early (-not $form.Controls.Find('CurrentImage',$true)[0].Enabled -and
                    $form.Controls.Find('NetworkSubnet',$true)[0].ReadOnly) 'advanced_selection_not_frozen'
                $c.Consent.Checked=$true;$c.Create.PerformClick();$c.Create.PerformClick()
                $watch=[Diagnostics.Stopwatch]::StartNew();$form.Close();$watch.Stop()
                $script:Early.CloseTiming=$watch.ElapsedMilliseconds
                Check-Early (-not $form.IsDisposed -and $c.Status.Text.Contains('cannot safely be cancelled')) 'pending_close_not_deferred'
                Check-Early (-not $script:FakeChild.Released) 'unfinished_fixture_released'
                $script:Early.CloseDeferred=$true;$script:Early.Step=2
            }
            2 {
                # Prove several UI timer deliveries while creation is pending.
                if($script:Early.Ticks -lt 10){return}
                $script:FakeChild.Terminal=$true;$script:Early.Step=3
            }
            3 {
                if(-not $c.Handoff.Enabled){return}
                 Check-Early ($c.Status.Text.Contains('Not signed in')) 'false_auth_claim'
                 Check-Early (($script:Early.Stages -join '|') -ceq 'PREFLIGHT|CREATE|VERIFY') 'fixture_duplicate_or_handoff'
                 $c.Handoff.PerformClick();$c.Handoff.PerformClick()
                 Check-Early (-not $c.Handoff.Enabled) 'pending_handoff_not_disabled'
                 $script:Early.Step=4
             }
             4 {
                 if(-not $c.Status.Text.StartsWith('Protected first access closed.')){return}
                 Check-Early ($c.Handoff.Enabled -and $c.Handoff.Text.StartsWith('Reopen') -and
                     $c.Handoff.AccessibleName -ceq $c.Handoff.Text) 'closed_dialog_recovery_unavailable'
                 Check-Early (-not $c.Create.Enabled -and -not $c.Check.Enabled) 'recovery_reenabled_creation'
                 Check-Early ($form.ActiveControl -eq $c.Handoff) 'recovery_focus_missing'
                 $script:Early.RecoveryCount++
                 $script:Early.ClosedTick=$script:Early.Ticks;$script:Early.Step=5
             }
             5 {
                 if($script:Early.Ticks -lt $script:Early.ClosedTick+4){return}
                 Check-Early (@($script:Early.Stages|Where-Object {$_ -ceq 'HANDOFF'}).Count -eq
                     $script:Early.RecoveryCount) 'automatic_recovery_handoff'
                 $c.Handoff.PerformClick();$c.Handoff.PerformClick()
                 $script:Early.Step=if($script:Early.RecoveryCount -eq 1){4}else{6}
             }
             6 {
                 if(-not $c.Status.Text.StartsWith('UNKNOWN.')){return}
                 Check-Early (-not $c.Handoff.Enabled -and -not $c.Create.Enabled -and
                     -not $c.Check.Enabled) 'failed_recovery_not_fenced'
                 $c.Handoff.PerformClick();$c.Create.PerformClick()
                 Check-Early (($script:Early.Stages -join '|') -ceq
                     'PREFLIGHT|CREATE|VERIFY|HANDOFF|HANDOFF|HANDOFF') 'duplicate_recovery_or_creation'
                 $script:Early.Step=7;$form.Close()
            }
        }
        if($script:Early.Ticks -gt 200){throw 'gui_watchdog'}
    }catch{
        $script:Early.Failure=if($_.Exception.Message -cmatch '\A[a-z_]+\z'){$_.Exception.Message}else{'early_gui_oracle_failed'}
        if($script:FakeChild){$script:FakeChild.Terminal=$true}
        if($form){$form.Close()}
    }
})
$driver.Start()
try{Show-CreationCandidate}finally{$driver.Stop();$driver.Dispose()}
if($script:Early.Failure){
    @{failure=$script:Early.Failure;step=$script:Early.Step;fixture_stages=$script:Early.Stages.ToArray()} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Root 'failure.json')
}
Check-Early (-not $script:Early.Failure -and $script:Early.Step -eq 7 -and $script:Early.AttemptWrites -eq 1) 'early_gui_failed'
Check-Early ($script:Early.Form.IsDisposed -and [NexusCreationV1.Child]::CustodyCount -eq 0) 'custody_not_released'
$results.Add(@{case='actual_form_synthetic_late_creation';pass=$true
    fixture_creator_invocations=1;fixture_attempt_writes=1;pending_close_deferred=$script:Early.CloseDeferred
    pending_close_ms=$script:Early.CloseTiming;ui_timer_deliveries=$script:Early.Ticks
    actual_docker_event_counts='NOT_RUN';automatic_handoff_or_read=0
    explicit_handoffs=3;successful_recovery_offers=$script:Early.RecoveryCount
    failed_recovery_fenced=$true;frozen_input_reused=$true})
$record=@{outcome='PASS_SCOPED_EARLY_ONLY';results=$results.ToArray();actual_docker_calls=0
    token_browser_clipboard_calls=0;production_preflight_creation_handoff='NOT_RUN'
    broad_gui_custody_fault_matrix='HELD_FOR_INDEPENDENT_REVIEW'}
$record|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json -Depth 8
