#requires -Version 5.1
# Fresh management ownership only; never executes first-access/token/desktop code.
param([string]$Repository,[switch]$ApproveScopedQualification)
$ErrorActionPreference='Stop'
if(-not $ApproveScopedQualification){throw 'qualification_consent_required'}
$script:Lab=[ordered]@{root='G:/NexusQualification/owned-subnet-v1/live';repo=[IO.Path]::GetFullPath($Repository)
    subnet='10.254.253.48/28';port=18907;name='nexus-owned-subnet95-v1';volume='nexus-owned-subnet95-v1-state'
    image='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'}
$pins=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'live-pins.json') -Raw|ConvertFrom-Json
foreach($p in $pins.PSObject.Properties){
    if((Get-FileHash -LiteralPath (Join-Path $script:Lab.repo $p.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $p.Value){
        throw 'source_pin_mismatch'
    }
}
[void](New-Item -ItemType Directory -Path $script:Lab.root -ErrorAction Stop)
$env:TEMP=$script:Lab.root;$env:TMP=$script:Lab.root
$env:PSModuleAnalysisCachePath=Join-Path $script:Lab.root 'module-cache.bin'
. (Join-Path $script:Lab.repo 'scripts/Manage-NexusManagementCandidate.ps1')
$script:NexusEvidence=$null
$script:NexusEventBuffer=New-Object Collections.Generic.List[object]
# Dot-source parameter names never supply the captured lab request.
$script:Public=[ordered]@{status='HOLD';phase='allocation';token_reads=0;desktop_calls=0;login_requests=0
    subnet=$script:Lab.subnet;image=$script:Lab.image;final_stopped=$false}
function Range {
    param([string]$Cidr)
    $p=$Cidr.Split('/');$ip=[Net.IPAddress]::Parse($p[0])
    if($ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork){return $null}
    $prefix=[int]$p[1];if($prefix -lt 0 -or $prefix -gt 32){throw 'invalid_prefix'}
    $b=$ip.GetAddressBytes();$n=[double]$b[0]*16777216+$b[1]*65536+$b[2]*256+$b[3]
    $size=[Math]::Pow(2,32-$prefix);$lo=[Math]::Floor($n/$size)*$size
    return @($lo,($lo+$size-1))
}
function No-Overlap {
    param($Cidr)
    $r=Range $Cidr
    if($null -ne $r -and $r[0] -le $script:RequestedRange[1] -and $r[1] -ge $script:RequestedRange[0]){
        throw 'allocation_overlap'
    }
}
try {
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
    $script:Public.allocation=[ordered]@{networks=$ids.Count;allocations=$allocations;routes=$routes.Count
        addresses=$addresses.Count;docker_overlap=$false;host_overlap=$false;reservation=$false}
    $script:Public.phase='launch'
    $evidence=Join-Path $script:Lab.root 'private-evidence'
    $result=Invoke-NexusOwnedEntry @{
        Operation='Launch';OwnershipManifest='';ImageId=$script:Lab.image;InstanceName=$script:Lab.name
        StateVolume=$script:Lab.volume;StateTarget='/var/lib/nexus';Port=$script:Lab.port
        EvidenceDirectory=$evidence;ApproveCreation=$true;NoBrowser=$true;NetworkSubnet=$script:Lab.subnet
    }
    if($result.outcome -cne 'MANAGEMENT_HEALTH_VERIFIED' -or -not $result.ownership_manifest){
        $script:Public.launch_code=$result.code;throw 'fresh_owned_launch_unverified'
    }
    $manifest=$result.ownership_manifest
    $script:Public.phase='authority-readback'
    $authority=Read-NexusOwnedManifest $manifest
    if($authority.data.network_subnet -cne $script:Lab.subnet -or $authority.data.image -cne $script:Lab.image){
        throw 'authority_contract_mismatch'
    }
    [void](Get-NexusOwnedObservation $authority)
    $script:Public.ownership_issued=$true
    $script:Public.manifest_mac_schema_provenance_verified=$true
    $script:Public.exact_network_binding_verified=$true
    $script:Public.health_verified=$result.health_verified
    $script:Public.phase='protected-boundary'
    $client=[Net.HttpWebRequest]::Create($authority.data.url+'/api/configuration')
    $client.Proxy=$null;$client.AllowAutoRedirect=$false
    $client.Timeout=5000;$client.ReadWriteTimeout=5000;$client.Method='GET'
    try{
        $response=$client.GetResponse()
        $response.Close()
        throw 'protected_endpoint_unexpected_success'
    }catch [Net.WebException]{
        if($null -eq $_.Exception.Response -or [int]$_.Exception.Response.StatusCode -ne 401){throw 'protected_endpoint_not_401'}
        $_.Exception.Response.Close()
        $script:Public.protected_status=401
    }
    $script:Public.phase='owned-stop'
    $stop=Invoke-NexusOwnedManagement 'Stop' $manifest $true $false
    if($stop.outcome -cne 'OWNED_OBSERVATION' -or $stop.running_observed -ne $false -or $stop.state_calls -ne 1){
        $script:Public.stop_code=$stop.code;throw 'owned_stop_unverified'
    }
    $script:Public.final_stopped=$true
    [void](Read-NexusOwnedManifest $manifest)
    [void](Get-NexusOwnedObservation $authority)
    foreach($p in $pins.PSObject.Properties){
        if((Get-FileHash -LiteralPath (Join-Path $script:Lab.repo $p.Name) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $p.Value){throw 'source_changed'}
    }
    $script:Public.status='PASS_SCOPED_FRESH95_OWNERSHIP'
    $script:Public.phase='complete'
    $script:Public.starts=1;$script:Public.stops=1
    $script:Public.resources_retained=$true
    $script:Public.scope='Real management-owned issuance/readback/network binding/protected401/Stop; not first-access capsule issuance, GUI, token, login, VPN or ordinary installation.'
}catch{
    $code=$_.Exception.Message
    if($code -cnotmatch '^[a-z_]+$'){$code='qualification_unverified'}
    $script:Public.failure=$code
    # No blind retry/cleanup, adoption or unverified resource mutation.
}finally{
    [IO.File]::WriteAllText((Join-Path $script:Lab.root 'public-results.json'),(($script:Public|ConvertTo-Json -Depth 8)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $script:Public|ConvertTo-Json -Depth 8
}
if($script:Public.status -cne 'PASS_SCOPED_FRESH95_OWNERSHIP'){exit 1}
