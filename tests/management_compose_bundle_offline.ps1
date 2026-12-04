#requires -Version 5.1
# Native entry/parser checks only; never approves creation or calls Docker.
param([Parameter(Mandatory=$true)][string]$Bundle,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
New-Item -ItemType Directory -Path $Root | Out-Null
$entry = Join-Path $Bundle 'Start-NexusComposeCandidate.ps1'
$positive = & "$PSHOME\powershell.exe" -NoProfile -NonInteractive -File $entry -NoBrowser
if ($LASTEXITCODE -ne 2) { throw 'consent_exit_mismatch' }
$plan = ($positive -join "`n") | ConvertFrom-Json
if ($plan.outcome -cne 'CONSENT_REQUIRED' -or $plan.plan.health_verified -ne $false -or
    $plan.plan.launch_authorized -ne $false) { throw 'consent_oracle_failed' }
Copy-Item -LiteralPath $Bundle -Destination (Join-Path $Root 'tampered') -Recurse
Add-Content -LiteralPath (Join-Path $Root 'tampered\compose.json') -Value 'corrupt fixture'
$negative = & "$PSHOME\powershell.exe" -NoProfile -NonInteractive -File `
    (Join-Path $Root 'tampered\Start-NexusComposeCandidate.ps1') -NoBrowser
if ($LASTEXITCODE -ne 1) { throw 'tampered_exit_mismatch' }
$blocked = ($negative -join "`n") | ConvertFrom-Json
if ($blocked.outcome -cne 'BLOCKED' -or $blocked.health_verified -ne $false -or
    $blocked.code -cne 'bundle_invalid_or_unavailable') { throw 'tampered_oracle_failed' }
'NATIVE_ENTRY_2_OF_2_PASS_NO_CREATION_CONSENT'
