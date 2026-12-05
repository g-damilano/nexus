#requires -Version 5.1
# One actual source-free graphical create -> verify -> protected dialog/cancel.
# No Read, Reveal, browser, login, old instance or VPN operation.
param([string]$Bundle,[string]$Root,[string]$AllocationHelper,[switch]$ApproveFreshQualification)
$ErrorActionPreference='Stop'
if(-not $ApproveFreshQualification){throw 'qualification_consent_required'}
$script:Graph=@{Bundle=[IO.Path]::GetFullPath($Bundle);Root=[IO.Path]::GetFullPath($Root)
    Instance=(Join-Path $Root 'instance');Port=18914;Subnet='10.254.253.96/28'
    Step=0;Failure=$null;Ticks=0;DialogSeen=$false;DialogCloseRequested=$false}
[void](New-Item -ItemType Directory -Path $script:Graph.Root -ErrorAction Stop)
$env:TEMP=$script:Graph.Root;$env:TMP=$script:Graph.Root
$env:LOCALAPPDATA=Join-Path $script:Graph.Root 'local'
[void](New-Item -ItemType Directory -Path (Join-Path $env:LOCALAPPDATA 'Temp/opencode') -Force)
$env:PSModuleAnalysisCachePath=Join-Path $script:Graph.Root 'module-cache.bin'
. (Join-Path $script:Graph.Bundle 'Manage-NexusManagementCandidate.ps1')
$script:NexusEvidence=$null;$script:NexusEventBuffer=New-Object Collections.Generic.List[object]
if((Get-FileHash -LiteralPath $AllocationHelper).Hash.ToLowerInvariant() -cne '9f48d6ce64db5147213631b0adf59f4d11a473c29b71519d42e0de692b4f728c'){throw 'allocation_helper_pin_mismatch'}
$tokens=$null;$errors=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($AllocationHelper,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'allocation_helper_parse_failed'}
foreach($name in @('Range','No-Overlap')){
    $nodes=@($tree.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
    if($nodes.Count -ne 1){throw 'allocation_helper_not_unique'}
    . ([scriptblock]::Create($nodes[0].Extent.Text))
}
$script:RequestedRange=Range $script:Graph.Subnet
$networkIds=@((Invoke-NexusCheckedDocker @('network','ls','--format','{{.ID}}')).Split("`n")|ForEach-Object {$_.Trim()}|Where-Object {$_})
foreach($id in $networkIds){
    $network=(Invoke-NexusCheckedDocker @('network','inspect',$id,'--format','{{json .}}'))|ConvertFrom-Json
    foreach($cfg in @($network.IPAM.Config)){if($cfg.Subnet){No-Overlap $cfg.Subnet}}
}
foreach($route in @(Get-NetRoute -AddressFamily IPv4|Where-Object {$_.DestinationPrefix -cne '0.0.0.0/0'})){No-Overlap $route.DestinationPrefix}
foreach($address in @(Get-NetIPAddress -AddressFamily IPv4)){No-Overlap ($address.IPAddress+'/'+$address.PrefixLength)}
. (Join-Path $script:Graph.Bundle 'CreateNexus.ps1')
[void](Test-CreationBundle $script:Graph.Bundle)
Initialize-Creation
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class NexusOwnedDialogCancel {
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder b,int n);
 [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);
 public static bool Close(IntPtr h,int expectedPid) {
  uint pid;GetWindowThreadProcessId(h,out pid);
  var text=new StringBuilder(256);GetWindowText(h,text,256);
  if(pid!=(uint)expectedPid || text.ToString()!="Nexus - protected first access") return false;
  return PostMessage(h,0x0010,IntPtr.Zero,IntPtr.Zero); // Only WM_CLOSE.
 }
}
'@
$watch=[Diagnostics.Stopwatch]::StartNew()
function Save-GraphicalForm {
    param($Form,[string]$Name)
    $bitmap=New-Object Drawing.Bitmap($Form.Width,$Form.Height)
    try{
        $Form.DrawToBitmap($bitmap,(New-Object Drawing.Rectangle(0,0,$Form.Width,$Form.Height)))
        $bitmap.Save((Join-Path $script:Graph.Root $Name),[Drawing.Imaging.ImageFormat]::Png)
    }finally{$bitmap.Dispose()}
}
$driver=New-Object Windows.Forms.Timer;$driver.Interval=100
$driver.Add_Tick({
    try{
        $script:Graph.Ticks++
        $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - create local candidate'})[0]
        if(-not $form){return}
        if($script:Graph.Failure){
            if([NexusCreationV1.Child]::CustodyCount -eq 0){$form.Close()}
            return
        }
        if($watch.Elapsed.TotalSeconds -gt 180){throw 'integrated_ui_timeout'}
        $c=@{};foreach($item in $form.Controls[0].Controls){if($item.Name){$c[$item.Name]=$item}}
        if($c.Status.Text.StartsWith('UNKNOWN') -or $c.Status.Text.StartsWith('Blocked:')){throw 'product_ui_reported_hold'}
        switch($script:Graph.Step){
            0{
                $c.Label.Text='Qualified current Nexus';$c.Root.Text=$script:Graph.Instance;$c.Port.Text=[string]$script:Graph.Port
                $c.Advanced.Checked=$true
                $form.Controls.Find('CurrentImage',$true)[0].Checked=$true
                $form.Controls.Find('NetworkSubnet',$true)[0].Text=$script:Graph.Subnet
                $c.Check.PerformClick();$script:Graph.Step=1
            }
            1{
                if(-not $c.Consent.Enabled){return}
                if(-not $c.Review.Text.Contains('current95') -or -not $c.Review.Text.Contains($script:Graph.Subnet)){throw 'review_does_not_match_selection'}
                $form.Controls[0].ScrollControlIntoView($form.Controls.Find('CurrentImage',$true)[0])
                Save-GraphicalForm $form 'actual-advanced.png'
                $form.Controls[0].ScrollControlIntoView($c.Review)
                Save-GraphicalForm $form 'actual-review.png'
                $c.Consent.Checked=$true;$c.Create.PerformClick();$script:Graph.Step=2
            }
            2{
                if(-not $c.Handoff.Enabled){return}
                if(-not $c.Status.Text.Contains('Not signed in')){throw 'false_signin_status'}
                $form.Controls[0].ScrollControlIntoView($c.Handoff)
                $c.Handoff.PerformClick();$script:Graph.Step=3
            }
            3{
                foreach($child in [NexusCreationV1.Child]::Snapshot()){
                    $process=$child.GetType().GetField('process',[Reflection.BindingFlags]'Instance,NonPublic').GetValue($child)
                    if(-not $process -or $process.HasExited){continue}
                    $process.Refresh()
                    if($process.MainWindowTitle -ceq 'Nexus - protected first access'){
                        $script:Graph.DialogSeen=$true
                        if(-not [NexusOwnedDialogCancel]::Close($process.MainWindowHandle,$process.Id)){throw 'owned_dialog_close_unverified'}
                        $script:Graph.DialogCloseRequested=$true;$script:Graph.Step=4
                    }
                }
            }
            4{
                if(-not $c.Status.Text.StartsWith('Protected first access closed.')){return}
                if([NexusCreationV1.Child]::CustodyCount -ne 0){throw 'child_custody_not_released'}
                $script:Graph.Step=5;$form.Close()
            }
        }
    }catch{
        $message=$_.Exception.Message
        $script:Graph.Failure=if($message -cmatch '\A[a-z_]+\z'){$message}else{'integrated_ui_unverified'}
        if($form -and [NexusCreationV1.Child]::CustodyCount -eq 0){$form.Close()}
    }
})
$driver.Start()
$report=[ordered]@{status='HOLD';driver_read_requests=0;browser_requests=0;login_requests=0
    subtype='Real UI and owned processes; no mocks. WM_CLOSE targets only owned PID and exact dialog title.'}
