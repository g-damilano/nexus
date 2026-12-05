#requires -Version 5.1
# Pure image/request plus real MAC/schema checks with synthetic metadata/host/IO.
param([string]$Creator,[string]$Core,[string]$Manager,[string]$Helper,[string]$Root)
$ErrorActionPreference='Stop'
$Creator=[IO.Path]::GetFullPath($Creator);$Core=[IO.Path]::GetFullPath($Core)
$Manager=[IO.Path]::GetFullPath($Manager);$Helper=[IO.Path]::GetFullPath($Helper)
[void](New-Item -ItemType Directory -Path $Root -ErrorAction Stop)
function Tree {
    param($Path)
    $tokens=$null;$errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'parse_failed'}
    return $ast
}
function Definition {
    param($Path,$Name)
    $nodes=@((Tree $Path).FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $Name},$true))
    if($nodes.Count -ne 1){throw 'definition_not_unique'}
    [scriptblock]::Create($nodes[0].Extent.Text)
}
foreach($n in @('Assert-NexusCandidate','Get-NexusLaunchPlan')){. (Definition $Core $n)}
. (Definition $Creator 'Get-NexusFirstAccessPlan')
foreach($n in @('Get-NexusOwnedMac','Get-NexusOwnedDigest','New-NexusOwnedKey','Assert-NexusOwnedArtifact',
    'Assert-NexusOwnedData','Read-NexusOwnedManifest','Invoke-NexusOwnedEntry')){. (Definition $Manager $n)}
. (Definition $Helper 'Get-NexusFirstAccessAuthority')
$results=New-Object Collections.Generic.List[object]
function Check {param($Value)if(-not $Value){throw 'oracle_failed'}}
function Case {
    param($Name,[scriptblock]$Body,$Accept=$true)
    $accepted=$true
    try {& $Body | Out-Null}catch{$accepted=$false}
    if($accepted -ne $Accept){throw "case_failed_$Name"}
    $results.Add([pscustomobject]@{name=$Name;status='PASS'})
}
$old='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$latest='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
$tree=Tree $Creator
Case 'legacy_default_unchanged' {
    $parameter=@($tree.ParamBlock.Parameters|Where-Object {$_.Name.VariablePath.UserPath -ceq 'ImageId'})
    Check ($parameter.Count -eq 1 -and $parameter[0].DefaultValue.SafeGetValue() -ceq $old)
}
Case 'image_captured_before_manager_dot_source' {
    $text=$tree.Extent.Text
    Check ($text.IndexOf('Image=$ImageId') -lt $text.IndexOf('. $manager'))
    $body=@($tree.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.TryStatementAst]})[0].Body.Extent.Text
    Check ($body.IndexOf('Get-NexusFirstAccessPlan $request.Image') -lt $body.IndexOf('New-Item'))
}
foreach($id in @($old,$latest)){
    Case ('canonical_plan_'+$results.Count) {
        $p=Get-NexusFirstAccessPlan $id 'nexus-fa95' 'nexus-fa95-state' 18900
        Check ($p.image -ceq $id -and $p.outcome -ceq 'PLAN_ONLY' -and -not $p.launch_authorized)
    }
}
foreach($id in @($latest.ToUpperInvariant(),($latest+"`0"),($latest+' '),'nexus:latest',
    'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1',('sha256:'+('a'*64)),$null)){
    Case ('reject_image_'+$results.Count) {Get-NexusFirstAccessPlan $id 'nexus-fa95' 'nexus-fa95-state' 18900} $false
}
Case 'invalid_descriptor_refuses' {Get-NexusFirstAccessPlan $latest '../bad' 'nexus-state' 18900} $false
Case 'privileged_port_refuses' {Get-NexusFirstAccessPlan $latest 'nexus-fa95' 'nexus-state' 80} $false
function Invoke-NexusManagementCandidate {
    param($ImageId,$InstanceName,$StateVolume,$StateTarget,$Port,$EvidenceDirectory,$Approved,$NoBrowser)
    Check ($Approved -eq $true -and $NoBrowser -eq $true -and $StateTarget -ceq '/var/lib/nexus')
    return [pscustomobject]@{outcome='SYNTHETIC_INTERCEPT';image_seen=$ImageId}
}
function New-NexusOwnedManifest {throw 'REAL_AUTHORITY_CREATION_FORBIDDEN'}
function Invoke-NexusDocker {throw 'DOCKER_FORBIDDEN'}
$commands=@($tree.FindAll({param($n)$n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -ceq 'Invoke-NexusOwnedEntry'},$true))
Check ($commands.Count -eq 1)
foreach($id in @($old,$latest)){
    Case ('creator_to_real_owned_dispatch_'+$results.Count) {
        $request=@{Image=$id;Name='nexus-fa95';Volume='nexus-fa95-state';Port=18900;Evidence=(Join-Path $Root 'no-real-evidence')}
        $r=& ([scriptblock]::Create($commands[0].Extent.Text))
        Check ($r.outcome -ceq 'SYNTHETIC_INTERCEPT' -and $r.image_seen -ceq $id)
        Check (-not (Test-Path -LiteralPath $request.Evidence))
    }
}

