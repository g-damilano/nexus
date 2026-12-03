#requires -Version 5.1
$ErrorActionPreference = 'Stop'
# Relocate only the original canary's three hardcoded fixture paths. Its exact
#07a04f4 source, malformed-inspect injection and reproduction assertion are intact.
function Join-Path {
    param([string]$Path, [string]$ChildPath)
    if ($Path -ceq 'G:\NexusQualification\launch-adapter-review-v1') {
        $base = 'G:\NexusQualification\launch-cleanup-independent-v1'
        switch -CaseSensitive ($ChildPath) {
            'frozen\management_launch_candidate_offline.ps1' {
                return [IO.Path]::Combine($base, 'frozen\original54.ps1')
            }
            'frozen\Start-NexusManagementCandidate.ps1' {
                return [IO.Path]::Combine($base, 'frozen\Start-NexusManagementCandidate.ps1')
            }
            'cleanup-canary' {
                return [IO.Path]::Combine($base, 'original-canary-case')
            }
            default { throw 'unexpected_original_canary_path' }
        }
    }
    return Microsoft.PowerShell.Management\Join-Path -Path $Path -ChildPath $ChildPath
}
& 'G:\NexusQualification\launch-cleanup-independent-v1\frozen\cleanup-proof-canary.ps1'
