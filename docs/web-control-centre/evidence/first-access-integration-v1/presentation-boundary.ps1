#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Source,
      [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') { throw 'sta_required' }
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\')) -or (Test-Path -LiteralPath $Root)) {
    throw 'fresh_g_root_required'
}
[void](New-Item -ItemType Directory -Path $Root)
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type -Path $Source -ReferencedAssemblies System.Windows.Forms,System.Drawing
$fixture=@'
using System;
public static class PresentationFixture {
 public static void Main() {
  Console.Write(new String('S',43)+"\n"+
   DateTimeOffset.UtcNow.AddSeconds(2).ToUnixTimeMilliseconds()+"\n");
 }
}
'@
$exe=Join-Path $Root 'presentation-fixture.exe'
Add-Type -TypeDefinition $fixture -OutputAssembly $exe -OutputType ConsoleApplication
$box=New-Object NexusFirstAccessV1.CodeBox
$observations=New-Object Collections.Generic.List[object]
try {
    foreach($mode in @('expiry_after_read_before_present','disposed_before_present')) {
        $r=[NexusFirstAccessV1.PrivatePipe]::Run($exe,'',1500)
        try {
            if ($r.Code -cne 'code_read_private') { throw 'synthetic_fixture_not_read' }
            if ($mode -eq 'disposed_before_present') { $r.Dispose() }
            else {
                while ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() -le $r.ExpiresMilliseconds) {
                    Start-Sleep -Milliseconds 25
                }
            }
            $refused=$false
            try { $r.Present($box) } catch { $refused=$true }
            if (-not $refused -or $box.Text.Length -ne 0 -or -not $box.UseSystemPasswordChar) {
                throw 'stale_or_disposed_payload_presented'
            }
            $observations.Add([pscustomobject]@{case=$mode;refused=$refused;box_empty_masked=$true})
        } finally { $r.Dispose();$box.ClearCode() }
    }
    [pscustomobject]@{outcome='PASS';cases=2;results=$observations.ToArray()
        actual_token_Docker_browser_clipboard_calls=0
        scope='Exact frozen C# private-pipe/presentation boundary; own hidden CodeBox and synthetic child only'} |
        ConvertTo-Json -Depth 6
} finally { $box.ClearCode();$box.Dispose() }
