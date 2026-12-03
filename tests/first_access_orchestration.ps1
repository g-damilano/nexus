#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
$names=@('Read-NexusFirstAccessPrivate','Get-NexusFirstAccessBoot','Get-NexusFirstAccessAuthority',
    'Initialize-NexusFirstAccess','Open-NexusCandidateBrowser')
. $Helper
$script:Results=New-Object Collections.Generic.List[object]
$script:Mode=''
function Initialize-NexusFirstAccess {
    if ($script:Mode -eq 'headless') { throw 'interactive_sta_desktop_required' }
}
function Get-NexusFirstAccessAuthority {
    param($Path)
    $script:Authorities++
    if ($script:Mode -eq 'bad_authority' -or
        ($script:Mode -eq 'changed_authority' -and $script:Authorities -gt 2)) { throw 'first_access_authority_rejected' }
    return [pscustomobject]@{data=@{url='http://127.0.0.1:18999';container_id=('a'*64)}}
}
function Get-NexusFirstAccessBoot {
    param($Authority)
    $script:Boots++
    if ($script:Mode -eq 'stopped') { throw 'first_access_boot_unknown' }
    if ($script:Mode -eq 'unhealthy') { throw 'first_access_health_unknown' }
    if ($script:Mode -eq 'before_race' -and $script:Boots -gt 1) { return 'changed' }
    if ($script:Mode -eq 'after_race' -and $script:Boots -gt 2) { return 'changed' }
    return 'same|boot|pid|restart'
}
function Read-NexusFirstAccessPrivate {
    param($Authority)
    $script:Reads++
    $code=if ($script:Mode -in @('missing','consumed','expired','timeout','overflow','invalid')) {
        'code_unavailable_or_stale'
    } else { 'code_read_private' }
    $value=[pscustomobject]@{Code=$code}
    $value | Add-Member ScriptMethod Present { param($Box) $script:Presented++ }
    $value | Add-Member ScriptMethod Dispose { $script:Disposed++ }
    return $value
}
function Open-NexusCandidateBrowser { param($Url) $script:Browsers++ }
foreach($mode in @('valid','no_consent','headless','bad_authority','stopped','unhealthy',
    'before_race','after_race','changed_authority','missing','consumed','expired','timeout','overflow','invalid')) {
    $script:Mode=$mode
    $script:Authorities=0;$script:Boots=0;$script:Reads=0
    $script:Presented=0;$script:Disposed=0;$script:Browsers=0
    $failed=$false
    try {
        $result=Invoke-NexusFirstAccessRead 'mock-authority' ($mode -ne 'no_consent') $null
    } catch {
        $failed=$true
        if ($_.Exception.Message -cnotmatch '^[a-z_]+$') { throw 'raw_exception_escaped_mock_boundary' }
    }
    if ($mode -eq 'valid') {
        if ($failed -or $result -cne 'code_presented_not_authenticated' -or
            $script:Presented -ne 1 -or $script:Reads -ne 1) { throw 'valid_read_not_presented' }
    } elseif (-not $failed -or $script:Presented -ne 0) { throw 'unproven_code_presented' }
    if ($mode -in @('no_consent','headless','bad_authority','stopped','unhealthy','before_race') -and
        $script:Reads -ne 0) { throw 'secret_read_before_proof' }
    if ($script:Reads -gt 1 -or $script:Browsers -ne 0 -or $script:Disposed -ne $script:Reads) {
        throw 'retry_browser_or_disposal_failure'
    }
    $script:Results.Add([pscustomobject]@{case=$mode;secret_reads=$script:Reads;presented=$script:Presented;pass=$true})
}
[pscustomobject]@{outcome='PASS';cases=$script:Results.Count;results=$script:Results.ToArray()
    actual_token_docker_gui_browser_clipboard_calls=0;scope='Orchestration mocks only'} |
    ConvertTo-Json -Depth 8
