#requires -Version 5.1
# Reuse existing synthetic real-MAC/schema harness; no Docker/desktop/token IO.
param([string]$Creator,[string]$Core,[string]$Manager,[string]$Helper,[string]$Root)
$outerRoot=$Root
$legacyRoot=Join-Path $Root 'legacy-controls'
[void](New-Item -ItemType Directory -Path $Root -ErrorAction Stop)
. (Join-Path $PSScriptRoot 'first_access95_binding_v1.ps1') -Creator $Creator -Core $Core -Manager $Manager -Helper $Helper -Root $legacyRoot | Out-Null
$Root=$outerRoot
foreach($n in @('Get-NexusCandidateSubnet','Assert-NexusCandidateSubnetBinding','Get-NexusNetworkCreateArguments')){
    . (Definition $Core $n)
}
$script:Key=New-NexusOwnedKey
$subnet='10.254.253.48/28'
function Extended-Fixture {
    Fixture $latest
    $script:Data | Add-Member NoteProperty network_subnet $subnet
    $events=@([Text.Encoding]::UTF8.GetString($script:Events).Split("`n")|ForEach-Object {$_|ConvertFrom-Json})
    $events[0] | Add-Member NoteProperty plan ([pscustomobject]@{network_subnet=$subnet})
    Save-Events $events
}
function Save-Events {
    param($Events)
    $script:Events=[Text.Encoding]::UTF8.GetBytes((($Events|ForEach-Object {$_|ConvertTo-Json -Depth 10 -Compress}) -join "`n"))
    $script:Data.launch_log_sha256=Get-NexusOwnedDigest $script:Events
    Rebind-Owner
}
function Rebind-Owner {
    Sign-Owner
    $script:First.manifest_sha256=Get-NexusOwnedDigest $script:OwnedBytes
    Sign-Capsule
}
try{
    Case 'default_plan_shape_preserved' {
        $p=Get-NexusLaunchPlan $latest 'nexus-net' 'nexus-net-state' '/var/lib/nexus' 18900
        Check (-not ($p.PSObject.Properties.Name -contains 'network_subnet'))
        $args=Get-NexusNetworkCreateArguments $p 'nonce'
        Check (($args -join '|') -ceq 'network|create|--label|nexus.qualification.session=nonce|nexus-net-network')
    }
    Case 'explicit_plan_and_exact_network_args' {
        $p=Get-NexusLaunchPlan $latest 'nexus-net' 'nexus-net-state' '/var/lib/nexus' 18900 $subnet
        Check ($p.network_subnet -ceq $subnet)
        Check (((Get-NexusNetworkCreateArguments $p 'nonce') -join '|') -ceq "network|create|--label|nexus.qualification.session=nonce|--subnet|$subnet|nexus-net-network")
    }
    foreach($bad in @('10.254.253.49/28','10.254.253.48/24','8.8.8.0/28',($subnet+"`0"),'010.254.253.48/28')){
        Case ('invalid_plan_'+$results.Count) {
            Check ((Get-NexusLaunchPlan $latest 'nexus-net' 'nexus-net-state' '/var/lib/nexus' 18900 $bad).code -ceq 'network_subnet_rejected')
        }
    }
    Case 'first_access_plan_forwards_explicit_subnet' {
        Check ((Get-NexusFirstAccessPlan $latest 'nexus-fa95' 'nexus-fa95-state' 18900 $subnet).network_subnet -ceq $subnet)
    }
    Case 'extended_owned_and_first_access_chain' {
        Extended-Fixture
        $a=Get-NexusFirstAccessAuthority $path
        Check ($a.data.network_subnet -ceq $subnet -and $a.plan.network_subnet -ceq $subnet)
    }
    foreach($mutation in @('empty','public','changed_without_mac','dropped_field','consent_mismatch','missing_consent_field','extra_field')){
        Case ('attested_refusal_'+$mutation) {
            Extended-Fixture
            switch($mutation){
                empty {$script:Data.network_subnet='';Rebind-Owner}
                public {$script:Data.network_subnet='8.8.8.0/28';Rebind-Owner}
                changed_without_mac {
                    $script:Data.network_subnet='10.254.253.64/28'
                    $script:OwnedBytes=[Text.Encoding]::UTF8.GetBytes(($script:Data|ConvertTo-Json -Depth 10 -Compress))
                    [IO.File]::WriteAllBytes($path,$script:OwnedBytes)
                }
                dropped_field {$script:Data.PSObject.Properties.Remove('network_subnet');Rebind-Owner}
                consent_mismatch {
                    $events=@([Text.Encoding]::UTF8.GetString($script:Events).Split("`n")|ForEach-Object {$_|ConvertFrom-Json})
                    $events[0].plan.network_subnet='10.254.253.64/28';Save-Events $events
                }
                missing_consent_field {
                    $events=@([Text.Encoding]::UTF8.GetString($script:Events).Split("`n")|ForEach-Object {$_|ConvertFrom-Json})
                    $events[0].plan.PSObject.Properties.Remove('network_subnet');Save-Events $events
                }
                extra_field {$script:Data|Add-Member NoteProperty network_subnet_alias $subnet;Rebind-Owner}
            }
            [void](Get-NexusFirstAccessAuthority $path)
        } $false
    }
    Case 'status_cannot_override_subnet' {
        $r=Invoke-NexusOwnedEntry @{Operation='Status';BoundKeys=@('NetworkSubnet');NetworkSubnet=$subnet}
        Check ($r.code -ceq 'owned_manifest_override_rejected')
    }
    Case 'owner_observation_has_shared_subnet_gate' {
        $node=Definition $Manager 'Get-NexusOwnedObservation'
        Check ($node.ToString().Contains('Assert-NexusCandidateSubnetBinding $network $Authority.plan.network_subnet'))
    }
    $report=[ordered]@{status='PASS';passed=$results.Count;legacy_cases=23;cases=$results
        docker_calls=0;desktop_calls=0;token_reads=0;scope='Real schema/MAC validation with explicitly synthetic metadata/host/artifact/launch seams; no live ownership.'}
    [IO.File]::WriteAllText((Join-Path $Root 'results.json'),(($report|ConvertTo-Json -Depth 10)+"`n"),(New-Object Text.UTF8Encoding($false)))
    $report|ConvertTo-Json -Depth 10
}finally{[Array]::Clear($script:Key,0,$script:Key.Length)}
