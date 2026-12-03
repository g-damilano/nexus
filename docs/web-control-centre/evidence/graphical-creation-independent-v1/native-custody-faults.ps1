#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Source,[Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_owned_g_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
$fixture=Join-Path $Root 'fixed child'
[void](New-Item -ItemType Directory -Path $fixture)
@'
param($Stage,$InstanceRoot,$InstanceName,$Port)
[Console]::OutputEncoding=[Text.Encoding]::UTF8
[Threading.Thread]::Sleep(350)
[Console]::Write('{"outcome":"PREFLIGHT_READY"}')
'@|Set-Content -LiteralPath (Join-Path $fixture 'CreationChecks.ps1') -Encoding UTF8
$original=[IO.File]::ReadAllText($Source)
$results=New-Object Collections.Generic.List[object]
foreach($mode in @('StartAfterAssociation','ProcessDispose')){
    $namespace='Review'+$mode
    $body=$original.Replace('namespace NexusCreationV1 {',"namespace $namespace {")
    if($mode -eq 'StartAfterAssociation'){
        $needle='if(!owned.process.Start())'
        if(($body.Split(@($needle),[StringSplitOptions]::None)).Count -ne 2){throw 'start_seam_not_unique'}
        $body=$body.Replace($needle,'if(!ReviewStart(owned.process))')
        $method='private static bool ReviewStart(Process p){p.Start();throw new InvalidOperationException("synthetic_after_association");}'
    }else{
        $needle='if(process!=null)process.Dispose();'
        if(($body.Split(@($needle),[StringSplitOptions]::None)).Count -ne 2){throw 'dispose_seam_not_unique'}
        $body=$body.Replace($needle,'if(process!=null)ReviewDispose(process);')
        $method='private static void ReviewDispose(Process p){throw new InvalidOperationException("synthetic_dispose_failure");}'
    }
    $body=$body.Replace('public override string ToString()',"$method`n        public override string ToString()")
    [IO.File]::WriteAllText((Join-Path $Root ($mode+'.cs')),$body)
    Add-Type -TypeDefinition $body -ReferencedAssemblies System.Web.Extensions
    $type=("$namespace.Child" -as [type])
    if($mode -eq 'StartAfterAssociation'){
        $job=[ReviewStartAfterAssociation.Child]::Preflight([string]$fixture,[string]$Root,'nexus-owned-fixture',25431)
    }else{
        $job=[ReviewProcessDispose.Child]::Preflight([string]$fixture,[string]$Root,'nexus-owned-fixture',25431)
    }
    $process=$type.GetField('process',[Reflection.BindingFlags]'NonPublic,Instance').GetValue($job)
    if($process -isnot [Diagnostics.Process]){throw 'real_process_required'}
    $retained=($type.GetProperty('CustodyCount').GetValue($null,$null) -eq 1)
    $before=$job.Release()
    if($before){throw 'unfinished_or_uncertain_release_claimed'}
    $watch=[Diagnostics.Stopwatch]::StartNew()
    while(-not $process.HasExited -and $watch.ElapsedMilliseconds -lt 15000){Start-Sleep -Milliseconds 10}
    if(-not $process.HasExited){throw 'fixed_owned_child_not_exited'}
    if($mode -eq 'StartAfterAssociation'){
        $after=$job.Release()
        $terminal=$job.Terminal
        $pass=$retained -and $job.StartupUncertain -and -not $terminal -and -not $after -and
            $type.GetProperty('CustodyCount').GetValue($null,$null) -eq 1 -and $job.Outcome -ceq 'UNKNOWN'
        # No stream tasks were allocated after the thrown Start. Reviewer drains
        # this tiny fixed child's streams only AFTER its actual exit.
        [void]$process.StandardOutput.ReadToEnd();[void]$process.StandardError.ReadToEnd()
    }else{
        $watch.Restart()
        while(-not $job.Terminal -and $watch.ElapsedMilliseconds -lt 5000){Start-Sleep -Milliseconds 10}
        if(-not $job.Terminal){throw 'fixed_child_streams_not_terminal'}
        $job.Evaluate()
        $nominal=$job.Verified
        $after=$job.Release()
        $terminal=$job.Terminal
        $pass=$nominal -and $retained -and -not $after -and $job.StartupUncertain -and -not $terminal -and
            $type.GetProperty('CustodyCount').GetValue($null,$null) -eq 1
    }
    $results.Add([pscustomobject]@{case=$mode;pass=$pass;real_owned_process=$true;actual_exit_observed=$process.HasExited
        custody_retained_on_return=$retained;first_release_clean=$before;post_exit_release_clean=$after
        retained_unknown_custody=$job.StartupUncertain;terminal_claim_after_fault=$terminal
        allocation_or_start_retry=0;Docker_HTTP_token_browser_clipboard_calls=0})
    # Observer-only cleanup after the recorded actual terminal state. Native
    # registry deliberately still holds its uncertain objects until this private
    # test host exits; no product cleanup or absence claim is made.
    $process.Dispose()
    if(-not $pass){throw 'native_custody_fault_oracle_failed'}
}
[pscustomobject]@{outcome='PASS_SCOPED_EXPECTED_UNCERTAIN';cases=2;results=$results.ToArray()
    production_control_flow='Unchanged except exact Start/Dispose expression seams and isolated namespaces; actual Process objects and fixed child'
    remaining='Stream allocation/EOF faults and physical OS failures NOT_RUN'}|ConvertTo-Json -Depth 7
