#requires -Version 5.1
<#
Prepare a fresh local candidate at one explicitly selected loopback port.
No Docker, management startup, token access, browser, scan or automatic retry.
Checksums provide local custody only, not publisher authentication.
#>
[CmdletBinding()]
param([int]$Port = 0, [string]$OutputDirectory = '')

function Assert-NexusPortPath {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path) -or $Path -match '(^|[\\/])\.\.([\\/]|$)') {
        throw 'port_path_rejected'
    }
    # Check the requested spelling BEFORE GetFullPath/provider normalization.
    # Win32 aliases can otherwise create a child through a nonmatching prefix.
    foreach ($component in ($Path -split '[\\/]')) {
        if ($component -ceq '.' -or $component -ceq '') { continue }
        if ($component -match '[ .]$' -or
            $component -match '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)') {
            throw 'port_path_rejected'
        }
    }
    $full = [IO.Path]::GetFullPath($Path)
    if ($full -cnotmatch '^[A-Za-z]:\\[A-Za-z0-9_. \\-]+$') { throw 'port_path_rejected' }
    $current = $full
    while ($current) {
        if (Test-Path -LiteralPath $current) {
            $item = Get-Item -LiteralPath $current -Force
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw 'port_linked_path_rejected'
            }
        }
        $parent = [IO.Path]::GetDirectoryName($current)
        if ($parent -ceq $current) { break }
        $current = $parent
    }
    return $full
}

function Read-NexusPortArtifact {
    param([string]$Path)
    [void](Assert-NexusPortPath $Path)
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        if ($stream.Length -lt 1 -or $stream.Length -gt 65536) { throw 'port_artifact_size_rejected' }
        $raw = New-Object byte[] ([int]$stream.Length)
        $offset = 0
        while ($offset -lt $raw.Length) {
            $count = $stream.Read($raw, $offset, $raw.Length - $offset)
            if ($count -eq 0) { throw 'port_artifact_changed' }
            $offset += $count
        }
        if ($stream.ReadByte() -ne -1) { throw 'port_artifact_changed' }
        return ,$raw
    } finally { $stream.Dispose() }
}

function Get-NexusPortDigest {
    param([byte[]]$Bytes)
    $hash = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($hash.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant() }
    finally { $hash.Dispose() }
}

function Write-NexusPortArtifact {
    param([string]$Path, [byte[]]$Bytes)
    $stream = [IO.File]::Open($Path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $stream.Write($Bytes, 0, $Bytes.Length); $stream.Flush($true) }
    finally { $stream.Dispose() }
}

