[CmdletBinding()]
param(
    [switch]$SkipRun,
    [string]$DockerCliPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-Info {
    param([string]$Message)
    Write-Host "[nexus] $Message"
}

function Ensure-DockerDesktopLinux {
    param([string]$DockerCliPath)

    $cliPath = $DockerCliPath
    if (-not $cliPath) {
        $programFiles = [Environment]::GetEnvironmentVariable('ProgramFiles')
        if ($programFiles) {
            $candidate = Join-Path $programFiles 'Docker\\Docker\\DockerCli.exe'
            if (Test-Path -LiteralPath $candidate) {
                $cliPath = $candidate
            }
        }
    }

    if (-not $cliPath -or -not (Test-Path -LiteralPath $cliPath)) {
        Write-Info 'DockerCli.exe not found; skipping engine switch check.'
        return
    }

    Write-Info 'Ensuring Docker Desktop is using the Linux engine...'
    & $cliPath -SwitchLinuxEngine | Out-Null

    $deadline = (Get-Date).AddSeconds(90)
    while ((Get-Date) -lt $deadline) {
        try {
            docker version --format '{{.Server.Version}}' | Out-Null
            Write-Info 'Docker engine is online.'
            return
        } catch {
            Start-Sleep -Seconds 2
        }
    }

    throw 'Docker engine did not become ready within the allotted time.'
}

function Invoke-Docker {
    param(
        [string[]]$Arguments
    )

    Write-Info "docker $($Arguments -join ' ')"
    docker @Arguments
}

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot '..')
Push-Location $repoRoot
try {
    Ensure-DockerDesktopLinux -DockerCliPath $DockerCliPath

    Invoke-Docker -Arguments @('build', '-f', 'docker/Dockerfile.debian', '-t', 'nexus-tests', '.')

    if (-not $SkipRun) {
        Invoke-Docker -Arguments @('run', '--rm', '-t', 'nexus-tests')
    }
} finally {
    Pop-Location
}
