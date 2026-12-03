#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
. $Helper
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
[void](New-Item -ItemType Directory -Path $Root)
$script:FirstAccessRoot=$Root
$path=Join-Path $Root 'ownership.json'
[IO.File]::WriteAllText($path,'nonsecret mocked old authority')
$names=@('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
$files=[ordered]@{}
foreach($name in $names) {
    [IO.File]::WriteAllText((Join-Path $Root $name),'nonsecret source identity fixture')
    $files[$name]=(Get-FileHash -LiteralPath (Join-Path $Root $name) -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Read-NexusOwnedManifest {
    param($Path)
    return [pscustomobject]@{data=@{container_id=('a'*64);nonce=('b'*32)}}
}
function Read-NexusOwnedArtifact {
    param($Path,$Maximum)
    $name=Split-Path $Path -Leaf
    if ($script:Mode -eq 'missing_capsule' -and $name -eq 'first-access.json') { throw 'owned_file_unreadable' }
    $bytes=if($name -eq 'first-access.json') {$script:Bytes.Clone()}
        elseif($name -eq 'first-access.mac') {$script:Mac.Clone()}
        elseif($name -eq 'ownership.key') {$script:Key.Clone()}
        else {throw 'unexpected_read'}
    return [pscustomobject]@{Bytes=[byte[]]$bytes;Links=1;Attributes=1;Length=$bytes.Length}
}
$results=New-Object Collections.Generic.List[object]
foreach($mode in @('valid','missing_capsule','bad_mac','foreign_id','foreign_nonce','manifest_digest',
    'extra_field','missing_file','extra_file','source_tamper')) {
    $script:Mode=$mode
    $script:Key=[byte[]](1..32)
    $data=[pscustomobject]@{purpose='nexus-first-access-v1';container_id=('a'*64);nonce=('b'*32)
        manifest_sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
        files=[pscustomobject]$files}
    switch($mode) {
        'foreign_id' {$data.container_id='c'*64}
        'foreign_nonce' {$data.nonce='c'*32}
        'manifest_digest' {$data.manifest_sha256='c'*64}
        'extra_field' {$data | Add-Member NoteProperty adoption $true}
        'missing_file' {$data.files=[pscustomobject]@{}}
        'extra_file' {$data.files=[pscustomobject]@{foreign='c'}}
        'source_tamper' {$data.files=[pscustomobject]@{};foreach($name in $names) {
            $data.files | Add-Member NoteProperty $name ('c'*64)
        }}
    }
    $script:Bytes=[Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Depth 10 -Compress))
    $script:Mac=Get-NexusOwnedMac $script:Bytes $script:Key
    if ($mode -eq 'bad_mac') { $script:Mac[0]=$script:Mac[0] -bxor 255 }
    $failed=$false
    try { $null=Get-NexusFirstAccessAuthority $path } catch { $failed=$true }
    if (($mode -eq 'valid') -eq $failed) { throw ('authority_case_failed_'+$mode) }
    $results.Add([pscustomobject]@{case=$mode;refused=$failed;pass=$true})
}
[pscustomobject]@{outcome='PASS';cases=$results.Count;results=$results.ToArray()
    actual_docker_token_browser_clipboard_calls=0
    scope='New capsule MAC/source gate; original owned authority mocked, not an adoption test'} |
    ConvertTo-Json -Depth 8
