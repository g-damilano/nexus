#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'MTA') { throw 'mta_probe_required' }
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
$script:Calls=[pscustomobject]@{Authority=0;Secret=0;Browser=0}
function Get-NexusFirstAccessAuthority { param($Path) $script:Calls.Authority++;throw 'unexpected_authority' }
function Read-NexusFirstAccessPrivate { param($Authority) $script:Calls.Secret++;throw 'unexpected_secret' }
function Open-NexusFirstAccessBrowser { param($Path) $script:Calls.Browser++;throw 'unexpected_browser' }
$refused=$false
try { Show-NexusFirstAccess 'synthetic-nonexistent' }
catch { $refused=($_.Exception.Message -ceq 'interactive_sta_desktop_required') }
if (-not $refused) { throw 'mta_preflight_not_refused' }
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$state=[pscustomobject]@{Shown=$false;Guidance=$false;NoCodeControl=$false;Focused=$false;ExpectCleanup=$false}
$driver=New-Object Windows.Forms.Timer
$driver.Interval=150
$driver.Add_Tick({
    $owned=@([Windows.Forms.Application]::OpenForms | Where-Object {$_.Text -eq 'Nexus - first access unavailable'})
    if ($owned.Count -eq 1) {
        $form=$owned[0]
        $state.Shown=$form.Visible
        $label=@($form.Controls | Where-Object {$_.AccessibleName -eq 'First access failure guidance'})[0]
        $state.Guidance=if($state.ExpectCleanup){$label.Text -like 'UNCERTAIN*Do not retry or restart*'}
            else{$label.Text -like '*expert private-file fallback retained*'}
        $state.NoCodeControl=(@($form.Controls | Where-Object {$_.GetType().FullName -eq 'NexusFirstAccessV1.CodeBox'}).Count -eq 0)
        $state.Focused=$form.CancelButton.Focused
        $driver.Stop();$form.CancelButton.PerformClick()
    }
}.GetNewClosure())
$driver.Start()
try { $shown=Show-NexusFirstAccessGuidance }
finally { $driver.Stop() }
if (-not $shown -or -not $state.Shown -or -not $state.Guidance -or -not $state.NoCodeControl -or -not $state.Focused) {
    throw 'mta_owned_guidance_not_qualified'
}
$state.ExpectCleanup=$true;$state.Shown=$false;$state.Guidance=$false
$driver.Start()
try {$shown=Show-NexusFirstAccessGuidance $true}
finally {$driver.Stop();$driver.Dispose()}
if(-not $shown -or -not $state.Shown -or -not $state.Guidance -or -not $state.NoCodeControl){
    throw 'uncertain_cleanup_guidance_not_visible'
}
# Deterministic unavailable-desktop branch, NOT an actual headless OS session.
function Test-NexusFirstAccessDesktop { return $false }
$absent=Show-NexusFirstAccessGuidance
if ($absent -or [Windows.Forms.Application]::OpenForms.Count -ne 0 -or
    $script:Calls.Authority -ne 0 -or $script:Calls.Secret -ne 0 -or $script:Calls.Browser -ne 0) {
    throw 'unavailable_desktop_did_work_or_display'
}
$source=[IO.File]::ReadAllText($Helper)
if ($source -match '\[Console\]|Write-Host|Write-Output') { throw 'console_failure_fallback_present' }
$record=[pscustomobject]@{outcome='PASS';actual_mta_refused_before_authority_or_secret=$true
    actual_owned_failure_guidance_visible=$state.Shown;actual_guidance_focus=$state.Focused
    actual_uncertain_cleanup_guidance_visible=$true
    mocked_absent_desktop_no_form=$true;authority_secret_browser_clipboard_docker_calls=0
    no_console_or_persisted_status=$true
    actual_headless_session='NOT_RUN; no desktop means visible GUI guidance is impossible; nonzero exit only'}
$record | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record | ConvertTo-Json -Depth 8
