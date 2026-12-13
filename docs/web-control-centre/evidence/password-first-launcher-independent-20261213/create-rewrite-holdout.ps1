#requires -Version 5.1
# Holdout probe: overlay create-argument rewrite invariants the 67-case harness
# does not cover (it only checks the last 5 create arguments):
#  - head preservation: every argument before the 4-tail survives byte-identical
#  - non-create passthrough: inspect/start/stop/volume/network arrays untouched
#  - malformed tails refused with zero downstream calls (contract mismatch)
#  - no shell evaluation of head content (array passing, injection inert)
$ErrorActionPreference = 'Stop'
$repo = 'H:\nexus-wcc-v01'
$overlay = Join-Path $repo 'scripts\Start-NexusPasswordFirstCandidate.ps1'
$pin = 'sha256:58c9d72d4935760008333d16d10eebdf57cacd35e41284b793589ea443f54641'
$results = New-Object Collections.Generic.List[object]
function Add-Result([string]$name, [bool]$pass, [string]$detail) {
    $script:Results.Add([pscustomobject]@{ probe = $name; pass = $pass; detail = $detail })
    if (-not $pass) { throw "PROBE_FAILED $name : $detail" }
}
function Same-Array([object[]]$a, [object[]]$b) {
    if ($a.Count -ne $b.Count) { return $false }
    for ($i = 0; $i -lt $a.Count; $i++) { if ($a[$i] -cne $b[$i]) { return $false } }
    return $true
}

. $overlay
$script:PasswordFirstImage = $pin
$script:Results = $results
$script:Recorded = New-Object Collections.Generic.List[object]
$script:OriginalDocker = {
    param([string[]]$Arguments)
    $script:Recorded.Add(@($Arguments))
    return [pscustomobject]@{ exit_code = 0; timed_out = $false; stdout = '{}'; stderr = '' }
}

# Core-shaped create call (core builds: container create <options> IMAGE --container-gateway --port PORT):
$head = @('container','create','--pull=never','--name','nexus-unit-management',
    '--label','nexus.qualification.session=abc123','--network','nexus-unit-network',
    '--user','10001:10001','--cap-drop','ALL','--security-opt','no-new-privileges:true',
    '--pids-limit','128','--tmpfs','/tmp','--publish','127.0.0.1:18772:8766',
    '--mount','type=volume,source=nexus-unit-state,target=/var/lib/nexus')
$create = @($head) + @($pin,'--container-gateway','--port','18772')

# --- C1: head preservation + exact insertion ---
$script:Recorded.Clear()
$null = Invoke-NexusDocker $create
$rec = @($script:Recorded[0])
Add-Result 'C1_head_preserved' ((Same-Array @($rec[0..($head.Count-1)]) @($head))) 'head arguments byte-identical to input'
$tail = @($rec[($rec.Count-5)..($rec.Count-1)])
Add-Result 'C1_tail_inserted' (($tail[0] -ceq $pin) -and ($tail[1] -ceq '--container-gateway') -and
    ($tail[2] -ceq '--container-first-setup') -and ($tail[3] -ceq '--port') -and ($tail[4] -ceq '18772')) "tail=$($tail -join ' ')"
Add-Result 'C1_single_call' ($script:Recorded.Count -eq 1) "calls=$($script:Recorded.Count)"

# --- C2: non-create passthrough byte-identical ---
$probeCalls = @(
    @('container','inspect','nexus-unit-management','--format','{{json .}}'),
    @('container','start','a'*64),
    @('container','stop','--time','10','a'*64),
    @('volume','create','--label','nexus.qualification.session=abc123','nexus-unit-state'),
    @('network','create','--label','nexus.qualification.session=abc123','--subnet','10.20.30.16/28','nexus-unit-network'),
    @('context','inspect','desktop-linux','--format','{{json .Endpoints.docker.Host}}'),
    @('version','--format','{{json .Server}}'),
    @('image','inspect',$pin,'--format','{{json .}}')
)
$script:Recorded.Clear()
foreach ($call in $probeCalls) { $null = Invoke-NexusDocker $call }
$allIdentical = ($script:Recorded.Count -eq $probeCalls.Count)
for ($i = 0; $i -lt $probeCalls.Count -and $allIdentical; $i++) {
    if (-not (Same-Array @($script:Recorded[$i]) @($probeCalls[$i]))) {
        $allIdentical = $false
        Add-Result ("C2_passthrough_"+$i) $false "call $i altered: $($script:Recorded[$i] -join ' ')"
    }
}
Add-Result 'C2_noncreate_passthrough' $allIdentical 'all non-create call arrays byte-identical'

# --- C3: malformed tails refused with zero downstream calls ---
$badTails = @(
    @{ name = 'legacy_pin'; args = @($head) + @('sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f','--container-gateway','--port','18772') },
    @{ name = 'tag'; args = @($head) + @('nexus:latest','--container-gateway','--port','18772') },
    @{ name = 'missing_gateway'; args = @($head) + @($pin,'--port','18772') },
    @{ name = 'swapped_order'; args = @($head) + @($pin,'--container-first-setup','--container-gateway','--port','18772') },
    @{ name = 'short_port'; args = @($head) + @($pin,'--container-gateway','--port','80') },
    @{ name = 'injection_port'; args = @($head) + @($pin,'--container-gateway','--port','18772; calc') },
    @{ name = 'trailing_extra'; args = @($head) + @($pin,'--container-gateway','--port','18772','--extra') }
)
$allRefused = $true
foreach ($bad in $badTails) {
    $script:Recorded.Clear()
    $refused = $false
    try { $null = Invoke-NexusDocker $bad.args } catch { $refused = ($_.Exception.Message -match 'create_command_contract') }
    if (-not $refused -or $script:Recorded.Count -ne 0) {
        $allRefused = $false
        Add-Result ("C3_refuse_"+$bad.name) $false "refused=$refused downstream_calls=$($script:Recorded.Count)"
    }
}
Add-Result 'C3_malformed_tails_refused' $allRefused 'all malformed tails refused before downstream'

# --- C4: head content is inert (array passing, no shell evaluation) ---
$script:Recorded.Clear()
$evilHead = @('container','create','--name','nexus-unit-management',
    '--label','note=$(whoami) `id` "quoted"','--publish','127.0.0.1:18772:8766')
$evil = @($evilHead) + @($pin,'--container-gateway','--port','18772')
$null = Invoke-NexusDocker $evil
$rec = @($script:Recorded[0])
$labelIdx = [Array]::IndexOf($rec,'--label')
Add-Result 'C4_inert_head' (($rec[$labelIdx+1] -ceq 'note=$(whoami) `id` "quoted"')) "label recorded as: $($rec[$labelIdx+1])"

Write-Output ('holdout_probe2_passed: ' + $results.Count)
$results | ForEach-Object { '{0} :: {1}' -f $_.probe, $_.detail }