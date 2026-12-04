#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Adapter,
      [Parameter(Mandatory=$true)][string]$OriginalAdapter,
      [Parameter(Mandatory=$true)][string]$FixtureSource,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'test_root_must_be_g' }
New-Item -ItemType Directory -Path $Root | Out-Null
# Reuse only the existing fixture and direct-guard mutation definitions by AST.
# Do not execute the old runner's workflow mocks,70 cases or external seams.
$tokens=$null; $errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($FixtureSource,[ref]$tokens,[ref]$errors)
if ($errors.Count) { throw 'fixture_parse_failed' }
$fixture=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and
    $n.Name -ceq 'New-ContainerFixture'},$true))
if ($fixture.Count -ne 1) { throw 'fixture_definition_not_unique' }
. ([scriptblock]::Create($fixture[0].Extent.Text))
$mutationAssignment=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and
    $n.Left.Extent.Text -ceq '$mutations'},$true))
if ($mutationAssignment.Count -ne 1) { throw 'mutation_definition_not_unique' }
. ([scriptblock]::Create($mutationAssignment[0].Extent.Text))
$legacyMutations=$mutations
$results=New-Object Collections.Generic.List[object]
$script:QualifiedImage='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
function Guard-Case {
    param($Name,$Value,[bool]$Accept,[bool]$Running=$false,$CasePlan=$script:Plan)
    $rejected=$false
    try { Assert-NexusStoppedBinding $Value $CasePlan 'nonce' ('a'*64) $Running }
    catch { $rejected=$true }
    if ($rejected -eq $Accept) { throw "guard_oracle_failed_$Name" }
    $results.Add([pscustomobject]@{name=$Name;expected_accept=$Accept;accepted=(-not $rejected)})
}
. $OriginalAdapter
$script:Plan=Get-NexusLaunchPlan $script:QualifiedImage 'nexus-unit' 'nexus-unit-state' '/var/lib/nexus' 18772
$v=New-ContainerFixture 'nonce'
$v.HostConfig.Binds=@("$($script:Plan.volume):/var/lib/nexus:rw")
Guard-Case 'original_actual_equivalent_rejected' $v $false
. $Adapter
foreach ($running in @($false,$true)) {
    foreach ($compose in @($false,$true)) {
        $v=New-ContainerFixture 'nonce';$v.State.Running=$running
        if ($compose) {$v.HostConfig.Binds=@("$($script:Plan.volume):/var/lib/nexus:rw")}
        Guard-Case "positive_compose_${compose}_running_${running}" $v $true $running
    }
}
$newMutations=@(
    @{name='host_path';apply={param($v)$v.HostConfig.Binds=@('/host/state:/var/lib/nexus:rw')}},
    @{name='docker_socket';apply={param($v)$v.HostConfig.Binds=@('/var/run/docker.sock:/var/run/docker.sock:rw')}},
    @{name='extra_bind';apply={param($v)$v.HostConfig.Binds+=@('/host/extra:/extra:rw')}},
    @{name='null_extra_bind';apply={param($v)$v.HostConfig.Binds+=@($null)}},
    @{name='wrong_bind_name';apply={param($v)$v.HostConfig.Binds=@('nexus-foreign:/var/lib/nexus:rw')}},
    @{name='wrong_bind_target';apply={param($v)$v.HostConfig.Binds=@("$($script:Plan.volume):/other:rw")}},
    @{name='wrong_bind_mode';apply={param($v)$v.HostConfig.Binds=@("$($script:Plan.volume):/var/lib/nexus:ro")}},
    @{name='missing_bind_mode';apply={param($v)$v.HostConfig.Binds=@("$($script:Plan.volume):/var/lib/nexus")}},
    @{name='scalar_bind';apply={param($v)$v.HostConfig.Binds="$($script:Plan.volume):/var/lib/nexus:rw"}},
    @{name='anonymous';apply={param($v)$v.HostConfig.Binds=@('/var/lib/nexus')}},
    @{name='mixed_structured';apply={param($v)$v.HostConfig | Add-Member NoteProperty Mounts @([pscustomobject]@{Type='volume';Source=$script:Plan.volume;Target='/var/lib/nexus'})}},
    @{name='forged_host_bind_type';apply={param($v)$v.Mounts[0].Type='bind'}},
    @{name='observed_name';apply={param($v)$v.Mounts[0].Name='nexus-foreign'}},
    @{name='observed_target';apply={param($v)$v.Mounts[0].Destination='/other'}},
    @{name='observed_readonly';apply={param($v)$v.Mounts[0].RW=$false}},
    @{name='observed_rw_type';apply={param($v)$v.Mounts[0].RW='true'}},
    @{name='observed_extra';apply={param($v)$v.Mounts+=@([pscustomobject]@{Type='bind';Destination='/extra';RW=$true})}},
    @{name='device_requests';apply={param($v)$v.HostConfig.DeviceRequests=@([pscustomobject]@{Count=1})}}
)
foreach ($mutation in $newMutations) {
    $v=New-ContainerFixture 'nonce';$v.HostConfig.Binds=@("$($script:Plan.volume):/var/lib/nexus:rw")
    & $mutation.apply $v
    Guard-Case ("compose_rejects_"+$mutation.name) $v $false
}
foreach ($name in @('../nexus-state','nexus-a/../state','nexus-state:extra',"nexus-state`n")) {
    $plan=$script:Plan | ConvertTo-Json | ConvertFrom-Json
    $plan.volume=$name
    $v=New-ContainerFixture 'nonce';$v.Mounts[0].Name=$name
    $v.HostConfig.Binds=@("${name}:/var/lib/nexus:rw")
    Guard-Case 'invalid_plan_volume' $v $false $false $plan
}
foreach ($mutation in $legacyMutations) {
    $v=New-ContainerFixture 'nonce'
    & $mutation.apply $v
    Guard-Case ("legacy_guard_"+$mutation.name) $v $false
}
$results.ToArray() | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $Root 'guard-results.json')
"CANONICAL_GUARD_$($results.Count)_OF_$($results.Count)_PASS_NO_EXTERNAL_CALLS"
