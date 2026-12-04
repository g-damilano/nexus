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
    if ($global:NexusFirstAccessOperation) {
        $global:NexusFirstAccessOperation.Check()
        return [NexusFirstAccessV1.PrivatePipe]::Run(
            'C:\Program Files\Docker\Docker\resources\bin\docker.exe',$encoded,10000,$global:NexusFirstAccessOperation)
    }
    return [NexusFirstAccessV1.PrivatePipe]::Run('C:\Program Files\Docker\Docker\resources\bin\docker.exe',$encoded,10000)
}

function Install-NexusFirstAccessWorkerBoundary {
    param($Operation)
    # Only this nested runspace's global scope, not environment/process globals.
    $global:NexusFirstAccessOperation=$Operation
    $global:NexusFirstAccessArtifactReader=${function:Read-NexusOwnedArtifact}
    function global:Read-NexusOwnedArtifact {
        param($Path,$Maximum)
        $global:NexusFirstAccessOperation.Check()
        $value=& $global:NexusFirstAccessArtifactReader $Path $Maximum
        $global:NexusFirstAccessOperation.Check()
        return $value
    }
    function global:Invoke-NexusDocker {
        param([string[]]$Arguments)
        $global:NexusFirstAccessOperation.Check()
        # Existing identity/binding code may only inspect these objects here.
        $allowed=($Arguments.Count -ge 2 -and (
            ($Arguments[0] -cin @('container','volume','network','image','context') -and $Arguments[1] -ceq 'inspect') -or
            ($Arguments[0] -ceq 'version' -and $Arguments[1] -ceq '--format')))
        Assert-NexusCandidate $allowed 'worker_docker_action_rejected'
        $all=@('--context','desktop-linux')+$Arguments
        $encoded=(($all | ForEach-Object {ConvertTo-NexusNativeArgument $_}) -join ' ')
        $value=[NexusFirstAccessV1.PrivatePipe]::Observe(
            'C:\Program Files\Docker\Docker\resources\bin\docker.exe',$encoded,$global:NexusFirstAccessOperation)
        $global:NexusFirstAccessOperation.Check()
        return $value # Observational only; no event logging or token exec here.
    }
    function global:Test-NexusManagementHealth {
        param([string]$Url)
        $global:NexusFirstAccessOperation.Check()
        $request=[Net.HttpWebRequest]::Create($Url+'/health')
        $request.Proxy=$null;$request.AllowAutoRedirect=$false
        $request.Timeout=2000;$request.ReadWriteTimeout=100
        $request.Headers['Origin']=$Url
        $response=$null;$bytes=New-Object byte[] 2049
        $clock=[Diagnostics.Stopwatch]::StartNew()
        try {
            $response=$request.GetResponse()
            $global:NexusFirstAccessOperation.Check()
            $stream=$response.GetResponseStream();$stream.ReadTimeout=100
            $count=0
            while($count -lt $bytes.Length) {
                $global:NexusFirstAccessOperation.Check()
                if($clock.ElapsedMilliseconds -ge 2000){return $false}
                $n=$stream.Read($bytes,$count,$bytes.Length-$count)
                $global:NexusFirstAccessOperation.Check()
                if($n -eq 0){break};$count+=$n
            }
            if($count -gt 2048 -or [int]$response.StatusCode -ne 200){return $false}
            $value=[Text.Encoding]::UTF8.GetString($bytes,0,$count)|ConvertFrom-Json
            return (@($value.PSObject.Properties).Count -eq 1 -and $value.management -ceq 'available')
        } catch {return $false}
        finally {
            $request.Abort()
            if($response){$response.Dispose()}
            [Array]::Clear($bytes,0,$bytes.Length)
        }
    }
}

function Invoke-NexusFirstAccessWorker {
    param([string]$Path,[string]$Action,$Operation)
    $secret=$null
    try {
        # UI authority was granted on its original interactive STA thread.
        # This same-process/current-user MTA worker must NOT re-run UI preflight.
        $Operation.Check()
        Assert-NexusCandidate ($Action -cin @('Read','Browser')) 'worker_action_rejected'
        $authority=Get-NexusFirstAccessAuthority $Path
        $Operation.Check()
        $before=Get-NexusFirstAccessBoot $authority
        $Operation.Check()
        $fresh=Get-NexusFirstAccessAuthority $Path
        $Operation.Check()
        Assert-NexusCandidate ((Get-NexusFirstAccessBoot $fresh) -ceq $before) 'first_access_boot_changed'
        $Operation.Check()
        if($Action -ceq 'Read') {
            $secret=Read-NexusFirstAccessPrivate $fresh
            $Operation.Check()
            Assert-NexusCandidate ($secret.Code -ceq 'code_read_private') $secret.Code
        }
        $after=Get-NexusFirstAccessAuthority $Path
        $Operation.Check()
        Assert-NexusCandidate ((Get-NexusFirstAccessBoot $after) -ceq $before) 'first_access_boot_changed'
        $Operation.Check()
        if($Action -ceq 'Read') {$Operation.Complete($secret,$after.data.url);$secret=$null}
        else {$Operation.CompleteBrowser($after.data.url)}
    } catch {$Operation.Fail()}
    finally {if($secret){$secret.Dispose()};$Operation.Finish()}
}

