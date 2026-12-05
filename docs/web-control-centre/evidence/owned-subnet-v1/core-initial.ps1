#requires -Version 5.1
<#
.SYNOPSIS
Fresh-instance Windows/Docker Desktop candidate; not a released installer.
.DESCRIPTION
Qualified only for the explicit local images below, Linux/amd64 and G: storage.
No Python, checkout import, pull, adoption, update, reset or data deletion.
Run without -ApproveCreation to review the plan. Consent applies to this fresh
volume/container/network and loopback publication only. EvidenceDirectory must
be new; a saved plan/evidence file never authorizes resume or overwrite.
The one-time token remains in the application's private file. It is never
copied, put in a URL, printed, logged or placed on the clipboard by this script.
#>
[CmdletBinding()]
param(
    [string]$ImageId = '',
    [string]$InstanceName = '',
    [string]$StateVolume = '',
    [string]$StateTarget = '/var/lib/nexus',
    [int]$Port = 8765,
    [string]$EvidenceDirectory = '',
    [switch]$ApproveCreation,
    [switch]$NoBrowser,
    [switch]$CheckPrerequisites,
    [string]$NetworkSubnet = ''
)

function Get-NexusCandidateSubnet {
    param($Value)
    if ($Value -isnot [string] -or $Value -cnotmatch '^([0-9.]+)/28$') { throw 'candidate_subnet_rejected' }
    $address = $null
    if (-not [Net.IPAddress]::TryParse($Matches[1], [ref]$address) -or
        $address.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or
        -not [string]::Equals($Value, ($address.ToString() + '/28'), [StringComparison]::Ordinal)) {
        throw 'candidate_subnet_rejected'
    }
    $bytes = $address.GetAddressBytes()
    $private = $bytes[0] -eq 10 -or ($bytes[0] -eq 172 -and $bytes[1] -ge 16 -and $bytes[1] -le 31) -or
        ($bytes[0] -eq 192 -and $bytes[1] -eq 168)
    if (-not $private -or $bytes[3] % 16 -ne 0) { throw 'candidate_subnet_rejected' }
    return $Value
}

function Assert-NexusCandidateSubnetBinding {
    param($Info, [string]$Subnet)
    if (-not $Subnet) { return }
    $Subnet = Get-NexusCandidateSubnet $Subnet
    $configs = @($Info.IPAM.Config)
    $parts = ($Subnet.Split('/')[0]).Split('.')
    $gateway = '{0}.{1}.{2}.{3}' -f $parts[0], $parts[1], $parts[2], ([int]$parts[3] + 1)
    if (-not [string]::Equals($Info.Driver, 'bridge', [StringComparison]::Ordinal) -or
        $Info.EnableIPv6 -isnot [bool] -or $Info.EnableIPv6 -ne $false -or
        -not [string]::Equals($Info.IPAM.Driver, 'default', [StringComparison]::Ordinal) -or $configs.Count -ne 1 -or
        -not [string]::Equals($configs[0].Subnet, $Subnet, [StringComparison]::Ordinal) -or
        -not [string]::Equals($configs[0].Gateway, $gateway, [StringComparison]::Ordinal)) {
        throw 'candidate_subnet_binding_mismatch'
    }
}

