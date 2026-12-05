#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Manager,
      [Parameter(Mandatory=$true)][string]$Instance,
      [Parameter(Mandatory=$true)][string]$Volume,
      [Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
    [IntPtr]::Size -ne 8) { throw 'powershell51_x64_required' }
# No override, mock, creation consent, Docker/readiness call or source mutation.
. $Manager -Operation Launch `
    -ImageId 'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1' `
    -InstanceName $Instance -StateVolume $Volume -StateTarget '/var/lib/nexus' `
    -Port 18896 -EvidenceDirectory $Evidence -NoBrowser
$result=Invoke-NexusOwnedEntry $script:NexusOwnedRequest
$events=@($script:NexusEventBuffer.ToArray() | Where-Object {$_.kind -ceq 'docker'})
[pscustomobject]@{outcome=$result.outcome;code=$result.code;exit_code=$result.exit_code
    docker_events=$events.Count;powershell51_x64=$true} | ConvertTo-Json
exit $(if ($result.outcome -ceq 'CONSENT_REQUIRED' -and $events.Count -eq 0) {0} else {1})
