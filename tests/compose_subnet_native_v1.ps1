#requires -Version 5.1
# Pure real PowerShell validators/command construction; external Docker seam fake.
param([string]$Adapter, [string]$Core, [string]$Root)
$ErrorActionPreference='Stop'
[void](New-Item -Path $Root -ItemType Directory -ErrorAction Stop)
function Load-Function {
    param([string]$Path,[string]$Name)
    $tokens=$null;$errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'source_parse_failed'}
    $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $Name},$true))
    if($nodes.Count -ne 1){throw 'function_not_unique'}
    return [scriptblock]::Create($nodes[0].Extent.Text)
}
. (Load-Function $Core 'Assert-NexusCandidate')
foreach($name in @('Get-NexusCandidateSubnet','Assert-NexusCandidateSubnetBinding','Get-NexusLaunchPlan')){
    . (Load-Function $Core $name)
}
$script:OriginalPlan=${function:Get-NexusLaunchPlan}
foreach($name in @('Get-NexusComposeSubnet','Assert-NexusComposeSubnetBinding','Invoke-NexusDocker','Get-NexusDockerObject','Get-NexusLaunchPlan')){
    . (Load-Function $Adapter $name)
}
$script:Results=New-Object Collections.Generic.List[object]
function Check {param([bool]$Value)if(-not $Value){throw 'oracle_failed'}}
function Case {
    param([string]$Name,[scriptblock]$Body,[bool]$ExpectedAccept)
    $accepted=$true
    try { & $Body | Out-Null } catch { $accepted=$false }
    if($accepted -ne $ExpectedAccept){throw "case_failed_$Name"}
    $script:Results.Add([pscustomobject]@{name=$Name;accepted=$accepted;status='PASS'})
}
foreach($value in @('10.254.253.0/28','172.31.250.240/28','192.168.250.16/28')){
    Case "valid_$value" {Check ((Get-NexusComposeSubnet $value) -ceq $value)} $true
}
foreach($value in @('', $null, $true, '10.254.253.1/28','10.254.253.0/24',
    "10.254.253.0/28`n","10.254.253.0/28`0",'010.254.253.0/28','8.8.8.0/28','100.64.0.0/28',
    '169.254.0.0/28','172.15.0.0/28','192.0.2.0/28','::/28')){
    Case ('invalid_'+$script:Results.Count) {Get-NexusComposeSubnet $value} $false
}
$script:BundleManifest=[pscustomobject]@{instance='nexus-subnet-native';image_id='sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1'}
$script:BundleNetworkSubnet=''
Case 'default_plan_unchanged' {
    $plan=Get-NexusLaunchPlan $script:BundleManifest.image_id 'nexus-subnet-native' 'nexus-state' '/var/lib/nexus' 18898
    Check (-not ($plan.PSObject.Properties.Name -contains 'network_subnet'))
} $true
$script:BundleNetworkSubnet='10.254.253.0/28'
Case 'explicit_plan_discloses_subnet' {
    $plan=Get-NexusLaunchPlan $script:BundleManifest.image_id 'nexus-subnet-native' 'nexus-state' '/var/lib/nexus' 18898
    Check ($plan.network_subnet -ceq '10.254.253.0/28' -and $plan.image -ceq $script:BundleManifest.image_id)
} $true
$script:Captured=@()
$script:OriginalDocker={param([string[]]$Arguments)$script:Captured=@($Arguments);return 'captured'}
$script:BundleNetworkSubnet=''
Case 'default_command_unchanged' {
    Invoke-NexusDocker @('network','create','--label','nexus.qualification.session=nonce','nexus-subnet-native-network')
    Check (($script:Captured -join '|') -ceq ('network|create|--label|nexus.bundle.image='+$script:BundleManifest.image_id+'|--label|nexus.qualification.session=nonce|nexus-subnet-native-network'))
} $true
$script:BundleNetworkSubnet='10.254.253.0/28'
Case 'explicit_subnet_exact_command' {
    Invoke-NexusDocker @('network','create','--label','nexus.qualification.session=nonce','--subnet','10.254.253.0/28','nexus-subnet-native-network')
    Check (($script:Captured -join '|') -ceq ('network|create|--label|nexus.bundle.image='+$script:BundleManifest.image_id+'|--label|nexus.qualification.session=nonce|--subnet|10.254.253.0/28|nexus-subnet-native-network'))
} $true
Case 'volume_not_given_subnet' {
    Invoke-NexusDocker @('volume','create','--label','nexus.qualification.session=nonce','nexus-subnet-native-state')
    Check (-not ($script:Captured -contains '--subnet'))
} $true
Case 'foreign_network_name_rejected' {Invoke-NexusDocker @('network','create','--label','x=y','nexus-foreign-network')} $false
Case 'duplicate_subnet_rejected' {Invoke-NexusDocker @('network','create','--subnet','10.1.1.0/28','--subnet','10.254.253.0/28','nexus-subnet-native-network')} $false
function Network {
    return [pscustomobject]@{Driver='bridge';EnableIPv6=$false
        Labels=[pscustomobject]@{'nexus.bundle.image'=$script:BundleManifest.image_id}
        IPAM=[pscustomobject]@{Driver='default';Config=@([pscustomobject]@{Subnet='10.254.253.0/28';Gateway='10.254.253.1'})}}
}
Case 'exact_actual_subnet_accepted' {Assert-NexusComposeSubnetBinding (Network) '10.254.253.0/28'} $true
Case 'default_no_new_ipam_requirement' {Assert-NexusComposeSubnetBinding $null ''} $true
foreach($mutation in @(
    @{name='subnet';body={param($n)$n.IPAM.Config[0].Subnet='10.254.254.0/28'}},
    @{name='gateway';body={param($n)$n.IPAM.Config[0].Gateway='10.254.253.2'}},
    @{name='driver_nul';body={param($n)$n.Driver="bridge`0"}},
    @{name='ipam_driver';body={param($n)$n.IPAM.Driver='other'}},
    @{name='ipv6';body={param($n)$n.EnableIPv6=$true}},
    @{name='ipv6_type';body={param($n)$n.EnableIPv6='false'}},
    @{name='extra_config';body={param($n)$n.IPAM.Config+=@([pscustomobject]@{Subnet='10.0.0.0/28'})}}
)){
    $n=Network;& $mutation.body $n
    Case ('binding_rejects_'+$mutation.name) {Assert-NexusComposeSubnetBinding $n '10.254.253.0/28'} $false
}
$script:OriginalObject={param($Kind,$Name)return $script:NetworkFixture}
$script:NetworkFixture=Network
Case 'wrapper_network_observation_guarded' {Get-NexusDockerObject 'network' 'nexus-subnet-native-network'} $true
$script:NetworkFixture.IPAM.Config[0].Subnet='10.254.254.0/28'
Case 'wrapper_wrong_subnet_rejected' {Get-NexusDockerObject 'network' 'nexus-subnet-native-network'} $false
$facts=[ordered]@{status='PASS_SCOPED';cases=@($script:Results.ToArray());docker_calls=0
    scope='Native pure validation/command construction with explicit external seam fake, not daemon observation.'
    source_sha256=(Get-FileHash -LiteralPath $Adapter -Algorithm SHA256).Hash.ToLowerInvariant()}
[IO.File]::WriteAllText((Join-Path $Root 'public-results.json'),($facts|ConvertTo-Json -Depth 8),(New-Object Text.UTF8Encoding($false)))
$facts|ConvertTo-Json -Depth 8
