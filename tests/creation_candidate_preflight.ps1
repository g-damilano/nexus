#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_g_test_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
Add-Type -Path (Join-Path $Bundle 'CreationNative.cs') -ReferencedAssemblies System.Web.Extensions
$original=[IO.File]::ReadAllText((Join-Path $Bundle 'CreationChecks.ps1'))
if(-not $original.Contains(".DriveFormat -ceq 'NTFS'")){throw 'ntfs_gate_missing'}
$bufferAt=$original.IndexOf('$script:NexusEventBuffer=')
if($bufferAt -lt 0 -or $bufferAt -gt $original.IndexOf("if("+'$creationRequest.Stage'+" -ceq 'PREFLIGHT')")){throw 'cold_verifier_buffer_missing'}
$marker=". (Join-Path `$PSScriptRoot 'Manage-NexusManagementCandidate.ps1')"
if(($original.Split(@($marker),[StringSplitOptions]::None)).Count -ne 2){throw 'preflight_seam_not_unique'}
$mocks=@'
function Test-NexusCandidateStorage {
 param($Directory,$RequireFreeSpace=$true)
 $script:Facts.storage_checks++
 if($script:MockMode -eq 'storage'){throw 'synthetic_storage_blocked'}
}
function Test-Path {
 [CmdletBinding()]param([string]$LiteralPath,[string]$Path,[string]$PathType)
 if($LiteralPath -ceq 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'){
  return $script:MockMode -ne 'dependency'
 }
 return Microsoft.PowerShell.Management\Test-Path @PSBoundParameters
}
function Invoke-NexusDocker {
 param([string[]]$Arguments)
 $script:Facts.denied_calls++
 throw 'unexpected_docker_call_denied'
}
function Invoke-NexusCheckedDocker {
 param([string[]]$Arguments)
 $script:Facts.mock_checked_queries++
 switch -CaseSensitive ($Arguments[0]){
  'context' {
   if($script:MockMode -eq 'context'){return '"tcp://not-local.invalid"'}
   return '"npipe:////./pipe/synthetic-only"'
  }
  'version' {return '{"Os":"linux","Arch":"amd64"}'}
   'image' {
    $script:Facts.image_seen=$Arguments[2]
    return (@{Id=$Arguments[2];Os='linux';Architecture='amd64';Config=@{User='10001:10001';Entrypoint=@('nexus-management');WorkingDir='/var/lib/nexus'}}|ConvertTo-Json -Compress)
   }
  default {$script:Facts.denied_calls++;throw 'unexpected_mock_query'}
 }
}
function Get-NexusDockerObject {
 param($Kind,$Name)
 if($Kind -notin @('container','volume','network') -or $Name -notmatch '^nexus-[0-9a-f]{32}-(management|state|network)$'){
  $script:Facts.denied_calls++;throw 'unexpected_mock_inspection'
 }
 $script:Facts.mock_name_inspections++
 if($script:MockMode -eq 'existing'){return [pscustomobject]@{Name=$Name}}
 return $null
}
function Test-NexusLoopbackPort {
 param($Port)
 if($Port -ne 25433){$script:Facts.denied_calls++;throw 'unexpected_mock_port'}
 $script:Facts.mock_port_checks++
 if($script:MockMode -eq 'occupied'){throw 'synthetic_port_occupied'}
}
'@
$records=New-Object Collections.Generic.List[object]
foreach($mode in @('nominal','dependency','storage','context','existing','occupied','current95','invalid_subnet')){
    $fixture=Join-Path $Root $mode;[void](New-Item -ItemType Directory -Path $fixture)
    $factsPath=Join-Path $fixture 'facts.json'
    $body=$original.Replace($marker,($marker+"`n"+$mocks))
    # Only test-local root substitution: original bundle checks still verify
    # original Git bytes, never this generated test wrapper.
    $body=$body.Replace('$PSScriptRoot',("'"+$Bundle.Replace("'","''")+"'"))
    $wrapper=@'
param($Stage,$InstanceRoot,$InstanceName,$Port,$ImageId,$NetworkSubnet='')
$ErrorActionPreference='Stop'
$script:MockMode='MODE'
$script:Facts=[ordered]@{storage_checks=0;mock_checked_queries=0;mock_name_inspections=0;mock_port_checks=0;denied_calls=0;actual_state_calls=0;actual_socket_calls=0}
$body=[IO.File]::ReadAllText((Join-Path $PSScriptRoot 'body.ps1'))
try {& ([scriptblock]::Create($body)) -Stage $Stage -InstanceRoot $InstanceRoot -InstanceName $InstanceName -Port $Port -ImageId $ImageId -NetworkSubnet $NetworkSubnet}
finally {$script:Facts|ConvertTo-Json -Compress|Set-Content -LiteralPath (Join-Path $PSScriptRoot 'facts.json')}
'@
    [IO.File]::WriteAllText((Join-Path $fixture 'body.ps1'),$body,[Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText((Join-Path $fixture 'CreationChecks.ps1'),$wrapper.Replace("'MODE'",("'"+$mode+"'")),[Text.UTF8Encoding]::new($false))
}
# Freeze generated bodies/wrappers BEFORE their first execution.
$hashes=@{}
Get-ChildItem -LiteralPath $Root -Filter '*.ps1' -File -Recurse|ForEach-Object {
    $hashes[$_.FullName.Substring($Root.Length+1)]=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()
}
$hashes|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $Root 'generated-before.json')
foreach($mode in @('nominal','dependency','storage','context','existing','occupied','current95','invalid_subnet')){
    $fixture=Join-Path $Root $mode
    if($mode -in @('current95','invalid_subnet')){
        $subnet=if($mode -eq 'current95'){'10.254.253.80/28'}else{'8.8.8.0/28'}
        $job=[NexusCreationV1.Child]::Preflight($fixture,(Join-Path $Root ('fresh-'+$mode)),('nexus-'+('a'*32)),25433,
            'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14',$subnet)
    }else{
        $job=[NexusCreationV1.Child]::Preflight($fixture,(Join-Path $Root ('fresh-'+$mode)),('nexus-'+('a'*32)),25433)
    }
    $watch=[Diagnostics.Stopwatch]::StartNew()
    while(-not $job.Terminal -and $watch.ElapsedMilliseconds -lt 15000){Start-Sleep -Milliseconds 10}
    if(-not $job.Terminal){throw 'preflight_fixture_not_terminal'}
    $job.Evaluate()
    $expected=if($mode -in @('nominal','current95')){'PREFLIGHT_READY'}else{'UNKNOWN'}
    if($job.Outcome -cne $expected -or -not $job.Release()){throw 'preflight_mock_oracle_failed'}
    $facts=Get-Content -LiteralPath (Join-Path $fixture 'facts.json') -Raw|ConvertFrom-Json
    if($facts.denied_calls -ne 0 -or $facts.actual_state_calls -ne 0 -or $facts.actual_socket_calls -ne 0){throw 'unexpected_preflight_call'}
    if($mode -eq 'nominal' -and ($facts.mock_checked_queries -ne 3 -or $facts.mock_name_inspections -ne 3 -or $facts.mock_port_checks -ne 1)){
        throw 'nominal_query_population_wrong'
    }
    if($mode -eq 'dependency' -and $facts.storage_checks -ne 0){throw 'dependency_not_blocking'}
    if($mode -eq 'current95' -and $facts.image_seen -cne 'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'){throw 'selected_image_lost'}
    if($mode -eq 'invalid_subnet' -and ($facts.storage_checks -ne 0 -or $facts.mock_checked_queries -ne 0)){throw 'invalid_subnet_reached_prerequisites'}
    $records.Add(@{case=$mode;pass=$true;fixed_outcome=$expected;facts=$facts})
}
foreach($entry in $hashes.GetEnumerator()){
    if((Get-FileHash -LiteralPath (Join-Path $Root $entry.Key)).Hash.ToLowerInvariant() -cne $entry.Value){throw 'preflight_source_changed'}
}
@{outcome='PASS_SCOPED_MOCKED_PREFLIGHT';results=$records.ToArray();generated_source_sha256=$hashes
    actual_Docker_HTTP_port_binding_token_browser_clipboard=0
    scope='Original CreationChecks preflight control flow plus test-local root and dependency/storage/query/name/port seams; no real prerequisite qualification'
}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
