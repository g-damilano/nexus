#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
[void](New-Item -ItemType Directory -Path $Root)
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type -Path $Source -ReferencedAssemblies System.Windows.Forms,System.Drawing
# Explicit synthetic fixture only. Never connected to Docker/auth/clipboard.
$fixture=@'
using System;
using System.Text;
using System.Threading;
public static class Fixture {
 public static void Main(string[] args) {
  string mode=args[0];
  string token=new String('S',43);
  string expiry=DateTimeOffset.UtcNow.AddMinutes(5).ToUnixTimeMilliseconds().ToString();
  if(mode=="expired") expiry=DateTimeOffset.UtcNow.AddMinutes(-1).ToUnixTimeMilliseconds().ToString();
  if(mode=="future") expiry=DateTimeOffset.UtcNow.AddHours(2).ToUnixTimeMilliseconds().ToString();
  if(mode=="stdout_overflow") { while(true) Console.Write(new String('Q',128)); }
  if(mode=="stderr_overflow") { while(true) Console.Error.Write(new String('Q',128)); }
  if(mode=="bad_utf8") { Console.OpenStandardOutput().Write(new byte[]{255,254,255},0,3); return; }
  if(mode=="empty") return;
  if(mode=="wrong_length") token=new String('S',42);
  if(mode=="bad_character") token=new String('!',43);
  Console.Write(token+"\n"+expiry+"\n");
  if(mode=="timeout") { Console.Out.Flush(); Thread.Sleep(30000); }
  if(mode=="stderr") Console.Error.Write(token);
  if(mode=="exit") Environment.Exit(7);
 }
}
'@
$exe=Join-Path $Root 'synthetic-pipe-fixture.exe'
Add-Type -TypeDefinition $fixture -OutputAssembly $exe -OutputType ConsoleApplication
$results=New-Object Collections.Generic.List[object]
foreach($mode in @('valid','expired','future','stdout_overflow','stderr_overflow','bad_utf8',
    'empty','wrong_length','bad_character','timeout','stderr','exit')) {
    $watch=[Diagnostics.Stopwatch]::StartNew()
    $result=[NexusFirstAccessV1.PrivatePipe]::Run($exe,$mode,1500)
    try {
        if ($mode -eq 'valid') {
            if ($result.Code -cne 'code_read_private') { throw 'valid_fixture_refused' }
            if ($result.ToString() -cne 'code_read_private') { throw 'secret_bearing_result' }
        } elseif ($result.Code -ceq 'code_read_private') { throw 'invalid_fixture_accepted' }
        if ($watch.ElapsedMilliseconds -gt 12000) { throw 'unbounded_pipe_wait' }
        # No payload/token public field/property and no raw diagnostics.
        if (@($result.GetType().GetProperties() | Where-Object {$_.Name -notin @('Code','ExpiresMilliseconds')}).Count) {
            throw 'public_payload_property'
        }
        $results.Add([pscustomobject]@{case=$mode;code=$result.Code;pass=$true})
    } finally { $result.Dispose() }
}
$record=[pscustomobject]@{outcome='PASS';cases=$results.Count;results=$results.ToArray()
    docker_token_browser_clipboard_calls=0;scope='Real isolated synthetic anonymous child pipes; not app authentication'}
$json=$record | ConvertTo-Json -Depth 8
if ($json.Contains(('S'*43))) { throw 'synthetic_sentinel_leaked' }
[IO.File]::WriteAllText((Join-Path $Root 'result.json'),$json)
$json
