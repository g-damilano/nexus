#requires -Version 5.1
# Pure owned-file diagnostic: no UI/child/socket/annotated-object serialization.
param([Parameter(Mandatory=$true)][string]$OriginalOracle,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1){throw 'powershell51_required'}
if($Root -notmatch '^G:\\' -or (Test-Path -LiteralPath $Root)){throw 'fresh_g_diagnostic_root_required'}
if((Get-FileHash -LiteralPath $OriginalOracle).Hash.ToLowerInvariant() -cne
    'ad2537439101f986556fd36396967b2e01b49d69e2e8ace9c57197f3c92d0671'){throw 'original_oracle_required'}
[void](New-Item -ItemType Directory -Path $Root)
$expected=[string[]]@('volume_create','bridge_create','container_create','start')
$eventsPath=Join-Path $Root 'literal-events.txt'
[IO.File]::WriteAllText($eventsPath,($expected -join "`n")+"`n",[Text.UTF8Encoding]::new($false))
$provider=@(Get-Content -LiteralPath $eventsPath|Where-Object {$_})
$direct=@([IO.File]::ReadAllLines($eventsPath)|Where-Object {$_})
# Access NAMES only. Never access provider note-property values or dump objects.
$providerNames=@($provider|ForEach-Object {$_.PSObject.Properties.Name}|Sort-Object -Unique)
$directNames=@($direct|ForEach-Object {$_.PSObject.Properties.Name}|Sort-Object -Unique)
$providerTypes=@($provider|ForEach-Object {$_.GetType().FullName}|Sort-Object -Unique)
$directTypes=@($direct|ForEach-Object {$_.GetType().FullName}|Sort-Object -Unique)
$valueParity=($provider.Count -eq 4 -and $direct.Count -eq 4)
for($i=0;$i -lt 4 -and $valueParity;$i++){
    $valueParity=([string]::Equals($provider[$i],$direct[$i],[StringComparison]::Ordinal) -and
        [string]::Equals($direct[$i],$expected[$i],[StringComparison]::Ordinal))
}
$expectedAnnotations=@('PSPath','PSProvider','PSDrive','ReadCount')
$annotations=(@($expectedAnnotations|Where-Object {$_ -notin $providerNames}).Count -eq 0)
$directUnannotated=(@($expectedAnnotations|Where-Object {$_ -in $directNames}).Count -eq 0)
$scalarTypes=($providerTypes.Count -eq 1 -and $providerTypes[0] -ceq 'System.String' -and
    $directTypes.Count -eq 1 -and $directTypes[0] -ceq 'System.String')

# Keys come from the original static oracle AST, not evaluated code.
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($OriginalOracle,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'original_oracle_parse_failed'}
$recordAst=$ast.Find({param($n)
    $n -is [Management.Automation.Language.HashtableAst] -and
    @($n.KeyValuePairs|Where-Object {$_.Item1.Value -ceq 'zero_Read_login_browser_token_clipboard'}).Count -eq 1
},$true)
$rootAst=$ast.Find({param($n)
    $n -is [Management.Automation.Language.HashtableAst] -and
    @($n.KeyValuePairs|Where-Object {$_.Item1.Value -ceq 'WSH_entry'}).Count -eq 1
},$true)
if(-not $recordAst -or -not $rootAst){throw 'original_result_schema_not_found'}
$recordKeys=@($recordAst.KeyValuePairs|ForEach-Object {$_.Item1.Value}|Sort-Object)
$rootKeys=@($rootAst.KeyValuePairs|ForEach-Object {$_.Item1.Value}|Sort-Object)

