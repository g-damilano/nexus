#requires -Version 5.1
# Independent replay driver. Original R2 body retained with counted fixture/pin bindings.
[CmdletBinding()]
param([string]$Root='G:\NexusQualification\compose-port-independent-native-v1-repaired-independent')
$ErrorActionPreference='Stop'
if($Root -cne 'G:\NexusQualification\compose-port-independent-native-v1-repaired-independent'){throw 'root_scope'}
if($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1){throw 'ps51_required'}
$env:TEMP=Join-Path $Root 'temp'; $env:TMP=$env:TEMP
$newHelper='2d3f172ea1c2f32b7a1cde24cde2c98e8647b4c6ec15f1295158e5dd1cd3c4ab'
$repo='G:\NexusQualification\integrate-ux-docker-v1'
$inputBundle='G:\NexusQualification\compose-port-native-v2\input-bundle'
$original='G:\NexusQualification\compose-port-independent-native-v1\R2-CONTROL.ps1'
if((Get-FileHash -LiteralPath $original).Hash.ToLowerInvariant() -cne
 'ed7a6df5d15364b486fdce1450eca2476df9435eda03c31c8d14a7651074d083'){throw 'original_r2_changed'}
$text=[IO.File]::ReadAllText($original)
$bindings=@(
 @('G:\NexusQualification\compose-port-native-v1\input-bundle',$inputBundle),
 @('93f7b09d927d4a4ca10a7cf8553feef61ba9667c5d417c35c2f50f3c14c38325',$newHelper)
)
foreach($binding in $bindings){
 if([regex]::Matches($text,[regex]::Escape($binding[0])).Count -ne 1){throw 'binding_count'}
 $text=$text.Replace($binding[0],$binding[1])
}
$encoding=New-Object Text.UTF8Encoding($false)
$adapted=Join-Path $Root 'adapted-r2-control.ps1'
if(Test-Path -LiteralPath $adapted){throw 'adapted_exists'}
[IO.File]::WriteAllText($adapted,$text,$encoding)
$facts=(& $adapted -Root $Root)|ConvertFrom-Json
function Check {param([bool]$Condition,[string]$Label) if(-not $Condition){throw $Label}}
Check (-not $facts.failure) 'r2_incomplete'
Check ($facts.preparation.outcome -ceq 'PREPARED' -and $facts.preparation.exit_code -eq 0) 'new_r2_prepared_oracle'
Check ($facts.raw_core_plan.outcome -ceq 'BLOCKED' -and $facts.raw_core_plan.code -ceq 'image_not_qualified') 'raw_core_gate_preserved'
Check ($facts.compose_policy_control.outcome -ceq 'PLAN_ONLY') 'compose_descriptor_control'
Check ($facts.output_exists -and -not $facts.source_changed) 'r2_source_unchanged'
Check ($facts.owned_reservation_stopped -and $facts.forbidden_commands.Count -eq 0) 'r2_guards'
Check ($facts.all_manifest_artifact_checksums_valid -and $facts.immutable_image_syntax_valid -and
 $facts.compose_manifest_image_binding -and $facts.label_image_binding) 'r2_bindings'
$source=Join-Path $Root 'r2-control-complete\source'
$output=Join-Path $Root 'r2-control-complete\output'
$oldCompose=Get-Content -LiteralPath (Join-Path $source 'compose.json') -Raw|ConvertFrom-Json
$newCompose=Get-Content -LiteralPath (Join-Path $output 'compose.json') -Raw|ConvertFrom-Json
$oldManifest=Get-Content -LiteralPath (Join-Path $source 'candidate.json') -Raw|ConvertFrom-Json
$newManifest=Get-Content -LiteralPath (Join-Path $output 'candidate.json') -Raw|ConvertFrom-Json
Check ($newManifest.image_id -ceq ('sha256:'+('a'*64)) -and
 $newCompose.services.management.image -ceq $newManifest.image_id -and
 $newCompose.services.management.labels.'nexus.bundle.image' -ceq $newManifest.image_id) 'actual_image_preserved'
Check ($newManifest.port -eq $facts.selected_port -and
 $newCompose.services.management.command[2] -ceq [string]$facts.selected_port -and
 $newCompose.services.management.ports[0].published -ceq [string]$facts.selected_port) 'three_port_bindings'
Check ($newManifest.files.'compose.json' -ceq (Get-FileHash -LiteralPath (Join-Path $output 'compose.json')).Hash.ToLowerInvariant()) 'compose_digest'
Check ($newManifest.derivation.parent_manifest_sha256 -ceq (Get-FileHash -LiteralPath (Join-Path $source 'candidate.json')).Hash.ToLowerInvariant() -and
 $newManifest.derivation.parent_compose_sha256 -ceq (Get-FileHash -LiteralPath (Join-Path $source 'compose.json')).Hash.ToLowerInvariant() -and
 $newManifest.derivation.previous_port -eq $oldManifest.port -and
 $newManifest.derivation.purpose -ceq 'nexus-explicit-compose-port-v1') 'provenance'
