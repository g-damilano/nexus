$ErrorActionPreference='Stop'
$base='G:/NexusQualification/integrate-ux-docker-v1'
function Load-Pure($path,$name) {
    $t=$null;$e=$null
    $a=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$t,[ref]$e)
    if($e.Count){throw 'parse_failed'}
    $f=@($a.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
    if($f.Count -ne 1){throw 'function_count'}
    [scriptblock]::Create($f[0].Extent.Text)
}
. (Load-Pure "$base/scripts/Start-NexusComposeCandidate.ps1" 'Assert-NexusComposeImageBinding')
$image='sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14'
$wheel='302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33'
$rows=New-Object Collections.Generic.List[object]
function Fixture {
    $p=[ordered]@{}
    1..95 | ForEach-Object {$p["x$_"]='synthetic'}
    [pscustomobject]@{image_id=$image;wheel_sha256=$wheel;package_sha256=[pscustomobject]$p}
}
function Test($name,$m,$expected) {
    $accepted=$true
    try{Assert-NexusComposeImageBinding $m}catch{$accepted=$false}
    if($accepted -ne $expected){throw "unexpected_$name"}
    $rows.Add([pscustomobject]@{name=$name;accepted=$accepted;status='PASS'})
}
$m=Fixture;$m.wheel_sha256=$wheel.ToUpperInvariant();Test uppercase_wheel $m $false
$m=Fixture;$m.wheel_sha256+=' ';Test trailing_space_wheel $m $false
$m=Fixture;$m.wheel_sha256=$null;Test null_wheel $m $false
$m=Fixture;$m.PSObject.Properties.Remove('wheel_sha256');Test absent_wheel $m $false
$m=Fixture;$m.image_id=$image.ToUpperInvariant();Test uppercase_image $m $false
$m=Fixture;$m.image_id=$null;Test null_image $m $false
$m=Fixture;$m.PSObject.Properties.Remove('image_id');Test absent_image $m $false
$m=Fixture;$m.image_id=@($image,'sha256:'+('a'*64));Test array_image $m $false
$m=Fixture;$m.wheel_sha256=@($wheel,'a'*64);Test array_wheel $m $false
$m=Fixture;$m.package_sha256=@(1..95);Test array_package $m $false
$m=Fixture;$m.package_sha256='x'*95;Test string_package $m $false
$m=Fixture;$m.image_id='sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1';$m.wheel_sha256='19d8ad49f6133366844806b8ddc9f8299e27203a7244a781ad714c770deff952';$m.package_sha256=$null;Test unchanged_legacy_guard_scope $m $true
$report=[ordered]@{status='PASS';count=$rows.Count;cases=$rows;docker_calls=0;scope='AST pure guard only; entrypoint never executed'}
$report | ConvertTo-Json -Depth 8 | Set-Content -Encoding UTF8 G:/NexusQualification/image95-binding-independent-v1/counterexamples.json
$report | ConvertTo-Json -Depth 8