# Fresh primitives only, including fresh ReadAllLines strings. Never place
# $provider, a PSProvider/PSDrive, a Form, Process or job into this record.
$record=[ordered]@{
    case='emergency';pass=$true;fixture_stages=[string[]]@('PREFLIGHT','CREATE')
    fixture_events=[string[]]$direct;actual_Docker_events='NOT_RUN';fixture_attempts=[int]1
    close_deferred=$true;escape_dispatch_ms=$null;sixty_second_warning=$false
    primary_timer_stop_observed=$true;forced_owned_modal=$true
    real_child_pending_at_modal=$true;emergency_visible=$true
    emergency_close_max_ms=[long]1;emergency_escape_dispatch_max_ms=[long]1
    historical_UNKNOWN_after_release=$true;timer_deliveries=[int]4
    zero_Read_login_browser_token_clipboard=$true
}
$copied=[ordered]@{}
foreach($name in @('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')){
    $copied[$name]='literal-not-a-fingerprint'
}
$literal=[ordered]@{
    outcome='SYNTHETIC_LITERAL_ONLY_NOT_A_GUI_RESULT';results=@($record);copied8_sha256=$copied
    fixture_source_sha256=[ordered]@{'CreationChecks.ps1'='literal-not-a-fingerprint';'New-FirstAccessCandidate.ps1'='literal-not-a-fingerprint'}
    desktop_predicate_bypassed=$false;production_source_changed=$false
    WSH_entry='NOT_RUN_LITERAL'
}
$schemaParity=((@($record.Keys|Sort-Object) -join '|') -ceq ($recordKeys -join '|') -and
    (@($literal.Keys|Sort-Object) -join '|') -ceq ($rootKeys -join '|'))
$typeMap=[ordered]@{}
$primitiveTypes=$true
foreach($key in $record.Keys){
    $value=$record[$key]
    $type=if($null -eq $value){'null'}else{$value.GetType().FullName}
    $typeMap[$key]=$type
    if($type -notin @('null','System.String','System.String[]','System.Boolean','System.Int32','System.Int64')){$primitiveTypes=$false}
    if($type -ceq 'System.String[]'){
        foreach($item in $value){if($item.GetType().FullName -cne 'System.String'){$primitiveTypes=$false}}
    }
}
if(-not $schemaParity -or -not $primitiveTypes){throw 'literal_schema_or_type_parity_failed'}
$literalPath=Join-Path $Root 'primitive-only-literal-record.json'
# The ORIGINAL depth and fresh Set-Content writer are preserved.
$literal|ConvertTo-Json -Depth 10|Set-Content -LiteralPath $literalPath
$parsed=[IO.File]::ReadAllText($literalPath)|ConvertFrom-Json
$roundtrip=($parsed.outcome -ceq $literal.outcome -and $parsed.results.Count -eq 1 -and
    $parsed.results[0].case -ceq 'emergency' -and $parsed.results[0].pass -is [bool] -and
    $parsed.results[0].fixture_attempts -eq 1 -and
    ($parsed.results[0].fixture_events -join '|') -ceq ($expected -join '|') -and
    (@($parsed.results[0].PSObject.Properties.Name|Sort-Object) -join '|') -ceq ($recordKeys -join '|') -and
    (@($parsed.PSObject.Properties.Name|Sort-Object) -join '|') -ceq ($rootKeys -join '|'))
$eligible=($annotations -and $directUnannotated -and $scalarTypes -and $valueParity -and
    $schemaParity -and $primitiveTypes -and $roundtrip)
$facts=[ordered]@{
    outcome=if($eligible){'PASS_CONDITIONAL_TEST_BOUNDARY_REPAIR_PREREQUISITES'}else{'STOP_CONDITIONS_NOT_MET'}
    powershell_version=$PSVersionTable.PSVersion.ToString()
    literal_event_count=4;get_content_CLR_types=$providerTypes;ReadAllLines_CLR_types=$directTypes
    get_content_PROPERTY_NAMES_only=$providerNames;ReadAllLines_PROPERTY_NAMES_only=$directNames
    provider_annotations_present=$annotations;direct_strings_without_provider_annotations=$directUnannotated
    scalar_types_match=$scalarTypes;value_and_order_parity=$valueParity
    original_record_keys=$recordKeys;original_root_keys=$rootKeys;primitive_record_CLR_types=$typeMap
    original_key_parity=$schemaParity;primitive_types_only=$primitiveTypes
    JSON_depth=10;fresh_write_and_readback=$roundtrip
    conditional_repair_prerequisites=$eligible
    annotated_serialization_attempts=0;provider_PROPERTY_VALUES_read_or_exported=$false
    raw_object_dump_or_recursive_getters=$false;test_output_fingerprints_exported=$false
    primitive_record='Secret-free literal data only; NOT an actual GUI result'
    actual_UI_child_Docker_socket_port_token_browser_clipboard_calls=0
}
$facts|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $Root 'facts.json')
if(-not $eligible){exit 3}
