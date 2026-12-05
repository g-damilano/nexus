#requires -Version 5.1
<#
.SYNOPSIS
Fresh launch and exact-owned-ID management Status/Stop/Start candidate.
.DESCRIPTION
Distribute beside Start-NexusManagementCandidate.ps1. No Python or checkout
imports. Only this entry's successful fresh Launch emits ownership.json.
That read-only, allowlisted file is authenticated by a fresh owner-only G: key,
original launch evidence, current host/source identity and live Docker objects.
No OS-profile crypto key store, adoption/reset/update/removal interface.
Integrity is not protection against a malicious same-user Docker administrator
who can run arbitrary code. No application token is read/copied.
#>
[CmdletBinding()]
param(
    [string]$Operation = 'Status',
    [string]$OwnershipManifest = '',
    [string]$ImageId = '',
    [string]$InstanceName = '',
    [string]$StateVolume = '',
    [string]$StateTarget = '/var/lib/nexus',
    [int]$Port = 8765,
    [string]$EvidenceDirectory = '',
    [switch]$ApproveCreation,
    [switch]$ApproveManagementChange,
    [switch]$NoBrowser,
    [switch]$OpenBrowser,
    [string]$NetworkSubnet = ''
)

$script:NexusOwnedSource = $PSCommandPath
$script:NexusOwnedCore = Join-Path $PSScriptRoot 'Start-NexusManagementCandidate.ps1'
# Dot-sourcing the core has a param block; preserve CLI intent first.
$script:NexusOwnedRequest = @{
    Operation=$Operation;OwnershipManifest=$OwnershipManifest;ImageId=$ImageId
    InstanceName=$InstanceName;StateVolume=$StateVolume;StateTarget=$StateTarget
    Port=$Port;EvidenceDirectory=$EvidenceDirectory;ApproveCreation=[bool]$ApproveCreation
    ApproveManagementChange=[bool]$ApproveManagementChange;NoBrowser=[bool]$NoBrowser
    OpenBrowser=[bool]$OpenBrowser;NetworkSubnet=$NetworkSubnet;BoundKeys=@($PSBoundParameters.Keys)
}
. $script:NexusOwnedCore