function Start-NexusFirstAccessWorker {
    param([string]$Path,[string]$Action,[int]$Milliseconds=60000)
    $operation=$null;$runspace=$null;$powershell=$null;$async=$null
    try {
        # Own every returned allocation before the next fallible step.
        $operation=[NexusFirstAccessV1.Operation]::FromUi($Milliseconds)
        $runspace=[RunspaceFactory]::CreateRunspace([Management.Automation.Runspaces.InitialSessionState]::CreateDefault2())
        $runspace.ApartmentState='MTA';$runspace.ThreadOptions='ReuseThread'
        $powershell=[PowerShell]::Create()
        $runspace.Open();$powershell.Runspace=$runspace
        $work=@'
param($Helper,$Path,$Action,$Operation)
$ErrorActionPreference='Stop'
$workerRequest=@{Context=$Operation;Path=$Path;Action=$Action}
try {
 . $Helper
 $Operation=$workerRequest.Context;$Path=$workerRequest.Path;$Action=$workerRequest.Action
 Install-NexusFirstAccessWorkerBoundary $Operation
 Invoke-NexusFirstAccessWorker $Path $Action $Operation | Out-Null
} catch { $workerRequest.Context.Fail();$workerRequest.Context.Finish() }
'@
        [void]$powershell.AddScript($work).AddArgument((Join-Path $script:FirstAccessRoot 'FirstAccess.ps1')).
            AddArgument($Path).AddArgument($Action).AddArgument($operation)
        $async=$powershell.BeginInvoke()
        return [pscustomobject]@{Operation=$operation;PowerShell=$powershell;Runspace=$runspace
            Async=$async;Action=$Action;StartupUncertain=$false}
    } catch {
        if($operation){$operation.Cancel()}
        $safe=$true
        try{
            if($powershell -and $powershell.InvocationStateInfo.State -notin @('NotStarted','Completed','Failed','Stopped')){
                $safe=$false
            }
            if($runspace -and $runspace.RunspaceStateInfo.State -notin @('BeforeOpen','Opened','Closed','Broken')){
                $safe=$false
            }
            if($operation -and $operation.ActiveChildren -ne 0){$safe=$false}
        }catch{$safe=$false}
        if($safe){
            if($operation){$operation.Finish()}
            if($operation -and -not $operation.CleanupConfirmed){$safe=$false}
        }
        if($safe){
            if($async -and $powershell){try{[void]$powershell.EndInvoke($async)}catch{}}
            if($powershell){try{$powershell.Dispose()}catch{$safe=$false}}
            if($runspace){try{$runspace.Dispose()}catch{$safe=$false}}
            if($safe){
                if($operation){$operation.Dispose()}
                throw 'worker_start_unavailable'
            }
        }
        # Running/partially opened/unknown work retains explicit ownership.
        # No Stop or unfinished Dispose, no missing-handle "success".
        if($operation){$operation.Uncertain()}
        return [pscustomobject]@{Operation=$operation;PowerShell=$powershell;Runspace=$runspace
            Async=$async;Action=$Action;StartupUncertain=$true}
    }
}

