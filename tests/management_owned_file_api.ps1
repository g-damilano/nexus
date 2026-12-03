param([Parameter(Mandatory=$true)][string]$Manager,[Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
. $Manager
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
New-Item -ItemType Directory -Path $Root -ErrorAction Stop | Out-Null
$key=New-NexusOwnedKey
$path=Join-Path $Root 'key-fixture'
Write-NexusOwnedArtifact $path $key
$record=Read-NexusOwnedArtifact $path 32
Assert-NexusOwnedArtifact $record 32
Assert-NexusOwnedKeyAccess $path
if ([Convert]::ToBase64String($record.Bytes) -cne [Convert]::ToBase64String($key)) { throw 'private_file_roundtrip_failed' }
$message=[Text.Encoding]::UTF8.GetBytes('{"scope":"nonsecret-ownership-fixture"}')
$signature=Get-NexusOwnedMac $message $record.Bytes
$changed=Get-NexusOwnedMac ([Text.Encoding]::UTF8.GetBytes('edited')) $record.Bytes
if ([Convert]::ToBase64String($signature) -ceq [Convert]::ToBase64String($changed)) { throw 'mac_failed_to_discriminate' }
$writeDenied=$false
try {
    $stream=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Write,[IO.FileShare]::None)
    $stream.Dispose()
} catch { $writeDenied=$true }
if (-not $writeDenied) { throw 'read_only_private_file_writable' }
$plain=Join-Path $Root 'linked-nonsecret-fixture'
[IO.File]::WriteAllText($plain,'nonsecret test data')
$linked=Join-Path $Root 'linked-nonsecret-alias'
New-Item -ItemType HardLink -Path $linked -Value $plain -ErrorAction Stop | Out-Null
[IO.File]::SetAttributes($plain,[IO.FileAttributes]::ReadOnly)
$hardlinkRejected=$false
try { [void](Read-NexusOwnedArtifact $plain 128) } catch { $hardlinkRejected=$true }
if (-not $hardlinkRejected) { throw 'hardlink_not_rejected' }
[Array]::Clear($key,0,$key.Length)
[Array]::Clear($record.Bytes,0,$record.Bytes.Length)
[pscustomobject]@{outcome='PASS';private_file_readonly_owner_acl=$true;native_handle_roundtrip=$true
    mac_edit_rejected=$true;real_ntfs_hardlink_rejected=$true;docker_network_browser_calls=0
    data='Nonsecret metadata/key fixture on G only; all files retained'} | ConvertTo-Json
