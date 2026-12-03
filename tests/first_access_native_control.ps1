#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Source,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') { throw 'sta_required' }
if (-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))) { throw 'g_test_root_required' }
if (Test-Path -LiteralPath $Root) { throw 'fresh_test_root_required' }
[void](New-Item -ItemType Directory -Path $Root)
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type -Path $Source -ReferencedAssemblies System.Windows.Forms,System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class OwnedControlMessages {
 [DllImport("user32.dll",CharSet=CharSet.Unicode)]
 public static extern IntPtr SendMessage(IntPtr h,int msg,IntPtr a,IntPtr b);
}
'@
$box=New-Object NexusFirstAccessV1.CodeBox
try {
    $box.Text='S'*43 # Synthetic non-auth code, never a real first-access secret.
    if (-not $box.ReadOnly -or $box.ShortcutsEnabled -or -not $box.UseSystemPasswordChar -or
        $box.ContextMenuStrip.Items.Count -ne 0) { throw 'native_control_defaults_unsafe' }
    # Handle belongs ONLY to this test. Each transfer is intercepted in our
    # WndProc before native base handling. Never read/write/clear the clipboard.
    $handle=$box.Handle
    foreach($msg in @(0x301,0x300,0x302,0x7b)) {
        if (-not $box.IsTransfer($msg)) { throw 'guard_not_installed' }
        [void][OwnedControlMessages]::SendMessage($handle,$msg,[IntPtr]::Zero,[IntPtr]::Zero)
    }
    if ($box.BlockedTransfers -ne 4 -or $box.Text.Length -ne 43) { throw 'native_transfer_not_blocked' }
    $method=$box.GetType().GetMethod('ProcessCmdKey',[Reflection.BindingFlags]'NonPublic,Instance')
    $keys=@(
        ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::C),
        ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::X),
        ([Windows.Forms.Keys]::Control -bor [Windows.Forms.Keys]::Insert),
        ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::Insert),
        ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::Delete),
        [Windows.Forms.Keys]::Apps,
        ([Windows.Forms.Keys]::Shift -bor [Windows.Forms.Keys]::F10))
    foreach($key in $keys) {
        $message=[Windows.Forms.Message]::Create($handle,0x100,[IntPtr]::Zero,[IntPtr]::Zero)
        if (-not $method.Invoke($box,[object[]]@($message,[Windows.Forms.Keys]$key))) {
            throw 'native_keyboard_transfer_not_blocked'
        }
    }
    $box.UseSystemPasswordChar=$false
    if ($box.UseSystemPasswordChar) { throw 'synthetic_reveal_failed' }
    $box.ClearCode()
    if ($box.Text.Length -ne 0 -or -not $box.UseSystemPasswordChar) { throw 'clear_or_remask_failed' }
    [pscustomobject]@{outcome='PASS';own_control_messages_blocked_before_base=4;key_routes_blocked_before_base=7
        readonly_mask_reveal_clear=$true;clipboard_api_calls=0
        scope='Hidden owned native control with synthetic non-auth code; not human/browser/DPI acceptance'} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Root 'result.json')
} finally { $box.Dispose() }
