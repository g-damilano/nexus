#requires -Version 5.1
<#
Local source-free candidate, not a released installer.
Only Compose stopped creation replaces the existing qualified adapter seam.
No new authentication/token policy, lifecycle writer or host Python dependency.
#>
[CmdletBinding()]
param([switch]$ApproveCreation, [string]$EvidenceDirectory = '', [switch]$NoBrowser,
      [switch]$CheckPrerequisites)

$ErrorActionPreference = 'Stop'
$requestedConsent = [bool]$ApproveCreation
$requestedEvidence = $EvidenceDirectory
$requestedNoBrowser = [bool]$NoBrowser
$requestedCheckPrerequisites = [bool]$CheckPrerequisites

function Get-NexusComposeSubnet {
    param($Value)
    return (Get-NexusCandidateSubnet $Value)
}

function Assert-NexusComposeSubnetBinding {
    param($Info, [string]$Subnet)
    Assert-NexusCandidateSubnetBinding $Info $Subnet
}

function Assert-NexusComposeImageBinding {
    param($Manifest)
    $image95 = 'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
    $wheel95 = '302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33'
    if ($Manifest.image_id -ceq $image95 -or $Manifest.wheel_sha256 -ceq $wheel95) {
        if (-not [string]::Equals($Manifest.image_id, $image95, [StringComparison]::Ordinal) -or
            -not [string]::Equals($Manifest.wheel_sha256, $wheel95, [StringComparison]::Ordinal) -or
            @($Manifest.package_sha256.PSObject.Properties).Count -ne 95) {
            throw 'bundle_image_artifact_binding_mismatch'
        }
    }
}