function Get-NexusOwnedHashes {
    return @{core=(Get-FileHash -LiteralPath $script:NexusOwnedCore -Algorithm SHA256).Hash.ToLowerInvariant()
        manager=(Get-FileHash -LiteralPath $script:NexusOwnedSource -Algorithm SHA256).Hash.ToLowerInvariant()}
}
function Get-NexusOwnedHostIdentity {
    return @{user_sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        machine_guid=(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Cryptography' -ErrorAction Stop).MachineGuid}
}
function Get-NexusOwnedDigest {
    param([byte[]]$Bytes)
    $hash=[Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($hash.ComputeHash($Bytes))).Replace('-','').ToLowerInvariant() }
    finally { $hash.Dispose() }
}
function Get-NexusOwnedMac {
    param([byte[]]$Bytes,[byte[]]$Key)
    Assert-NexusCandidate ($Key.Length -eq 32) 'owned_key_rejected'
    $mac=New-Object Security.Cryptography.HMACSHA256
    try {
        $mac.Key=$Key
        $domain=[Text.Encoding]::UTF8.GetBytes("Nexus owned management v1`n")
        return ,($mac.ComputeHash([byte[]]($domain+$Bytes)))
    } finally { $mac.Dispose() }
}
function New-NexusOwnedKey {
    $bytes=New-Object byte[] 32
    $random=[Security.Cryptography.RandomNumberGenerator]::Create()
    try { $random.GetBytes($bytes);return ,$bytes } finally { $random.Dispose() }
}

function Assert-NexusOwnedPath {
    param([string]$Path)
    $full=[IO.Path]::GetFullPath($Path)
    Assert-NexusCandidate ($full.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase) -and
        $full -notmatch '[*?\[\]]') 'owned_path_not_qualified'
    $at=Get-Item -LiteralPath $full -Force -ErrorAction Stop
    while ($at) {
        Assert-NexusCandidate (($at.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'owned_linked_path_rejected'
        if ($at -is [IO.FileInfo]) { $at=$at.Directory } else { $at=$at.Parent }
    }
}
function Initialize-NexusOwnedReader {
    if ('NexusOwnedReader' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public sealed class NexusOwnedFile {
    public byte[] Bytes; public uint Links; public uint Attributes; public long Length;
}
public static class NexusOwnedReader {
    [StructLayout(LayoutKind.Sequential)]
    public struct Info {
        public uint Attributes;
        public System.Runtime.InteropServices.ComTypes.FILETIME Created, Accessed, Written;
        public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
    }
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern SafeFileHandle CreateFileW(string p, uint a, uint s, IntPtr x, uint c, uint f, IntPtr t);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool GetFileInformationByHandle(SafeFileHandle h, out Info i);
    public static NexusOwnedFile Read(string path, int maximum) {
        // OPEN_REPARSE_POINT prevents following the final symlink. Share-read
        // only keeps writers/deleters out while checking and reading this handle.
        using (SafeFileHandle h=CreateFileW(path,0x80000000,1,IntPtr.Zero,3,0x00200000,IntPtr.Zero)) {
            Info i;
            if (h.IsInvalid || !GetFileInformationByHandle(h,out i)) throw new IOException("owned_file_unreadable");
            long length=((long)i.SizeHigh<<32)|i.SizeLow;
            if (i.Links!=1 || (i.Attributes&0x410)!=0 || length<1 || length>maximum)
                throw new IOException("owned_file_rejected");
            byte[] bytes=new byte[(int)length];
            using (FileStream f=new FileStream(h,FileAccess.Read)) {
                int at=0,n;
                while(at<bytes.Length && (n=f.Read(bytes,at,bytes.Length-at))>0) at+=n;
                if(at!=bytes.Length || f.ReadByte()!=-1) throw new IOException("owned_file_changed");
            }
            return new NexusOwnedFile {Bytes=bytes,Links=i.Links,Attributes=i.Attributes,Length=length};
        }
    }
}
'@
}
function Read-NexusOwnedArtifact {
    param([string]$Path, [int]$Maximum)
    Assert-NexusOwnedPath $Path
    Initialize-NexusOwnedReader
    $record=[NexusOwnedReader]::Read($Path,$Maximum)
    Assert-NexusOwnedPath $Path
    return $record
}
function Assert-NexusOwnedArtifact {
    param($Record, [int]$Maximum)
    Assert-NexusCandidate ($Record.Links -eq 1 -and ($Record.Attributes -band 0x410) -eq 0 -and
        ($Record.Attributes -band 1) -eq 1 -and $Record.Length -gt 0 -and
        $Record.Length -le $Maximum -and $Record.Bytes.Length -eq $Record.Length) 'owned_artifact_proof_rejected'
}
function Get-NexusOwnedFileSecurity {
    param([bool]$ReadOnly)
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $security=New-Object Security.AccessControl.FileSecurity
    $security.SetOwner($user)
    $security.SetAccessRuleProtection($true,$false)
    $rights=if ($ReadOnly) { [Security.AccessControl.FileSystemRights]::Read } else { [Security.AccessControl.FileSystemRights]::FullControl }
    $security.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule(
        $user,$rights,[Security.AccessControl.AccessControlType]::Allow)))
    return $security
}
function Assert-NexusOwnedKeyAccess {
    param([string]$Path)
    $security=Get-Acl -LiteralPath $Path -ErrorAction Stop
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().User
    Assert-NexusCandidate ($security.GetOwner([Security.Principal.SecurityIdentifier]).Value -ceq $user.Value -and
        $security.AreAccessRulesProtected) 'owned_key_acl_rejected'
    $rules=@($security.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    Assert-NexusCandidate ($rules.Count -eq 1 -and $rules[0].IdentityReference.Value -ceq $user.Value -and
        $rules[0].AccessControlType -eq [Security.AccessControl.AccessControlType]::Allow -and
        $rules[0].FileSystemRights -eq ([Security.AccessControl.FileSystemRights]::Read -bor
            [Security.AccessControl.FileSystemRights]::Synchronize)) 'owned_key_acl_rejected'
}
function Write-NexusOwnedArtifact {
    param([string]$Path,[byte[]]$Bytes)
    # Private DACL is installed atomically on CreateNew; no broad inherited
    # access window for the ownership key. Then reduce this new file to read.
    $security=Get-NexusOwnedFileSecurity $false
    $file=New-Object IO.FileStream($Path,[IO.FileMode]::CreateNew,
        [Security.AccessControl.FileSystemRights]::Write,[IO.FileShare]::None,4096,[IO.FileOptions]::None,$security)
    try { $file.Write($Bytes,0,$Bytes.Length); $file.Flush($true) } finally { $file.Dispose() }
    [IO.File]::SetAttributes($Path,([IO.File]::GetAttributes($Path) -bor [IO.FileAttributes]::ReadOnly))
    # Persist ACCESS only, not owner/audit sections. Set-Acl can request
    # SeSecurityPrivilege for a freshly constructed security descriptor.
    $access=(New-Object IO.FileInfo($Path)).GetAccessControl([Security.AccessControl.AccessControlSections]::Access)
    foreach($rule in @($access.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))) {
        $access.RemoveAccessRuleSpecific($rule)
    }
    $access.SetAccessRuleProtection($true,$false)
    $access.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule(
        [Security.Principal.WindowsIdentity]::GetCurrent().User,
        [Security.AccessControl.FileSystemRights]::Read,[Security.AccessControl.AccessControlType]::Allow)))
    [IO.File]::SetAccessControl($Path,$access)
}

