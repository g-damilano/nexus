#requires -Version 5.1
# Synthetic only. No socket/Docker/token/browser/clipboard path is permitted.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_g_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. (Join-Path $Bundle 'CreationLibrary.ps1')
Add-Type -Path (Join-Path $Bundle 'CreationNative.cs') -ReferencedAssemblies System.Web.Extensions
$records=New-Object Collections.Generic.List[object]
function Check-Broader {param($Condition,$Code) if(-not $Condition){throw $Code}}
function Wait-Broader {param($Job)
    $watch=[Diagnostics.Stopwatch]::StartNew()
    while(-not $Job.Terminal -and $watch.ElapsedMilliseconds -lt 15000){Start-Sleep -Milliseconds 10}
    Check-Broader $Job.Terminal 'fixture_terminal_unproved'
}
# Manifest variations are isolated copies. Never execute their payload.
foreach($mode in @('missing_file','corrupt_file','unknown_manifest_file','missing_manifest_file','corrupt_manifest','reparse_payload')){
    $dir=Join-Path $Root $mode;[void](New-Item -ItemType Directory -Path $dir)
    foreach($file in Get-ChildItem -LiteralPath $Bundle -File){Copy-Item -LiteralPath $file.FullName -Destination $dir}
    $file=Join-Path $dir 'CreationNative.cs'
    $manifest=Join-Path $dir 'source-manifest.json'
    switch($mode){
        'missing_file' {Remove-Item -LiteralPath $file}
        'corrupt_file' {[IO.File]::AppendAllText($file,'// altered')}
        'unknown_manifest_file' {
            $m=Get-Content -LiteralPath $manifest -Raw|ConvertFrom-Json
            $m.files|Add-Member NoteProperty unknown.ps1 $m.files.'CreationNative.cs'
            $m|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $manifest
        }
        'missing_manifest_file' {
            $m=Get-Content -LiteralPath $manifest -Raw|ConvertFrom-Json
            $m.files.PSObject.Properties.Remove('CreationNative.cs')
            $m|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $manifest
        }
        'corrupt_manifest' {[IO.File]::WriteAllText($manifest,'not json')}
        'reparse_payload' {
            # Own directory junction, targeting only this new fixture root.
            # No administrator/symlink privilege or operator path is required.
            Remove-Item -LiteralPath $file
            [void](New-Item -ItemType Junction -Path $file -Target $Bundle)
        }
    }
    $rejected=$false
    try{[void](Test-CreationBundle $dir)}catch{$rejected=$true}
    Check-Broader $rejected 'manifest_negative_accepted'
    $records.Add(@{case=$mode;pass=$true;payload_executed=$false})
}
# Fresh parent and reparse ancestor; neither touches an operator path.
$target=Join-Path $Root 'own parent';[void](New-Item -ItemType Directory -Path $target)
$junction=Join-Path $Root 'own junction';[void](New-Item -ItemType Junction -Path $junction -Target $target)
foreach($row in @(@('Good',(Join-Path $Root 'absent parent\child'),'25432'),
    @('Good',(Join-Path $junction 'child'),'25432'),
    @('Good',(Join-Path $Root 'CON'),'25432'),
    @('Good',(Join-Path $Root 'trailing.'),'25432'),
    @('Quote"label',(Join-Path $Root 'fresh'),'25432'),
    @('Good',(Join-Path $Root 'quote"folder'),'25432'))){
    $rejected=$false
    try{[void](Get-CreationInput $row[0] $row[1] $row[2])}catch{$rejected=$true}
    Check-Broader $rejected 'input_negative_accepted'
}
$records.Add(@{case='six_additional_input_negatives';pass=$true})
# Source check repeated after a once-valid read; not an atomic execution lock.
$race=Join-Path $Root 'source repeat';[void](New-Item -ItemType Directory -Path $race)
foreach($file in Get-ChildItem -LiteralPath $Bundle -File){Copy-Item -LiteralPath $file.FullName -Destination $race}
[void](Test-CreationBundle $race)
[IO.File]::AppendAllText((Join-Path $race 'CreationChecks.ps1'),'# changed after first check')
$rejected=$false
try{[void](Test-CreationBundle $race)}catch{$rejected=$true}
Check-Broader $rejected 'repeated_source_check_failed'
$records.Add(@{case='repeat_source_check';pass=$true;atomic_execution_lock=$false})
# Original native type: distinct result negatives (overflow inherited from
# exact early cohort, not replayed). Only fixed tiny own scripts are launched.
$fixture=Join-Path $Root 'result fixture';[void](New-Item -ItemType Directory -Path $fixture)
@'
param($Stage,$InstanceRoot,$InstanceName,$Port)
if($InstanceName -eq 'nexus-nonzero'){[Console]::Write('{"outcome":"PREFLIGHT_READY"}');exit 1}
if($InstanceName -eq 'nexus-stderr'){[Console]::Error.Write('PRIVATE_SYNTHETIC_ERROR_NOT_FOR_UI');[Console]::Write('{"outcome":"PREFLIGHT_READY"}');exit 0}
if($InstanceName -eq 'nexus-shrunk'){[Console]::Write('{}');exit 0}
[Console]::Write('invalid-json')
'@|Set-Content -LiteralPath (Join-Path $fixture 'CreationChecks.ps1')
foreach($mode in @('nonzero','stderr','shrunk','invalid')){
    $job=[NexusCreationV1.Child]::Preflight($fixture,$Root,("nexus-"+$mode),25432)
    Wait-Broader $job;$job.Evaluate()
    Check-Broader ($job.Outcome -ceq 'UNKNOWN' -and -not $job.Verified) 'result_negative_accepted'
    Check-Broader ($job.Release()) 'result_negative_release_unproved'
    $records.Add(@{case=("native_result_"+$mode);pass=$true;fixed_outcome='UNKNOWN';retry_or_handoff=0})
}
# Native fault variants are exact source with one named expression seam plus
# isolated namespace. They never replace Terminal/Release/oracles.
$original=[IO.File]::ReadAllText((Join-Path $Bundle 'CreationNative.cs'))
$specs=@(
    @('Allocation','owned.process=new Process();','owned.process=Fault.Allocate();',
        'internal static Process Allocate(){throw new InvalidOperationException();}',$true),
    @('Property','owned.startAttempted=true;','Fault.Property(owned.process);owned.startAttempted=true;',
        'internal static void Property(Process p){p.StartInfo=new ProcessStartInfo();throw new InvalidOperationException();}',$true),
    @('Schedule','owned.output=Task.Run(()=>Drain(owned.process.StandardOutput.BaseStream));',
        'owned.output=Fault.Schedule(()=>Drain(owned.process.StandardOutput.BaseStream));',
        'internal static Task<Capture> Schedule(Func<Capture> f){throw new InvalidOperationException();}',$false),
    @('StreamAccess','owned.process.StandardOutput.BaseStream','Fault.Output(owned.process)',
        'internal static Stream Output(Process p){Stream s=p.StandardOutput.BaseStream;throw new IOException();}',$false),
    @('MissingEof','return new Capture{Bytes=memory.ToArray(),Eof=true,Overflow=overflow};',
        'return Fault.NoEof(memory.ToArray(),overflow);',
        'internal static Capture NoEof(byte[] bytes,bool overflow){return new Capture{Bytes=bytes,Eof=false,Overflow=overflow};}',$false),
    @('DrainRead','stream.Read(buffer,0,buffer.Length)','Fault.Read(stream,buffer)',
        'internal static int Read(Stream s,byte[] b){int n=s.Read(b,0,b.Length);if(n==0)throw new IOException();return n;}',$false)
)
$generated=Join-Path $Root 'native variants';[void](New-Item -ItemType Directory -Path $generated)
$nativeFixture=Join-Path $Root 'tiny bounded child';[void](New-Item -ItemType Directory -Path $nativeFixture)
@'
param($Stage,$InstanceRoot,$InstanceName,$Port)
Start-Sleep -Milliseconds 200
[Console]::Write('{"outcome":"PREFLIGHT_READY"}')
'@|Set-Content -LiteralPath (Join-Path $nativeFixture 'CreationChecks.ps1')
foreach($spec in $specs){
    $name=$spec[0];$ns='NexusCreationFault'+$name
    Check-Broader (($original.Split(@($spec[1]),[StringSplitOptions]::None)).Count -eq 2) 'fault_seam_not_unique'
    $code=$original.Replace('namespace NexusCreationV1 {',("namespace "+$ns+" {")).Replace($spec[1],$spec[2])
    $code+="`nnamespace $ns {internal static class Fault {$($spec[3])}}"
    $source=Join-Path $generated ($name+'.cs')
    [IO.File]::WriteAllText($source,$code,[Text.UTF8Encoding]::new($false))
}
# All generated unexecuted sources recorded before ANY fault compile/execute.
$identities=@{}
Get-ChildItem -LiteralPath $generated -File|ForEach-Object {$identities[$_.Name]=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}
$identities|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'native-variants-before.json')
foreach($spec in $specs){
    $name=$spec[0];$ns='NexusCreationFault'+$name
    Add-Type -Path (Join-Path $generated ($name+'.cs')) -ReferencedAssemblies System.Web.Extensions
    $type=($ns+'.Child') -as [type]
    # Strong primitive arguments, not PSObject reflection conversion.
    $method=$type.GetMethod('Preflight')
    $job=$method.Invoke($null,[object[]]@([string]$nativeFixture,[string]$Root,[string]'nexus-fixture',[int]25432))
    if($spec[4]){
        Check-Broader ($job.Terminal -and $job.Outcome -ceq 'UNKNOWN' -and $job.Release()) 'prestart_fault_not_safe'
        $records.Add(@{case=$name;pass=$true;real_child_started=$false;known_prestart_absence=$true})
    }else{
        $process=$type.GetField('process',[Reflection.BindingFlags]'Instance,NonPublic').GetValue($job)
        Check-Broader ($null -ne $process -and $process.Id -gt 0) 'real_fault_child_missing'
        $first=$job.Release()
        Check-Broader (-not $first -and -not $job.Terminal) 'fault_cleanup_false_success'
        Check-Broader ($process.WaitForExit(15000)) 'bounded_fault_child_not_exited'
        # Let the REAL pipe tasks finish/fault; no observer process Kill.
        Start-Sleep -Milliseconds 100
        Check-Broader (-not $job.Release() -and -not $job.Terminal) 'postexit_uncertainty_lost'
        Check-Broader ($type.GetProperty('CustodyCount').GetValue($null,$null) -eq 1) 'registry_reference_lost'
        # TEST cleanup is distinct from product Release: only exited tiny
        # fixture pipe(s) without a task owner may be drained by this observer.
        foreach($pair in @(@('output','StandardOutput'),@('error','StandardError'))){
            $task=$type.GetField($pair[0],[Reflection.BindingFlags]'Instance,NonPublic').GetValue($job)
            if($null -eq $task){[void]$process.($pair[1]).ReadToEnd()}
        }
        $process.Dispose()
        $records.Add(@{case=$name;pass=$true;real_child_started=$true;actual_exit_observed=$true
            product_terminal_after_fault=$false;product_clean_release=$false;registry_retained=$true
            allocation_start_retry=0;test_observer_cleanup_only_after_exit=$true})
    }
}
foreach($entry in $identities.GetEnumerator()){
    Check-Broader ((Get-FileHash -LiteralPath (Join-Path $generated $entry.Key)).Hash.ToLowerInvariant() -ceq $entry.Value) 'variant_source_changed'
}
$record=@{outcome='PASS_SCOPED_PURE_NATIVE';results=$records.ToArray();native_fault_variants=$identities
    inherited_not_replayed='Early4 groups and independent StartAfterAssociation/ProcessDispose on exact eabd'
    actual_docker_HTTP_port_token_browser_clipboard_calls=0;production_source_changed=$false
    real_nonsecret_fixture_processes=8;synthetic_unexited_processes_at_end=0
    remaining='Production preflight mocks and real desktop GUI branch recorded separately'}
$record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json -Depth 10
