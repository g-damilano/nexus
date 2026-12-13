#requires -Version 5.1
# Holdout probe: main-block param-clobber data path, zero Docker calls.
# The committed 67-case harness dot-sources the adapter and calls the function
# directly, so it never exercises the overlay main block where
# $script:Requested* captures are consumed. These probes close that gap
# using only plan-rejection / consent / preflight-conflict outcomes, all of
# which return before any docker invocation.
$ErrorActionPreference = 'Stop'
$repo = 'H:\nexus-wcc-v01'
$overlay = Join-Path $repo 'scripts\Start-NexusPasswordFirstCandidate.ps1'
$pin = 'sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641'
$legacy = 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$results = New-Object Collections.Generic.List[object]

function Add-Result([string]$name, [bool]$pass, [string]$detail) {
    $script:Results.Add([pscustomobject]@{ probe = $name; pass = $pass; detail = $detail })
    if (-not $pass) { throw "PROBE_FAILED $name : $detail" }
}

# --- Probe A: capture correctness under real clobber (in-process dot-source) ---
# Dot-source with requested values that differ from core defaults. The core's
# param block rebinds same-named variables into this shared scope; Requested*
# must survive.
. $overlay -ImageId $pin -InstanceName 'nexus-unit' -StateVolume 'nexus-unit-state' `
    -StateTarget '/var/lib/nexus' -Port 18772 -EvidenceDirectory '' `
    -ApproveCreation -NoBrowser -NetworkSubnet '10.20.30.16/28'
Add-Result 'A1_clobber_is_real' ($Port -eq 8765) "shared-scope Port after dot-source = $Port (core default; requested 18772 was clobbered)"
Add-Result 'A2_requested_port' ($script:RequestedPort -eq 18772) "RequestedPort=$($script:RequestedPort)"
Add-Result 'A3_requested_image' ($script:RequestedImageId -ceq $pin) "RequestedImageId matched pin"
Add-Result 'A4_requested_instance' ($script:RequestedInstanceName -ceq 'nexus-unit') "RequestedInstanceName=$($script:RequestedInstanceName)"
Add-Result 'A5_requested_volume' ($script:RequestedStateVolume -ceq 'nexus-unit-state') "RequestedStateVolume=$($script:RequestedStateVolume)"
Add-Result 'A6_requested_target' ($script:RequestedStateTarget -ceq '/var/lib/nexus') "RequestedStateTarget=$($script:RequestedStateTarget)"
Add-Result 'A7_requested_approve' ($script:RequestedApproveCreation -eq $true) "RequestedApproveCreation=$($script:RequestedApproveCreation)"
Add-Result 'A8_requested_nobrowser' ($script:RequestedNoBrowser -eq $true) "RequestedNoBrowser=$($script:RequestedNoBrowser)"
Add-Result 'A9_requested_checkprereq' ($script:RequestedCheckPrerequisites -eq $false) "RequestedCheckPrerequisites=$($script:RequestedCheckPrerequisites)"
Add-Result 'A10_requested_subnet' ($script:RequestedNetworkSubnet -ceq '10.20.30.16/28') "RequestedNetworkSubnet=$($script:RequestedNetworkSubnet)"
Add-Result 'A11_pin_literal' ($script:PasswordFirstImage -ceq $pin) "overlay pin literal matches"

# --- Probe B: main-block end-to-end, child process, zero Docker ---
function Run-MainBlock([string[]]$CliArgs) {
    $out = & powershell -NoProfile -ExecutionPolicy Bypass -File $overlay @CliArgs 2>&1
    $exit = $LASTEXITCODE
    $json = ($out | Out-String)
    return @{ exit = $exit; json = $json }
}

# B1: valid pin, no approval -> CONSENT_REQUIRED exit 2; plan carries requested
# image/port/url/instance/subnet (proves Requested* flow; clobber would BLOCK or diverge).
$r = Run-MainBlock @('-ImageId', $pin, '-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state',
    '-Port', '18772', '-NetworkSubnet', '10.20.30.16/28')
