$ErrorActionPreference = 'Stop'
$repo = 'H:\nexus-wcc-v01'
$ev = Join-Path $repo 'docs\web-control-centre\evidence\password-first-launcher-independent-20261213'
$work = 'C:\Users\giaco\AppData\Local\Temp\opencode\pwf-independent-probes'
if (-not (Test-Path $ev)) { New-Item -ItemType Directory -Path $ev -Force | Out-Null }

$sha = [Security.Cryptography.SHA256]::Create()
function Get-HexFile([string]$path) {
    return ([BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($path)))).Replace('-','').ToLower()
}

# ---- 1. Custody hashes (independent, computed now) ----
$custodyFiles = [ordered]@{
    'scripts/Start-NexusPasswordFirstCandidate.ps1' = (Join-Path $repo 'scripts\Start-NexusPasswordFirstCandidate.ps1')
    'tests/management_password_first_launch_offline.ps1' = (Join-Path $repo 'tests\management_password_first_launch_offline.ps1')
    'scripts/Start-NexusManagementCandidate.ps1' = (Join-Path $repo 'scripts\Start-NexusManagementCandidate.ps1')
    'scripts/Start-NexusComposeCandidate.ps1' = (Join-Path $repo 'scripts\Start-NexusComposeCandidate.ps1')
    'tests/management_launch_candidate_offline.ps1' = (Join-Path $repo 'tests\management_launch_candidate_offline.ps1')
    'docs/web-control-centre/password-first-launcher-receipt-20261213.md' = (Join-Path $repo 'docs\web-control-centre\password-first-launcher-receipt-20261213.md')
    'producer/source-hashes.txt' = (Join-Path $repo 'docs\web-control-centre\evidence\password-first-launcher-20261213\source-hashes.txt')
    'producer/pin-provenance.json' = (Join-Path $repo 'docs\web-control-centre\evidence\password-first-launcher-20261213\pin-provenance.json')
    'producer/offline-summary.json' = (Join-Path $repo 'docs\web-control-centre\evidence\password-first-launcher-20261213\offline-summary.json')
    'independent-harness-run1/offline-summary.json' = 'C:\Users\giaco\AppData\Local\Temp\opencode\pwf-independent-harness-run1\offline-summary.json'
    'proof.json' = 'C:\Users\giaco\AppData\Local\Temp\opencode\nexus-a97-native-20261213\proof.json'
}
$custody = [ordered]@{}
foreach ($k in $custodyFiles.Keys) {
    $p = $custodyFiles[$k]
    if ($p -and (Test-Path -LiteralPath $p)) { $custody[$k] = [pscustomobject]@{ path = $p; sha256 = (Get-HexFile $p) } }
    else { $custody[$k] = [pscustomobject]@{ path = $p; sha256 = 'NOT_FOUND' } }
}
# Cross-check the five producer source hashes against the independent computation
$prodHashes = @{
    'scripts/Start-NexusPasswordFirstCandidate.ps1' = 'a44d2ff3d0075ca9e073ecef28b2edf611848ee57fdc0b2c7446a36795e73c1a'
    'tests/management_password_first_launch_offline.ps1' = 'cf9fd2bac8026849b06689efcc811eb66fa49ef15f05af612dc53aed6a27a24b'
    'scripts/Start-NexusManagementCandidate.ps1' = '245eeaa2f1fd935516aa8ac28b208b5b606210f0cf0a055988394bdf6445d6da'
    'scripts/Start-NexusComposeCandidate.ps1' = '1a2942b7175725e4c21a5504c28f955c4effcf4a26b8f90331121fbd1be0f699'
    'tests/management_launch_candidate_offline.ps1' = '45c731df79ad34f90cae4cf3effbd13fff835f29afbc297b00ff5d9b632ef64a'
}
$xcheck = 0; $xcheckFail = @()
foreach ($k in $prodHashes.Keys) {
    if ($custody[$k].sha256 -ceq $prodHashes[$k]) { $xcheck++ } else { $xcheckFail += $k }
}
"SOURCE_HASH_CROSSCHECK: $xcheck/5 match producer source-hashes.txt"
if ($xcheckFail.Count) { "  MISMATCH: $($xcheckFail -join ', ')" }