function Get-NexusLaunchPlan {
    param($ImageId, $InstanceName, $StateVolume, $StateTarget, $Port, $NetworkSubnet = '')
    $code = ''
    if ([string]::IsNullOrEmpty($StateVolume)) { $code = 'explicit_state_volume_missing' }
    elseif ($StateTarget -cne '/var/lib/nexus') { $code = 'state_destination_mismatch' }
    elseif ($StateVolume -cnotmatch '^nexus-[a-z0-9][a-z0-9_.-]{0,70}$') { $code = 'state_name_rejected' }
    elseif ($InstanceName -cnotmatch '^nexus-[a-z0-9][a-z0-9-]{0,55}$') { $code = 'instance_name_rejected' }
    elseif ($Port -lt 1024 -or $Port -gt 65535) { $code = 'port_rejected' }
    elseif ($ImageId -isnot [string] -or
        (-not [string]::Equals($ImageId, 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f', [StringComparison]::Ordinal) -and
         -not [string]::Equals($ImageId, 'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1', [StringComparison]::Ordinal) -and
         -not [string]::Equals($ImageId, 'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14', [StringComparison]::Ordinal))) {
        $code = 'image_not_qualified'
    }
    if (-not $code -and $NetworkSubnet) {
        try { $NetworkSubnet = Get-NexusCandidateSubnet $NetworkSubnet }
        catch { $code = 'network_subnet_rejected' }
    }
    if ($code) { return [pscustomobject]@{ outcome = 'BLOCKED'; code = $code; exit_code = 1
        recovery = 'Choose the explicit fresh named state, canonical target and qualified local image; nothing was created.' } }
    $plan = [pscustomobject]@{
        outcome = 'PLAN_ONLY'; code = 'explicit_named_state_declared'; exit_code = 0
        image = $ImageId; container = "$InstanceName-management"; volume = $StateVolume
        network = "$InstanceName-network"; state_target = '/var/lib/nexus'
        port = $Port; url = "http://127.0.0.1:$Port"
        launch_authorized = $false; health_verified = $false; persistence_verified = $false
    }
}

function Assert-NexusCandidate {
    param([bool]$Condition, [string]$Code)
    if (-not $Condition) { throw $Code }
}

function Write-NexusCandidateEvent {
    param($Value)
    if ($script:NexusEvidence) {
        [IO.File]::AppendAllText((Join-Path $script:NexusEvidence 'events-private.jsonl'),
            (($Value | ConvertTo-Json -Depth 30 -Compress) + "`n"), (New-Object Text.UTF8Encoding($false)))
    } else {
        $script:NexusEventBuffer.Add($Value)
    }
}

function ConvertTo-NexusNativeArgument {
    param([string]$Value)
    # Windows CommandLineToArgvW quoting, including trailing slashes/quotes.
    return '"' + ([regex]::Replace(
        ([regex]::Replace($Value, '(\\*)"', '$1$1\"')), '(\\+)$', '$1$1')) + '"'
}

function Invoke-NexusDocker {
    param([string[]]$Arguments)
    $start = New-Object Diagnostics.ProcessStartInfo
    $start.FileName = 'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
    $all = @('--context', 'desktop-linux') + $Arguments
    $start.Arguments = (($all | ForEach-Object { ConvertTo-NexusNativeArgument $_ }) -join ' ')
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.StandardOutputEncoding = [Text.Encoding]::UTF8
    $start.StandardErrorEncoding = [Text.Encoding]::UTF8
    $process = New-Object Diagnostics.Process
    $process.StartInfo = $start
    try {
        try { Assert-NexusCandidate ($process.Start()) 'docker_client_start_failed' }
        catch { throw 'docker_client_unavailable' }
        $out = $process.StandardOutput.ReadToEndAsync()
        $err = $process.StandardError.ReadToEndAsync()
        $finished = $process.WaitForExit(45000)
        if (-not $finished) {
            $process.Kill()
            [void]$process.WaitForExit(5000)
        }
        [void]$out.Wait(5000)
        [void]$err.Wait(5000)
        $result = [pscustomobject]@{
            exit_code = $(if ($finished) { $process.ExitCode } else { -1 })
            timed_out = (-not $finished)
            stdout = $(if ($out.IsCompleted) { $out.Result } else { '' })
            stderr = $(if ($err.IsCompleted) { $err.Result } else { '' })
        }
        Write-NexusCandidateEvent @{ kind = 'docker'; arguments = $all; result = $result }
        return $result
    } finally { $process.Dispose() }
}

function Invoke-NexusCheckedDocker {
    param([string[]]$Arguments)
    $result = Invoke-NexusDocker $Arguments
    Assert-NexusCandidate (($result.exit_code -eq 0) -and (-not $result.timed_out)) 'docker_operation_uncertain'
    return $result.stdout
}

function Get-NexusDockerObject {
    param([string]$Kind, [string]$Name)
    $result = Invoke-NexusDocker @($Kind, 'inspect', $Name, '--format', '{{json .}}')
    if ($result.exit_code -eq 0 -and -not $result.timed_out) {
        return ($result.stdout | ConvertFrom-Json)
    }
    $message = $result.stderr.Trim().ToLowerInvariant()
    $escaped = [regex]::Escape($Name.ToLowerInvariant())
    $absent = switch ($Kind) {
        'container' { "^error response from daemon: no such container: ${escaped}$" }
        'volume' { "^error response from daemon: get ${escaped}: no such volume$" }
        'network' { "^error response from daemon: network ${escaped} not found$" }
        default { throw 'unqualified_resource_kind' }
    }
    if (-not $result.timed_out -and $message -match $absent) {
        return $null
    }
    throw 'resource_inspection_unknown'
}

function Test-NexusCandidateStorage {
    param([string]$Directory, [bool]$RequireFreeSpace = $true)
    Assert-NexusCandidate ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) 'windows_host_required'
    Assert-NexusCandidate ([IntPtr]::Size -eq 8) 'host_arch_not_qualified'
    $full = [IO.Path]::GetFullPath($Directory)
    Assert-NexusCandidate ($full.StartsWith('G:\', [StringComparison]::OrdinalIgnoreCase)) 'g_evidence_required'
    Assert-NexusCandidate ($full -notmatch '[*?\[\]]') 'evidence_path_not_qualified'
    $parent = Split-Path $full -Parent
    Assert-NexusCandidate (Test-Path -LiteralPath $parent -PathType Container) 'evidence_parent_missing'
    $at = Get-Item -LiteralPath $parent -ErrorAction Stop
    while ($at) {
        Assert-NexusCandidate (($at.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) 'evidence_reparse_rejected'
        $at = $at.Parent
    }
    if ($RequireFreeSpace) {
        Assert-NexusCandidate ((New-Object IO.DriveInfo('G:\')).AvailableFreeSpace -ge 10GB) 'g_storage_insufficient'
    }
    $backend = @(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss' -ErrorAction Stop |
        ForEach-Object { Get-ItemProperty $_.PSPath } | Where-Object { $_.DistributionName -eq 'docker-desktop' })
    Assert-NexusCandidate ($backend.Count -gt 0) 'docker_storage_unverified'
    foreach ($entry in $backend) {
        Assert-NexusCandidate ($entry.BasePath -match '(?i)(^|[?\\])G:\\') 'docker_storage_not_g'
    }
    # OS-known folder, not caller-overridden LOCALAPPDATA (same boundary as the
    # existing Python qualification guard). Add-Type's temp stays in child TMP.
    if (-not ('NexusCandidateKnownFolder' -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class NexusCandidateKnownFolder {
    [DllImport("shell32.dll", CharSet=CharSet.Unicode)]
    public static extern int SHGetFolderPathW(IntPtr a, int b, IntPtr c, int d, StringBuilder e);
}
'@
    }
    $folder = New-Object Text.StringBuilder(32768)
    Assert-NexusCandidate ([NexusCandidateKnownFolder]::SHGetFolderPathW([IntPtr]::Zero, 0x1C, [IntPtr]::Zero, 0, $folder) -eq 0) 'known_folder_unknown'
    $legacy = Join-Path $folder.ToString() 'Docker\wsl'
    if (Test-Path -LiteralPath $legacy) {
        Assert-NexusCandidate (@(Get-ChildItem -LiteralPath $legacy -Filter '*.vhdx' -Recurse -File -ErrorAction Stop).Count -eq 0) 'default_c_docker_vhd_present'
    }
    Assert-NexusCandidate (@(Get-ChildItem 'G:\Docker' -Filter 'docker_data.vhdx' -Recurse -File -ErrorAction Stop).Count -gt 0) 'g_docker_data_unobserved'
}

function Test-NexusLoopbackPort {
    param([int]$Port)
    $probe = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, $Port)
    $probe.Server.ExclusiveAddressUse = $true
    try { $probe.Start() } catch { throw 'loopback_port_unavailable' } finally { $probe.Stop() }
}

function Assert-NexusStoppedBinding {
    param($Info, $Plan, [string]$Nonce, [string]$ExpectedId = '', [bool]$ExpectedRunning = $false)
    Assert-NexusCandidate ($null -ne $Info) 'container_absent'
    Assert-NexusCandidate ($Info.Name -ceq ('/' + $Plan.container) -and $Info.Id -cmatch '^[0-9a-f]{64}$') 'container_identity_mismatch'
    if ($ExpectedId) { Assert-NexusCandidate ($Info.Id -ceq $ExpectedId) 'container_replaced' }
    Assert-NexusCandidate ($Info.Image -ceq $Plan.image -and $Info.Config.Labels.'nexus.qualification.session' -ceq $Nonce) 'container_ownership_mismatch'
    Assert-NexusCandidate ($Info.State.Running -is [bool] -and $Info.State.Running -eq $ExpectedRunning) 'container_running_state_mismatch'
    Assert-NexusCandidate ($Info.Config.User -ceq '10001:10001') 'container_user_mismatch'
    Assert-NexusCandidate (($Info.Config.Entrypoint -join '|') -ceq 'nexus-management') 'entrypoint_mismatch'
    Assert-NexusCandidate (($Info.Config.Cmd -join '|') -ceq "--container-gateway|--port|$($Plan.port)") 'command_mismatch'
    Assert-NexusCandidate ($Info.Config.WorkingDir -ceq '/var/lib/nexus') 'workdir_mismatch'
    $state = @($Info.Config.Env | Where-Object { $_ -clike 'NEXUS_STATE_DIR=*' })
    Assert-NexusCandidate ($state.Count -eq 1 -and $state[0] -ceq 'NEXUS_STATE_DIR=/var/lib/nexus') 'effective_state_mismatch'
    $hostConfig = $Info.HostConfig
    Assert-NexusCandidate ($hostConfig.ReadonlyRootfs -is [bool] -and $hostConfig.ReadonlyRootfs -eq $true -and
        $hostConfig.Privileged -is [bool] -and $hostConfig.Privileged -eq $false) 'root_security_mismatch'
    Assert-NexusCandidate (($hostConfig.CapDrop -join '|') -ceq 'ALL' -and @($hostConfig.CapAdd | Where-Object { $null -ne $_ }).Count -eq 0) 'capability_mismatch'
    Assert-NexusCandidate (@($hostConfig.SecurityOpt).Count -eq 1 -and $hostConfig.SecurityOpt[0] -ceq 'no-new-privileges:true') 'privilege_escalation_mismatch'
    Assert-NexusCandidate (@($hostConfig.Devices | Where-Object { $null -ne $_ }).Count -eq 0 -and
        @($hostConfig.DeviceRequests | Where-Object { $null -ne $_ }).Count -eq 0) 'device_or_bind_rejected'
    $binds = @()
    if ($null -ne $hostConfig.Binds) { $binds = @($hostConfig.Binds) }
    # Compose may encode a named volume in Binds, not a host-path mount.
    # Keep the raw representation and require the independent actual Mounts
    # type/name/destination/RW proof below; never accept a host bind or shadow.
    Assert-NexusCandidate ($binds.Count -eq 0 -or (
        $hostConfig.Binds -is [Array] -and $binds.Count -eq 1 -and
        $Plan.volume -cmatch '\Anexus-[a-z0-9][a-z0-9_.-]{0,70}\z' -and
        $binds[0] -is [string] -and $binds[0] -ceq "$($Plan.volume):/var/lib/nexus:rw" -and
        @($hostConfig.Mounts | Where-Object { $null -ne $_ }).Count -eq 0
    )) 'device_or_bind_rejected'
    $tmpfs = @($hostConfig.Tmpfs.PSObject.Properties)
    Assert-NexusCandidate ($tmpfs.Count -eq 1 -and $tmpfs[0].Name -ceq '/tmp' -and
        $tmpfs[0].Value -ceq 'rw,noexec,nosuid,size=32m') 'tmpfs_mismatch'
    Assert-NexusCandidate ($hostConfig.PidsLimit -eq 128 -and $hostConfig.Memory -eq 536870912 -and
        $hostConfig.NanoCpus -eq 1000000000) 'resource_limit_mismatch'
    $ports = @($hostConfig.PortBindings.PSObject.Properties)
    $binding = @($hostConfig.PortBindings.'8766/tcp')
    Assert-NexusCandidate ($ports.Count -eq 1 -and $ports[0].Name -ceq '8766/tcp' -and $binding.Count -eq 1 -and
        $binding[0].HostIp -ceq '127.0.0.1' -and $binding[0].HostPort -ceq [string]$Plan.port) 'publication_mismatch'
    $mounts = @($Info.Mounts)
    Assert-NexusCandidate ($mounts.Count -eq 1 -and $mounts[0].Type -ceq 'volume' -and
        $mounts[0].Name -ceq $Plan.volume -and $mounts[0].Destination -ceq '/var/lib/nexus' -and
        $mounts[0].RW -is [bool] -and $mounts[0].RW -eq $true) 'observed_state_volume_mismatch'
    Assert-NexusCandidate ($hostConfig.NetworkMode -ceq $Plan.network) 'network_mismatch'
    $networks = @($Info.NetworkSettings.Networks.PSObject.Properties)
    Assert-NexusCandidate ($networks.Count -eq 1 -and $networks[0].Name -ceq $Plan.network) 'network_membership_mismatch'
}

function Test-NexusManagementHealth {
    param([string]$Url)
    $request = [Net.HttpWebRequest]::Create($Url + '/health')
    $request.Proxy = $null
    $request.AllowAutoRedirect = $false
    $request.Timeout = 2000
    $request.Headers['Origin'] = $Url
    $response = $null
    try {
        $response = $request.GetResponse()
        $buffer = New-Object byte[] 2049
        $stream = $response.GetResponseStream()
        $count = 0
        while ($count -lt $buffer.Length) {
            $n = $stream.Read($buffer, $count, $buffer.Length - $count)
            if ($n -eq 0) { break }
            $count += $n
        }
        if ($count -gt 2048 -or [int]$response.StatusCode -ne 200) { return $false }
        $value = [Text.Encoding]::UTF8.GetString($buffer, 0, $count) | ConvertFrom-Json
        return (@($value.PSObject.Properties).Count -eq 1 -and $value.management -ceq 'available')
    } catch { return $false }
    finally { if ($response) { $response.Dispose() } }
}

function Open-NexusCandidateBrowser { param([string]$Url) Start-Process -FilePath $Url | Out-Null }

function Test-NexusCandidatePrerequisites {
    param($Plan, $ImageId, $Port, $EvidenceDirectory)
    # Shared with actual creation. No resource mutation or persistent authority.
    $script:NexusPrerequisitePhase = 'storage'
    Test-NexusCandidateStorage $EvidenceDirectory
    Assert-NexusCandidate (-not (Test-Path -LiteralPath $EvidenceDirectory)) 'evidence_exists_refuse_resume'
    $script:NexusPrerequisitePhase = 'context'
    Assert-NexusCandidate (-not $env:DOCKER_HOST) 'docker_host_override_rejected'
    $context = (Invoke-NexusCheckedDocker @('context', 'inspect', 'desktop-linux', '--format', '{{json .Endpoints.docker.Host}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($context.StartsWith('npipe:////./pipe/')) 'local_context_required'
    $script:NexusPrerequisitePhase = 'engine'
    $server = (Invoke-NexusCheckedDocker @('version', '--format', '{{json .Server}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($server.Os -ceq 'linux' -and $server.Arch -ceq 'amd64') 'server_not_qualified'
    $script:NexusPrerequisitePhase = 'image'
    $image = (Invoke-NexusCheckedDocker @('image', 'inspect', $ImageId, '--format', '{{json .}}')) | ConvertFrom-Json
    Assert-NexusCandidate ($image.Id -ceq $ImageId -and $image.Os -ceq 'linux' -and $image.Architecture -ceq 'amd64') 'image_identity_mismatch'
    Assert-NexusCandidate ($image.Config.User -ceq '10001:10001' -and
        ($image.Config.Entrypoint -join '|') -ceq 'nexus-management' -and
        $image.Config.WorkingDir -ceq '/var/lib/nexus') 'image_contract_mismatch'
    $script:NexusPrerequisitePhase = 'resource_names'
    foreach ($pair in @(@('container', $plan.container), @('volume', $plan.volume), @('network', $plan.network))) {
        Assert-NexusCandidate ($null -eq (Get-NexusDockerObject $pair[0] $pair[1])) 'existing_resource_refuse_adoption'
    }
    $script:NexusPrerequisitePhase = 'port'
    Test-NexusLoopbackPort $Port
    $script:NexusPrerequisitePhase = 'complete'
}

function Get-NexusPrerequisiteRecovery {
    param([string]$Phase)
    switch -CaseSensitive ($Phase) {
        'storage' { return 'Use a new G: evidence directory with an existing non-linked parent and at least 10 GiB free. This candidate requires existing Docker data on G:; it will not move data or change permissions.' }
        'context' { return 'Use the existing local Docker Desktop context without a DOCKER_HOST override. This check will not switch or start infrastructure.' }
        'engine' { return 'The existing Linux/amd64 Docker engine and Compose must be available. This check will not install, start or reconfigure them.' }
        'image' { return 'The exact qualified image must already exist locally with the expected unprivileged entry point. Do not substitute a tag or pull an unverified image.' }
        'resource_names' { return 'A requested name exists or absence is unverified. Preserve existing resources and choose a fresh instance and state name; no adoption or reset is performed.' }
        'port' { return 'The requested loopback port is unavailable or unverified. Preserve the listener and use explicit port preparation; no automatic port selection is performed.' }
        default { return 'Prerequisites could not be verified. Nothing was created; review this candidate before any explicit creation approval.' }
    }
    if ($NetworkSubnet) { $plan | Add-Member NoteProperty network_subnet $NetworkSubnet }
    return $plan
}

function Get-NexusNetworkCreateArguments {
    param($Plan, [string]$Nonce)
    $arguments = @('network', 'create', '--label', "nexus.qualification.session=$Nonce")
    if ($Plan.PSObject.Properties.Name -ccontains 'network_subnet') {
        $arguments += @('--subnet', (Get-NexusCandidateSubnet $Plan.network_subnet))
    }
    return ,($arguments + @($Plan.network))
}
function Invoke-NexusManagementCandidate {
    param($ImageId, $InstanceName, $StateVolume, $StateTarget, $Port, $EvidenceDirectory,
          [bool]$ApproveCreation, [bool]$NoBrowser, [bool]$CheckPrerequisites = $false,
          $NetworkSubnet = '')
    $ErrorActionPreference = 'Stop'
    $script:NexusEvidence = $null
    $script:NexusEventBuffer = New-Object Collections.Generic.List[object]
    if ($CheckPrerequisites -and $ApproveCreation) {
        return [pscustomobject]@{outcome='BLOCKED';code='preflight_creation_conflict';exit_code=1
            recovery='Check prerequisites and approve creation as separate actions; neither was performed.'
            creation_authorized=$false;resources_created=$false;health_verified=$false}
    }
    $plan = Get-NexusLaunchPlan $ImageId $InstanceName $StateVolume $StateTarget $Port $NetworkSubnet
    if ($plan.outcome -eq 'BLOCKED') { return $plan }
    if ($CheckPrerequisites) {
        $script:NexusPrerequisitePhase = 'unknown'
        try {
            Test-NexusCandidatePrerequisites $plan $ImageId $Port $EvidenceDirectory
            return [pscustomobject]@{outcome='PREREQUISITES_VERIFIED';code='snapshot_only_review_then_approve'
                exit_code=0;plan=$plan;creation_authorized=$false;resources_created=$false
                health_verified=$false;protected_first_access_verified=$false
                recovery='This snapshot reserves nothing and grants no launch authority. Review and explicitly approve fresh creation; all checks run again.'}
        } catch {
            $phase = $script:NexusPrerequisitePhase
            if ($phase -cnotin @('storage','context','engine','image','resource_names','port')) { $phase = 'unknown' }
            return [pscustomobject]@{outcome='BLOCKED';code=('prerequisite_'+$phase+'_failed')
                exit_code=1;phase=$phase;recovery=(Get-NexusPrerequisiteRecovery $phase)
                creation_authorized=$false;resources_created=$false;health_verified=$false}
        } finally { $script:NexusEventBuffer.Clear() }
    }
    if (-not $ApproveCreation) {
        return [pscustomobject]@{ outcome = 'CONSENT_REQUIRED'; code = 'review_then_approve_fresh_creation'
            plan = $plan; exit_code = 2 }
    }
    $nonce = [Guid]::NewGuid().ToString('N')
    $id = ''
    $volumeAttempted = $false
    $networkAttempted = $false
    $containerAttempted = $false
    try {
        Test-NexusCandidatePrerequisites $plan $ImageId $Port $EvidenceDirectory
        New-Item -ItemType Directory -Path $EvidenceDirectory -ErrorAction Stop | Out-Null
        $script:NexusEvidence = $EvidenceDirectory
        foreach ($buffered in $script:NexusEventBuffer.ToArray()) { Write-NexusCandidateEvent $buffered }
        $script:NexusEventBuffer.Clear()
        Write-NexusCandidateEvent @{ kind = 'consent'; approved_creation = $true; plan = $plan; nonce = $nonce }
        $volumeAttempted = $true
        [void](Invoke-NexusCheckedDocker @('volume', 'create', '--label', "nexus.qualification.session=$nonce", $plan.volume))
        $volume = Get-NexusDockerObject 'volume' $plan.volume
        Assert-NexusCandidate ($volume.Name -ceq $plan.volume -and $volume.Labels.'nexus.qualification.session' -ceq $nonce) 'volume_ownership_mismatch'
        $networkAttempted = $true
        [void](Invoke-NexusCheckedDocker (Get-NexusNetworkCreateArguments $plan $nonce))
        $network = Get-NexusDockerObject 'network' $plan.network
        Assert-NexusCandidate ($network.Name -ceq $plan.network -and $network.Labels.'nexus.qualification.session' -ceq $nonce) 'network_ownership_mismatch'
        Assert-NexusCandidateSubnetBinding $network $plan.network_subnet
        $containerAttempted = $true
        [void](Invoke-NexusCheckedDocker @('container', 'create', '--pull=never', '--name', $plan.container,
            '--label', "nexus.qualification.session=$nonce", '--network', $plan.network,
            '--user', '10001:10001', '--read-only', '--cap-drop', 'ALL',
            '--security-opt', 'no-new-privileges:true', '--pids-limit', '128',
            '--memory', '512m', '--cpus', '1', '--tmpfs', '/tmp:rw,noexec,nosuid,size=32m',
            '--publish', "127.0.0.1:$($plan.port):8766", '--mount',
            "type=volume,source=$($plan.volume),target=/var/lib/nexus",
            $ImageId, '--container-gateway', '--port', [string]$Port))
        $info = Get-NexusDockerObject 'container' $plan.container
        Assert-NexusStoppedBinding $info $plan $nonce
        $id = $info.Id
        Write-NexusCandidateEvent @{ kind = 'stopped_binding_verified'; id = $id; volume = $plan.volume }
        [void](Invoke-NexusCheckedDocker @('container', 'start', $id))
        $healthy = $false
        for ($i = 0; $i -lt 40; $i++) {
            $info = Get-NexusDockerObject 'container' $plan.container
            Assert-NexusCandidate ($info.Id -ceq $id -and $info.Image -ceq $ImageId -and
                $info.Config.Labels.'nexus.qualification.session' -ceq $nonce -and
                $info.State.Running -is [bool] -and $info.State.Running -eq $true) 'started_container_identity_or_liveness_failed'
            if (Test-NexusManagementHealth $plan.url) { $healthy = $true; break }
            Start-Sleep -Milliseconds 250
        }
        Assert-NexusCandidate $healthy 'management_health_unverified'
        Write-NexusCandidateEvent @{ kind = 'management_health_verified'; url = $plan.url }
        $browser = 'suppressed'
        if (-not $NoBrowser) {
            try { Open-NexusCandidateBrowser $plan.url; $browser = 'request_sent' }
            catch { $browser = 'open_failed_use_verified_url' }
        }
        $result = [pscustomobject]@{
            outcome = 'MANAGEMENT_HEALTH_VERIFIED'; code = 'protected_login_still_required'; exit_code = 0
            url = $plan.url; container = $plan.container; container_id = $id; volume = $plan.volume
            nonce = $nonce; state_binding_verified = $true; health_verified = $true
            persistence_verified = $false; browser_handling = $browser
            token_file = '/var/lib/nexus/bootstrap-token'
            token_handling = 'Existing private container file fallback only; token not copied or disclosed.'
        }
        Write-NexusCandidateEvent @{ kind = 'result'; result = $result }
        return $result
    } catch {
        $code = $_.Exception.Message
        if ($code -cnotmatch '^[a-z_]+$') { $code = 'candidate_operation_failed' }
        $cleanup = 'no_container_attempt'
        $custody = @{}
        foreach ($pair in @(@('volume', $volumeAttempted, $plan.volume), @('network', $networkAttempted, $plan.network))) {
            if ($pair[1]) {
                try {
                    $partial = Get-NexusDockerObject $pair[0] $pair[2]
                    if ($null -eq $partial) { $custody[$pair[0]] = 'confirmed_absent' }
                    else {
                        Assert-NexusCandidate ($partial.Name -ceq $pair[2] -and
                            $partial.Labels.'nexus.qualification.session' -ceq $nonce) 'partial_ownership_refused'
                        $custody[$pair[0]] = 'owned_retained'
                    }
                } catch { $custody[$pair[0]] = 'unknown_or_refused' }
            }
        }
        if ($containerAttempted) {
            try {
                $current = Get-NexusDockerObject 'container' $plan.container
                if ($null -eq $current) { $cleanup = 'container_confirmed_absent' }
                else {
                    Assert-NexusCandidate ($current.Name -ceq ('/' + $plan.container) -and $current.Id -cmatch '^[0-9a-f]{64}$' -and
                        $current.Image -ceq $ImageId -and $current.Config.Labels.'nexus.qualification.session' -ceq $nonce) 'cleanup_ownership_refused'
                    if ($id) { Assert-NexusCandidate ($current.Id -ceq $id) 'cleanup_identity_refused' }
                    Assert-NexusCandidate ($current.State.Running -is [bool]) 'cleanup_state_unknown'
                    if ($current.State.Running -eq $true) {
                        [void](Invoke-NexusCheckedDocker @('container', 'stop', '--time', '10', $current.Id))
                    }
                    $after = Get-NexusDockerObject 'container' $plan.container
                    Assert-NexusCandidate ($after.Id -ceq $current.Id -and
                        $after.State.Running -is [bool] -and $after.State.Running -eq $false) 'cleanup_unconfirmed'
                    $cleanup = 'owned_container_nonrunning_retained'
                }
            } catch { $cleanup = 'unknown_or_refused_requires_owned_resource_review' }
        }
        $recovery = 'Review prerequisites and retained private evidence. No success is claimed; no state was deleted.'
        if ($code -eq 'existing_resource_refuse_adoption') {
            $recovery = 'A requested name exists. Preserve it: this candidate cannot adopt, reset or repair existing instances.'
        } elseif ($code -eq 'docker_operation_uncertain') {
            $recovery = 'Do not blindly retry or create new storage. Review the exact labelled resources retained in private evidence.'
        } elseif ($code -eq 'evidence_exists_refuse_resume') {
            $recovery = 'Existing evidence is not resume authority. Review that attempt and its partial resources before another action.'
        } elseif ($code -eq 'docker_client_unavailable') {
            $recovery = 'The existing Docker Desktop client/engine prerequisite is unavailable. This candidate will not install or start infrastructure.'
        } elseif ($code -eq 'loopback_port_unavailable') {
            $recovery = 'The requested loopback port is unavailable. Preserve the existing listener and choose an explicitly unused port.'
        }
        $result = [pscustomobject]@{ outcome = 'BLOCKED'; code = $code; exit_code = 1; recovery = $recovery
            cleanup = $cleanup; partial_custody = $custody; resources_retained = $true; health_verified = $false
            persistence_verified = $false }
        try { Write-NexusCandidateEvent @{ kind = 'blocked'; result = $result } } catch { }
        return $result
    } finally { $script:NexusEvidence = $null }
}

if ($MyInvocation.InvocationName -ne '.') {
    $result = Invoke-NexusManagementCandidate $ImageId $InstanceName $StateVolume $StateTarget $Port `
        $EvidenceDirectory ([bool]$ApproveCreation) ([bool]$NoBrowser) ([bool]$CheckPrerequisites) $NetworkSubnet
    $result | ConvertTo-Json -Depth 12
    exit $result.exit_code
}
