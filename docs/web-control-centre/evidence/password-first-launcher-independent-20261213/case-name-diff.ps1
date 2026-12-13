$ErrorActionPreference = 'Stop'
# Per-case parity: my independent run vs producer's offline-summary.json
$mine = Get-Content 'C:\Users\giaco\AppData\Local\Temp\opencode\pwf-independent-harness-run1\offline-summary.json' -Raw | ConvertFrom-Json
$prod = Get-Content 'H:\nexus-wcc-v01\docs\web-control-centre\evidence\password-first-launcher-20261213\offline-summary.json' -Raw | ConvertFrom-Json

$mn = @($mine.results | ForEach-Object { $_.case })
$pn = @($prod.results | ForEach-Object { $_.case })
"mine_count=$($mn.Count) producer_count=$($pn.Count)"
$missing = @($pn | Where-Object { $_ -notin $mn })
$extra = @($mn | Where-Object { $_ -notin $pn })
"missing_in_mine=$($missing.Count) extra_in_mine=$($extra.Count)"
if ($missing.Count) { "MISSING: $($missing -join '; ')" }
if ($extra.Count) { "EXTRA: $($extra -join '; ')" }

$mismatch = @()
$idx = 0
foreach ($pc in $prod.results) {
    $mc = $mine.results[$idx]
    if (-not $mc -or $mc.case -cne $pc.case) { $mismatch += "order/name mismatch at $idx"; break }
    foreach ($f in @('outcome','code','volume_creates','container_creates','starts','stops','health_checks','browser_requests')) {
        if ($mc.$f -cne $pc.$f) { $mismatch += "$($pc.case): $f mine=$($mc.$f) prod=$($pc.$f)" }
    }
    $idx++
}
"per_case_field_mismatches=$($mismatch.Count)"
if ($mismatch.Count) { $mismatch | ForEach-Object { "  $_" } }

# Offline guarantee: every case shows zero external-effect counters
$sum = ($mine.results | Measure-Object -Property volume_creates,container_creates,starts,stops,health_checks,browser_requests -Sum)
$sum | ForEach-Object { "mine_total_$($_.Property)=$($_.Sum)" }
"adapter_field_mine=$($mine.adapter)"
"adapter_field_prod=$($prod.adapter)"