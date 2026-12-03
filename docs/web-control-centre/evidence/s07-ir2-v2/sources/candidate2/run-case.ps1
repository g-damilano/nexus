param([Parameter(Mandatory=$true)][string]$Case,[string]$RunId='first')
$b=$PSScriptRoot
$env:TEMP="$b\temp";$env:TMP=$env:TEMP;$env:LOCALAPPDATA=$b;$env:PYTHONDONTWRITEBYTECODE='1'
if(Test-Path -LiteralPath "$b\$Case-$RunId.log"){throw 'fresh_log_required'}
(Get-FileHash -Algorithm SHA256 -LiteralPath "$b\sampler.py").Hash.ToLower()|Set-Content "$b\$Case-$RunId-source.sha256.txt"
& 'G:\NexusQualification\ux-runtime\venv\Scripts\python.exe' -P "$b\sampler.py" --case $Case --run-id $RunId --installed 'G:\NexusQualification\ux-stage07-runtime\candidate2-installed' --browser 'C:\Program Files\Google\Chrome\Application\chrome.exe' > "$b\$Case-$RunId.log" 2>&1
$code=$LASTEXITCODE
Set-Content "$b\$Case-$RunId.exit.txt" $code
Get-Content "$b\$Case-$RunId.log"
exit $code
