$ErrorActionPreference = 'Stop'
$coreText = Get-Content 'H:\nexus-wcc-v01\scripts\Start-NexusManagementCandidate.ps1' -Raw
$ovText = Get-Content 'H:\nexus-wcc-v01\scripts\Start-NexusPasswordFirstCandidate.ps1' -Raw

function Extract-Function([string]$text, [string]$name) {
    $m = [regex]::Match($text, "(?ms)^function $name \{.*?^\}")
    if (-not $m.Success) { throw "function $name not found" }
    return $m.Value
}
function Token-Stream([string]$fn) {
    $lines = $fn -split "`r?`n" | ForEach-Object { $_.Trim() } |
        Where-Object { $_ -ne '' -and -not $_.StartsWith('#') }
    return (($lines -join ' ') -replace '\s+', ' ')
}
$ct = Token-Stream (Extract-Function $coreText 'Assert-NexusStoppedBinding')
$ot = Token-Stream (Extract-Function $ovText 'Assert-NexusStoppedBinding')

# The only intended difference: command check literal gains --container-first-setup|
$expected = $ct.Replace('-ceq "--container-gateway|--port|', '-ceq "--container-gateway|--container-first-setup|--port|')
if ($expected -ceq $ot) {
    "PARITY_PROVEN: token streams identical modulo the single documented command-check insertion"
} else {
    "PARITY_FAILED: unexpected divergence beyond the command check"
    # locate first divergence
    $min = [Math]::Min($ct.Length, $ot.Length)
    for ($i = 0; $i -lt $min; $i++) {
        if ($expected[$i] -cne $ot[$i]) {
            "first divergence at char $i"
            "expected: ..." + $expected.Substring([Math]::Max(0,$i-60), 120)
            "overlay:  ..." + $ot.Substring([Math]::Max(0,$i-60), 120)
            break
        }
    }
    "lengths: expected=$($ct.Length) overlay=$($ot.Length)"
}