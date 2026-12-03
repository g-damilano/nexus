#requires -Version 5.1
param([string]$OwnershipManifest='')
$ErrorActionPreference='Stop'
$script:FirstAccessRoot=$PSScriptRoot
$script:NexusFirstAccessManifest=$OwnershipManifest
$manager=Join-Path $PSScriptRoot 'Manage-NexusManagementCandidate.ps1'
if (-not (Test-Path -LiteralPath $manager)) {
    $manager=Join-Path (Split-Path $PSScriptRoot -Parent) 'Manage-NexusManagementCandidate.ps1'
}
$script:NexusFirstAccessManagerUnavailable=$false
try { . $manager } catch { $script:NexusFirstAccessManagerUnavailable=$true }

function Test-NexusFirstAccessDesktop {
    return ([Environment]::UserInteractive -and [NexusFirstAccessV1.Desktop]::Available())
}

function Initialize-NexusFirstAccess {
    # This gate runs before any token read, including failures/headless execution.
    if ($script:NexusFirstAccessManagerUnavailable -or -not [Environment]::UserInteractive -or
        [Threading.Thread]::CurrentThread.ApartmentState -ne [Threading.ApartmentState]::STA) {
        throw 'interactive_sta_desktop_required'
    }
    Add-Type -AssemblyName System.Windows.Forms,System.Drawing
    if (-not ('NexusFirstAccessV1.PrivatePipe' -as [type])) {
        Add-Type -Path (Join-Path $script:FirstAccessRoot 'NativeFirstAccess.cs') `
            -ReferencedAssemblies System.Windows.Forms,System.Drawing
    }
    if (-not (Test-NexusFirstAccessDesktop)) { throw 'interactive_sta_desktop_required' }
}

function Get-NexusFirstAccessAuthority {
    param([string]$Path)
    $authority=Read-NexusOwnedManifest $Path
    $directory=Split-Path ([IO.Path]::GetFullPath($Path)) -Parent
    $record=Read-NexusOwnedArtifact (Join-Path $directory 'first-access.json') 16384
    $signature=Read-NexusOwnedArtifact (Join-Path $directory 'first-access.mac') 32
    $key=Read-NexusOwnedArtifact (Join-Path $directory 'ownership.key') 32
    Assert-NexusOwnedArtifact $record 16384
    Assert-NexusOwnedArtifact $signature 32
    Assert-NexusOwnedArtifact $key 32
    try { $expected=Get-NexusOwnedMac $record.Bytes $key.Bytes }
    finally { [Array]::Clear($key.Bytes,0,$key.Bytes.Length) }
    Assert-NexusCandidate ([Convert]::ToBase64String($expected) -ceq
        [Convert]::ToBase64String($signature.Bytes)) 'first_access_authority_rejected'
    $data=[Text.Encoding]::UTF8.GetString($record.Bytes) | ConvertFrom-Json
    Assert-NexusCandidate (($data.PSObject.Properties.Name | Sort-Object) -join '|' -ceq
        'container_id|files|manifest_sha256|nonce|purpose') 'first_access_authority_rejected'
    Assert-NexusCandidate ($data.purpose -ceq 'nexus-first-access-v1' -and
        $data.container_id -ceq $authority.data.container_id -and $data.nonce -ceq $authority.data.nonce -and
        $data.manifest_sha256 -ceq (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    ) 'first_access_authority_rejected'
    $names=@('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
        'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
    Assert-NexusCandidate (($data.files.PSObject.Properties.Name | Sort-Object) -join '|' -ceq
        (($names | Sort-Object) -join '|')) 'first_access_source_rejected'
    foreach($name in $names) {
        $source=Join-Path $script:FirstAccessRoot $name
        Assert-NexusOwnedPath $source
        Assert-NexusCandidate ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() -ceq
            $data.files.$name) 'first_access_source_rejected'
    }
    return $authority
}

function Get-NexusFirstAccessBoot {
    param($Authority)
    $info=Get-NexusOwnedObservation $Authority
    Assert-NexusCandidate ($info.State.Running -eq $true -and $info.State.Pid -is [int] -and
        $info.State.Pid -gt 0 -and $info.RestartCount -is [int] -and $info.RestartCount -ge 0 -and
        $info.State.StartedAt -is [string] -and
        $info.State.StartedAt -cmatch '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+Z$') 'first_access_boot_unknown'
    Assert-NexusCandidate (Test-NexusManagementHealth $Authority.data.url) 'first_access_health_unknown'
    # Exact same ID+running is insufficient: detect same-container restarts.
    return ($info.Id+'|'+$info.State.StartedAt+'|'+$info.State.Pid+'|'+$info.RestartCount)
}

function Read-NexusFirstAccessPrivate {
    param($Authority)
    # Static, non-shell code; no app key, no arbitrary paths or user arguments.
    # Read metadata before/after and validate token->verifier+expiry. The
    # canonical server alone consumes it; this is not a credential-test POST.
    $program=@'
import os,stat,json,time,hashlib,sys
def read(p,n):
 f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  s=os.fstat(f)
  if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.geteuid() or s.st_mode&0o077 or not 0<s.st_size<=n: raise ValueError()
  b=os.read(f,n+1)
  if len(b)!=s.st_size or os.read(f,1): raise ValueError()
  return b
 finally: os.close(f)
try:
 if os.geteuid()!=10001: raise ValueError()
 a=read('/var/lib/nexus/bootstrap-auth.json',1024)
 t=read('/var/lib/nexus/bootstrap-token',128)
 d=json.loads(a)
 if a!=read('/var/lib/nexus/bootstrap-auth.json',1024) or t!=read('/var/lib/nexus/bootstrap-token',128): raise ValueError()
 c=t.decode('ascii').removesuffix('\n')
 if len(c)!=43 or any(x not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-' for x in c): raise ValueError()
 if type(d.get('expires_at')) not in (int,float) or not time.time()<d['expires_at']<=time.time()+3600: raise ValueError()
 if hashlib.sha256(c.encode()).hexdigest()!=d.get('verifier'): raise ValueError()
 sys.stdout.write(c+'\n'+str(int(d['expires_at']*1000))+'\n')
except BaseException: sys.exit(21)
'@
    $arguments=@('--context','desktop-linux','container','exec','--user','10001:10001',
        $Authority.data.container_id,'python','-I','-B','-c',$program)
    $encoded=(($arguments | ForEach-Object { ConvertTo-NexusNativeArgument $_ }) -join ' ')
    # Never call Invoke-NexusDocker/Write-NexusCandidateEvent here.
    return [NexusFirstAccessV1.PrivatePipe]::Run(
        'C:\Program Files\Docker\Docker\resources\bin\docker.exe',$encoded,10000)
}

function Invoke-NexusFirstAccessRead {
    param([string]$Path,[bool]$ExplicitConsent,$Box)
    Assert-NexusCandidate $ExplicitConsent 'first_access_consent_required'
    if ($Box) { $Box.ClearCode() }
    Initialize-NexusFirstAccess
    $secret=$null
    try {
        $authority=Get-NexusFirstAccessAuthority $Path
        $before=Get-NexusFirstAccessBoot $authority
        $fresh=Get-NexusFirstAccessAuthority $Path
        Assert-NexusCandidate ((Get-NexusFirstAccessBoot $fresh) -ceq $before) 'first_access_boot_changed'
        $secret=Read-NexusFirstAccessPrivate $fresh
        Assert-NexusCandidate ($secret.Code -ceq 'code_read_private') $secret.Code
        $after=Get-NexusFirstAccessAuthority $Path
        Assert-NexusCandidate ((Get-NexusFirstAccessBoot $after) -ceq $before) 'first_access_boot_changed'
        $secret.Present($Box)
        return 'code_presented_not_authenticated'
    } finally { if ($secret) { $secret.Dispose() } }
}

function Open-NexusFirstAccessBrowser {
    param([string]$Path)
    $authority=Get-NexusFirstAccessAuthority $Path
    [void](Get-NexusFirstAccessBoot $authority)
    Open-NexusCandidateBrowser $authority.data.url
    return 'browser_request_sent_not_authenticated'
}

function Show-NexusFirstAccess {
    param([string]$Path)
    Initialize-NexusFirstAccess
    $authority=Get-NexusFirstAccessAuthority $Path
    [void](Get-NexusFirstAccessBoot $authority)
    $form=New-Object Windows.Forms.Form
    $form.Text='Nexus - protected first access'
    $form.StartPosition='CenterScreen'
    $form.AutoScaleMode='Dpi'
    $form.ClientSize=New-Object Drawing.Size(640,690)
    $form.MinimumSize=New-Object Drawing.Size(640,600)
    $form.Font=New-Object Drawing.Font('Segoe UI',12)
    $form.BackColor=[Drawing.ColorTranslator]::FromHtml('#F6F8FA')
    $form.ForeColor=[Drawing.ColorTranslator]::FromHtml('#193B56')
    $layout=New-Object Windows.Forms.FlowLayoutPanel
    $layout.Dock='Fill';$layout.FlowDirection='TopDown';$layout.WrapContents=$false
    $layout.AutoScroll=$true;$layout.Padding=New-Object Windows.Forms.Padding(24)
    $form.Controls.Add($layout)
    $mark=New-Object NexusFirstAccessV1.Mark
    $mark.Size=New-Object Drawing.Size(48,48)
    $mark.AccessibleName='Nexus network mark';$mark.TabStop=$false
    $layout.Controls.Add($mark)
    $heading=New-Object Windows.Forms.Label
    $heading.Text="Nexus | Protected first access`n$($authority.data.url)"
    $heading.Size=New-Object Drawing.Size(570,60)
    $layout.Controls.Add($heading)
    $instruction=New-Object Windows.Forms.Label
    $instruction.Text='Read the local one-time code only if you intend to sign in. Reveal it and manually type all 43 characters into the canonical browser form. No copy, automatic login or restart. Code validity can change; reading is not sign-in.'
    $instruction.Size=New-Object Drawing.Size(570,110)
    $layout.Controls.Add($instruction)
    $box=New-Object NexusFirstAccessV1.CodeBox
    $box.Name='OneTimeCode';$box.Width=570;$layout.Controls.Add($box)
    $status=New-Object Windows.Forms.Label
    $status.Size=New-Object Drawing.Size(570,60)
    $status.Text='No code read. Close cancels. This dialog clears after 60 seconds.'
    $status.AccessibleName='First access status'
    $layout.Controls.Add($status)
    $read=New-Object Windows.Forms.Button
    $read.Text='Read local sign-in code';$read.Size=New-Object Drawing.Size(570,44)
    $read.BackColor=[Drawing.ColorTranslator]::FromHtml('#276B65')
    $read.ForeColor=[Drawing.Color]::White;$read.AccessibleName=$read.Text
    $reveal=New-Object Windows.Forms.Button
    $reveal.Text='Reveal / hide code';$reveal.Size=New-Object Drawing.Size(570,44);$reveal.Enabled=$false
    $browser=New-Object Windows.Forms.Button
    $browser.Text='Open management (no code in address)';$browser.Size=New-Object Drawing.Size(570,44)
    $close=New-Object Windows.Forms.Button
    $close.Text='Close and clear';$close.Size=New-Object Drawing.Size(570,44)
    foreach($control in @($read,$reveal,$browser,$close)) {
        $control.AccessibleName=$control.Text
        $layout.Controls.Add($control)
    }
    $form.CancelButton=$close
    $read.Add_Click({
        $read.Enabled=$false # One shot even on failure/cancellation; no reread.
        try {
            $result=Invoke-NexusFirstAccessRead $Path $true $box
            $status.Text='Code presented, not signed in. Type it into management. It may be used or expired.'
            $reveal.Enabled=$true
        } catch { $box.ClearCode();$status.Text='Code unavailable or possibly stale. No login or restart attempted. Expert private-file fallback remains available.' }
    }.GetNewClosure())
    $reveal.Add_Click({ $box.UseSystemPasswordChar=-not $box.UseSystemPasswordChar }.GetNewClosure())
    $browser.Add_Click({
        try { $status.Text=Open-NexusFirstAccessBrowser $Path }
        catch { $status.Text='Browser unavailable or authority/health unknown. No login attempted.' }
    }.GetNewClosure())
    $close.Add_Click({ $box.ClearCode();$form.Close() }.GetNewClosure())
    $timer=New-Object Windows.Forms.Timer
    $timer.Interval=60000
    $timer.Add_Tick({ $box.ClearCode();$form.Close() }.GetNewClosure())
    $form.Add_Shown({ [void]$read.Focus();$timer.Start() }.GetNewClosure())
    try { [void]$form.ShowDialog() }
    finally { $timer.Stop();$box.ClearCode();$timer.Dispose();$form.Dispose() }
}

function Show-NexusFirstAccessGuidance {
    # An available interactive desktop can display failure even when STA
    # preflight failed. Never emit a code or a console fallback. A genuinely
    # absent desktop cannot display anything: return failure to the launcher.
    Add-Type -AssemblyName System.Windows.Forms,System.Drawing
    if (-not ('NexusFirstAccessV1.Desktop' -as [type])) {
        Add-Type -Path (Join-Path $script:FirstAccessRoot 'NativeFirstAccess.cs') `
            -ReferencedAssemblies System.Windows.Forms,System.Drawing
    }
    if (-not (Test-NexusFirstAccessDesktop)) { return $false }
    $form=New-Object Windows.Forms.Form
    $form.Text='Nexus - first access unavailable'
    $form.ClientSize=New-Object Drawing.Size(640,240)
    $form.Font=New-Object Drawing.Font('Segoe UI',12)
    $form.BackColor=[Drawing.ColorTranslator]::FromHtml('#F6F8FA')
    $form.ForeColor=[Drawing.ColorTranslator]::FromHtml('#193B56')
    $form.StartPosition='CenterScreen'
    $label=New-Object Windows.Forms.Label
    $label.Text='Protected first access unavailable. Use an interactive current-user desktop and the matching fresh candidate bundle. No automatic sign-in or restart requested; expert private-file fallback retained.'
    $label.SetBounds(24,24,592,130)
    $label.AccessibleName='First access failure guidance'
    $close=New-Object Windows.Forms.Button
    $close.Text='Close';$close.AccessibleName='Close first access guidance'
    $close.SetBounds(24,170,592,44)
    $form.Controls.Add($label);$form.Controls.Add($close)
    $form.CancelButton=$close
    $close.Add_Click({ $form.Close() }.GetNewClosure())
    $form.Add_Shown({ [void]$close.Focus() }.GetNewClosure())
    try { [void]$form.ShowDialog();return $true }
    finally { $form.Dispose() }
}

if ($MyInvocation.InvocationName -ne '.') {
    try { Show-NexusFirstAccess $script:NexusFirstAccessManifest }
    catch {
        # Fixed owned GUI guidance only when a desktop exists. No raw error,
        # console/code reveal, persisted status/secret, or hidden restart.
        try { [void](Show-NexusFirstAccessGuidance) } catch {}
        exit 1
    }
}
