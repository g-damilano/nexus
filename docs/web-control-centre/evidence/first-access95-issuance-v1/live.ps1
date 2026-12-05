#requires -Version 5.1
# Fresh capsule/shortcut issuance only. Never launches the entry or desktop/token path.
param([string]$Repository,[switch]$ApproveScopedQualification)
$ErrorActionPreference='Stop'
if(-not $ApproveScopedQualification){throw 'qualification_consent_required'}
$script:Lab=[ordered]@{repo=[IO.Path]::GetFullPath($Repository)
    root='G:/NexusQualification/first-access95-issuance-v1/live';subnet='10.254.253.64/28'
    name='nexus-fa95-issuance-v1';volume='nexus-fa95-issuance-v1-state';port=18909
    image='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'}
$pins=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'source-pins.json') -Raw|ConvertFrom-Json
foreach($p in $pins.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path $script:Lab.repo $p.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $p.Value){throw 'source_pin_mismatch'}
}
[void](New-Item -ItemType Directory -Path $script:Lab.root -ErrorAction Stop)
$script:InputFolder=Join-Path $script:Lab.root 'distribution'
[void](New-Item -ItemType Directory -Path $script:InputFolder)
foreach($p in $pins.PSObject.Properties){[IO.File]::Copy((Join-Path $script:Lab.repo $p.Name),(Join-Path $script:InputFolder (Split-Path $p.Name -Leaf)),$false)}
$env:TEMP=$script:Lab.root;$env:TMP=$script:Lab.root
$env:LOCALAPPDATA=Join-Path $script:Lab.root 'local'
[void](New-Item -ItemType Directory -Path (Join-Path $env:LOCALAPPDATA 'Temp/opencode') -Force)
$env:PSModuleAnalysisCachePath=Join-Path $script:Lab.root 'module-cache.bin'
. (Join-Path $script:InputFolder 'Manage-NexusManagementCandidate.ps1')
$script:NexusEvidence=$null;$script:NexusEventBuffer=New-Object Collections.Generic.List[object]
# Reuse the pinned existing read-only allocation helpers, not another validator.
$prior=Join-Path $script:Lab.repo 'docs/web-control-centre/evidence/owned-subnet-v1/live.ps1'
if((Get-FileHash -LiteralPath $prior -Algorithm SHA256).Hash.ToLowerInvariant() -cne '9f48d6ce64db5147213631b0adf59f4d11a473c29b71519d42e0de692b4f728c'){throw 'allocation_helper_pin_mismatch'}
$tokens=$null;$errors=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($prior,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'allocation_helper_parse_failed'}
foreach($n in @('Range','No-Overlap')){
    $nodes=@($tree.FindAll({param($a)$a -is [Management.Automation.Language.FunctionDefinitionAst] -and $a.Name -ceq $n},$true))
    if($nodes.Count -ne 1){throw 'allocation_helper_not_unique'}
    . ([scriptblock]::Create($nodes[0].Extent.Text))
}
$script:Public=[ordered]@{status='HOLD';phase='allocation';token_reads=0;desktop_calls=0
    entry_launches=0;login_requests=0;final_stopped=$false;subnet=$script:Lab.subnet;image=$script:Lab.image}
