#requires -Version 5.1
# Pure AST-extracted planning/binding controls; no entrypoint or Docker call.
param([string]$Core,[string]$Adapter,[string]$Root)
$ErrorActionPreference='Stop'
[void](New-Item -ItemType Directory -Path $Root -ErrorAction Stop)
function Load-Definition {
    param($Path,$Name)
    $tokens=$null;$errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)
    if($errors.Count){throw 'parse_failed'}
    $nodes=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $Name},$true))
    if($nodes.Count -ne 1){throw 'function_count'}
    [scriptblock]::Create($nodes[0].Extent.Text)
}
. (Load-Definition $Core 'Assert-NexusCandidate')
. (Load-Definition $Core 'Get-NexusLaunchPlan')
$script:OriginalPlan=${function:Get-NexusLaunchPlan}
. (Load-Definition $Adapter 'Assert-NexusComposeImageBinding')
$results=New-Object Collections.Generic.List[object]
function Check {param($Value)if(-not $Value){throw 'oracle_failed'}}
function Case {
    param($Name,[scriptblock]$Body,$Accept)
    $accepted=$true
    try {& $Body | Out-Null}catch{$accepted=$false}
    if($accepted -ne $Accept){throw "case_failed_$Name"}
    $results.Add([pscustomobject]@{name=$Name;status='PASS'})
}
$old='sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1'
$earlier='sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f'
$new='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
$wheel='302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33'
foreach($image in @($old,$earlier,$new)){
    Case ('plan_'+$results.Count) {
        $p=Get-NexusLaunchPlan $image 'nexus-binding' 'nexus-binding-state' '/var/lib/nexus' 18898
        Check ($p.outcome -ceq 'PLAN_ONLY' -and $p.image -ceq $image -and -not $p.launch_authorized)
    } $true
}
foreach($image in @($new.ToUpperInvariant(),($new+"`0"),($new+' '),'nexus:latest',('sha256:'+('a'*64)))){
    Case ('rejected_plan_'+$results.Count) {Check ((Get-NexusLaunchPlan $image 'nexus-binding' 'nexus-state' '/var/lib/nexus' 18898).code -ceq 'image_not_qualified')} $true
}
function Manifest {
    $members=[ordered]@{}
    1..95 | ForEach-Object {$members["member$_"]='synthetic'}
    [pscustomobject]@{image_id=$new;wheel_sha256=$wheel;package_sha256=[pscustomobject]$members}
}
Case 'exact_pair' {Assert-NexusComposeImageBinding (Manifest)} $true
foreach($mutation in @('old_image','old_wheel','missing_package','short_package','long_package','nul_image','nul_wheel')){
    Case $mutation {
        $m=Manifest
        switch($mutation){
            old_image {$m.image_id=$old}
            old_wheel {$m.wheel_sha256='19d8ad49f6133366844806b8ddc9f8299e27203a7244a781ad714c770deff952'}
            missing_package {$m.package_sha256=$null}
            short_package {$m.package_sha256.PSObject.Properties.Remove('member95')}
            long_package {$m.package_sha256 | Add-Member NoteProperty extra 'synthetic'}
            nul_image {$m.image_id+="`0"}
            nul_wheel {$m.wheel_sha256+="`0"}
        }
        Assert-NexusComposeImageBinding $m
    } $false
}
. (Load-Definition $Adapter 'Get-NexusLaunchPlan')
$script:BundleNetworkSubnet=''
$script:BundleManifest=[pscustomobject]@{image_id=$new}
Case 'compose_passes_actual_image' {
    Check ((Get-NexusLaunchPlan $new 'nexus-binding' 'nexus-state' '/var/lib/nexus' 18898).image -ceq $new)
} $true
$script:BundleManifest.image_id='sha256:'+('b'*64)
Case 'compose_cannot_translate_unknown_to_qualified' {
    Check ((Get-NexusLaunchPlan $script:BundleManifest.image_id 'nexus-binding' 'nexus-state' '/var/lib/nexus' 18898).code -ceq 'image_not_qualified')
} $true
$report=[ordered]@{status='PASS';passed=$results.Count;cases=$results;docker_calls=0}
[IO.File]::WriteAllText((Join-Path $Root 'results.json'),(($report|ConvertTo-Json -Depth 8)+"`n"),(New-Object Text.UTF8Encoding($false)))
$report | ConvertTo-Json -Depth 8
