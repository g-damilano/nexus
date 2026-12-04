# Pure predicate shared by the versioned outer preparation and its controls.
function Test-CreationOuterSelfV2 {
    param([long]$OwnPid,[AllowNull()][AllowEmptyCollection()][object[]]$Samples)
    if($null -eq $Samples -or $Samples.Count -ne 1){return $false}
    $s=$Samples[0]
    if($null -eq $s -or $s.pid -ne $OwnPid){return $false}
    if($s.path -isnot [string] -or [string]::IsNullOrWhiteSpace($s.path)){return $false}
    if($s.CLI -isnot [string] -or [string]::IsNullOrWhiteSpace($s.CLI)){return $false}
    if(($s.creation_unix_ms -isnot [long] -and $s.creation_unix_ms -isnot [int]) -or
        $s.creation_unix_ms -le 0){return $false}
    return $true
}
