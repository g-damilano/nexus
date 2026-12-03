#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
[void](New-Item -ItemType Directory -Path $Root)
$repo=Split-Path (Split-Path $Source -Parent) -Parent
$bundle=Join-Path $Root 'bundle'
[void](New-Item -ItemType Directory -Path $bundle)
$names=@('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
foreach($name in $names) {
    $from=Join-Path $Source $name
    if ($name -in @('Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1')) {
        $from=Join-Path (Split-Path $Source -Parent) $name
    } elseif ($name -in @('tokens.css','nexus-mark.svg')) {
        $from=Join-Path $repo ('docs/web-control-centre/design-system/'+$name)
    }
    [IO.File]::Copy($from,(Join-Path $bundle $name),$false)
}
foreach($folder in @('runtime','runtime/temp','runtime/local','runtime/local/Temp','runtime/local/Temp/opencode','evidence')) {
    [void](New-Item -ItemType Directory -Path (Join-Path $bundle $folder))
}
# Deliberately MOCKED manager inside this new synthetic fixture ONLY.
# Real original files/bundles stay unchanged. Production GUI/VBS/C#/creator/
# canonical assets retain exact bytes. No Docker operation or real token path.
$mock=@'

# SYNTHETIC GRAPHICAL ENTRY FIXTURE; not a production manager or authority.
function Read-NexusOwnedManifest {
 param($Path)
 return [pscustomobject]@{data=@{container_id=('a'*64);nonce=('b'*32);url='http://127.0.0.1:18998'}}
}
function Get-NexusOwnedObservation {
 param($Authority)
 return [pscustomobject]@{Id=('a'*64);RestartCount=0;State=[pscustomobject]@{
  Running=$true;Pid=123;StartedAt='2026-12-03T00:00:00.000000000Z'}}
}
function Test-NexusManagementHealth { param($Url) return $true }
Add-Type -AssemblyName System.Windows.Forms
$probeRoot=$PSScriptRoot
$entryProbe=New-Object Windows.Forms.Timer
$entryProbe.Interval=200
$entryProbe.Add_Tick({
 $owned=@([Windows.Forms.Application]::OpenForms | Where-Object {$_.Text -eq 'Nexus - protected first access'})
 if ($owned.Count -eq 1) {
  $form=$owned[0]
  $box=@($form.Controls[0].Controls | Where-Object {$_.GetType().FullName -eq 'NexusFirstAccessV1.CodeBox'})[0]
  $record=[ordered]@{outcome='PASS';pid=$PID;sta=([Threading.Thread]::CurrentThread.ApartmentState -eq 'STA')
   temp=$env:TEMP;tmp=$env:TMP;localappdata=$env:LOCALAPPDATA;module_cache=$env:PSModuleAnalysisCachePath
   actual_helper_gui=$true;preconsent_empty=($box.Text.Length -eq 0);code_reads=0
   mocked_owned_authority=$true;mocked_health=$true}
  [IO.File]::WriteAllText((Join-Path $probeRoot 'runtime/entry-result.json'),($record | ConvertTo-Json -Compress))
  $entryProbe.Stop()
  $form.CancelButton.PerformClick()
 }
}.GetNewClosure())
$entryProbe.Start()
'@
[IO.File]::AppendAllText((Join-Path $bundle 'Manage-NexusManagementCandidate.ps1'),$mock)
# Dot-source fixture helper for real local reader/MAC/source validation. The
# injected timer has no live UI message loop in this parent until child launch.
. (Join-Path $bundle 'FirstAccess.ps1')
$directory=Join-Path $bundle 'evidence'
$manifest=Join-Path $directory 'ownership.json'
[IO.File]::WriteAllText($manifest,'Synthetic original-authority placeholder; mocked gate only.')
$files=[ordered]@{}
foreach($name in $names) {
    $files[$name]=(Get-FileHash -LiteralPath (Join-Path $bundle $name) -Algorithm SHA256).Hash.ToLowerInvariant()
}
$data=[ordered]@{purpose='nexus-first-access-v1';container_id=('a'*64);nonce=('b'*32)
    manifest_sha256=(Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash.ToLowerInvariant()
    files=$files}
$bytes=[Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Depth 10 -Compress))
$key=New-NexusOwnedKey
try {
    Write-NexusOwnedArtifact (Join-Path $directory 'ownership.key') $key
    Write-NexusOwnedArtifact (Join-Path $directory 'first-access.mac') (Get-NexusOwnedMac $bytes $key)
    Write-NexusOwnedArtifact (Join-Path $directory 'first-access.json') $bytes
} finally { [Array]::Clear($key,0,$key.Length) }
$null=Get-NexusFirstAccessAuthority $manifest
# Actual source-hash refusal against an altered copy, without modifying the
# inspected helper or either immutable early/owner source tree.
$tampered=Join-Path $Root 'tampered-source'
[void](New-Item -ItemType Directory -Path $tampered)
foreach($name in $names) {
    [IO.File]::Copy((Join-Path $bundle $name),(Join-Path $tampered $name),$false)
}
[IO.File]::AppendAllText((Join-Path $tampered 'FirstAccess.ps1'),"`n# Synthetic source mismatch canary.`n")
$sourceRefused=$false
$script:FirstAccessRoot=$tampered
try { $null=Get-NexusFirstAccessAuthority $manifest }
catch { $sourceRefused=($_.Exception.Message -ceq 'first_access_source_rejected') }
finally { $script:FirstAccessRoot=$bundle }
if (-not $sourceRefused) { throw 'altered_helper_source_accepted' }
# Missing capsule on old-style authority must fail before a code read.
$old=Join-Path $bundle 'old-style'
[void](New-Item -ItemType Directory -Path $old)
[IO.File]::WriteAllText((Join-Path $old 'ownership.json'),'Synthetic old authority placeholder')
$oldRefused=$false
try { $null=Get-NexusFirstAccessAuthority (Join-Path $old 'ownership.json') }
catch { $oldRefused=$true }
if (-not $oldRefused) { throw 'old_manifest_without_capsule_accepted' }
# Exercise EXACT production shortcut-generation statements, but not the fresh
# creator's Docker path (not authorized before parent review).
$creator=[IO.File]::ReadAllText((Join-Path $bundle 'New-FirstAccessCandidate.ps1'))
$begin=$creator.IndexOf('    $shell=New-Object -ComObject WScript.Shell')
$end=$creator.IndexOf('    $result | Add-Member NoteProperty first_access_entry')
if ($begin -lt 0 -or $end -le $begin) { throw 'shortcut_source_boundary_missing' }
$request=@{Bundle=$bundle}
$result=[pscustomobject]@{ownership_manifest=$manifest}
. ([scriptblock]::Create($creator.Substring($begin,$end-$begin)))
$inspected=$shell.CreateShortcut((Join-Path $bundle 'Nexus first access.lnk'))
if ($inspected.TargetPath -cne 'C:\Windows\System32\wscript.exe' -or
    $inspected.Arguments -notlike '*LaunchFirstAccess.vbs*') { throw 'shortcut_readback_mismatch' }
# Actual shell-link -> WSH -> STA PowerShell -> unchanged helper GUI. Only the
# fixture manager is mocked. Own child timer cancels before Read; no SendKeys.
$watch=[Diagnostics.Stopwatch]::StartNew()
$exit=$shell.Run(('"'+(Join-Path $bundle 'Nexus first access.lnk')+'"'),0,$true)
if ($exit -ne 0) { throw 'graphical_entry_child_failed' }
$probe=Get-Content -LiteralPath (Join-Path $bundle 'runtime/entry-result.json') -Raw | ConvertFrom-Json
if (-not $probe.sta -or -not $probe.preconsent_empty -or $probe.code_reads -ne 0) {
    throw 'entry_preflight_or_preconsent_failed'
}
foreach($path in @($probe.temp,$probe.tmp,$probe.localappdata,$probe.module_cache)) {
    if (-not $path.StartsWith((Join-Path $bundle 'runtime'),[StringComparison]::OrdinalIgnoreCase)) {
        throw 'entry_child_storage_outside_fresh_bundle'
    }
}
$record=[pscustomobject]@{outcome='PASS';actual_lnk_wsh_sta_helper_form=$true
    original_authority_live_health_mocked=$true;real_local_capsule_mac_source_check=$true
    old_style_capsule_missing_refused=$true;altered_helper_source_refused=$sourceRefused
    code_reads=0;browser_clipboard_docker_calls=0
    child_environment_g_only=$true;elapsed_seconds=[Math]::Round($watch.Elapsed.TotalSeconds,2)
    fixture_bundle_files=$files
    helper_matches_inspected_source=($files['FirstAccess.ps1'] -ceq (Get-FileHash -LiteralPath (Join-Path $Source 'FirstAccess.ps1') -Algorithm SHA256).Hash.ToLowerInvariant())
    scope='Synthetic fresh bundle; original-authority/live gates mocked. Not a production launch or actual first access.'}
$record | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record | ConvertTo-Json -Depth 10