try{
    Show-CreationCandidate
    if($script:Graph.Failure){throw $script:Graph.Failure}
    if($script:Graph.Step -ne 5 -or -not $script:Graph.DialogSeen -or -not $script:Graph.DialogCloseRequested){throw 'integrated_flow_incomplete'}
    $manifest=Join-Path $script:Graph.Instance 'evidence/ownership.json'
    . (Join-Path $script:Graph.Instance 'bundle/FirstAccess.ps1')
    $authority=Get-NexusFirstAccessAuthority $manifest
    if($authority.data.image -cne 'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14' -or
        $authority.plan.network_subnet -cne $script:Graph.Subnet){throw 'selected_runtime_binding_mismatch'}
    [void](Get-NexusOwnedObservation $authority)
    $request=[Net.HttpWebRequest]::Create($authority.data.url+'/api/configuration')
    $request.Proxy=$null;$request.AllowAutoRedirect=$false;$request.Timeout=5000;$request.ReadWriteTimeout=5000
    try{$response=$request.GetResponse();$response.Close();throw 'protected_boundary_not_401'}
    catch [Net.WebException]{
        if($null -eq $_.Exception.Response -or [int]$_.Exception.Response.StatusCode -ne 401){throw 'protected_boundary_not_401'}
        $_.Exception.Response.Close()
    }
    $stop=Invoke-NexusOwnedManagement 'Stop' $manifest $true $false
    if($stop.outcome -cne 'OWNED_OBSERVATION' -or $stop.running_observed -ne $false -or $stop.state_calls -ne 1){throw 'owned_stop_unverified'}
    [void](Get-NexusFirstAccessAuthority $manifest);[void](Get-NexusOwnedObservation $authority)
    $report.status='PASS_SCOPED_ACTUAL_GRAPHICAL95_CREATE_AND_DIALOG'
    $report.current95_and_subnet_bound=$true;$report.protected_status=401;$report.final_stopped=$true
    $report.dialog_opened_and_cancelled=$true;$report.child_custody_released=$true
    $report.source_manifest_sha256=(Get-FileHash -LiteralPath (Join-Path $script:Graph.Bundle 'source-manifest.json')).Hash.ToLowerInvariant()
}catch{
    $message=$_.Exception.Message
    $report.failure=if($message -cmatch '\A[a-z_]+\z'){$message}else{'integrated_result_unverified'}
}finally{
    $driver.Stop();$driver.Dispose()
    $report.phase_step=$script:Graph.Step
    $report.dialog_seen=$script:Graph.DialogSeen
    [IO.File]::WriteAllText((Join-Path $script:Graph.Root 'public-results.json'),(($report|ConvertTo-Json -Depth 6)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $report|ConvertTo-Json -Depth 6
}
if($report.status -cne 'PASS_SCOPED_ACTUAL_GRAPHICAL95_CREATE_AND_DIALOG'){exit 1}
