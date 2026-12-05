#requires -Version 5.1
param([ValidateSet('PREFLIGHT','VERIFY','HANDOFF')][string]$Stage,
    [string]$InstanceRoot,[string]$InstanceName,[int]$Port,
    [string]$ImageId='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f',
    [string]$NetworkSubnet='')
$ErrorActionPreference='Stop'
$creationRequest=@{Stage=$Stage;Root=$InstanceRoot;Name=$InstanceName;Port=$Port
    Image=$ImageId;Subnet=$NetworkSubnet}
try{
    . (Join-Path $PSScriptRoot 'CreationLibrary.ps1')
    $sourceManifest=Test-CreationBundle $PSScriptRoot
    Assert-Creation ($creationRequest.Stage -cin @('PREFLIGHT','VERIFY','HANDOFF'))
    Assert-Creation ($creationRequest.Name -cmatch '\Anexus-[0-9a-f]{32}\z')
    Assert-Creation ($creationRequest.Port -ge 1024 -and $creationRequest.Port -le 65535 -and
        -not ($creationRequest.Port -ge 18765 -and $creationRequest.Port -le 18773) -and $creationRequest.Port -notin @(18780,18790,18791,18792))
    [void](Test-CreationPath $creationRequest.Root ($creationRequest.Stage -ceq 'PREFLIGHT'))
    . (Join-Path $PSScriptRoot 'Manage-NexusManagementCandidate.ps1')
    $script:NexusEvidence=$null
    $script:NexusEventBuffer=New-Object Collections.Generic.List[object]
    Assert-Creation ([string]::Equals($creationRequest.Image,$script:CreationImage,[StringComparison]::Ordinal) -or
        [string]::Equals($creationRequest.Image,$script:CreationCurrentImage,[StringComparison]::Ordinal))
    $requestedPlan=Get-NexusLaunchPlan $creationRequest.Image $creationRequest.Name `
        ($creationRequest.Name+'-state') '/var/lib/nexus' $creationRequest.Port $creationRequest.Subnet
    Assert-Creation ($requestedPlan.outcome -ceq 'PLAN_ONLY')
    if($creationRequest.Stage -ceq 'PREFLIGHT'){
        Assert-Creation (Test-Path -LiteralPath 'C:\Program Files\Docker\Docker\resources\bin\docker.exe' -PathType Leaf)
        Assert-Creation ((New-Object IO.DriveInfo('G:\')).DriveFormat -ceq 'NTFS')
        # Root does not exist before approval; use that fresh slot for the
        # canonical storage check. Creation rechecks its actual evidence slot.
        Test-NexusCandidatePrerequisites $requestedPlan $creationRequest.Image `
            $creationRequest.Port $creationRequest.Root
        [pscustomobject]@{outcome='PREFLIGHT_READY'}|ConvertTo-Json -Compress
    }else{
        # New fresh bundle only, no old-manifest picker. No token read.
        $bundle=Join-Path $creationRequest.Root 'bundle'
        [void](Test-CreationPath $bundle)
        foreach($name in @('FirstAccess.ps1','NativeFirstAccess.cs','New-FirstAccessCandidate.ps1','LaunchFirstAccess.vbs',
            'Manage-NexusManagementCandidate.ps1','Start-NexusManagementCandidate.ps1','tokens.css','nexus-mark.svg')){
            $file=Join-Path $bundle $name
            Assert-Creation (((Get-Item -LiteralPath $file).Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0)
            Assert-Creation ((Get-FileHash -LiteralPath $file).Hash.ToLowerInvariant() -ceq $sourceManifest.files.$name.sha256)
        }
        . (Join-Path $bundle 'FirstAccess.ps1')
        $manifest=Join-Path $creationRequest.Root 'evidence\ownership.json'
        $authority=Get-NexusFirstAccessAuthority $manifest
        Assert-Creation ($authority.data.container -ceq "$($creationRequest.Name)-management" -and
            $authority.data.volume -ceq "$($creationRequest.Name)-state" -and $authority.data.image -ceq $creationRequest.Image -and
            $authority.data.url -ceq "http://127.0.0.1:$($creationRequest.Port)")
        $hasSubnet=$authority.data.PSObject.Properties.Name -ccontains 'network_subnet'
        Assert-Creation ($hasSubnet -eq [bool]$creationRequest.Subnet)
        if($hasSubnet){Assert-Creation ($authority.data.network_subnet -ceq $requestedPlan.network_subnet)}
        $boot=Get-NexusFirstAccessBoot $authority
        Assert-Creation ($boot -ceq (Get-NexusFirstAccessBoot (Get-NexusFirstAccessAuthority $manifest)))
        if($creationRequest.Stage -ceq 'HANDOFF'){
            # Explicit GUI button already supplied consent to open, NOT to Read.
            Show-NexusFirstAccess $manifest
            [pscustomobject]@{outcome='HANDOFF_CLOSED';url="http://127.0.0.1:$($creationRequest.Port)"}|ConvertTo-Json -Compress
        }else{
            [pscustomobject]@{outcome='FRESH_VERIFIED';url="http://127.0.0.1:$($creationRequest.Port)"}|ConvertTo-Json -Compress
        }
    }
}catch{
    [pscustomobject]@{outcome='UNKNOWN';code='candidate_checks_unverified'}|ConvertTo-Json -Compress
    exit 1
}
