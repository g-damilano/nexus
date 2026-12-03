#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Bundle,[Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_owned_g_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. (Join-Path $Bundle 'CreateNexus.ps1')
Initialize-Creation
$fixture=Join-Path $Root 'fixed native scripts'
[void](New-Item -ItemType Directory -Path $fixture)
@'
param($Stage,$InstanceRoot,$InstanceName,$Port)
[Console]::OutputEncoding=[Text.Encoding]::UTF8
[Console]::Write('{"outcome":"PREFLIGHT_READY"}')
'@|Set-Content -LiteralPath (Join-Path $fixture 'CreationChecks.ps1') -Encoding UTF8
@'
param($BundleDirectory,$EvidenceDirectory,$InstanceName,$StateVolume,[int]$Port,[switch]$ApproveCreation)
if(-not $ApproveCreation){exit 2}
[Console]::OutputEncoding=[Text.Encoding]::UTF8
[Threading.Thread]::Sleep(1400)
[Console]::Write(([ordered]@{outcome='MANAGEMENT_HEALTH_VERIFIED';url="http://127.0.0.1:$Port"
    ownership_manifest=(Join-Path $EvidenceDirectory 'ownership.json');container_id=('0'*64)
    container="$InstanceName-management";volume=$StateVolume}|ConvertTo-Json -Compress))
'@|Set-Content -LiteralPath (Join-Path $fixture 'New-FirstAccessCandidate.ps1') -Encoding UTF8
$script:Review=[pscustomobject]@{Step=0;Ticks=0;Stages=(New-Object Collections.Generic.List[string])
    Timer=$null;Primary=$null;Job=$null;Failure=$null;Emergency=$false;PendingRealChild=$false
    CallbacksStopped=$false;RegistryRetained=$false;CloseDeferred=$false;CloseMs=$null
    ResultPath=(Join-Path $Root 'result.json');Fixture=$fixture;Instance=(Join-Path $Root 'instance')}
