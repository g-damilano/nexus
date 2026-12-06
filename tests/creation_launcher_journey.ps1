#requires -Version 5.1
# Normal WSH entry and non-secret GUI setup. Leaves the operator at sign-in.
# Never reads a code control, clicks Read/Reveal, or captures a secret/dialog.
param([string]$Bundle,[string]$Root,[string]$AllocationHelper,[switch]$ApproveFreshQualification)
$ErrorActionPreference='Stop'
if(-not $ApproveFreshQualification){throw 'qualification_consent_required'}
$script:Journey=@{Bundle=[IO.Path]::GetFullPath($Bundle);Root=[IO.Path]::GetFullPath($Root)
    Instance=(Join-Path $Root 'instance');Port=18915;Subnet='10.254.253.112/28'}
if(-not $script:Journey.Bundle.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase) -or
    -not $script:Journey.Root.StartsWith('G:\',[StringComparison]::OrdinalIgnoreCase)){throw 'qualified_g_paths_required'}
[void](New-Item -ItemType Directory -Path $script:Journey.Root -ErrorAction Stop)
$env:TEMP=$script:Journey.Root;$env:TMP=$script:Journey.Root
. (Join-Path $script:Journey.Bundle 'Manage-NexusManagementCandidate.ps1')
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
$script:RequestedRange=Range $script:Journey.Subnet
foreach($id in @((Invoke-NexusCheckedDocker @('network','ls','--format','{{.ID}}')).Split("`n")|ForEach-Object {$_.Trim()}|Where-Object {$_})){
    $network=(Invoke-NexusCheckedDocker @('network','inspect',$id,'--format','{{json .}}'))|ConvertFrom-Json
    foreach($cfg in @($network.IPAM.Config)){if($cfg.Subnet){No-Overlap $cfg.Subnet}}
}
foreach($r in @(Get-NetRoute -AddressFamily IPv4|Where-Object {$_.DestinationPrefix -cne '0.0.0.0/0'})){No-Overlap $r.DestinationPrefix}
foreach($a in @(Get-NetIPAddress -AddressFamily IPv4)){No-Overlap ($a.IPAddress+'/'+$a.PrefixLength)}
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
function Wait-Journey {
    param([scriptblock]$Read,[string]$Failure,[int]$Seconds=90)
    $watch=[Diagnostics.Stopwatch]::StartNew()
    do{
        $value=& $Read
        if($value){return $value}
        Start-Sleep -Milliseconds 200
    }while($watch.Elapsed.TotalSeconds -lt $Seconds)
    throw $Failure
}
function Find-JourneyControl {
    param([string]$Name,$Type)
    $condition=New-Object Windows.Automation.AndCondition(
        (New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::NameProperty,$Name)),
        (New-Object Windows.Automation.PropertyCondition([Windows.Automation.AutomationElement]::ControlTypeProperty,$Type)))
    return $script:Journey.Window.FindFirst([Windows.Automation.TreeScope]::Descendants,$condition)
}
function Set-JourneyText {
    param([string]$Name,[string]$Value)
    $element=Find-JourneyControl $Name ([Windows.Automation.ControlType]::Edit)
    if(-not $element -or $element.Current.IsPassword){throw 'nonsecret_edit_not_found'}
    $element.SetFocus()
    $element.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).SetValue($Value)
}
function Invoke-JourneyButton {
    param([string]$Name)
    $element=Find-JourneyControl $Name ([Windows.Automation.ControlType]::Button)
    if(-not $element -or -not $element.Current.IsEnabled){throw 'button_unavailable'}
    $element.SetFocus()
    $element.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
}
function Toggle-JourneyOption {
    param([string]$Name)
    $element=Find-JourneyControl $Name ([Windows.Automation.ControlType]::CheckBox)
    if(-not $element){throw 'option_unavailable'}
    $element.SetFocus()
    $pattern=$element.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern)
    if($pattern.Current.ToggleState -ne [Windows.Automation.ToggleState]::On){$pattern.Toggle()}
}
$report=[ordered]@{status='HOLD';phase='normal-launch';driver_read_actions=0;browser_actions=0;login_requests=0}
$hostProcess=$null
try{
    $start=New-Object Diagnostics.ProcessStartInfo
    $start.FileName='C:\Windows\System32\wscript.exe'
    $start.Arguments='//B //Nologo '+(ConvertTo-NexusNativeArgument (Join-Path $script:Journey.Bundle 'LaunchCreate.vbs'))
    $start.UseShellExecute=$false
    $hostProcess=[Diagnostics.Process]::Start($start)
    if(-not $hostProcess){throw 'wsh_start_unconfirmed'}
    $child=Wait-Journey {
        @(Get-CimInstance Win32_Process -Filter ("ParentProcessId = "+$hostProcess.Id)|Where-Object {
            $_.ExecutablePath -ieq 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -and
            $_.CommandLine.IndexOf((Join-Path $script:Journey.Bundle 'CreateNexus.ps1'),[StringComparison]::OrdinalIgnoreCase) -ge 0
        })|Select-Object -First 1
    } 'normal_gui_child_unavailable'
    $gui=Get-Process -Id $child.ProcessId
    $handle=Wait-Journey {
        $gui.Refresh()
        if($gui.MainWindowTitle -ceq 'Nexus - create local candidate'){$gui.MainWindowHandle}
    } 'normal_gui_window_unavailable'
    $script:Journey.Window=[Windows.Automation.AutomationElement]::FromHandle($handle)
    if($script:Journey.Window.Current.ProcessId -ne $child.ProcessId){throw 'normal_gui_window_owner_mismatch'}
    [IO.File]::WriteAllText((Join-Path $script:Journey.Root 'process-custody-private.json'),(@{
        wscript_pid=$hostProcess.Id;gui_pid=$child.ProcessId;gui_creation=$child.CreationDate
        source_manifest=(Get-FileHash -LiteralPath (Join-Path $script:Journey.Bundle 'source-manifest.json')).Hash.ToLowerInvariant()
    }|ConvertTo-Json))
    $report.phase='graphical-setup'
    Set-JourneyText 'Instance label (display only)' 'Nexus protected sign-in'
    Set-JourneyText 'New G: child folder (parent must exist)' $script:Journey.Instance
    Set-JourneyText 'Loopback management port (1024-65535)' ([string]$script:Journey.Port)
    Toggle-JourneyOption 'Advanced candidate image and network'
    Toggle-JourneyOption 'Use qualified current95 instead of legacy033'
    Set-JourneyText 'Optional private IPv4 /28 network' $script:Journey.Subnet
    Invoke-JourneyButton 'Check prerequisites (no creation)'
    [void](Wait-Journey {
        $e=Find-JourneyControl 'Approve new resources and non-cancellable creation consequences' ([Windows.Automation.ControlType]::CheckBox)
        if($e -and $e.Current.IsEnabled){$e}
    } 'prerequisite_review_not_ready')
    Toggle-JourneyOption 'Approve new resources and non-cancellable creation consequences'
    Invoke-JourneyButton 'Create this new instance'
    [void](Wait-Journey {
        $e=Find-JourneyControl 'Open protected first access (no automatic Read)' ([Windows.Automation.ControlType]::Button)
        if($e -and $e.Current.IsEnabled){$e}
    } 'fresh_gui_verification_not_ready' 120)
    $manifest=Join-Path $script:Journey.Instance 'evidence/ownership.json'
    $authority=Read-NexusOwnedManifest $manifest
    if($authority.data.image -cne 'sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14' -or
        $authority.plan.network_subnet -cne $script:Journey.Subnet){throw 'fresh_authority_selection_mismatch'}
    $status=Invoke-NexusOwnedManagement 'Status' $manifest $false $false
    if($status.outcome -cne 'OWNED_OBSERVATION' -or -not $status.running_observed -or -not $status.health_verified){throw 'fresh_management_not_observed'}
    $report.status='NORMAL_WSH_GRAPHICAL95_READY_FOR_OPERATOR_SIGNIN'
    $report.phase='operator-signin'
    $report.url=$authority.data.url
    $report.normal_launcher_observed=$true;$report.creation_and_owner_verified=$true
    $report.authentication_verified=$false
    $report.next='Operator opens protected access, opens management FIRST, then reads/reveals and manually types the code. Never send the code to the agent.'
    [IO.File]::WriteAllText((Join-Path $script:Journey.Root 'ready-public.json'),(($report|ConvertTo-Json)+"`n"))
    $report|ConvertTo-Json
    # Retain normal WSH host ownership while the operator uses/closes its GUI.
    if(-not $hostProcess.WaitForExit(900000)){throw 'operator_session_still_open'}
    $report.phase='launcher-terminal';$report.launcher_exit=$hostProcess.ExitCode
    $report.status='NORMAL_WSH_HOST_EXIT_OBSERVED_NOT_SIGNIN_PROOF'
}catch{
    $report.status='HOLD'
    $message=$_.Exception.Message
    $report.failure=if($message -cmatch '\A[a-z_]+\z'){$message}else{'normal_journey_unverified'}
}finally{
    [IO.File]::WriteAllText((Join-Path $script:Journey.Root 'observer-public.json'),(($report|ConvertTo-Json)+"`n"))
    if($hostProcess -and $hostProcess.HasExited){$hostProcess.Dispose()}
}
