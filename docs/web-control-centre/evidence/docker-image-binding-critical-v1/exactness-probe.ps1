#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Core)
$ErrorActionPreference='Stop'
if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
    [IntPtr]::Size -ne 8) { throw 'powershell51_x64_required' }
. $Core
$known='sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1'
$variant=$known+[char]0
$positive=Get-NexusLaunchPlan $known 'nexus-pure' 'nexus-pure-state' '/var/lib/nexus' 18772
$actual=Get-NexusLaunchPlan $variant 'nexus-pure' 'nexus-pure-state' '/var/lib/nexus' 18772
$ordinal=[string]::Equals($known,$variant,[StringComparison]::Ordinal)
$facts=[ordered]@{
    phase='pure_closed_image_string_exactness'
    canonical_positive=($positive.outcome -ceq 'PLAN_ONLY')
    variant='trailing_u0000'
    input_is_string=($variant -is [string])
    input_length_delta=($variant.Length-$known.Length)
    ordinal_equal=$ordinal
    powershell_case_sensitive_equal=($variant -ceq $known)
    expected_outcome='BLOCKED'
    expected_code='image_not_qualified'
    actual_outcome=$actual.outcome
    actual_code=$actual.code
    returned_image_is_variant=[string]::Equals($actual.image,$variant,[StringComparison]::Ordinal)
    stateful_operation_invoked=$false
}
$facts | ConvertTo-Json
if (-not $facts.canonical_positive -or $ordinal -or $actual.outcome -cne 'BLOCKED' -or
    $actual.code -cne 'image_not_qualified') { exit 1 }
exit 0