function Assert-NexusOwnedData {
    param($Data,[string]$ManifestPath)
    $names=@('schema','purpose','user_sid','machine_guid','core_sha256','manager_sha256','evidence_directory',
        'launch_log_sha256','image','container','container_id','nonce','volume','volume_created_at',
        'volume_mountpoint','network','network_id','port','url')
    $subnet = ''
    if ($Data.PSObject.Properties.Name -ccontains 'network_subnet') {
        $names += 'network_subnet'
        $subnet = Get-NexusCandidateSubnet $Data.network_subnet
    }
    Assert-NexusCandidate (($Data.PSObject.Properties.Name | Sort-Object) -join '|' -ceq
        (($names | Sort-Object) -join '|')) 'owned_manifest_schema_rejected'
    Assert-NexusCandidate ($Data.schema -eq 1 -and $Data.purpose -ceq 'nexus-owned-management-v1') 'owned_manifest_version_rejected'
    $instance=$Data.container -creplace '-management$',''
    $plan=Get-NexusLaunchPlan $Data.image $instance $Data.volume '/var/lib/nexus' $Data.port $subnet
    Assert-NexusCandidate ($plan.outcome -ceq 'PLAN_ONLY' -and $Data.network -ceq $plan.network -and
        $Data.container -ceq $plan.container -and $Data.url -ceq $plan.url) 'owned_manifest_contract_mismatch'
    Assert-NexusCandidate ($Data.container_id -cmatch '^[0-9a-f]{64}$' -and
        $Data.network_id -cmatch '^[0-9a-f]{64}$' -and $Data.nonce -cmatch '^[0-9a-f]{32}$' -and
        $Data.launch_log_sha256 -cmatch '^[0-9a-f]{64}$') 'owned_manifest_identity_rejected'
    Assert-NexusCandidate ($Data.volume_created_at -is [string] -and $Data.volume_created_at.Length -gt 0 -and
        $Data.volume_created_at.Length -le 128 -and $Data.volume_mountpoint -is [string] -and
        $Data.volume_mountpoint.StartsWith('/') -and $Data.volume_mountpoint.Length -le 4096) 'owned_volume_identity_rejected'
    $identity=Get-NexusOwnedHostIdentity
    $hashes=Get-NexusOwnedHashes
    Assert-NexusCandidate ($Data.user_sid -ceq $identity.user_sid -and
        $Data.machine_guid -ceq $identity.machine_guid) 'owned_host_or_user_mismatch'
    Assert-NexusCandidate ($Data.core_sha256 -ceq $hashes.core -and
        $Data.manager_sha256 -ceq $hashes.manager) 'owned_source_authority_stale'
    $parent=Split-Path ([IO.Path]::GetFullPath($ManifestPath)) -Parent
    Assert-NexusCandidate ((Split-Path $ManifestPath -Leaf) -ceq 'ownership.json' -and
        [string]::Equals($parent,$Data.evidence_directory,[StringComparison]::OrdinalIgnoreCase)) 'owned_evidence_path_mismatch'
    return $plan
}

