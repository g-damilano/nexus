# Same ten synthetic cases from c2c39d; actual shared predicate, no CIM/launch.
param([Parameter(Mandatory=$true)][string]$Predicate,
    [Parameter(Mandatory=$true)][string]$Result)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Result){throw 'fresh_pure_result_required'}
. $Predicate
function Sample {param($PidValue=500,$ParentValue=400,$PathValue='synthetic observer',
    $CLIValue='synthetic fixed source entry',$CreationValue=1000)
    return @{pid=$PidValue;parent_pid=$ParentValue;path=$PathValue;CLI=$CLIValue;creation_unix_ms=$CreationValue}
}
$own=Sample
$cases=@(
    @{name='self_only_no_older_ancestry_required';samples=@($own);expect=$true},
    @{name='self_parent_zero_no_root_lookup';samples=@((Sample -ParentValue 0));expect=$true},
    @{name='self_parent_missing_from_snapshot';samples=@((Sample -ParentValue 999));expect=$true},
    @{name='missing_self';samples=@();expect=$false},
    @{name='wrong_self_PID';samples=@((Sample -PidValue 501));expect=$false},
    @{name='ambiguous_self';samples=@($own,$own);expect=$false},
    @{name='unavailable_self_path';samples=@((Sample -PathValue $null));expect=$false},
    @{name='unavailable_self_CLI';samples=@((Sample -CLIValue $null));expect=$false},
    @{name='unavailable_self_creation';samples=@((Sample -CreationValue $null));expect=$false},
    @{name='invalid_self_creation';samples=@((Sample -CreationValue 0));expect=$false}
)
$rows=@(foreach($case in $cases){
    $actual=Test-CreationOuterSelfV2 -OwnPid 500 -Samples $case.samples
    [pscustomobject]@{name=$case.name;expected=$case.expect;actual=$actual
        pass=($actual -is [bool] -and $actual -eq $case.expect)}
})
$failed=@($rows|Where-Object {-not $_.pass})
@{outcome=if($failed.Count){'FAIL_ACTUAL_SELF_PREDICATE_PURE'}else{'PASS_ACTUAL_SELF_PREDICATE_PURE'}
    controls=10;positive=3;negative=7;failed=$failed.Count;results=$rows
    synthetic_only=$true;Windows_CIM_queries=0;WSH_GUI_launches=0
}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $Result
if($failed.Count){throw 'pure_self_predicate_failed'}