$custodyOut = [ordered]@{
    computed_at = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    method = 'SHA-256 over raw file bytes, computed independently in this session'
    files = $custody
    producer_source_hash_crosscheck = [pscustomobject]@{
        matched = $xcheck
        total = 5
        mismatches = @($xcheckFail)
    }
}
$custodyOut | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $ev 'custody.json') -Encoding UTF8

# ---- 2. Read-only docker image inspect + audit container image ----
$pin = 'sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641'
$img = docker image inspect $pin | ConvertFrom-Json
$auditImg = (docker inspect nexus-audit-password-first-20261213 --format '{{.Image}}')
$insp = [ordered]@{
    method = 'docker image inspect (read-only); docker inspect --format (read-only); no container start/stop/other actions'
    queried_pin = $pin
    image_id = $img[0].Id
    repo_digests = @($img[0].RepoDigests)
    architecture = $img[0].Architecture
    os = $img[0].Os
    audit_container = 'nexus-audit-password-first-20261213'
    audit_container_image = $auditImg
    id_matches_pin = ($img[0].Id -eq $pin)
    audit_image_matches_pin = ($auditImg -eq $pin)
}
$insp | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $ev 'docker-inspect.json') -Encoding UTF8
"DOCKER_INSPECT: id_match=$($insp.id_matches_pin) audit_match=$($insp.audit_image_matches_pin) arch=$($insp.architecture)/$($insp.os)"

# ---- 3. Image vs proof-map vs git blobs (rerun comparison script, capture output) ----
$cmpOut = powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $work '..\pwf-independent-crlf\compare-blobs.ps1') 2>&1 | Out-String
Set-Content -LiteralPath (Join-Path $ev 'image-blob-comparison.txt') -Value $cmpOut -Encoding UTF8
"COMPARISON captured:"
$cmpOut

# ---- 4. Re-run probes, capture outputs ----
foreach ($probe in @('validator-parity2.ps1','main-block-clobber-holdout.ps1','create-rewrite-holdout.ps1','case-name-diff.ps1')) {
    $out = powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $work $probe) 2>&1 | Out-String
    $exit = $LASTEXITCODE
    Set-Content -LiteralPath (Join-Path $ev ("probe-output-" + ($probe -replace '\.ps1$','') + ".txt")) -Value ("exit=$exit`r`n" + $out) -Encoding UTF8
    "PROBE $probe exit=$exit"
}

# copy probe scripts into evidence for reproducibility
foreach ($probe in @('validator-parity2.ps1','main-block-clobber-holdout.ps1','create-rewrite-holdout.ps1','case-name-diff.ps1')) {
    Copy-Item -LiteralPath (Join-Path $work $probe) -Destination (Join-Path $ev $probe) -Force
}
"PROBE SCRIPTS copied"

# ---- 5. Leak re-check after all probe runs (read-only) ----
$leak = [ordered]@{
    method = 'docker ps -a / volume ls / network ls filtered for nexus-unit* (read-only)'
    containers = @((docker ps -a --format '{{.Names}}') | Where-Object { $_ -like 'nexus-unit*' })
    volumes = @((docker volume ls --format '{{.Name}}') | Where-Object { $_ -like 'nexus-unit*' })
    networks = @((docker network ls --format '{{.Name}}') | Where-Object { $_ -like 'nexus-unit*' })
}
$leak | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $ev 'docker-leak-check.json') -Encoding UTF8
"LEAK: containers=$($leak.containers.Count) volumes=$($leak.volumes.Count) networks=$($leak.networks.Count)"

# ---- 6. Git state ----
$gitState = @{}
$gitState['head'] = (git -C $repo rev-parse HEAD)
$gitState['status_porcelain'] = @((git -C $repo status --porcelain) | ForEach-Object { $_ })
$gitState['diff_tracked_core'] = @((git -C $repo diff --stat -- scripts/Start-NexusManagementCandidate.ps1 scripts/Start-NexusComposeCandidate.ps1) | ForEach-Object { $_ })
$gitState | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $ev 'git-state.json') -Encoding UTF8
"GIT: head=$($gitState['head']) tracked_core_diff_lines=$($gitState['diff_tracked_core'].Count)"