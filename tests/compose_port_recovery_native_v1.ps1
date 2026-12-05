#requires -Version 5.1
# Real PowerShell/filesystem/owned-loopback qualification; no Docker or app start.
param([string]$Repository, [string]$BundleDirectory, [string]$EvidenceRoot)
$ErrorActionPreference = 'Stop'
[void](New-Item -Path $EvidenceRoot -ItemType Directory -ErrorAction Stop)
. (Join-Path $Repository 'scripts/Prepare-NexusComposePortCandidate.ps1')
$script:Cases = New-Object Collections.Generic.List[object]
$script:CurrentCase = 'initialization'

function Check {
    param([bool]$Condition, [string]$Label)
    if (-not $Condition) { throw $Label }
}
function Record {
    param([string]$Name)
    $script:Cases.Add([pscustomobject]@{name=$Name;status='PASS'})
}
function Tree {
    param([string]$Directory)
    return ((Get-ChildItem -LiteralPath $Directory -Recurse -Force | Sort-Object FullName |
        ForEach-Object {
            $relative = $_.FullName.Substring($Directory.Length)
            if ($_.PSIsContainer) { 'directory|' + $relative }
            else { 'file|' + $relative + '|' + (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash }
        }) -join "`n")
}
function Clone {
    param([string]$Name)
    $out = Join-Path $EvidenceRoot $Name
    [void](New-Item -Path $out -ItemType Directory)
    Get-ChildItem -LiteralPath $BundleDirectory -File | ForEach-Object {
        [IO.File]::Copy($_.FullName, (Join-Path $out $_.Name), $false)
    }
    return $out
}
function FreePort {
    $probe = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
    try { $probe.Start(); return $probe.LocalEndpoint.Port }
    finally { $probe.Stop() }
}
function Blocked {
    param([string]$Name, [string]$Code, [string]$InputBundle, [int]$ChosenPort, [string]$Output)
    $script:CurrentCase = $Name
    $result = New-NexusComposePortCandidate $InputBundle $ChosenPort $Output
    Check ($result.outcome -ceq 'BLOCKED' -and $result.code -ceq $Code -and
        $result.exit_code -eq 1 -and $result.launch_authorized -eq $false) $Name
    Check (-not (Test-Path -LiteralPath $Output)) ($Name + '_no_output')
    Record $Name
}
function SaveCompose {
    param([string]$InputBundle, $Document)
    $path = Join-Path $InputBundle 'compose.json'
    [IO.File]::WriteAllText($path, ($Document | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding($false)))
    $manifestPath = Join-Path $InputBundle 'candidate.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $manifest.files.'compose.json' = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding($false)))
}

$before = Tree $BundleDirectory
$public = [ordered]@{status='NOT_COMPLETED'; cases=@(); original_unchanged=$false
    docker_calls=0; management_starts=0; token_reads=0; browser_calls=0
    scope='Native adapter tests; no Docker/app/first-access acceptance or OS sandbox claim.'}
try {
    $script:CurrentCase = 'tree_empty_directory_control'
    $oracleRoot = Join-Path $EvidenceRoot 'tree-oracle'
    [void](New-Item -Path $oracleRoot -ItemType Directory)
    $emptyTree = Tree $oracleRoot
    [void](New-Item -Path (Join-Path $oracleRoot 'new-empty-directory') -ItemType Directory)
    Check ((Tree $oracleRoot) -cne $emptyTree) 'tree_detects_empty_directory_mutation'
    Record 'tree_empty_directory_control'
    $occupied = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
    try {
        $occupied.Start()
        Blocked 'occupied_port' 'loopback_port_unavailable' $BundleDirectory $occupied.LocalEndpoint.Port (Join-Path $EvidenceRoot 'occupied-out')
        Check ($occupied.Server.IsBound) 'existing_listener_preserved'
    } finally { $occupied.Stop() }

    foreach ($invalid in @(0, 80, 65536)) {
        Blocked ("invalid_port_$invalid") 'port_rejected' $BundleDirectory $invalid (Join-Path $EvidenceRoot "invalid-$invalid-out")
    }
    $manifest = Get-Content -LiteralPath (Join-Path $BundleDirectory 'candidate.json') -Raw | ConvertFrom-Json
    Blocked 'unchanged_port' 'port_unchanged' $BundleDirectory $manifest.port (Join-Path $EvidenceRoot 'unchanged-out')
    $port = FreePort
    Check ($port -ne $manifest.port) 'explicit_port_fixture_collision'
    Blocked 'nested_output' 'port_destination_not_disjoint' $BundleDirectory $port (Join-Path $BundleDirectory 'nested-out')
    Blocked 'case_alias_child' 'port_destination_not_disjoint' $BundleDirectory $port ($BundleDirectory.ToUpperInvariant() + '\case-out')
    Blocked 'trailing_separator_child' 'port_destination_not_disjoint' ($BundleDirectory + '\') $port (Join-Path $BundleDirectory 'slash-out')
    Blocked 'trailing_dot_output_alias' 'port_path_rejected' $BundleDirectory $port ($BundleDirectory + '.\dot-out')
    Blocked 'trailing_space_output_alias' 'port_path_rejected' $BundleDirectory $port ($BundleDirectory + ' \space-out')
    Blocked 'trailing_dot_source_alias' 'port_path_rejected' ($BundleDirectory + '.') $port (Join-Path $EvidenceRoot 'source-dot-out')
    Blocked 'device_name_output' 'port_path_rejected' $BundleDirectory $port (Join-Path $EvidenceRoot 'CON')
    Blocked 'traversal_output' 'port_path_rejected' $BundleDirectory $port (Join-Path $EvidenceRoot 'detour/../traversal-out')
    Blocked 'missing_parent' 'port_output_parent_missing' $BundleDirectory $port (Join-Path $EvidenceRoot 'absent/out')

    $script:CurrentCase = 'existing_output'
    $existing = Join-Path $EvidenceRoot 'existing'
    [void](New-Item -Path $existing -ItemType Directory)
    [IO.File]::WriteAllText((Join-Path $existing 'sentinel'), 'preserve')
    $result = New-NexusComposePortCandidate $BundleDirectory $port $existing
    Check ($result.code -ceq 'port_output_exists' -and (Get-Content -LiteralPath (Join-Path $existing 'sentinel') -Raw) -ceq 'preserve') 'existing_output'
    Record 'existing_output'

    $tampered = Clone 'tampered'
    [IO.File]::AppendAllText((Join-Path $tampered 'Start-NexusManagementCandidate.ps1'), "`n# changed")
    Blocked 'tampered_script' 'port_bundle_artifact_mismatch' $tampered $port (Join-Path $EvidenceRoot 'tampered-out')
    $wrongHost = Clone 'wrong-host'
    $doc = Get-Content -LiteralPath (Join-Path $wrongHost 'compose.json') -Raw | ConvertFrom-Json
    $doc.services.management.ports[0].host_ip = '0.0.0.0'
    SaveCompose $wrongHost $doc
    Blocked 'nonloopback_contract' 'port_bundle_contract_mismatch' $wrongHost $port (Join-Path $EvidenceRoot 'wrong-host-out')
    $wrongPort = Clone 'wrong-port'
    $doc = Get-Content -LiteralPath (Join-Path $wrongPort 'compose.json') -Raw | ConvertFrom-Json
    $doc.services.management.command[2] = '19000'
    SaveCompose $wrongPort $doc
    Blocked 'port_binding_mismatch' 'port_bundle_contract_mismatch' $wrongPort $port (Join-Path $EvidenceRoot 'wrong-port-out')
    $partial = Clone 'partial-input'
    [IO.File]::WriteAllText((Join-Path $partial '.port-preparation-incomplete'), 'incomplete')
    Blocked 'partial_input' 'port_preparation_incomplete' $partial $port (Join-Path $EvidenceRoot 'partial-input-out')
    $extraPort = Clone 'extra-publication'
    $doc = Get-Content -LiteralPath (Join-Path $extraPort 'compose.json') -Raw | ConvertFrom-Json
    $doc.services.management.ports = @($doc.services.management.ports) + @($doc.services.management.ports)
    SaveCompose $extraPort $doc
    Blocked 'extra_publication' 'port_bundle_contract_mismatch' $extraPort $port (Join-Path $EvidenceRoot 'extra-publication-out')
    $otherImage = Clone 'other-compose-image'
    $doc = Get-Content -LiteralPath (Join-Path $otherImage 'compose.json') -Raw | ConvertFrom-Json
    $doc.services.management.image = 'sha256:' + ('a' * 64)
    $doc.services.management.labels.'nexus.bundle.image' = $doc.services.management.image
    SaveCompose $otherImage $doc
    $otherManifest = Get-Content -LiteralPath (Join-Path $otherImage 'candidate.json') -Raw | ConvertFrom-Json
    $otherManifest.image_id = $doc.services.management.image
    [IO.File]::WriteAllText((Join-Path $otherImage 'candidate.json'),
        ($otherManifest | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding($false)))
    $script:CurrentCase = 'compose_descriptor_image_policy'
    $otherOutput = Join-Path $EvidenceRoot 'other-image-out'
    $otherResult = New-NexusComposePortCandidate $otherImage (FreePort) $otherOutput
    Check ($otherResult.outcome -ceq 'PREPARED' -and $otherResult.launch_authorized -eq $false) 'compose_descriptor_image_policy'
    $preparedOther = Get-Content -LiteralPath (Join-Path $otherOutput 'candidate.json') -Raw | ConvertFrom-Json
    Check ($preparedOther.image_id -ceq $otherManifest.image_id) 'compose_descriptor_image_preserved'
    Record 'compose_descriptor_image_policy'
    $invalidImage = Clone 'invalid-image'
    $invalidManifest = Get-Content -LiteralPath (Join-Path $invalidImage 'candidate.json') -Raw | ConvertFrom-Json
    $invalidManifest.image_id = 'nexus:latest'
    [IO.File]::WriteAllText((Join-Path $invalidImage 'candidate.json'),
        ($invalidManifest | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding($false)))
    Blocked 'mutable_image_refused' 'port_bundle_invalid' $invalidImage $port (Join-Path $EvidenceRoot 'mutable-image-out')
    $linked = Join-Path $EvidenceRoot 'linked-input'
    [void](New-Item -Path $linked -ItemType Junction -Target $BundleDirectory)
    Blocked 'linked_input' 'port_linked_path_rejected' $linked $port (Join-Path $EvidenceRoot 'linked-out')

    $script:CurrentCase = 'valid_derivation'
    $derived = Join-Path $EvidenceRoot 'derived'
    $result = New-NexusComposePortCandidate $BundleDirectory $port $derived
    Check ($result.outcome -ceq 'PREPARED' -and $result.exit_code -eq 0 -and
        $result.port -eq $port -and $result.launch_authorized -eq $false -and
        $result.health_verified -eq $false) 'valid_derivation'
    $doc = Get-Content -LiteralPath (Join-Path $derived 'compose.json') -Raw | ConvertFrom-Json
    $next = Get-Content -LiteralPath (Join-Path $derived 'candidate.json') -Raw | ConvertFrom-Json
    Check ($doc.services.management.command[2] -ceq [string]$port -and
        $doc.services.management.ports[0].published -ceq [string]$port -and
        $next.port -eq $port) 'derived_port_binding'
    Check ($next.derivation.parent_manifest_sha256 -ceq
        (Get-FileHash -LiteralPath (Join-Path $BundleDirectory 'candidate.json') -Algorithm SHA256).Hash.ToLowerInvariant()) 'parent_manifest_custody'
    $doc.services.management.command[2] = [string]$manifest.port
    $doc.services.management.ports[0].published = [string]$manifest.port
    $originalDoc = Get-Content -LiteralPath (Join-Path $BundleDirectory 'compose.json') -Raw | ConvertFrom-Json
    Check (($doc | ConvertTo-Json -Depth 30 -Compress) -ceq
        ($originalDoc | ConvertTo-Json -Depth 30 -Compress)) 'all_other_compose_fields_exact'
    Check ($next.files.'compose.json' -ceq
        (Get-FileHash -LiteralPath (Join-Path $derived 'compose.json') -Algorithm SHA256).Hash.ToLowerInvariant()) 'derived_compose_hash'
    foreach ($name in @('Start-NexusManagementCandidate.ps1','Start-NexusComposeCandidate.ps1','Prepare-NexusComposePortCandidate.ps1','README.txt')) {
        Check ((Get-FileHash -LiteralPath (Join-Path $derived $name)).Hash -ceq
            (Get-FileHash -LiteralPath (Join-Path $BundleDirectory $name)).Hash) 'other_file_bytes_preserved'
    }
    $next.port = $manifest.port
    $next.files.'compose.json' = $manifest.files.'compose.json'
    $next.PSObject.Properties.Remove('derivation')
    Check (($next | ConvertTo-Json -Depth 30 -Compress) -ceq
        ($manifest | ConvertTo-Json -Depth 30 -Compress)) 'all_other_manifest_fields_exact'
    Check (-not (Test-Path -LiteralPath (Join-Path $derived '.port-preparation-incomplete'))) 'complete_marker_removed'
    Record 'valid_derivation'
    Blocked 'derived_input_refused' 'port_bundle_already_derived' $derived (FreePort) (Join-Path $EvidenceRoot 'derived-again')

    $script:CurrentCase = 'injected_partial_copy'
    $script:SavedPortWriter = ${function:Write-NexusPortArtifact}
    function Write-NexusPortArtifact {
        param([string]$Path, [byte[]]$Bytes)
        if ([IO.Path]::GetFileName($Path) -ceq 'candidate.json') { throw 'injected_write_failure' }
        & $script:SavedPortWriter $Path $Bytes
    }
    $incomplete = Join-Path $EvidenceRoot 'injected-partial'
    try { $failed = New-NexusComposePortCandidate $BundleDirectory (FreePort) $incomplete }
    finally { Set-Item Function:Write-NexusPortArtifact $script:SavedPortWriter }
    Check ($failed.outcome -ceq 'BLOCKED' -and
        (Test-Path -LiteralPath (Join-Path $incomplete '.port-preparation-incomplete')) -and
        -not (Test-Path -LiteralPath (Join-Path $incomplete 'candidate.json'))) 'partial_retained_marked'
    Record 'injected_partial_copy'
    Blocked 'injected_partial_refused' 'port_preparation_incomplete' $incomplete (FreePort) (Join-Path $EvidenceRoot 'partial-reuse')

    $public.original_unchanged = (Tree $BundleDirectory) -ceq $before
    Check $public.original_unchanged 'original_bundle_unchanged'
    $public.status = 'PASS_SCOPED'
} catch {
    $public.failed_case = $script:CurrentCase
    $public.exception_class = $_.Exception.GetType().Name
} finally {
    $public.cases = @($script:Cases.ToArray())
    [IO.File]::WriteAllText((Join-Path $EvidenceRoot 'public-results.json'),
        ($public | ConvertTo-Json -Depth 12), (New-Object Text.UTF8Encoding($false)))
    $public | ConvertTo-Json -Depth 12
}
if ($public.status -cne 'PASS_SCOPED') { exit 1 }