$script:Manifest=$null
try{
    $script:RequestedRange=Range $script:Lab.subnet
    $ids=@((Invoke-NexusCheckedDocker @('network','ls','--format','{{.ID}}')).Split("`n")|ForEach-Object {$_.Trim()}|Where-Object {$_})
    $allocations=0
    foreach($id in $ids){
        $net=(Invoke-NexusCheckedDocker @('network','inspect',$id,'--format','{{json .}}'))|ConvertFrom-Json
        foreach($cfg in @($net.IPAM.Config)){if($cfg.Subnet){No-Overlap $cfg.Subnet;$allocations++}}
    }
    $routes=@(Get-NetRoute -AddressFamily IPv4 -ErrorAction Stop|Where-Object {$_.DestinationPrefix -cne '0.0.0.0/0'})
    foreach($r in $routes){No-Overlap $r.DestinationPrefix}
    $addresses=@(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop)
    foreach($a in $addresses){No-Overlap ($a.IPAddress+'/'+$a.PrefixLength)}
    $script:Public.allocation=@{networks=$ids.Count;allocations=$allocations;routes=$routes.Count
        addresses=$addresses.Count;overlap=$false;reservation=$false}
    $script:Bundle=Join-Path $script:Lab.root 'candidate'
    $script:Evidence=Join-Path $script:Lab.root 'private-evidence'
    $script:Public.phase='creator'
    $arguments=@('-NoProfile','-NonInteractive','-File',(Join-Path $script:InputFolder 'New-FirstAccessCandidate.ps1')
        '-BundleDirectory',$script:Bundle,'-EvidenceDirectory',$script:Evidence,'-InstanceName',$script:Lab.name
        '-StateVolume',$script:Lab.volume,'-Port',[string]$script:Lab.port,'-ImageId',$script:Lab.image
        '-NetworkSubnet',$script:Lab.subnet,'-ApproveCreation')
    $start=New-Object Diagnostics.ProcessStartInfo
    $start.FileName='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
    $start.Arguments=(($arguments|ForEach-Object {ConvertTo-NexusNativeArgument $_}) -join ' ')
    $start.WorkingDirectory=$script:Lab.root
    $start.UseShellExecute=$false;$start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
    $process=New-Object Diagnostics.Process
    $process.StartInfo=$start
    try{
        if(-not $process.Start()){throw 'creator_start_failed'}
        $out=$process.StandardOutput.ReadToEndAsync();$err=$process.StandardError.ReadToEndAsync()
        if(-not $process.WaitForExit(90000)){
            # No terminate/retry/adoption on an uncertain creation.
            throw 'creator_completion_uncertain'
        }
        if(-not $out.Wait(5000) -or -not $err.Wait(5000)){throw 'creator_streams_uncertain'}
        [IO.File]::WriteAllText((Join-Path $script:Lab.root 'creator-private-stdout.json'),$out.Result)
        [IO.File]::WriteAllText((Join-Path $script:Lab.root 'creator-private-stderr.txt'),$err.Result)
        if($process.ExitCode -ne 0 -or $err.Result){throw 'creator_did_not_succeed'}
        $result=$out.Result|ConvertFrom-Json
    }finally{$process.Dispose()}
    if($result.outcome -cne 'MANAGEMENT_HEALTH_VERIFIED' -or $result.first_access_capsule_verified -ne $true){
        throw 'creator_capsule_not_verified'
    }
    $expectedManifest=Join-Path $script:Evidence 'ownership.json'
    if(-not [string]::Equals($result.ownership_manifest,$expectedManifest,[StringComparison]::OrdinalIgnoreCase)){throw 'creator_manifest_path_mismatch'}
    $script:Manifest=$expectedManifest
    $script:Public.phase='installed-consumer'
    . (Join-Path $script:Bundle 'FirstAccess.ps1')
    if('NexusFirstAccessV1.PrivatePipe' -as [type]){throw 'unexpected_private_reader_initialization'}
    $authority=Get-NexusFirstAccessAuthority $script:Manifest
    if($authority.data.image -cne $script:Lab.image -or $authority.plan.network_subnet -cne $script:Lab.subnet -or
        $authority.data.container -cne ($script:Lab.name+'-management') -or $authority.data.volume -cne $script:Lab.volume){
        throw 'installed_authority_contract_mismatch'
    }
    $info=Get-NexusOwnedObservation $authority
    if($info.State.Running -ne $true){throw 'fresh_management_not_running'}
    foreach($p in $pins.PSObject.Properties){
        foreach($folder in @($script:InputFolder,$script:Bundle)){
            if((Get-FileHash -LiteralPath (Join-Path $folder (Split-Path $p.Name -Leaf)) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $p.Value){throw 'installed_source_mismatch'}
        }
    }
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
    foreach($relative in @('runtime','runtime/temp','runtime/local','runtime/local/Temp','runtime/local/Temp/opencode')){
        $acl=Get-Acl -LiteralPath (Join-Path $script:Bundle $relative)
        if(-not $acl.AreAccessRulesProtected -or $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -cne $sid.Value){throw 'runtime_acl_unverified'}
        $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
        if($rules.Count -ne 1 -or $rules[0].IdentityReference.Value -cne $sid.Value -or
            $rules[0].AccessControlType -ne [Security.AccessControl.AccessControlType]::Allow -or
            $rules[0].FileSystemRights -ne [Security.AccessControl.FileSystemRights]::FullControl){throw 'runtime_acl_unverified'}
    }
    $script:Public.runtime_acl_verified=$true
    $shortcut=Join-Path $script:Bundle 'Nexus first access.lnk'
    Assert-NexusOwnedPath $shortcut
    if($result.first_access_entry -cne $shortcut){throw 'shortcut_result_mismatch'}
    $shell=New-Object -ComObject WScript.Shell
    $link=$shell.CreateShortcut($shortcut) # Load metadata only: never Save, Run or Exec.
    $expectedArgs='//B //Nologo '+(ConvertTo-NexusNativeArgument (Join-Path $script:Bundle 'LaunchFirstAccess.vbs'))+
        ' '+(ConvertTo-NexusNativeArgument $script:Manifest)
    if(-not [string]::Equals($link.TargetPath,'C:\Windows\System32\wscript.exe',[StringComparison]::OrdinalIgnoreCase) -or
        $link.Arguments -cne $expectedArgs -or
        -not [string]::Equals($link.WorkingDirectory,$script:Bundle,[StringComparison]::OrdinalIgnoreCase)){throw 'shortcut_metadata_mismatch'}
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($link)
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($shell)
    $script:Public.shortcut_metadata_verified=$true
    $script:Public.capsule_source_and_manifest_verified=$true
    $script:Public.health_verified=$result.health_verified
    $client=[Net.HttpWebRequest]::Create($authority.data.url+'/api/configuration')
    $client.Proxy=$null;$client.AllowAutoRedirect=$false;$client.Timeout=5000;$client.ReadWriteTimeout=5000
    try{$response=$client.GetResponse();$response.Close();throw 'protected_endpoint_unexpected_success'}
    catch [Net.WebException]{
        if($null -eq $_.Exception.Response -or [int]$_.Exception.Response.StatusCode -ne 401){throw 'protected_endpoint_not_401'}
        $_.Exception.Response.Close();$script:Public.protected_status=401
    }
    $script:Public.phase='owned-stop'
    $stop=Invoke-NexusOwnedManagement 'Stop' $script:Manifest $true $false
    if($stop.outcome -cne 'OWNED_OBSERVATION' -or $stop.running_observed -ne $false -or $stop.state_calls -ne 1){throw 'owned_stop_unverified'}
    $script:Public.final_stopped=$true
    [void](Get-NexusFirstAccessAuthority $script:Manifest)
    [void](Get-NexusOwnedObservation $authority)
    foreach($p in $pins.PSObject.Properties){
        if((Get-FileHash -LiteralPath (Join-Path $script:Lab.repo $p.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $p.Value){throw 'repository_source_changed'}
    }
    $script:Public.status='PASS_SCOPED_FRESH95_CAPSULE_ISSUANCE'
    $script:Public.phase='complete';$script:Public.starts=1;$script:Public.stops=1
    $script:Public.resources_retained=$true
    $script:Public.scope='Real source-free creator, fresh95 ownership/capsule/readback/runtime ACL/shortcut metadata/protected401/owned Stop. Shortcut not launched; no desktop/private reader/token/browser/VPN acceptance.'
}catch{
    $code=$_.Exception.Message
    if($code -cnotmatch '^[a-z_]+$'){$code='qualification_unverified'}
    $script:Public.failure=$code
    # No blind retry, fallback authority, adoption or cleanup after uncertainty.
}finally{
    [IO.File]::WriteAllText((Join-Path $script:Lab.root 'public-results.json'),(($script:Public|ConvertTo-Json -Depth 8)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $script:Public|ConvertTo-Json -Depth 8
}
if($script:Public.status -cne 'PASS_SCOPED_FRESH95_CAPSULE_ISSUANCE'){exit 1}
