' Token-free candidate entry only. No secret, clipboard, browser or disk export.
Option Explicit
Dim shell, files, root, runtime, environment, command
If WScript.Arguments.Count <> 1 Then WScript.Quit 1
Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
root = files.GetParentFolderName(WScript.ScriptFullName)
If LCase(Left(root, 3)) <> "g:\" Then WScript.Quit 1
runtime = files.BuildPath(root, "runtime")
If Not files.FolderExists(files.BuildPath(runtime, "temp")) Then WScript.Quit 1
If Not files.FolderExists(files.BuildPath(runtime, "local")) Then WScript.Quit 1
Set environment = shell.Environment("PROCESS")
environment("TEMP") = files.BuildPath(runtime, "temp")
environment("TMP") = files.BuildPath(runtime, "temp")
environment("LOCALAPPDATA") = files.BuildPath(runtime, "local")
environment("PSModuleAnalysisCachePath") = files.BuildPath(runtime, "module-cache")
command = Quote("C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe") & _
    " -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File " & _
    Quote(files.BuildPath(root, "FirstAccess.ps1")) & _
    " -OwnershipManifest " & Quote(WScript.Arguments(0))
' Wait for our child; hidden console, actual native dialog remains visible.
WScript.Quit shell.Run(command, 0, True)
Function Quote(value)
    If InStr(value, Chr(34)) > 0 Or InStr(value, vbCr) > 0 Or InStr(value, vbLf) > 0 Then WScript.Quit 1
    Quote = Chr(34) & value & Chr(34)
End Function
