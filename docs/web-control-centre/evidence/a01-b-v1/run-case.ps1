param(
  [Parameter(Mandatory=$true)][ValidateSet(1,5,25)][int]$Count,
  [Parameter(Mandatory=$true)][ValidateSet('bound','unbound')][string]$Mode,
  [string]$Attempt='first'
)
$root=$PSScriptRoot
$name="$Mode-$Count-$Attempt"
if (Test-Path "$root\$name.exit.txt") { throw 'never overwrite an attempt' }
$env:TEMP="$root\temp"
$env:TMP=$env:TEMP
$env:LOCALAPPDATA="$root"
$env:PYTHONDONTWRITEBYTECODE='1'
New-Item -ItemType Directory -Force -Path "$root\Temp\opencode" | Out-Null
& 'G:\NexusQualification\ux-runtime\venv\Scripts\python.exe' -P "$root\sampler.py" `
 --installed 'G:\NexusQualification\ux-stage07-runtime\candidate2-installed' `
 --browser 'C:\Program Files\Google\Chrome\Application\chrome.exe' `
 --count $Count --mode $Mode > "$root\$name.log" 2>&1
$code=$LASTEXITCODE
Set-Content "$root\$name.exit.txt" $code
Get-Content "$root\$name.log"
exit $code