# Only native executable/script SOURCE seam: real original registry/Process/
# async drains/catch/Release/Terminal implementation, never a fake Child.
function Start-CreationChild {
    param($InputData,[string]$Stage)
    $script:Review.Stages.Add($Stage)
    switch -CaseSensitive ($Stage){
        'PREFLIGHT' {return [NexusCreationV1.Child]::Preflight($script:Review.Fixture,$InputData.Root,$InputData.Name,$InputData.Port)}
        'CREATE' {return [NexusCreationV1.Child]::Create($script:Review.Fixture,$InputData.Root,$InputData.Name,$InputData.Port)}
        default {throw 'unexpected_follow_on_stage_after_interface_fault'}
    }
}
# Observing seam only: retain the original allocated primary timer reference.
# No exception handling, branching, callback or lifetime logic is replaced.
$body=${function:Show-CreationCandidate}.ToString()
$needle='$timer=New-Object Windows.Forms.Timer;$timer.Interval=50'
if(($body.Split(@($needle),[StringSplitOptions]::None)).Count -ne 2){throw 'timer_observation_seam_not_unique'}
$body=$body.Replace($needle,($needle+';$script:Review.Timer=$timer'))
Set-Item -Path Function:Show-CreationCandidate -Value ([scriptblock]::Create($body))
[IO.File]::WriteAllText((Join-Path $Root 'observed-form-body.ps1'),$body)
$driver=New-Object Windows.Forms.Timer;$driver.Interval=50
$driver.Add_Tick({
    try{
        $script:Review.Ticks++
        $primary=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - create local candidate'})[0]
        $emergency=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - UNKNOWN creation custody'})[0]
        switch($script:Review.Step){
            0 {
                if(-not $primary){return}
                $script:Review.Primary=$primary
                $c=@{};foreach($item in $primary.Controls[0].Controls){if($item.Name){$c[$item.Name]=$item}}
                $c.Root.Text=$script:Review.Instance;$c.Port.Text='25431'
                $c.Check.PerformClick();$script:Review.Step=1
            }
            1 {
                if(-not $primary){return}
                $c=@{};foreach($item in $primary.Controls[0].Controls){if($item.Name){$c[$item.Name]=$item}}
                if(-not $c.Consent.Enabled){return}
                $c.Consent.Checked=$true;$c.Create.PerformClick();$c.Create.PerformClick()
                $job=[NexusCreationV1.Child]::Snapshot()[0]
                $process=$job.GetType().GetField('process',[Reflection.BindingFlags]'NonPublic,Instance').GetValue($job)
                $script:Review.Job=$job
                $script:Review.PendingRealChild=($process -is [Diagnostics.Process] -and -not $process.HasExited -and -not $job.Terminal)
                $script:Review.Step=2
                # Explicitly induced failure of ONLY this owned primary Form.
                # It bypasses normal FormClosing as an exceptional modal exit,
                # while the real fixed child remains pending.
                $primary.Dispose()
            }
            2 {
                if(-not $emergency){return}
                $script:Review.Emergency=$emergency.Visible
                $script:Review.CallbacksStopped=(-not $script:Review.Timer.Enabled)
                $script:Review.RegistryRetained=([NexusCreationV1.Child]::CustodyCount -eq 1)
                $watch=[Diagnostics.Stopwatch]::StartNew();$emergency.Close();$watch.Stop()
                $script:Review.CloseMs=$watch.ElapsedMilliseconds
                $script:Review.CloseDeferred=(-not $emergency.IsDisposed -and $emergency.Visible)
                $script:Review.Step=3
            }
            3 {
                if([NexusCreationV1.Child]::CustodyCount -ne 0){return}
                if(-not $emergency){throw 'emergency_ui_missing_before_explicit_close'}
                $pass=$script:Review.PendingRealChild -and $script:Review.Emergency -and
                    $script:Review.CallbacksStopped -and $script:Review.RegistryRetained -and
                    $script:Review.CloseDeferred -and $script:Review.Primary.IsDisposed -and
                    ($script:Review.Stages -join '|') -ceq 'PREFLIGHT|CREATE' -and
                    (Test-Path -LiteralPath (Join-Path $script:Review.Instance 'creation-attempt.json'))
                $record=[pscustomobject]@{outcome=$(if($pass){'PASS_SCOPED_EXCEPTIONAL_CUSTODY'}else{'FAIL'})
                    actual_original_form=$true;actual_pending_native_child=$script:Review.PendingRealChild
                    exceptional_primary_disposal=$script:Review.Primary.IsDisposed
                    original_UI_callbacks_stopped=$script:Review.CallbacksStopped
                    emergency_visible=$script:Review.Emergency;registry_retained_while_pending=$script:Review.RegistryRetained
                    emergency_Close_deferred=$script:Review.CloseDeferred;emergency_Close_ms=$script:Review.CloseMs
                    fixture_creation_invocations=@($script:Review.Stages|Where-Object {$_ -ceq 'CREATE'}).Count
                    attempt_record_exists=(Test-Path -LiteralPath (Join-Path $script:Review.Instance 'creation-attempt.json'))
                    follow_on_verify_handoff_read=@($script:Review.Stages|Where-Object {$_ -in @('VERIFY','HANDOFF')}).Count
                    terminal_native_custody_released=([NexusCreationV1.Child]::CustodyCount -eq 0)
                    Docker_HTTP_token_browser_clipboard_calls=0;ui_timer_deliveries=$script:Review.Ticks
                    expected_original_top_level_exit=1
                    scope='Real original Child registry/process/drains and original exceptional wrapper; only source path and observing timer seam'}
                $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $script:Review.ResultPath -Encoding UTF8
                $driver.Stop();$driver.Dispose()
                $emergency.Close()
            }
        }
        if($script:Review.Ticks -gt 300){throw 'owned_fixture_observation_bound'}
    }catch{
        $script:Review.Failure='owned_emergency_fixture_oracle_failed'
        [pscustomobject]@{outcome='INCOMPLETE';code=$script:Review.Failure;step=$script:Review.Step
            custody=[NexusCreationV1.Child]::CustodyCount}|ConvertTo-Json|Set-Content -LiteralPath $script:Review.ResultPath -Encoding UTF8
        # Never Stop/Kill or dispose an unfinished child on test failure.
        foreach($child in [NexusCreationV1.Child]::Snapshot()){if($child.Terminal){[void]$child.Release()}}
        if([NexusCreationV1.Child]::CustodyCount -eq 0){
            $driver.Stop();if($emergency){$emergency.Close()}elseif($primary){$primary.Close()}
        }
    }
})
$driver.Start()
# Execute exact original top-level exceptional wrapper, not a reviewer
# reimplementation. Its exit1 is EXPECTED after the emergency closes; the
# outside collector reads result.json. No replacement of its cleanup oracle.
$text=[IO.File]::ReadAllText((Join-Path $Bundle 'CreateNexus.ps1'))
$at=$text.IndexOf("if(`$MyInvocation.InvocationName -ne '.')")
if($at -lt 0){throw 'original_top_level_boundary_missing'}
& ([scriptblock]::Create($text.Substring($at)))