# Synthetic attestation data, never live Docker authority. Real MAC/schema/link
# verifier code is reused; storage/key-access/host/file metadata seams are fake.
$capsule=Join-Path $Root 'synthetic-capsule'
[void](New-Item -ItemType Directory -Path $capsule)
$script:FirstAccessRoot=$capsule
$repo=Split-Path (Split-Path (Split-Path $Creator -Parent) -Parent) -Parent
$names=@('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
$files=[ordered]@{}
foreach($name in $names){
    $from=Join-Path (Split-Path $Creator -Parent) $name
    if($name -ceq 'Manage-NexusManagementCandidate.ps1'){$from=$Manager}
    if($name -ceq 'Start-NexusManagementCandidate.ps1'){$from=$Core}
    if($name -cin @('tokens.css','nexus-mark.svg')){$from=Join-Path $repo ('docs/web-control-centre/design-system/'+$name)}
    [IO.File]::Copy($from,(Join-Path $capsule $name),$false)
    $files[$name]=(Get-FileHash -LiteralPath $from -Algorithm SHA256).Hash.ToLowerInvariant()
}
$path=Join-Path $capsule 'ownership.json'
$script:Key=New-NexusOwnedKey
function Test-NexusCandidateStorage {param($Path,$Free)}
function Assert-NexusOwnedKeyAccess {param($Path)}
function Assert-NexusOwnedPath {param($Path)Check (([IO.Path]::GetFullPath($Path)).StartsWith([IO.Path]::GetFullPath($capsule),[StringComparison]::OrdinalIgnoreCase))}
function Get-NexusOwnedHostIdentity {return @{user_sid='SYNTHETIC-SID';machine_guid='SYNTHETIC-GUID'}}
function Get-NexusOwnedHashes {return @{core='d'*64;manager='e'*64}}
function Read-NexusOwnedArtifact {
    param($Path,$Maximum)
    $bytes=switch(Split-Path $Path -Leaf){
        ownership.json {$script:OwnedBytes}
        ownership.mac {$script:OwnedMac}
        ownership.key {$script:Key}
        events-private.jsonl {$script:Events}
        first-access.json {$script:FirstBytes}
        first-access.mac {$script:FirstMac}
        default {throw 'unexpected_artifact'}
    }
    return [pscustomobject]@{Bytes=[byte[]]$bytes.Clone();Links=1;Attributes=1;Length=$bytes.Length}
}
function Sign-Owner {
    $script:OwnedBytes=[Text.Encoding]::UTF8.GetBytes(($script:Data|ConvertTo-Json -Depth 10 -Compress))
    $script:OwnedMac=Get-NexusOwnedMac $script:OwnedBytes $script:Key
    [IO.File]::WriteAllBytes($path,$script:OwnedBytes)
}
function Sign-Capsule {
    $script:FirstBytes=[Text.Encoding]::UTF8.GetBytes(($script:First|ConvertTo-Json -Depth 10 -Compress))
    $script:FirstMac=Get-NexusOwnedMac $script:FirstBytes $script:Key
}
function Fixture {
    param($Image)
    $plan=Get-NexusFirstAccessPlan $Image 'nexus-fa95' 'nexus-fa95-state' 18900
    $script:Events=[Text.Encoding]::UTF8.GetBytes((
        (@{kind='consent';approved_creation=$true;nonce=('b'*32)}|ConvertTo-Json -Compress)+"`n"+
        (@{kind='result';result=@{outcome='MANAGEMENT_HEALTH_VERIFIED';container_id=('a'*64);nonce=('b'*32)
            container=$plan.container;volume=$plan.volume;url=$plan.url}}|ConvertTo-Json -Compress)))
    $script:Data=[pscustomobject][ordered]@{schema=1;purpose='nexus-owned-management-v1';user_sid='SYNTHETIC-SID';machine_guid='SYNTHETIC-GUID'
        core_sha256=('d'*64);manager_sha256=('e'*64);evidence_directory=[IO.Path]::GetFullPath($capsule)
        launch_log_sha256=(Get-NexusOwnedDigest $script:Events);image=$Image;container=$plan.container;container_id=('a'*64)
        nonce=('b'*32);volume=$plan.volume;volume_created_at='SYNTHETIC';volume_mountpoint='/SYNTHETIC/state'
        network=$plan.network;network_id=('c'*64);port=$plan.port;url=$plan.url}
    Sign-Owner
    $script:First=[pscustomobject]@{purpose='nexus-first-access-v1';container_id=('a'*64);nonce=('b'*32)
        manifest_sha256=(Get-NexusOwnedDigest $script:OwnedBytes);files=[pscustomobject]$files}
    Sign-Capsule
}
try {
    foreach($id in @($old,$latest)){
        Case ('real_layered_verifiers_'+$results.Count) {
            Fixture $id
            $a=Get-NexusFirstAccessAuthority $path
            Check ($a.data.image -ceq $id -and $a.plan.image -ceq $id)
        }
    }
    foreach($mutation in @('image_no_mac','image_owned_only_resign','unknown_image_resigned','bad_capsule_mac','foreign_capsule_id','creator_digest')){
        Case $mutation {
            Fixture $latest
            switch($mutation){
                image_no_mac {$script:Data.image=$old;$script:OwnedBytes=[Text.Encoding]::UTF8.GetBytes(($script:Data|ConvertTo-Json -Depth 10 -Compress));[IO.File]::WriteAllBytes($path,$script:OwnedBytes)}
                image_owned_only_resign {$script:Data.image=$old;Sign-Owner}
                unknown_image_resigned {$script:Data.image='sha256:'+('f'*64);Sign-Owner;$script:First.manifest_sha256=Get-NexusOwnedDigest $script:OwnedBytes;Sign-Capsule}
                bad_capsule_mac {$script:FirstMac[0]=$script:FirstMac[0] -bxor 255}
                foreign_capsule_id {$script:First.container_id='f'*64;Sign-Capsule}
                creator_digest {$script:First.files.'New-FirstAccessCandidate.ps1'='0'*64;Sign-Capsule}
            }
            [void](Get-NexusFirstAccessAuthority $path)
        } $false
    }
    $report=[ordered]@{status='PASS';passed=$results.Count;cases=$results;docker_calls=0;desktop_calls=0;token_reads=0
        scope='Synthetic image/request and real MAC/schema verifier code; host/storage/file metadata and management launch seams fake. Not live authority or first-access execution.'}
    [IO.File]::WriteAllText((Join-Path $Root 'results.json'),(($report|ConvertTo-Json -Depth 10)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $report|ConvertTo-Json -Depth 10
}finally{[Array]::Clear($script:Key,0,$script:Key.Length)}
