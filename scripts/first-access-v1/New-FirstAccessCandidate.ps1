#requires -Version 5.1
# Fresh candidate bundle only. No Start Menu/Desktop/system installation.
[CmdletBinding()]
param([string]$BundleDirectory,[string]$EvidenceDirectory,[string]$InstanceName,
    [string]$StateVolume,[int]$Port,[switch]$ApproveCreation,
    [string]$ImageId='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f',
    [string]$NetworkSubnet='')
$ErrorActionPreference='Stop'
$request=@{Bundle=$BundleDirectory;Evidence=$EvidenceDirectory;Name=$InstanceName
    Volume=$StateVolume;Port=$Port;Approved=[bool]$ApproveCreation;Image=$ImageId;Subnet=$NetworkSubnet}
$source=$PSScriptRoot
$repo=Split-Path (Split-Path $source -Parent) -Parent
$manager=Join-Path $source 'Manage-NexusManagementCandidate.ps1'
# Also works from an inspected flat distribution bundle.
if (-not (Test-Path -LiteralPath $manager)) {
    $manager=Join-Path (Split-Path $source -Parent) 'Manage-NexusManagementCandidate.ps1'
}
. $manager

function Get-NexusFirstAccessPlan {
    param($ImageId,$InstanceName,$StateVolume,$Port,$NetworkSubnet='')
    # Preserve the old default; current95 is an explicit, exact-image choice.
    if ($ImageId -isnot [string] -or
        (-not [string]::Equals($ImageId,'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f',[StringComparison]::Ordinal) -and
         -not [string]::Equals($ImageId,'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14',[StringComparison]::Ordinal))) {
        throw 'first_access_image_not_qualified'
    }
    $plan=Get-NexusLaunchPlan $ImageId $InstanceName $StateVolume '/var/lib/nexus' $Port $NetworkSubnet
    Assert-NexusCandidate ($plan.outcome -cne 'BLOCKED') 'first_access_plan_rejected'
    return $plan
}

try {
    Assert-NexusCandidate $request.Approved 'fresh_creation_consent_required'
    # Refuse unsupported image/descriptor inputs before bundle or authority writes.
    [void](Get-NexusFirstAccessPlan $request.Image $request.Name $request.Volume $request.Port $request.Subnet)
    Test-NexusCandidateStorage $request.Bundle
    Assert-NexusCandidate (-not (Test-Path -LiteralPath $request.Bundle)) 'fresh_bundle_required'
    # No existing authority parameter; old instances cannot enter this path.
    [void](New-Item -ItemType Directory -Path $request.Bundle -ErrorAction Stop)
    $names=@('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
        'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
    foreach($name in $names) {
        $from=Join-Path $source $name
        if ($name -in @('Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1')) {
            $from=Join-Path (Split-Path $manager -Parent) $name
        } elseif (-not (Test-Path -LiteralPath $from) -and $name -in @('tokens.css','nexus-mark.svg')) {
            $from=Join-Path $repo ('docs/web-control-centre/design-system/'+$name)
        }
        Assert-NexusOwnedPath $from
        [IO.File]::Copy($from,(Join-Path $request.Bundle $name),$false)
    }
    # New candidate-only runtime paths, private at creation. WSH sets these on
    # the GUI PowerShell child BEFORE startup, not user/system environment.
    $security=New-Object Security.AccessControl.DirectorySecurity
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $security.SetOwner($user);$security.SetAccessRuleProtection($true,$false)
    $security.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule(
        $user,[Security.AccessControl.FileSystemRights]::FullControl,
        ([Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [Security.AccessControl.InheritanceFlags]::ObjectInherit),
        [Security.AccessControl.PropagationFlags]::None,[Security.AccessControl.AccessControlType]::Allow)))
    $runtime=Join-Path $request.Bundle 'runtime'
    foreach($folder in @($runtime,(Join-Path $runtime 'temp'),(Join-Path $runtime 'local'),
        (Join-Path $runtime 'local/Temp'),(Join-Path $runtime 'local/Temp/opencode'))) {
        [void][IO.Directory]::CreateDirectory($folder,$security)
    }
    . (Join-Path $request.Bundle 'Manage-NexusManagementCandidate.ps1')
    $result=Invoke-NexusOwnedEntry @{
        Operation='Launch';OwnershipManifest='';ImageId=$request.Image;NetworkSubnet=$request.Subnet
        InstanceName=$request.Name;StateVolume=$request.Volume;StateTarget='/var/lib/nexus'
        Port=$request.Port;EvidenceDirectory=$request.Evidence;ApproveCreation=$true
        ApproveManagementChange=$false;NoBrowser=$true;OpenBrowser=$false;BoundKeys=@()
    }
    Assert-NexusCandidate ($result.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED') 'fresh_management_unverified'
    $authority=Read-NexusOwnedManifest $result.ownership_manifest
    $files=[ordered]@{}
    foreach($name in $names) {
        $files[$name]=(Get-FileHash -LiteralPath (Join-Path $request.Bundle $name) -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    $data=[ordered]@{purpose='nexus-first-access-v1';container_id=$authority.data.container_id
        nonce=$authority.data.nonce;manifest_sha256=(Get-FileHash -LiteralPath $result.ownership_manifest -Algorithm SHA256).Hash.ToLowerInvariant()
        files=$files}
    $bytes=[Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Depth 10 -Compress))
    $directory=Split-Path $result.ownership_manifest -Parent
    $key=Read-NexusOwnedArtifact (Join-Path $directory 'ownership.key') 32
    try { $mac=Get-NexusOwnedMac $bytes $key.Bytes }
    finally { [Array]::Clear($key.Bytes,0,$key.Bytes.Length) }
    Write-NexusOwnedArtifact (Join-Path $directory 'first-access.mac') $mac
    Write-NexusOwnedArtifact (Join-Path $directory 'first-access.json') $bytes
    # User-launched GUI only inside this newly created candidate bundle.
    # Shell link arguments contain source/authority paths, never a credential.
    $shell=New-Object -ComObject WScript.Shell
    $link=$shell.CreateShortcut((Join-Path $request.Bundle 'Nexus first access.lnk'))
    $link.TargetPath='C:\Windows\System32\wscript.exe'
    $link.Arguments='//B //Nologo '+(ConvertTo-NexusNativeArgument (Join-Path $request.Bundle 'LaunchFirstAccess.vbs'))+
        ' '+(ConvertTo-NexusNativeArgument $result.ownership_manifest)
    $link.WorkingDirectory=$request.Bundle
    $link.Description='Nexus protected first access - manual entry, no clipboard or automatic login'
    $link.Save()
    $result | Add-Member NoteProperty first_access_entry (Join-Path $request.Bundle 'Nexus first access.lnk')
    $result | ConvertTo-Json -Depth 12
} catch {
    # No raw error serialization. Fresh resources may exist; retain everything.
    [pscustomobject]@{outcome='UNKNOWN';code='first_access_bundle_unverified';resources_retained=$true
        recovery='No adoption, retry, cleanup, token read or browser requested.'} | ConvertTo-Json
    exit 1
}