function Read-NexusOwnedManifest {
    param([string]$Path)
    Test-NexusCandidateStorage $Path $false
    $directory=Split-Path ([IO.Path]::GetFullPath($Path)) -Parent
    $manifest=Read-NexusOwnedArtifact $Path 16384
    $signature=Read-NexusOwnedArtifact (Join-Path $directory 'ownership.mac') 32
    $keyPath=Join-Path $directory 'ownership.key'
    $key=Read-NexusOwnedArtifact $keyPath 32
    Assert-NexusOwnedArtifact $manifest 16384
    Assert-NexusOwnedArtifact $signature 32
    Assert-NexusOwnedArtifact $key 32
    Assert-NexusOwnedKeyAccess $keyPath
    try { $expected=Get-NexusOwnedMac $manifest.Bytes $key.Bytes }
    finally { [Array]::Clear($key.Bytes,0,$key.Bytes.Length) }
    Assert-NexusCandidate ([Convert]::ToBase64String($expected) -ceq
        [Convert]::ToBase64String([byte[]]$signature.Bytes)) 'owned_attestation_mismatch'
    $data=[Text.Encoding]::UTF8.GetString($manifest.Bytes) | ConvertFrom-Json
    $plan=Assert-NexusOwnedData $data $Path
    $launch=Read-NexusOwnedArtifact (Join-Path $directory 'events-private.jsonl') 4194304
    Assert-NexusOwnedArtifact $launch 4194304
    Assert-NexusCandidate ((Get-NexusOwnedDigest $launch.Bytes) -ceq $data.launch_log_sha256) 'owned_launch_evidence_mismatch'
    $events=@([Text.Encoding]::UTF8.GetString($launch.Bytes).Split("`n") |
        Where-Object { $_.Trim() } | ForEach-Object { $_ | ConvertFrom-Json })
    $results=@($events | Where-Object { $_.kind -ceq 'result' })
    $consent=@($events | Where-Object { $_.kind -ceq 'consent' })
    Assert-NexusCandidate ($results.Count -eq 1 -and $consent.Count -eq 1 -and
        $consent[0].approved_creation -is [bool] -and $consent[0].approved_creation -eq $true -and
        $consent[0].nonce -ceq $data.nonce) 'owned_launch_provenance_rejected'
    $declared = $data.PSObject.Properties.Name -ccontains 'network_subnet'
    Assert-NexusCandidate (($consent[0].plan.PSObject.Properties.Name -ccontains 'network_subnet') -eq $declared) 'owned_subnet_provenance_rejected'
    if ($declared) {
        Assert-NexusCandidate ([string]::Equals($consent[0].plan.network_subnet,$data.network_subnet,[StringComparison]::Ordinal)) 'owned_subnet_provenance_rejected'
    }
    $result=$results[0].result
    Assert-NexusCandidate ($result.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED' -and
        $result.container_id -ceq $data.container_id -and $result.container -ceq $data.container -and
        $result.nonce -ceq $data.nonce -and $result.volume -ceq $data.volume -and
        $result.url -ceq $data.url) 'owned_launch_provenance_rejected'
    return [pscustomobject]@{data=$data;plan=$plan}
}

