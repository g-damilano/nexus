$ErrorActionPreference = 'Stop'
$repo = 'H:\nexus-wcc-v01'
$parent = 'a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb'
$head = 'b2f44a8e429a8150e77c98595c518e7e0ba65aeb'
$sha = [Security.Cryptography.SHA256]::Create()
function Get-Sha256File([string]$p) {
    return ([BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($p)))).Replace('-','').ToLower()
}

# ---- 1. Exact path-set equality: commit diff vs allowlist ----
$diffPaths = @(git -C $repo diff --name-only $parent $head) | Where-Object { $_ -ne '' }
$allowRaw = Get-Content (Join-Path $repo 'docs\web-control-centre\evidence\password-first-launcher-checkpoint-20261213\prospective-path-allowlist.txt')
$allowPaths = @($allowRaw | ForEach-Object {
    if ($_ -match '^(M|A|\?\?)\s+(\S.+)$') { $Matches[2] }
}) | Where-Object { $_ }
"pathset: diff_count=$($diffPaths.Count) allowlist_count=$($allowPaths.Count)"
$missingInDiff = @($allowPaths | Where-Object { $_ -notin $diffPaths })
$extraInDiff = @($diffPaths | Where-Object { $_ -notin $allowPaths })
"missing_in_commit=$($missingInDiff.Count) extra_in_commit=$($extraInDiff.Count)"
if ($missingInDiff.Count) { $missingInDiff | ForEach-Object { "  NOT_COMMITTED: $_" } }
if ($extraInDiff.Count) { $extraInDiff | ForEach-Object { "  EXTRA: $_" } }
$pathsetExact = ($missingInDiff.Count -eq 0 -and $extraInDiff.Count -eq 0)
"PATHSET_EXACT: $pathsetExact"

# status types match (M vs A)?
$diffStatus = @{}
git -C $repo diff --name-status $parent $head | ForEach-Object {
    $f = $_ -split "`t"; $diffStatus[$f[1]] = $f[0]
}
$typeMismatch = @()
foreach ($p in $allowPaths) {
    $expected = if ($p -eq 'docs/web-control-centre/CURRENT-STATUS.md') { 'M' } else { 'A' }
    if ($diffStatus[$p] -cne $expected) { $typeMismatch += "$p expected=$expected actual=$($diffStatus[$p])" }
}
"status_type_mismatches=$($typeMismatch.Count)"
if ($typeMismatch.Count) { $typeMismatch | ForEach-Object { "  $_" } }

