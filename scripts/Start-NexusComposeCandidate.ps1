#requires -Version 5.1
<#
Local source-free candidate, not a released installer.
Only Compose stopped creation replaces the existing qualified adapter seam.
No new authentication/token policy, lifecycle writer or host Python dependency.
#>
[CmdletBinding()]
param([switch]$ApproveCreation, [string]$EvidenceDirectory = '', [switch]$NoBrowser)

$ErrorActionPreference = 'Stop'
$requestedConsent = [bool]$ApproveCreation
$requestedEvidence = $EvidenceDirectory
$requestedNoBrowser = [bool]$NoBrowser
try {
    $bundle = $PSScriptRoot
    if (Test-Path -LiteralPath (Join-Path $bundle '.port-preparation-incomplete')) { throw 'bundle_preparation_incomplete' }
    $manifest = Get-Content -LiteralPath (Join-Path $bundle 'candidate.json') -Raw | ConvertFrom-Json
    if ($manifest.schema -ne 1 -or $manifest.image_id -cnotmatch '^sha256:[0-9a-f]{64}$') { throw 'bundle_manifest_rejected' }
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
    $script:BundleManifest = $manifest
    $script:BundlePath = $bundle
    $script:OriginalPlan = ${function:Get-NexusLaunchPlan}
    $script:OriginalDocker = ${function:Invoke-NexusDocker}
    $script:OriginalObject = ${function:Get-NexusDockerObject}

    function Get-NexusDockerObject {
        param([string]$Kind, [string]$Name)
        $info = & $script:OriginalObject $Kind $Name
        if ($null -ne $info -and $Kind -cin @('volume', 'network')) {
            Assert-NexusCandidate ($info.Labels.'nexus.bundle.image' -ceq $script:BundleManifest.image_id) 'resource_image_binding_mismatch'
        }
        return $info
    }

    function Get-NexusLaunchPlan {
        param($ImageId, $InstanceName, $StateVolume, $StateTarget, $Port)
        Assert-NexusCandidate ($ImageId -ceq $script:BundleManifest.image_id) 'bundle_image_mismatch'
        $plan = & $script:OriginalPlan 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f' `
            $InstanceName $StateVolume $StateTarget $Port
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
            }
        } elseif ($Arguments.Count -ge 1 -and $Arguments[0] -ceq 'version') {
            # Fail before any resource creation if Compose is unavailable.
            $prerequisite = & $script:OriginalDocker @('compose', 'version', '--short')
            Assert-NexusCandidate ($prerequisite.exit_code -eq 0 -and -not $prerequisite.timed_out) 'compose_prerequisite_unavailable'
        }
        return (& $script:OriginalDocker $Arguments)
    }

    $result = Invoke-NexusManagementCandidate $manifest.image_id $manifest.instance $manifest.state_volume `
        '/var/lib/nexus' ([int]$manifest.port) $requestedEvidence $requestedConsent $requestedNoBrowser
    $result | ConvertTo-Json -Depth 12
    exit $result.exit_code
} catch {
    # Never print raw exceptions, private daemon output, token or state contents.
    '{"outcome":"BLOCKED","code":"bundle_invalid_or_unavailable","health_verified":false,"exit_code":1}'
    exit 1
}