function New-NexusComposePortCandidate {
    param([string]$BundleDirectory, [int]$Port, [string]$OutputDirectory)
    $ErrorActionPreference = 'Stop'
    $selectedPort = $Port
    $code = 'port_bundle_invalid'
    try {
        if ($selectedPort -lt 1024 -or $selectedPort -gt 65535) { throw 'port_rejected' }
        $bundle = Assert-NexusPortPath $BundleDirectory
        $output = Assert-NexusPortPath $OutputDirectory
        if ([string]::Equals($bundle, $output, [StringComparison]::OrdinalIgnoreCase) -or
            $output.StartsWith($bundle.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw 'port_destination_not_disjoint'
        }
        if (Test-Path -LiteralPath $output) { throw 'port_output_exists' }
        if (-not (Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($output)) -PathType Container)) {
            throw 'port_output_parent_missing'
        }
        if (Test-Path -LiteralPath (Join-Path $bundle '.port-preparation-incomplete')) {
            throw 'port_preparation_incomplete'
        }
        $names = @('compose.json', 'Start-NexusManagementCandidate.ps1',
            'Start-NexusComposeCandidate.ps1', 'Prepare-NexusComposePortCandidate.ps1')
        $original = @{}
        foreach ($name in @('candidate.json', 'README.txt') + $names) {
            $original[$name] = Read-NexusPortArtifact (Join-Path $bundle $name)
        }
        $manifest = [Text.Encoding]::UTF8.GetString($original['candidate.json']) | ConvertFrom-Json
        if ($manifest.schema -isnot [int] -or $manifest.schema -ne 1 -or
            $manifest.image_id -cnotmatch '^sha256:[0-9a-f]{64}$' -or
            $manifest.source_commit -cnotmatch '^[0-9a-f]{40}$' -or
            $manifest.port -isnot [int] -or $manifest.port -lt 1024 -or $manifest.port -gt 65535) {
            throw 'port_bundle_invalid'
        }
        if ($manifest.PSObject.Properties.Name -contains 'derivation') { throw 'port_bundle_already_derived' }
        if ($manifest.port -eq $selectedPort) { throw 'port_unchanged' }
        if ((@($manifest.files.PSObject.Properties.Name | Sort-Object) -join '|') -cne
            (@($names | Sort-Object) -join '|')) { throw 'port_bundle_files_rejected' }
        foreach ($name in $names) {
            if ((Get-NexusPortDigest $original[$name]) -cne $manifest.files.$name) {
                throw 'port_bundle_artifact_mismatch'
            }
        }
        $compose = [Text.Encoding]::UTF8.GetString($original['compose.json']) | ConvertFrom-Json
        $service = $compose.services.management
        if ($service.image -cne $manifest.image_id -or
            $compose.name -cne $manifest.instance -or $compose.volumes.state.name -cne $manifest.state_volume -or
            ($service.command -join '|') -cne "--container-gateway|--port|$($manifest.port)" -or
            @($service.ports).Count -ne 1 -or $service.ports[0].target -ne 8766 -or
            $service.ports[0].published -cne [string]$manifest.port -or
            $service.ports[0].host_ip -cne '127.0.0.1' -or $service.ports[0].protocol -cne 'tcp') {
            throw 'port_bundle_contract_mismatch'
        }
        # Load definitions only, after exact artifact checks. Canonical core's
        # dot-source guard does not invoke Docker or launch the product.
        . (Join-Path $bundle 'Start-NexusManagementCandidate.ps1')
        # Use the existing Compose wrapper's descriptor-planning policy. The
        # core's actual-image gate is unchanged; this does not authorize launch.
        $plan = Get-NexusLaunchPlan 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f' `
            $manifest.instance $manifest.state_volume '/var/lib/nexus' $selectedPort
        if ($plan.outcome -eq 'BLOCKED') { throw 'port_bundle_plan_rejected' }
        Test-NexusLoopbackPort $selectedPort

        $previousPort = $manifest.port
        $service.command[2] = [string]$selectedPort
        $service.ports[0].published = [string]$selectedPort
        $encoding = New-Object Text.UTF8Encoding($false)
        $composeBytes = $encoding.GetBytes(($compose | ConvertTo-Json -Depth 30) + "`n")
        $manifest.port = $selectedPort
        $manifest.files.'compose.json' = Get-NexusPortDigest $composeBytes
        $manifest | Add-Member -MemberType NoteProperty -Name derivation -Value ([ordered]@{
            purpose = 'nexus-explicit-compose-port-v1'
            parent_manifest_sha256 = Get-NexusPortDigest $original['candidate.json']
            parent_compose_sha256 = Get-NexusPortDigest $original['compose.json']
            previous_port = $previousPort
        })
        # Creation is deliberately non-idempotent: never adopt a racing/existing
        # destination. A failed partial copy is retained, marked and not launched.
        [void](New-Item -Path $output -ItemType Directory -ErrorAction Stop)
        $marker = Join-Path $output '.port-preparation-incomplete'
        Write-NexusPortArtifact $marker $encoding.GetBytes("incomplete`n")
        foreach ($name in $names) {
            $bytes = if ($name -ceq 'compose.json') { $composeBytes } else { $original[$name] }
            Write-NexusPortArtifact (Join-Path $output $name) $bytes
        }
        Write-NexusPortArtifact (Join-Path $output 'README.txt') $original['README.txt']
        Write-NexusPortArtifact (Join-Path $output 'candidate.json') $encoding.GetBytes(
            ($manifest | ConvertTo-Json -Depth 30) + "`n")
        [IO.File]::Delete($marker)
        return [pscustomobject]@{ outcome = 'PREPARED'; code = 'explicit_port_bundle_prepared'; exit_code = 0
            port = $selectedPort; url = "http://127.0.0.1:$selectedPort"; launch_authorized = $false
            health_verified = $false; persistence_verified = $false
            recovery = 'Review the derived bundle, then separately approve its normal launch. Port availability is rechecked at launch.' }
    } catch {
        $allowed = @('port_rejected', 'port_path_rejected', 'port_linked_path_rejected',
            'port_destination_not_disjoint', 'port_output_exists', 'port_output_parent_missing',
            'port_preparation_incomplete', 'port_bundle_already_derived', 'port_unchanged',
            'port_bundle_files_rejected', 'port_bundle_artifact_mismatch', 'port_bundle_contract_mismatch',
            'port_bundle_plan_rejected', 'loopback_port_unavailable', 'port_artifact_size_rejected', 'port_artifact_changed')
        if ($allowed -ccontains $_.Exception.Message) { $code = $_.Exception.Message }
        return [pscustomobject]@{ outcome = 'BLOCKED'; code = $code; exit_code = 1
            launch_authorized = $false; health_verified = $false; persistence_verified = $false
            recovery = 'Preserve the original and any partial output. Choose one explicit available port and a fresh disjoint destination; no resource was launched or adopted.' }
    }
}

if ($MyInvocation.InvocationName -ne '.') {
    $result = New-NexusComposePortCandidate $PSScriptRoot $Port $OutputDirectory
    $result | ConvertTo-Json -Depth 8
    exit $result.exit_code
}
