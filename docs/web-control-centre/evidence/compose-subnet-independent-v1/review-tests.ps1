#requires -Version 5.1
param([string]$Repo='G:\NexusQualification\integrate-ux-docker-v1')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if(Test-Path -LiteralPath "$root\results.json"){throw 'result_already_exists'}
$adapter=Join-Path $Repo 'scripts\Start-NexusComposeCandidate.ps1'
$core=Join-Path $Repo 'scripts\Start-NexusManagementCandidate.ps1'
$tokens=$null;$parseErrors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($adapter,[ref]$tokens,[ref]$parseErrors)
if($parseErrors.Count){throw 'adapter_parse_error'}
function Extract([string]$Path,[string]$Name){
    $t=$null;$e=$null
    $a=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$t,[ref]$e)
    if($e.Count){throw 'parse_error'}
    $f=@($a.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $Name},$true))
    if($f.Count -ne 1){throw 'function_count'}
    [scriptblock]::Create($f[0].Extent.Text)
}
. (Extract $core 'Assert-NexusCandidate')
foreach($fn in @('Get-NexusComposeSubnet','Assert-NexusComposeSubnetBinding','Get-NexusDockerObject','Invoke-NexusDocker','Get-NexusLaunchPlan')){
    . (Extract $adapter $fn)
}
$rows=New-Object Collections.Generic.List[object]
function Check([bool]$ok){if(-not $ok){throw 'review_oracle_failed'}}
function Reject([string]$name,[scriptblock]$body,[string]$code){
    $actual=''
    try{& $body | Out-Null}catch{$actual=$_.Exception.Message}
    if($actual -cne $code){throw "reject_oracle_failed_$name"}
    $rows.Add([pscustomobject]@{case=$name;status='PASS';observed=$actual})
}
function Accept([string]$name,[scriptblock]$body){
    & $body | Out-Null
    $rows.Add([pscustomobject]@{case=$name;status='PASS';observed='accepted_with_assertions'})
}
foreach($v in @('10.1/28','167772160/28','0x0a000000/28','10.0.0.00/28',
    '10.0.0.0/028','10.0.0.0/255.255.255.240','10.0.0.0/28 ',
    "10.0.0.0/28`r`n","10.0.0.`00/28",'172.32.0.0/28','192.169.0.0/28','127.0.0.0/28')){
    Reject ('alias_or_boundary_'+$rows.Count) {Get-NexusComposeSubnet $v} 'bundle_subnet_rejected'
}
foreach($v in @('10.0.0.0/28','10.255.255.240/28','172.16.0.0/28','192.168.255.240/28')){
    Accept ('rfc1918_boundary_'+$rows.Count) {Check ([string]::Equals((Get-NexusComposeSubnet $v),$v,[StringComparison]::Ordinal))}
}
$script:BundleManifest=[pscustomobject]@{instance='nexus-review';image_id=('sha256:'+('a'*64))}
$script:BundleNetworkSubnet='10.254.253.0/28'
function Fixture {
    '{"Driver":"bridge","EnableIPv6":false,"IPAM":{"Driver":"default","Config":[{"Subnet":"10.254.253.0/28","Gateway":"10.254.253.1"}]},"Labels":{}}'|ConvertFrom-Json
}
foreach($m in @(
    @{name='subnet_nul';body={param($n)$n.IPAM.Config[0].Subnet="10.254.253.0/28`0"}},
    @{name='gateway_nul';body={param($n)$n.IPAM.Config[0].Gateway="10.254.253.1`0"}},
    @{name='gateway_alias';body={param($n)$n.IPAM.Config[0].Gateway='10.254.253.01'}},
    @{name='driver_case';body={param($n)$n.Driver='Bridge'}},
    @{name='ipam_driver_nul';body={param($n)$n.IPAM.Driver="default`0"}},
    @{name='missing_config';body={param($n)$n.IPAM.Config=$null}},
    @{name='missing_ipv6';body={param($n)$n.PSObject.Properties.Remove('EnableIPv6')}},
    @{name='integer_ipv6';body={param($n)$n.EnableIPv6=0}}
)){
    $n=Fixture
    & $m.body $n
    Reject $m.name {Assert-NexusComposeSubnetBinding $n $script:BundleNetworkSubnet} 'bundle_subnet_binding_mismatch'
}
$script:OriginalObject={param($Kind,$Name)return $script:fixture}
$script:fixture=Fixture
$script:fixture.Labels | Add-Member NoteProperty 'nexus.bundle.image' $script:BundleManifest.image_id
Accept 'wrapper_valid_json_fixture' {Check ($null -ne (Get-NexusDockerObject 'network' 'nexus-review-network'))}
$script:fixture.IPAM.Config[0].Gateway='10.254.253.2'
Reject 'wrapper_gateway_mismatch' {Get-NexusDockerObject 'network' 'nexus-review-network'} 'bundle_subnet_binding_mismatch'
$script:fixture=Fixture
$script:fixture.Labels | Add-Member NoteProperty 'nexus.bundle.image' ('sha256:'+('b'*64))
Reject 'wrapper_wrong_image_precedes_ipam' {Get-NexusDockerObject 'network' 'nexus-review-network'} 'resource_image_binding_mismatch'
$script:OriginalDocker={param([string[]]$Arguments)$script:captured=@($Arguments);$script:seamCalls++;return 'fake'}
$script:seamCalls=0
Accept 'volume_arguments_no_subnet' {
    Invoke-NexusDocker @('volume','create','--label','x=y','nexus-review-state')
    Check (($script:captured -join '|') -ceq ('volume|create|--label|nexus.bundle.image='+$script:BundleManifest.image_id+'|--label|x=y|nexus-review-state'))
}
$script:BundleNetworkSubnet=''
Accept 'default_network_command_exact' {
    Invoke-NexusDocker @('network','create','--label','x=y','nexus-review-network')
    Check (($script:captured -join '|') -ceq ('network|create|--label|nexus.bundle.image='+$script:BundleManifest.image_id+'|--label|x=y|nexus-review-network'))
}
$script:BundleNetworkSubnet='10.254.253.0/28'
Accept 'explicit_network_command_exact' {
    Invoke-NexusDocker @('network','create','--label','x=y','nexus-review-network')
    Check (($script:captured -join '|') -ceq ('network|create|--label|nexus.bundle.image='+$script:BundleManifest.image_id+'|--label|x=y|--subnet|10.254.253.0/28|nexus-review-network'))
}
# Characterize an intentional limit, not a stronger binding claim.
Accept 'unchecked_additional_ipam_fields_characterized' {
    $n=Fixture
    $n.IPAM.Config[0]|Add-Member NoteProperty IPRange '10.254.253.8/29'
    $n.IPAM.Config[0]|Add-Member NoteProperty AuxiliaryAddresses ([pscustomobject]@{reserved='10.254.253.9'})
    Assert-NexusComposeSubnetBinding $n $script:BundleNetworkSubnet
}
$source=Get-Content -LiteralPath $adapter -Raw
$coreSource=Get-Content -LiteralPath $core -Raw
Accept 'source_binding_precedes_container_creation' {
    Check ($source.Contains("if (`$Kind -ceq 'network') { Assert-NexusComposeSubnetBinding `$info `$script:BundleNetworkSubnet }"))
    Check ($coreSource.IndexOf("`$network = Get-NexusDockerObject 'network' `$plan.network") -lt $coreSource.IndexOf("[void](Invoke-NexusCheckedDocker @('container', 'create'"))
    Check ($source.IndexOf('Get-NexusComposeSubnet $manifest.network_subnet') -lt $source.IndexOf(". (Join-Path `$bundle 'Start-NexusManagementCandidate.ps1')"))
}
$custody=@()
foreach($relative in @('scripts/Start-NexusComposeCandidate.ps1','scripts/management_compose_bundle.py','scripts/Start-NexusManagementCandidate.ps1','scripts/Prepare-NexusComposePortCandidate.ps1','tests/test_management_compose_bundle.py','tests/compose_subnet_native_v1.ps1','docs/web-control-centre/compose-subnet-capacity-v1.md')){
    $path=Join-Path $Repo $relative
    $custody+=@{path=$relative;sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
$facts=[ordered]@{status='PASS_SCOPED';powershell=$PSVersionTable.PSVersion.ToString();cases=$rows.ToArray();case_count=$rows.Count;external_seam_calls=$script:seamCalls;real_docker_calls=0;custody=$custody}
$encoding=New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText("$root\results.json",($facts|ConvertTo-Json -Depth 12),$encoding)
foreach($relative in @('scripts/Start-NexusComposeCandidate.ps1','scripts/management_compose_bundle.py')){
    [IO.File]::WriteAllBytes((Join-Path $root ([IO.Path]::GetFileName($relative))),[IO.File]::ReadAllBytes((Join-Path $Repo $relative)))
}
$facts|ConvertTo-Json -Depth 12