try {
    $bundle = $PSScriptRoot
    if (Test-Path -LiteralPath (Join-Path $bundle '.port-preparation-incomplete')) { throw 'bundle_preparation_incomplete' }
    $manifest = Get-Content -LiteralPath (Join-Path $bundle 'candidate.json') -Raw | ConvertFrom-Json
    if ($manifest.schema -ne 1 -or $manifest.image_id -cnotmatch '^sha256:[0-9a-f]{64}$') { throw 'bundle_manifest_rejected' }
    Assert-NexusComposeImageBinding $manifest
    $requestedSubnet = ''
    if ($manifest.PSObject.Properties.Name -ccontains 'network_subnet') {
        $requestedSubnet = $manifest.network_subnet
    }
    foreach ($name in @('compose.json', 'Start-NexusManagementCandidate.ps1', 'Start-NexusComposeCandidate.ps1')) {
        $hash = (Get-FileHash -LiteralPath (Join-Path $bundle $name) -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($hash -cne $manifest.files.$name) { throw 'bundle_artifact_mismatch' }
    }
    # Validate exact serialized artifact inputs before loading any controlling code.
    $compose = Get-Content -LiteralPath (Join-Path $bundle 'compose.json') -Raw | ConvertFrom-Json
    if ($compose.services.management.image -cne $manifest.image_id -or
        $compose.volumes.state.name -cne $manifest.state_volume -or
        $compose.services.management.command[2] -cne [string]$manifest.port -or
        $compose.name -cne $manifest.instance) { throw 'bundle_contract_mismatch' }
    . (Join-Path $bundle 'Start-NexusManagementCandidate.ps1')
    if ($manifest.PSObject.Properties.Name -ccontains 'network_subnet') {
        $requestedSubnet = Get-NexusComposeSubnet $requestedSubnet
    }
    $script:BundleManifest = $manifest
    $script:BundlePath = $bundle
    $script:BundleNetworkSubnet = $requestedSubnet
    $script:OriginalPlan = ${function:Get-NexusLaunchPlan}
    $script:OriginalDocker = ${function:Invoke-NexusDocker}
    $script:OriginalObject = ${function:Get-NexusDockerObject}

    function Get-NexusDockerObject {
        param([string]$Kind, [string]$Name)
        $info = & $script:OriginalObject $Kind $Name
        if ($null -ne $info -and $Kind -cin @('volume', 'network')) {
            Assert-NexusCandidate ($info.Labels.'nexus.bundle.image' -ceq $script:BundleManifest.image_id) 'resource_image_binding_mismatch'
            if ($Kind -ceq 'network') { Assert-NexusComposeSubnetBinding $info $script:BundleNetworkSubnet }
        }
        return $info
    }

    function Get-NexusLaunchPlan {
        param($ImageId, $InstanceName, $StateVolume, $StateTarget, $Port, $NetworkSubnet = '')
        Assert-NexusCandidate ($ImageId -ceq $script:BundleManifest.image_id) 'bundle_image_mismatch'
        Assert-NexusCandidate (-not $NetworkSubnet -or $NetworkSubnet -ceq $script:BundleNetworkSubnet) 'bundle_subnet_input_mismatch'
        $plan = & $script:OriginalPlan $ImageId `
            $InstanceName $StateVolume $StateTarget $Port $script:BundleNetworkSubnet
        if ($plan.outcome -ne 'BLOCKED') { $plan.image = $ImageId }
        return $plan
    }

    function Invoke-NexusDocker {
        param([string[]]$Arguments)
        if ($Arguments.Count -ge 2 -and $Arguments[1] -ceq 'create') {
            if ($Arguments[0] -ceq 'container') {
                # No generic command interception: only the canonical stopped-create seam.
                $labelAt = [Array]::IndexOf($Arguments, '--label')
                Assert-NexusCandidate ($labelAt -ge 0 -and $labelAt + 1 -lt $Arguments.Count) 'compose_session_missing'
                $sessionMatch = [regex]::Match($Arguments[$labelAt + 1], '^nexus\.qualification\.session=([0-9a-f]{32})$')
                Assert-NexusCandidate $sessionMatch.Success 'compose_session_missing'
                $old = $env:NEXUS_BUNDLE_SESSION
                try {
                    $env:NEXUS_BUNDLE_SESSION = $sessionMatch.Groups[1].Value
                    return (& $script:OriginalDocker @('compose', '--project-name', $script:BundleManifest.instance,
                        '--file', (Join-Path $script:BundlePath 'compose.json'), 'create',
                        '--no-build', '--pull', 'never', '--no-recreate', 'management'))
                } finally { $env:NEXUS_BUNDLE_SESSION = $old }
            } elseif ($Arguments[0] -cin @('volume', 'network')) {
                $Arguments = @($Arguments[0], $Arguments[1], '--label',
                    "nexus.bundle.image=$($script:BundleManifest.image_id)") + $Arguments[2..($Arguments.Count - 1)]
                if ($Arguments[0] -ceq 'network' -and $script:BundleNetworkSubnet) {
                    Assert-NexusCandidate ($Arguments[-1] -ceq ($script:BundleManifest.instance + '-network')) 'bundle_network_name_mismatch'
                    $indices = @(0..($Arguments.Count - 1) | Where-Object { $Arguments[$_] -ceq '--subnet' })
                    Assert-NexusCandidate ($indices.Count -eq 1 -and $indices[0] -eq $Arguments.Count - 3 -and
                        $Arguments[$indices[0] + 1] -ceq $script:BundleNetworkSubnet) 'bundle_subnet_arguments_mismatch'
                } elseif ($Arguments[0] -ceq 'network') {
                    Assert-NexusCandidate (-not ($Arguments -contains '--subnet')) 'bundle_subnet_arguments_mismatch'
                }
            }
        } elseif ($Arguments.Count -ge 1 -and $Arguments[0] -ceq 'version') {
            # Fail before any resource creation if Compose is unavailable.
            $prerequisite = & $script:OriginalDocker @('compose', 'version', '--short')
            Assert-NexusCandidate ($prerequisite.exit_code -eq 0 -and -not $prerequisite.timed_out) 'compose_prerequisite_unavailable'
        }
        return (& $script:OriginalDocker $Arguments)
    }

    $result = Invoke-NexusManagementCandidate $manifest.image_id $manifest.instance $manifest.state_volume `
        '/var/lib/nexus' ([int]$manifest.port) $requestedEvidence $requestedConsent $requestedNoBrowser $requestedCheckPrerequisites
    $result | ConvertTo-Json -Depth 12
    exit $result.exit_code
} catch {
    # Never print raw exceptions, private daemon output, token or state contents.
    '{"outcome":"BLOCKED","code":"bundle_invalid_or_unavailable","health_verified":false,"exit_code":1}'
    exit 1
}
