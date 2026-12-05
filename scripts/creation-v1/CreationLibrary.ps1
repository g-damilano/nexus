# Dot-source only. Local candidate functions; never creates Docker resources.
$script:CreationRoot=$PSScriptRoot
$script:CreationFiles=@('CreateNexus.ps1','CreationLibrary.ps1','CreationNative.cs','CreationChecks.ps1','LaunchCreate.vbs',
    'FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
    'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')
$script:CreationImage='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$script:CreationCurrentImage='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'

function Assert-Creation {
    param([bool]$Condition)
    if(-not $Condition){throw 'local_creation_candidate_blocked'}
}
function Test-CreationPath {
    param([string]$Path,[bool]$Fresh=$false)
    Assert-Creation ($Path -cmatch '\AG:\\[A-Za-z0-9 _.-]+(?:\\[A-Za-z0-9 _.-]+)*\z')
    $full=[IO.Path]::GetFullPath($Path)
    Assert-Creation ($full -ceq $Path -and $full.Length -le 180)
    foreach($part in $Path.Substring(3).Split('\')){
        Assert-Creation ($part -notmatch '[ .]$' -and $part -notmatch '^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)')
    }
    if($Fresh){Assert-Creation (-not (Test-Path -LiteralPath $full))}
    $at=$full
    while($at){
        if(Test-Path -LiteralPath $at){
            $item=Get-Item -LiteralPath $at -Force -ErrorAction Stop
            Assert-Creation (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
        }elseif($at -ne $full){throw 'local_creation_candidate_blocked'}
        $at=Split-Path $at -Parent
    }
    return $full
}
function Get-CreationInput {
    param([string]$Label,[string]$Path,[string]$PortText,
        [bool]$UseCurrentImage=$false,[string]$NetworkSubnet='')
    Assert-Creation ($Label -cmatch '\A[A-Za-z0-9][A-Za-z0-9 -]{0,39}\z')
    Assert-Creation ($PortText -cmatch '\A[1-9][0-9]{3,4}\z')
    $port=[int]$PortText
    Assert-Creation ($port -ge 1024 -and $port -le 65535)
    # Protected qualification labs are not candidate input.
    Assert-Creation (-not ($port -ge 18765 -and $port -le 18773) -and $port -notin @(18780,18790,18791,18792))
    $full=Test-CreationPath $Path $true
    Assert-Creation (-not $full.StartsWith($script:CreationRoot+'\',[StringComparison]::OrdinalIgnoreCase))
    Assert-Creation (-not $NetworkSubnet -or $NetworkSubnet -cmatch '\A[0-9.]{7,15}/28\z')
    return [pscustomobject]@{Label=$Label;Root=$full;Port=$port;Name=('nexus-'+[Guid]::NewGuid().ToString('N'))
        ImageId=$(if($UseCurrentImage){$script:CreationCurrentImage}else{$script:CreationImage})
        NetworkSubnet=$NetworkSubnet}
}
function Test-CreationBundle {
    param([string]$Directory)
    [void](Test-CreationPath $Directory)
    $manifestPath=Join-Path $Directory 'source-manifest.json'
    Assert-Creation ((Get-Item -LiteralPath $manifestPath).Length -le 32768)
    Assert-Creation (((Get-Item -LiteralPath $manifestPath).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
    $m=[IO.File]::ReadAllText($manifestPath)|ConvertFrom-Json
    Assert-Creation ($m.purpose -ceq 'nexus-local-creation-candidate-v1' -and $m.base -cmatch '\A[0-9a-f]{40}\z')
    Assert-Creation ((@($m.files.PSObject.Properties.Name|Sort-Object) -join '|') -ceq
        (@($script:CreationFiles|Sort-Object) -join '|'))
    foreach($name in $script:CreationFiles){
        $file=Join-Path $Directory $name
        Assert-Creation ((Get-Item -LiteralPath $file -Force).Length -le 262144)
        Assert-Creation (((Get-Item -LiteralPath $file -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
        $entry=$m.files.$name
        Assert-Creation ($entry.sha256 -cmatch '\A[0-9a-f]{64}\z' -and $entry.blob -cmatch '\A[0-9a-f]{40}\z')
        Assert-Creation ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ceq $entry.sha256)
        $bytes=[IO.File]::ReadAllBytes($file)
        $prefix=[Text.Encoding]::ASCII.GetBytes("blob $($bytes.Length)"+[char]0)
        $sha=[Security.Cryptography.SHA1]::Create()
        try{$blob=([BitConverter]::ToString($sha.ComputeHash([byte[]]($prefix+$bytes)))).Replace('-','').ToLowerInvariant()}
        finally{$sha.Dispose()}
        Assert-Creation ($blob -ceq $entry.blob)
    }
    return $m
}
function Initialize-Creation {
    [void](Test-CreationBundle $script:CreationRoot)
    . (Join-Path $script:CreationRoot 'FirstAccess.ps1')
    Initialize-NexusFirstAccess
    if(-not ('NexusCreationV1.Child' -as [type])){
        Add-Type -Path (Join-Path $script:CreationRoot 'CreationNative.cs') -ReferencedAssemblies System.Web.Extensions
    }
}
function Start-CreationChild {
    param($InputData,[string]$Stage)
    [void](Test-CreationBundle $script:CreationRoot)
    switch -CaseSensitive ($Stage){
        'PREFLIGHT' {return [NexusCreationV1.Child]::Preflight($script:CreationRoot,$InputData.Root,$InputData.Name,$InputData.Port,$InputData.ImageId,$InputData.NetworkSubnet)}
        'CREATE' {return [NexusCreationV1.Child]::Create($script:CreationRoot,$InputData.Root,$InputData.Name,$InputData.Port,$InputData.ImageId,$InputData.NetworkSubnet)}
        'HANDOFF' {return [NexusCreationV1.Child]::Handoff($script:CreationRoot,$InputData.Root,$InputData.Name,$InputData.Port,$InputData.ImageId,$InputData.NetworkSubnet)}
        'VERIFY' {return [NexusCreationV1.Child]::Verify($script:CreationRoot,$InputData.Root,$InputData.Name,$InputData.Port,$InputData.ImageId,$InputData.NetworkSubnet)}
        default {throw 'local_creation_candidate_blocked'}
    }
}
function New-CreationAttempt {
    param($InputData)
    [void](Test-CreationBundle $script:CreationRoot)
    [void](Test-CreationPath $InputData.Root $true)
    $security=New-Object Security.AccessControl.DirectorySecurity
    $user=[Security.Principal.WindowsIdentity]::GetCurrent().User
    $security.SetOwner($user);$security.SetAccessRuleProtection($true,$false)
    $security.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($user,'FullControl',
        'ContainerInherit, ObjectInherit','None','Allow')))
    # New-Item without Force refuses an intervening existing directory.
    [void](New-Item -ItemType Directory -Path $InputData.Root -ErrorAction Stop)
    Set-Acl -LiteralPath $InputData.Root -AclObject $security -ErrorAction Stop
    [void](Test-CreationPath $InputData.Root)
    $record=[ordered]@{purpose='creation-attempt-evidence-not-resume-authority';approved=$true
        name=$InputData.Name;label=$InputData.Label;port=$InputData.Port;root=$InputData.Root
        image_id=$InputData.ImageId;network_subnet=$InputData.NetworkSubnet
        source_manifest_sha256=(Get-FileHash (Join-Path $script:CreationRoot 'source-manifest.json')).Hash.ToLowerInvariant()
        creation_result='UNKNOWN_UNTIL_VERIFIED';core_may_stop_exact_new_owned_container_on_failure=$true}
    $path=Join-Path $InputData.Root 'creation-attempt.json'
    [IO.File]::WriteAllText($path,($record|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
}
function Get-CreationColor {
    param([string]$Token)
    $css=[IO.File]::ReadAllText((Join-Path $script:CreationRoot 'tokens.css'))
    $match=[regex]::Match($css,('--nx-'+[regex]::Escape($Token)+':\s*(#[0-9A-Fa-f]{6});'))
    Assert-Creation $match.Success
    return [Drawing.ColorTranslator]::FromHtml($match.Groups[1].Value)
}