# ---- 2. The five source hashes vs my independent custody values ----
$five = [ordered]@{
    'scripts/Start-NexusPasswordFirstCandidate.ps1' = 'a44d2ff3d0075ca9e073ecef28b2edf611848ee57fdc0b2c7446a36795e73c1a'
    'tests/management_password_first_launch_offline.ps1' = 'cf9fd2bac8026849b06689efcc811eb66fa49ef15f05af612dc53aed6a27a24b'
    'scripts/Start-NexusManagementCandidate.ps1' = '245eeaa2f1fd935516aa8ac28b208b5b606210f0cf0a055988394bdf6445d6da'
    'scripts/Start-NexusComposeCandidate.ps1' = '1a2942b7175725e4c21a5504c28f955c4effcf4a26b8f90331121fbd1be0f699'
    'tests/management_launch_candidate_offline.ps1' = '45c731df79ad34f90cae4cf3effbd13fff835f29afbc297b00ff5d9b632ef64a'
}
$hashResults = @{}
foreach ($k in $five.Keys) {
    $actual = Get-Sha256File (Join-Path $repo ($k -replace '/','\'))
    $hashResults[$k] = [pscustomobject]@{ expected = $five[$k]; actual = $actual; match = ($actual -ceq $five[$k]) }
    "HASH $k : $(if ($actual -ceq $five[$k]) { 'MATCH' } else { "MISMATCH actual=$actual" })"
}
# Also confirm core/compose/template are absent from the commit diff (unchanged)
$coreInDiff = @($five.Keys | Where-Object { $_ -in @('scripts/Start-NexusManagementCandidate.ps1','scripts/Start-NexusComposeCandidate.ps1','tests/management_launch_candidate_offline.ps1') -and $_ -in $diffPaths })
"core_compose_template_in_commit_diff=$($coreInDiff.Count)"

# ---- 3. Blob-hash-map vs measured committed blobs ----
$mapLines = Get-Content (Join-Path $repo 'docs\web-control-centre\evidence\password-first-launcher-checkpoint-20261213\blob-hash-map.txt') |
    Where-Object { $_ -match '^([0-9a-f]{40})\s+(\d+)\s+(\S.*)$' }
"map_entries_parsed=$($mapLines.Count)"
# committed blob ids at HEAD via ls-tree
$lsTree = git -C $repo ls-tree -r $head
$blobAt = @{}
foreach ($l in $lsTree) {
    $f = $l -split "`t"
    $meta = $f[0] -split ' '   # mode type hash
    $blobAt[$f[1]] = $meta[2]
}
$mapBlobMismatch = @(); $mapSizeNote = @()
foreach ($l in $mapLines) {
    if ($l -match '^([0-9a-f]{40})\s+(\d+)\s+(\S.*)$') {
        $recHash = $Matches[1]; $recSize = [int]$Matches[2]; $p = $Matches[3]
        $committed = $blobAt[$p]
        if ($committed -cne $recHash) { $mapBlobMismatch += "$p map=$recHash committed=$committed" }
        $wtSize = (Get-Item -LiteralPath (Join-Path $repo ($p -replace '/','\'))).Length
        if ($wtSize -ne $recSize) { $mapSizeNote += "$p map_bytes=$recSize worktree_bytes=$wtSize" }
    }
}
"map_blob_hash_mismatches_vs_COMMITTED=$($mapBlobMismatch.Count)"
if ($mapBlobMismatch.Count) { $mapBlobMismatch | ForEach-Object { "  $_" } }
"map_size_notes_vs_worktree=$($mapSizeNote.Count)"
if ($mapSizeNote.Count) { $mapSizeNote | ForEach-Object { "  $_" } }

# ---- 4. Record §8 transcriptions vs measured ----
$record = Get-Content (Join-Path $repo 'docs\web-control-centre\password-first-launcher-checkpoint-20261213.md') -Raw
$transcriptions = [ordered]@{
    'docs/web-control-centre/evidence/password-first-launcher-checkpoint-20261213/prospective-path-allowlist.txt' = @{ blob='a878c9cd5f1f8f86010636b558073449cf85489f'; size=5568 }
    'docs/web-control-centre/evidence/password-first-launcher-checkpoint-20261213/privacy-hygiene-exceptions.md' = @{ blob='d27557080f82471f73df3caf73e0c8ef81f156b9'; size=4666 }
    'docs/web-control-centre/evidence/password-first-launcher-checkpoint-20261213/blob-hash-map.txt' = @{ blob='d0a092c4e8cd19167950f2bde49b52938ed2af3a'; size=6690 }
}
foreach ($k in $transcriptions.Keys) {
    $t = $transcriptions[$k]
    $committed = $blobAt[$k]
    $wt = Join-Path $repo ($k -replace '/','\')
    $wtSize = (Get-Item -LiteralPath $wt).Length
    $inRecord = $record.Contains($t.blob)
    "TRANSCRIPTION $k"
    "  record_blob=$($t.blob) in_record=$inRecord committed_blob=$committed match=$($committed -ceq $t.blob)"
    "  record_size=$($t.size) worktree_size=$wtSize size_match=$($wtSize -eq $t.size)"
}

# ---- 5. Whitespace census claims ----
$wsFiles = @{
    'docs/web-control-centre/evidence/password-first-committed-replay-20261213/git-show-check-capture.txt' = 21
    'docs/web-control-centre/evidence/password-first-committed-replay-20261213/union-run-output.txt' = 5
}
foreach ($k in $wsFiles.Keys) {
    $text = [IO.File]::ReadAllText((Join-Path $repo ($k -replace '/','\')))
    $lines = $text -split "`r?`n"
    $count = @($lines | Where-Object { $_ -match '[ \t]+$' }).Count
    "WS_CLAIM $k claimed=$($wsFiles[$k]) measured=$count match=$($count -eq $wsFiles[$k])"
}
# all other allowlist files: zero trailing-ws?
$others = @($allowPaths | Where-Object { $_ -notin $wsFiles.Keys })
$otherWs = @()
foreach ($p in $others) {
    $fp = Join-Path $repo ($p -replace '/','\')
    if (-not (Test-Path -LiteralPath $fp)) { continue }
    $text = [IO.File]::ReadAllText($fp)
    $c = @(($text -split "`r?`n") | Where-Object { $_ -match '[ \t]+$' }).Count
    if ($c -gt 0) { $otherWs += "$p ws_lines=$c" }
}
"other_files_with_trailing_ws=$($otherWs.Count)"
if ($otherWs.Count) { $otherWs | ForEach-Object { "  $_" } }

# ---- 6. Runtime/mirror/docker untouched in commit ----
$runtimeTouch = @($diffPaths | Where-Object { $_ -match '^(src/|nexus/|docker/|pyproject|setup\.|requirements)' })
"runtime_mirror_docker_paths_in_commit=$($runtimeTouch.Count)"
if ($runtimeTouch.Count) { $runtimeTouch | ForEach-Object { "  $_" } }

# ---- 7. Parent linkage ----
$pOfHead = (git -C $repo rev-parse "$head^")
"parent_of_HEAD=$pOfHead expected=$parent match=$($pOfHead -eq $parent)"