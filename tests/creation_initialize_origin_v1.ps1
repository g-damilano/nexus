#requires -Version 5.1
# One cold real initialization only. Never invoke Show-CreationCandidate.
param([Parameter(Mandatory=$true)][string]$Bundle,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if($Bundle -notmatch '^G:\\' -or $Root -notmatch '^G:\\'){throw 'owned_g_paths_required'}
if(Test-Path -LiteralPath $Root){throw 'fresh_origin_evidence_required'}
[void](New-Item -ItemType Directory -Path $Root)
$origin=[ordered]@{classification='INITIALIZE_ORIGIN_NOT_COMPLETED';source_file='';source_line=0
    stages=[ordered]@{PS51=($PSVersionTable.PSVersion.Major -eq 5 -and $PSVersionTable.PSVersion.Minor -eq 1)
        STA=([Threading.Thread]::CurrentThread.ApartmentState -eq [Threading.ApartmentState]::STA)
        user_interactive=[Environment]::UserInteractive
        cold_creation_type=(-not ('NexusCreationV1.Child' -as [type]))
        cold_first_access_type=(-not ('NexusFirstAccessV1.PrivatePipe' -as [type]))
        dot_source_attempted=$false;dot_source_returned=$false
        initialize_attempted=$false;initialize_returned=$false
        first_access_type_after=$false;creation_type_after=$false
        production13_before_after_equal=$false;diagnostic_completed=$false}}
$before=@{}
foreach($file in (Get-ChildItem -LiteralPath $Bundle -File|Where-Object Name -ne 'source-manifest.json')){
    $before[$file.Name]=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
}
try{
    if(-not $origin.stages.PS51 -or -not $origin.stages.STA -or
        -not $origin.stages.cold_creation_type -or -not $origin.stages.cold_first_access_type){
        throw 'cold_PS51_STA_required'
    }
    $origin.stages.dot_source_attempted=$true
    . (Join-Path $Bundle 'CreateNexus.ps1')
    $origin.stages.dot_source_returned=$true
    $origin.stages.initialize_attempted=$true
    Initialize-Creation
    $origin.stages.initialize_returned=$true
    $origin.classification='INITIALIZE_CREATION_RETURNED'
}catch{
    $errorRecord=$_
    $info=$errorRecord.InvocationInfo
    $origin.classification=if($origin.stages.initialize_attempted){'INITIALIZE_CREATION_EXCEPTION'}else{'INITIALIZE_PREPARATION_EXCEPTION'}
    if($info.ScriptName){$origin.source_file=[IO.Path]::GetFileName($info.ScriptName)}
    $origin.source_line=$info.ScriptLineNumber
    $private=[ordered]@{exception_type=$errorRecord.Exception.GetType().FullName
        message=$errorRecord.Exception.Message;exception_string=$errorRecord.Exception.ToString()
        fully_qualified_error_id=$errorRecord.FullyQualifiedErrorId
        error_details=$errorRecord.ErrorDetails.Message;script_stack_trace=$errorRecord.ScriptStackTrace
        invocation=[ordered]@{script_name=$info.ScriptName;line=$info.ScriptLineNumber
            offset=$info.OffsetInLine;statement=$info.Line;position=$info.PositionMessage
            invocation_name=$info.InvocationName;command_name=$info.MyCommand.Name}}
    [IO.File]::WriteAllText((Join-Path $Root 'origin-error-private.json'),($private|ConvertTo-Json -Depth 8))
}finally{
    $origin.stages.first_access_type_after=[bool]('NexusFirstAccessV1.PrivatePipe' -as [type])
    $origin.stages.creation_type_after=[bool]('NexusCreationV1.Child' -as [type])
    $equal=$before.Count -eq 13
    foreach($name in $before.Keys){
        if((Get-FileHash -LiteralPath (Join-Path $Bundle $name) -Algorithm SHA256).Hash -cne $before[$name]){$equal=$false}
    }
    $origin.stages.production13_before_after_equal=$equal
}
$origin.stages.diagnostic_completed=$true
[IO.File]::WriteAllText((Join-Path $Root 'origin-facts.json'),($origin|ConvertTo-Json -Depth 5))
# Exit0 means the diagnostic completed, never initialization/product acceptance.
exit 0