$j = $r.json | ConvertFrom-Json
Add-Result 'B1_consent_exit' ($r.exit -eq 2 -and $j.outcome -ceq 'CONSENT_REQUIRED') "exit=$($r.exit) outcome=$($j.outcome)"
Add-Result 'B1_consent_plan' ($j.plan.image -ceq $pin -and $j.plan.port -eq 18772 -and
    $j.plan.url -ceq 'http://127.0.0.1:18772' -and $j.plan.container -ceq 'nexus-unit-management' -and
    $j.plan.network_subnet -ceq '10.20.30.16/28') "plan=image:$($j.plan.image) port:$($j.plan.port) url:$($j.plan.url) container:$($j.plan.container) subnet:$($j.plan.network_subnet)"
Add-Result 'B1_no_token_fields' (-not $j.PSObject.Properties.Name.Contains('token_file') -and
    -not $j.PSObject.Properties.Name.Contains('token_handling')) 'consent result carries no token fields'

# B2: requested port 80 -> port_rejected exit 1 (clobber to 8765 would give CONSENT).
$r = Run-MainBlock @('-ImageId', $pin, '-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state', '-Port', '80')
$j = $r.json | ConvertFrom-Json
Add-Result 'B2_port_rejected' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'port_rejected') "exit=$($r.exit) code=$($j.code)"

# B3: requested target /wrong -> state_destination_mismatch (clobber would pass).
$r = Run-MainBlock @('-ImageId', $pin, '-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state',
    '-StateTarget', '/wrong', '-Port', '18772')
$j = $r.json | ConvertFrom-Json
Add-Result 'B3_target_rejected' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'state_destination_mismatch') "exit=$($r.exit) code=$($j.code)"

# B4: legacy pin -> image_not_qualified exit 1 (end-to-end legacy rejection).
$r = Run-MainBlock @('-ImageId', $legacy, '-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state', '-Port', '18772')
$j = $r.json | ConvertFrom-Json
Add-Result 'B4_legacy_rejected' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'image_not_qualified') "exit=$($r.exit) code=$($j.code)"

# B5: tag -> image_not_qualified exit 1 (end-to-end tag rejection).
$r = Run-MainBlock @('-ImageId', 'nexus:latest', '-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state', '-Port', '18772')
$j = $r.json | ConvertFrom-Json
Add-Result 'B5_tag_rejected' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'image_not_qualified') "exit=$($r.exit) code=$($j.code)"

# B6: bad instance name -> instance_name_rejected (case-sensitive rule preserved).
$r = Run-MainBlock @('-ImageId', $pin, '-InstanceName', 'Nexus_Unit', '-StateVolume', 'nexus-unit-state', '-Port', '18772')
$j = $r.json | ConvertFrom-Json
Add-Result 'B6_instance_rejected' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'instance_name_rejected') "exit=$($r.exit) code=$($j.code)"

# B7: -CheckPrerequisites -ApproveCreation -> preflight_creation_conflict exit 1
# (proves both switches flowed; clobber to false would give CONSENT/other path).
$r = Run-MainBlock @('-ImageId', $pin, '-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state',
    '-Port', '18772', '-CheckPrerequisites', '-ApproveCreation')
$j = $r.json | ConvertFrom-Json
Add-Result 'B7_preflight_conflict' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'preflight_creation_conflict') "exit=$($r.exit) code=$($j.code)"

# B8: empty image -> image_not_qualified (no silent default).
$r = Run-MainBlock @('-InstanceName', 'nexus-unit', '-StateVolume', 'nexus-unit-state', '-Port', '18772')
$j = $r.json | ConvertFrom-Json
Add-Result 'B8_empty_rejected' ($r.exit -eq 1 -and $j.outcome -ceq 'BLOCKED' -and $j.code -ceq 'image_not_qualified') "exit=$($r.exit) code=$($j.code)"

Write-Output ('holdout_probes_passed: ' + $results.Count)
$results | ForEach-Object { '{0} {1} :: {2}' -f ($(if ($_.pass) { 'PASS' } else { 'FAIL' }), $_.probe, $_.detail) }