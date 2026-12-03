#requires -Version 5.1
# Discriminating no-Docker reproduction of imported parameter shadowing.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop'
if($Output -notmatch '^G:\\' -or (Test-Path -LiteralPath $Output)){throw 'fresh_g_output_required'}
$InstanceName='nexus-'+('a'*32);$Port=25435
$before=@{instance=$InstanceName;port=$Port}
# Exactly the production import; the dot-sourced CLI entry must not run.
. (Join-Path $Bundle 'Manage-NexusManagementCandidate.ps1')
$after=@{instance=$InstanceName;port=$Port}
if($before.instance -ceq $after.instance -or $before.port -eq $after.port){throw 'shadow_reproduction_not_discriminating'}
@{outcome='REPRODUCED_ADAPTER_REQUEST_SHADOW';before=$before;after=$after
    resulting_container_name=("$InstanceName-management")
    actual_Docker_HTTP_socket_token_browser_clipboard_calls=0
    source_repair='NOT_APPLIED; awaiting separate parent authority'
}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $Output
