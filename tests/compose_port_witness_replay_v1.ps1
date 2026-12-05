#requires -Version 5.1
# Exact original path cases with declared fixture/pin bindings; NOT a claim that
# the known-broken original full R2 harness has passed.
param([string]$Witness, [string]$BundleDirectory, [string]$ExpectedHelperSha256, [string]$Root)
$ErrorActionPreference = 'Stop'
if ((Get-FileHash -LiteralPath $Witness -Algorithm SHA256).Hash.ToLowerInvariant() -cne
    '52eb48b534855ad7c67f134410dd0e601308279afb79d7c083c1c963cf92743c') { throw 'original_witness_changed' }
if ($ExpectedHelperSha256 -cnotmatch '^[0-9a-f]{64}$' -or
    $BundleDirectory -match "'" -or $Root -notmatch '^G:\\NexusQualification\\compose-port-independent-native-v1-[A-Za-z0-9-]+$') {
    throw 'replay_binding_rejected'
}
if ((Get-FileHash -LiteralPath (Join-Path $BundleDirectory 'Prepare-NexusComposePortCandidate.ps1')).Hash.ToLowerInvariant() -cne
    $ExpectedHelperSha256) { throw 'candidate_identity_mismatch' }
$text = [IO.File]::ReadAllText($Witness)
function Replace-Once {
    param([string]$Before, [string]$After)
    if ([regex]::Matches($script:text, [regex]::Escape($Before)).Count -ne 1) {
        throw 'witness_binding_count_changed'
    }
    $script:text = $script:text.Replace($Before, $After)
}
Replace-Once "`$inputBundle = 'G:\NexusQualification\compose-port-native-v1\input-bundle'" ("`$inputBundle = '" + $BundleDirectory + "'")
Replace-Once "`$expectedHelper = '93f7b09d927d4a4ca10a7cf8553feef61ba9667c5d417c35c2f50f3c14c38325'" ("`$expectedHelper = '" + $ExpectedHelperSha256 + "'")
Replace-Once "    `$rows.Add((Run-Case 'outside-image-control' '' `$true))" ''
[void](New-Item -Path $Root -ItemType Directory -ErrorAction Stop)
$adapted = Join-Path $Root 'adapted-path-witness.ps1'
[IO.File]::WriteAllText($adapted, $text, (New-Object Text.UTF8Encoding($false)))
$facts = (& $adapted -Root $Root) | ConvertFrom-Json
if ($facts.failure -or $facts.cases.Count -ne 3 -or
    -not $facts.all_owned_reservations_stopped -or $facts.forbidden_commands.Count -ne 0) { throw 'path_replay_incomplete' }
foreach ($row in $facts.cases) {
    if ($row.source_changed -or $row.source_child_exists_after) { throw 'original_nonmutation_regression' }
    if ($row.name -ceq 'normal-control') {
        if ($row.result.outcome -cne 'PREPARED' -or -not $row.destination_exists_after) { throw 'normal_control_failed' }
    } elseif ($row.result.outcome -cne 'BLOCKED' -or $row.destination_exists_after) { throw 'alias_refusal_failed' }
}
$public = [ordered]@{status='PASS_SCOPED'; original_witness_sha256='52eb48b534855ad7c67f134410dd0e601308279afb79d7c083c1c963cf92743c'
    helper_sha256=$ExpectedHelperSha256; original_path_cases=3
    source_trees_unchanged=$true; aliases_blocked=$true; reservations_stopped=$true; forbidden_commands=@()
    bindings='input bundle and candidate helper pin; known scope-broken R2 row omitted explicitly, separately tested in native family'
    adapted_script_sha256=(Get-FileHash -LiteralPath $adapted -Algorithm SHA256).Hash.ToLowerInvariant()
    original_full_script_pass_claimed=$false}
[IO.File]::WriteAllText((Join-Path $Root 'public-regression-result.json'),
    ($public | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding($false)))
$public | ConvertTo-Json -Depth 8
