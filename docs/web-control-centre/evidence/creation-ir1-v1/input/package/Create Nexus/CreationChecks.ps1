#requires -Version 5.1
param([ValidateSet('PREFLIGHT','VERIFY','HANDOFF')][string]$Stage,
    [string]$InstanceRoot,[string]$InstanceName,[int]$Port)
$ErrorActionPreference='Stop'
$creationRequest=@{Stage=$Stage;Root=$InstanceRoot;Name=$InstanceName;Port=$Port}
try{
    . (Join-Path $PSScriptRoot 'CreationLibrary.ps1')
    $sourceManifest=Test-CreationBundle $PSScriptRoot
    Assert-Creation ($creationRequest.Stage -cin @('PREFLIGHT','VERIFY','HANDOFF'))
    Assert-Creation ($creationRequest.Name -cmatch '\Anexus-[0-9a-f]{32}\z')
    Assert-Creation ($creationRequest.Port -ge 1024 -and $creationRequest.Port -le 65535 -and
        -not ($creationRequest.Port -ge 18765 -and $creationRequest.Port -le 18773) -and $creationRequest.Port -notin @(18780,18790,18791,18792))
    [void](Test-CreationPath $creationRequest.Root ($creationRequest.Stage -ceq 'PREFLIGHT'))
    . (Join-Path $PSScriptRoot 'Manage-NexusManagementCandidate.ps1')
    if($creationRequest.Stage -ceq 'PREFLIGHT'){
        Assert-Creation (Test-Path -LiteralPath 'C:\Program Files\Docker\Docker\resources\bin\docker.exe' -PathType Leaf)
        Test-NexusCandidateStorage $creationRequest.Root
        Assert-Creation ((New-Object IO.DriveInfo('G:\')).DriveFormat -ceq 'NTFS')
        Assert-Creation (-not $env:DOCKER_HOST)
        $script:NexusEvidence=$null
        $script:NexusEventBuffer=New-Object Collections.Generic.List[object]
        $context=(Invoke-NexusCheckedDocker @('context','inspect','desktop-linux','--format','{{json .Endpoints.docker.Host}}'))|ConvertFrom-Json
        Assert-Creation ($context -is [string] -and $context.StartsWith('npipe:////./pipe/'))
        $server=(Invoke-NexusCheckedDocker @('version','--format','{{json .Server}}'))|ConvertFrom-Json
        Assert-Creation ($server.Os -ceq 'linux' -and $server.Arch -ceq 'amd64')
        $image=(Invoke-NexusCheckedDocker @('image','inspect',$script:CreationImage,'--format','{{json .}}'))|ConvertFrom-Json
        Assert-Creation ($image.Id -ceq $script:CreationImage -and $image.Os -ceq 'linux' -and
            $image.Architecture -ceq 'amd64' -and $image.Config.User -ceq '10001:10001' -and
            ($image.Config.Entrypoint -join '|') -ceq 'nexus-management' -and $image.Config.WorkingDir -ceq '/var/lib/nexus')
        foreach($pair in @(@('container',"$($creationRequest.Name)-management"),@('volume',"$($creationRequest.Name)-state"),@('network',"$($creationRequest.Name)-network"))){
            Assert-Creation ($null -eq (Get-NexusDockerObject $pair[0] $pair[1]))
        }
        Test-NexusLoopbackPort $creationRequest.Port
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
            $authority.data.volume -ceq "$($creationRequest.Name)-state" -and $authority.data.image -ceq $script:CreationImage -and
            $authority.data.url -ceq "http://127.0.0.1:$($creationRequest.Port)")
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