$newCompose.services.management.command[2]=[string]$oldManifest.port
$newCompose.services.management.ports[0].published=[string]$oldManifest.port
Check (($newCompose|ConvertTo-Json -Depth 60 -Compress) -ceq ($oldCompose|ConvertTo-Json -Depth 60 -Compress)) 'all_other_compose_fields'
$newManifest.port=$oldManifest.port
$newManifest.files.'compose.json'=$oldManifest.files.'compose.json'
$newManifest.PSObject.Properties.Remove('derivation')
Check (($newManifest|ConvertTo-Json -Depth 60 -Compress) -ceq ($oldManifest|ConvertTo-Json -Depth 60 -Compress)) 'all_other_manifest_fields'
foreach($name in @('README.txt','Prepare-NexusComposePortCandidate.ps1','Start-NexusComposeCandidate.ps1','Start-NexusManagementCandidate.ps1')){
 Check ((Get-FileHash -LiteralPath (Join-Path $source $name)).Hash -ceq (Get-FileHash -LiteralPath (Join-Path $output $name)).Hash) 'copied_bytes'
}
function FullTree {
 return ((Get-ChildItem -LiteralPath $source -Recurse -Force|Sort-Object FullName|ForEach-Object{
  if($_.PSIsContainer){'directory|'+$_.FullName.Substring($source.Length)}
  else{'file|'+$_.FullName.Substring($source.Length)+'|'+(Get-FileHash -LiteralPath $_.FullName).Hash}
 }) -join "`n")
}
$treeBefore=FullTree
. (Join-Path $source 'Prepare-NexusComposePortCandidate.ps1')
$sourceSpace=New-NexusComposePortCandidate ($source+' ') $facts.selected_port (Join-Path $Root 'source-space-out')
$device=New-NexusComposePortCandidate $source $facts.selected_port (Join-Path $Root 'CON.txt')
Check ($sourceSpace.outcome -ceq 'BLOCKED' -and $sourceSpace.code -ceq 'port_path_rejected' -and
 -not(Test-Path -LiteralPath (Join-Path $Root 'source-space-out'))) 'heldout_source_space'
Check ($device.outcome -ceq 'BLOCKED' -and $device.code -ceq 'port_path_rejected' -and
 -not(Test-Path -LiteralPath (Join-Path $Root 'CON.txt'))) 'heldout_device_extension'
Check ((FullTree) -ceq $treeBefore) 'heldout_tree_unchanged'
[IO.File]::WriteAllText((Join-Path $Root 'heldout-before-tree.txt'),$treeBefore,$encoding)
[IO.File]::WriteAllText((Join-Path $Root 'heldout-after-tree.txt'),(FullTree),$encoding)
$custody=Get-Content -LiteralPath (Join-Path $repo 'docs\web-control-centre\evidence\compose-port-v1\repaired-custody.json') -Raw|ConvertFrom-Json
$sourceHashes=[ordered]@{}
foreach($property in $custody.source_files.PSObject.Properties){
 $hash=(Get-FileHash -LiteralPath (Join-Path $repo $property.Name)).Hash.ToLowerInvariant()
 Check ($hash -ceq $property.Value) ('custody_source_'+$property.Name)
 $sourceHashes[$property.Name]=$hash
}
$inputHashes=[ordered]@{}
foreach($property in $custody.actual_input_bundle.PSObject.Properties){
 $hash=(Get-FileHash -LiteralPath (Join-Path $inputBundle $property.Name)).Hash.ToLowerInvariant()
 Check ($hash -ceq $property.Value) ('custody_input_'+$property.Name)
 $inputHashes[$property.Name]=$hash
}
$evidenceHashes=[ordered]@{}
foreach($property in $custody.outputs.PSObject.Properties){
 $item=Get-Item -LiteralPath (Join-Path $repo ('docs\web-control-centre\evidence\compose-port-v1\'+$property.Name))
 $hash=(Get-FileHash -LiteralPath $item.FullName).Hash.ToLowerInvariant()
 Check ($hash -ceq $property.Value.sha256 -and $item.Length -eq $property.Value.bytes) ('custody_evidence_'+$property.Name)
 $evidenceHashes[$property.Name]=$hash
}
$public=[ordered]@{status='PASS_SCOPED';helper_sha256=$newHelper
 original_r2_sha256='ed7a6df5d15364b486fdce1450eca2476df9435eda03c31c8d14a7651074d083'
 bindings='exactly one input-bundle replacement and one candidate helper-pin replacement; Root parameter relocation'
 original_scope_bug_harness_rerun=$false
 new_oracle='PREPARED, actual image preserved, original tree unchanged, raw core still rejects outside image'
 r2_prepared=$true;actual_image_preserved=$true;source_unchanged=$true;raw_core_image_gate_preserved=$true
 protected_compose_and_manifest_fields_exact=$true;copied_script_and_readme_bytes_exact=$true
 heldout_source_trailing_space=$sourceSpace;heldout_reserved_device_extension=$device
 heldout_source_tree_unchanged=$true;owned_reservation_stopped=$facts.owned_reservation_stopped
 forbidden_commands=@($facts.forbidden_commands)
 source_hashes=$sourceHashes;input_bundle_hashes=$inputHashes;evidence_hashes=$evidenceHashes
 parent_custody_sha256=(Get-FileHash -LiteralPath (Join-Path $repo 'docs\web-control-centre\evidence\compose-port-v1\repaired-custody.json')).Hash.ToLowerInvariant()
 driver_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()
 adapted_r2_sha256=(Get-FileHash -LiteralPath $adapted).Hash.ToLowerInvariant()
 powershell=$PSVersionTable.PSVersion.ToString();clr=[Environment]::Version.ToString()
 scope='Independent targeted preparation only; parent full native/generator/CLI results producer-attributed, not rerun; no OS-wide proof'}
[IO.File]::WriteAllText((Join-Path $Root 'independent-results-and-custody.json'),(($public|ConvertTo-Json -Depth 60)+"`n"),$encoding)
$public|ConvertTo-Json -Depth 60