function Get-NexusOwnedObservation {
    param($Authority)
    $data=$Authority.data
    Assert-NexusCandidate (-not $env:DOCKER_HOST) 'docker_host_override_rejected'
    $context=(Invoke-NexusCheckedDocker @('context','inspect','desktop-linux','--format','{{json .Endpoints.docker.Host}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($context.StartsWith('npipe:////./pipe/')) 'local_context_required'
    $server=(Invoke-NexusCheckedDocker @('version','--format','{{json .Server}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($server.Os -ceq 'linux' -and $server.Arch -ceq 'amd64') 'server_not_qualified'
    $image=(Invoke-NexusCheckedDocker @('image','inspect',$data.image,'--format','{{json .}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($image.Id -ceq $data.image -and $image.Os -ceq 'linux' -and
        $image.Architecture -ceq 'amd64') 'owned_image_mismatch'
    $volume=Get-NexusDockerObject 'volume' $data.volume
    Assert-NexusCandidate ($volume.Name -ceq $data.volume -and
        $volume.Labels.'nexus.qualification.session' -ceq $data.nonce -and
        $volume.Driver -ceq 'local' -and $volume.Scope -ceq 'local' -and -not $volume.Options -and
        $volume.CreatedAt -ceq $data.volume_created_at -and $volume.Mountpoint -ceq $data.volume_mountpoint) 'owned_volume_replaced_or_mismatched'
    $network=Get-NexusDockerObject 'network' $data.network
    Assert-NexusCandidate ($network.Name -ceq $data.network -and $network.Id -ceq $data.network_id -and
        $network.Labels.'nexus.qualification.session' -ceq $data.nonce -and
        $network.Driver -ceq 'bridge' -and $network.Scope -ceq 'local' -and
        $network.Internal -is [bool] -and $network.Internal -eq $false) 'owned_network_replaced_or_mismatched'
    Assert-NexusCandidateSubnetBinding $network $Authority.plan.network_subnet
    $info=Get-NexusDockerObject 'container' $data.container
    Assert-NexusCandidate ($info.State.Running -is [bool]) 'owned_running_state_unknown'
    Assert-NexusStoppedBinding $info $Authority.plan $data.nonce $data.container_id $info.State.Running
    Assert-NexusCandidate ($info.Mounts[0].Source -ceq $data.volume_mountpoint) 'owned_volume_source_mismatch'
    foreach ($flag in @('Paused','Restarting','Dead','OOMKilled')) {
        Assert-NexusCandidate ($info.State.$flag -is [bool] -and $info.State.$flag -eq $false) 'owned_state_not_qualified'
    }
    Assert-NexusCandidate ($info.State.Error -is [string] -and -not $info.State.Error -and
        (($info.State.Running -eq $true -and $info.State.Status -ceq 'running') -or
         ($info.State.Running -eq $false -and $info.State.Status -cin @('created','exited')))) 'owned_state_not_qualified'
    return $info
}

function New-NexusOwnedManifest {
    param($Result,$Plan,[string]$Directory)
    Assert-NexusCandidate ($Result.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED') 'owned_launch_not_successful'
    Assert-NexusOwnedPath $Directory
    $volume=Get-NexusDockerObject 'volume' $Result.volume
    $network=Get-NexusDockerObject 'network' $Plan.network
    $identity=Get-NexusOwnedHostIdentity
    $hashes=Get-NexusOwnedHashes
    $logPath=Join-Path $Directory 'events-private.jsonl'
    [IO.File]::SetAttributes($logPath,([IO.File]::GetAttributes($logPath) -bor [IO.FileAttributes]::ReadOnly))
    $log=Read-NexusOwnedArtifact $logPath 4194304
    Assert-NexusOwnedArtifact $log 4194304
    $data=[pscustomobject][ordered]@{
        schema=1;purpose='nexus-owned-management-v1';user_sid=$identity.user_sid;machine_guid=$identity.machine_guid
        core_sha256=$hashes.core;manager_sha256=$hashes.manager;evidence_directory=[IO.Path]::GetFullPath($Directory)
        launch_log_sha256=(Get-NexusOwnedDigest $log.Bytes);image=$Plan.image;container=$Result.container
        container_id=$Result.container_id;nonce=$Result.nonce;volume=$Result.volume
        volume_created_at=$volume.CreatedAt;volume_mountpoint=$volume.Mountpoint
        network=$Plan.network;network_id=$network.Id;port=$Plan.port;url=$Plan.url
    }
    if ($Plan.PSObject.Properties.Name -ccontains 'network_subnet') {
        $data | Add-Member NoteProperty network_subnet (Get-NexusCandidateSubnet $Plan.network_subnet)
    }
    $path=Join-Path $Directory 'ownership.json'
    $authority=[pscustomobject]@{data=$data;plan=$Plan}
    [void](Assert-NexusOwnedData $data $path)
    [void](Get-NexusOwnedObservation $authority)
    $bytes=[Text.Encoding]::UTF8.GetBytes(($data | ConvertTo-Json -Depth 10 -Compress))
    $key=New-NexusOwnedKey
    try {
        $signature=Get-NexusOwnedMac $bytes $key
        Write-NexusOwnedArtifact (Join-Path $Directory 'ownership.key') $key
        Write-NexusOwnedArtifact (Join-Path $Directory 'ownership.mac') $signature
    } finally { [Array]::Clear($key,0,$key.Length) }
    Write-NexusOwnedArtifact $path $bytes
    [void](Read-NexusOwnedManifest $path)
    return $path
}

function Invoke-NexusOwnedManagement {
    param([string]$Action,[string]$ManifestPath,[bool]$Approved,[bool]$OpenBrowser)
    $ErrorActionPreference='Stop'
    $script:NexusEvidence=$null
    $script:NexusEventBuffer=New-Object Collections.Generic.List[object]
    $stateCalls=0
    try {
        Assert-NexusCandidate ($Action -cin @('Status','Stop','Start')) 'owned_action_rejected'
        Assert-NexusCandidate (-not $OpenBrowser -or $Action -ceq 'Start') 'owned_browser_option_rejected'
        $authority=Read-NexusOwnedManifest $ManifestPath
        if ($Action -cne 'Status' -and -not $Approved) {
            return [pscustomobject]@{outcome='CONSENT_REQUIRED';code='approve_management_access_disruption';exit_code=2
                impact='Stop disrupts management/auth access, not a VPN service stop. Start uses existing private state and canonical first-access rotation.'
                state_calls=0;auth_verified=$false;persistence_verified=$false}
        }
        $info=Get-NexusOwnedObservation $authority
        $running=$info.State.Running
        $changed=$false
        if (($Action -ceq 'Stop' -and $running) -or ($Action -ceq 'Start' -and -not $running)) {
            if ($Action -ceq 'Start') { Test-NexusLoopbackPort $authority.data.port }
            # Fresh proof immediately before EVERY stateful call; no name-only
            # targeting, no post-failure stop/start retry or adoption.
            $info=Get-NexusOwnedObservation $authority
            Assert-NexusCandidate ($info.State.Running -eq $running) 'owned_state_changed_before_action'
            $args=@('container',$Action.ToLowerInvariant())
            if ($Action -ceq 'Stop') { $args+=@('--time','10') }
            $args+=@($authority.data.container_id)
            $stateCalls++
            $response=Invoke-NexusDocker $args
            if ($response.exit_code -ne 0 -or $response.timed_out) {
                $observed=Get-NexusOwnedObservation $authority
                return [pscustomobject]@{outcome='UNKNOWN';code='owned_daemon_response_uncertain';exit_code=1
                    running_observed=$observed.State.Running;state_calls=1;health_verified=$false
                    auth_verified=$false;persistence_verified=$false;resources_retained=$true}
            }
            $changed=$true
            $info=Get-NexusOwnedObservation $authority
            Assert-NexusCandidate ($info.State.Running -eq ($Action -ceq 'Start')) 'owned_action_not_confirmed'
        }
        $health=$false
        if ($info.State.Running) {
            for ($i=0;$i -lt 40;$i++) {
                $info=Get-NexusOwnedObservation $authority
                Assert-NexusCandidate ($info.State.Running -eq $true) 'owned_start_exited'
                if (Test-NexusManagementHealth $authority.data.url) { $health=$true;break }
                if ($Action -ceq 'Status' -or -not $changed) { break }
                Start-Sleep -Milliseconds 250
            }
        }
        if ($Action -ceq 'Start') { Assert-NexusCandidate $health 'owned_management_health_unverified' }
        $browser='not_requested'
        if ($OpenBrowser -and $health) {
            try { Open-NexusCandidateBrowser $authority.data.url;$browser='request_sent' }
            catch { $browser='open_failed_use_verified_url' }
        }
        return [pscustomobject]@{outcome='OWNED_OBSERVATION';code=($Action.ToLowerInvariant()+'_observed');exit_code=0
            running_observed=$info.State.Running;binding_verified=$true;health_verified=$health
            auth_verified=$false;persistence_verified=$false;state_changed=$changed;state_calls=[int]$changed
            container_id=$authority.data.container_id;url=$authority.data.url;browser_handling=$browser
            token_handling='Existing private file fallback only; no token read, copy, replay or auto-login.'}
    } catch {
        $code=$_.Exception.Message
        if ($code -cnotmatch '^[a-z_]+$') { $code='owned_proof_unavailable' }
        return [pscustomobject]@{outcome='UNKNOWN';code=$code;exit_code=1;health_verified=$false
            auth_verified=$false;persistence_verified=$false;resources_retained=$true;state_calls=$stateCalls
            recovery='No blind retry or new storage. Review exact owned authority/resources; no automatic cleanup was attempted.'}
    } finally { $script:NexusEvidence=$null }
}

function Invoke-NexusOwnedEntry {
    param($Request)
    if ($Request.Operation -ceq 'Launch') {
        if ($Request.OwnershipManifest -or $Request.ApproveManagementChange -or $Request.OpenBrowser) {
            return [pscustomobject]@{outcome='BLOCKED';code='launch_cannot_adopt_manifest';exit_code=1}
        }
        $result=Invoke-NexusManagementCandidate $Request.ImageId $Request.InstanceName $Request.StateVolume `
            $Request.StateTarget $Request.Port $Request.EvidenceDirectory $Request.ApproveCreation $Request.NoBrowser $false $Request.NetworkSubnet
        if ($result.outcome -ceq 'MANAGEMENT_HEALTH_VERIFIED') {
            try {
                $plan=Get-NexusLaunchPlan $Request.ImageId $Request.InstanceName $Request.StateVolume $Request.StateTarget $Request.Port $Request.NetworkSubnet
                $path=New-NexusOwnedManifest $result $plan $Request.EvidenceDirectory
                $result | Add-Member NoteProperty ownership_manifest $path
            } catch {
                return [pscustomobject]@{outcome='UNKNOWN';code='owned_manifest_creation_unverified';exit_code=1
                    resources_retained=$true;recovery='Fresh management may be running; no adoption or cleanup was attempted.'}
            }
        }
        return $result
    }
    $forbidden=@('ImageId','InstanceName','StateVolume','StateTarget','Port','EvidenceDirectory','ApproveCreation','NetworkSubnet')
    if (@($Request.BoundKeys | Where-Object { $_ -cin $forbidden }).Count -gt 0 -or
        ($Request.NoBrowser -and $Request.OpenBrowser)) {
        return [pscustomobject]@{outcome='BLOCKED';code='owned_manifest_override_rejected';exit_code=1}
    }
    return Invoke-NexusOwnedManagement $Request.Operation $Request.OwnershipManifest `
        $Request.ApproveManagementChange $Request.OpenBrowser
}

if ($MyInvocation.InvocationName -ne '.') {
    $result=Invoke-NexusOwnedEntry $script:NexusOwnedRequest
    $result | ConvertTo-Json -Depth 12
    exit $result.exit_code
}