function Close-NexusFirstAccessWorker {
    param($Job)
    if(-not $Job){return $true}
    try {
    $Job.Operation.Cancel()
    # Never a blocking Stop()/Dispose() on an unfinished pipeline. All production
    # native/health waits are bounded and cancellation-aware. Truthful hold if
    # termination/drain cannot be proved within this join budget.
    $done=$false
    if($Job.Async){
        $done=$Job.Async.AsyncWaitHandle.WaitOne(3000)
    }else{
        # A throwing start may have scheduled work without returning its
        # async handle. Observe only owned SDK states, with the same join cap.
        $join=[Diagnostics.Stopwatch]::StartNew()
        while($join.ElapsedMilliseconds -lt 3000){
            $pipelineDone=(-not $Job.PowerShell -or $Job.PowerShell.InvocationStateInfo.State -in @('NotStarted','Completed','Failed','Stopped'))
            $spaceDone=(-not $Job.Runspace -or $Job.Runspace.RunspaceStateInfo.State -in @('BeforeOpen','Opened','Closed','Broken'))
            if($pipelineDone -and $spaceDone){$done=$true;break}
            [Threading.Thread]::Sleep(10)
        }
    }
    if(-not $done){$Job.Operation.Uncertain();return $false}
    if($Job.Async -and $Job.PowerShell){try {[void]$Job.PowerShell.EndInvoke($Job.Async)}catch{}}
    if($Job.Operation.ActiveChildren -ne 0){$Job.Operation.Uncertain();return $false}
    $Job.Operation.Finish()
    $clean=$Job.Operation.CleanupConfirmed
    if($Job.PowerShell){$Job.PowerShell.Streams.Error.Clear();$Job.PowerShell.Dispose()}
    if($Job.Runspace){$Job.Runspace.Dispose()}
    $Job.Operation.Dispose()
    return $clean
    } catch {$Job.Operation.Uncertain();return $false}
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
    $heading.Text="Nexus | Protected first access`nOwnership record: $([IO.Path]::GetFileName((Split-Path $Path -Parent))) (checked on Read)"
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
    $state=[pscustomobject]@{Job=$null;Generation=0;ReadRequested=$false;Closing=$false;CleanupUncertain=$false}
    $start={
        param($action)
        if($state.Closing -or $state.Job){return}
        if($action -ceq 'Read'){
            if($state.ReadRequested){return};$state.ReadRequested=$true
        }
        $state.Generation++
        $box.ClearCode();$read.Enabled=$false;$reveal.Enabled=$false;$browser.Enabled=$false
        $status.Text='Checking this owned instance. Close cancels; no automatic login or restart.'
        try {
            $state.Job=Start-NexusFirstAccessWorker $Path $action
            $state.Job | Add-Member NoteProperty Generation $state.Generation
            if($state.Job.StartupUncertain){
                $state.CleanupUncertain=$true
                $status.Text='UNCERTAIN worker startup custody. Close to attempt bounded cleanup; do not retry or restart.'
            }
        } catch {
            $status.Text='First access unavailable. No login or restart attempted.'
            $browser.Enabled=$true;$read.Enabled=-not $state.ReadRequested
        }
    }.GetNewClosure()
    $read.Add_Click({ & $start 'Read' }.GetNewClosure())
    $reveal.Add_Click({
        if(-not $state.Job -and -not $state.Closing){$box.UseSystemPasswordChar=-not $box.UseSystemPasswordChar}
    }.GetNewClosure())
    $browser.Add_Click({ & $start 'Browser' }.GetNewClosure())
    $close.Add_Click({$form.Close()}.GetNewClosure())
    $form.Add_FormClosing({
        $state.Closing=$true;$state.Generation++
        if($state.Job){$state.Job.Operation.Cancel()}
        $box.ClearCode()
    }.GetNewClosure())
    $completion=New-Object Windows.Forms.Timer
    $completion.Interval=50
    $completion.Add_Tick({
        $job=$state.Job
        if(-not $job -or $job.StartupUncertain -or -not $job.Async.IsCompleted){return}
        if(-not $state.Closing -and $job.Generation -eq $state.Generation){
            try {
                if($job.Action -ceq 'Read' -and $job.Operation.Present($box)){
                    $heading.Text="Nexus | Protected first access`n$($job.Operation.BrowserUrl)"
                    $reveal.Enabled=$true
                    $status.Text='Code presented, not signed in. Type it into management. It may be used or expired.'
                } elseif($job.Action -ceq 'Browser' -and $job.Operation.Code -ceq 'browser_verified'){
                    Open-NexusCandidateBrowser $job.Operation.BrowserUrl
                    $status.Text='Browser requested without a code in its address. Not signed in.'
                } else {$box.ClearCode();$status.Text='Code unavailable or possibly stale. No login or restart attempted.'}
            } catch {$box.ClearCode();$status.Text='First access unavailable. No login or restart attempted.'}
        }
        $clean=Close-NexusFirstAccessWorker $job
        $state.Job=$null
        if(-not $clean){$status.Text='UNCERTAIN worker cleanup. No retry or restart attempted.'}
        $browser.Enabled=$clean;$read.Enabled=($clean -and -not $state.ReadRequested)
    }.GetNewClosure())
    $timer=New-Object Windows.Forms.Timer
    $timer.Interval=60000
    $timer.Add_Tick({ $box.ClearCode();$form.Close() }.GetNewClosure())
    $form.Add_Shown({ [void]$read.Focus();$timer.Start();$completion.Start() }.GetNewClosure())
    try { [void]$form.ShowDialog() }
    finally {
        $timer.Stop();$completion.Stop();$box.ClearCode()
        $clean=Close-NexusFirstAccessWorker $state.Job
        $timer.Dispose();$completion.Dispose();$form.Dispose()
        if(-not $clean -or $state.CleanupUncertain){throw 'worker_cleanup_uncertain'}
    }
}

function Show-NexusFirstAccessGuidance {
    param([bool]$CleanupUncertain=$false)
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
    if($CleanupUncertain){
        $label.Text='UNCERTAIN worker cleanup. Cancelled work did not prove bounded cleanup. Do not retry or restart. Close this dialog and use the expert recovery path.'
    }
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
        $cleanupUncertain=($_.Exception.Message -ceq 'worker_cleanup_uncertain')
        try { [void](Show-NexusFirstAccessGuidance $cleanupUncertain) } catch {}
        exit 1
    }
}
