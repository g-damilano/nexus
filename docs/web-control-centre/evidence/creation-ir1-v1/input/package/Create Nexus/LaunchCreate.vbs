' Source-bound local candidate entry. No publisher/signature claim.
Option Explicit
Dim shell, files, root, runtime, env, command
If WScript.Arguments.Count <> 0 Then WScript.Quit 1
Set shell=CreateObject("WScript.Shell")
Set files=CreateObject("Scripting.FileSystemObject")
root=files.GetParentFolderName(WScript.ScriptFullName)
If LCase(Left(root,3))<>"g:\" Then WScript.Quit 1
runtime=files.BuildPath(root,"runtime")
If Not files.FolderExists(runtime) Then files.CreateFolder runtime
If Not files.FolderExists(files.BuildPath(runtime,"temp")) Then files.CreateFolder files.BuildPath(runtime,"temp")
If Not files.FolderExists(files.BuildPath(runtime,"local")) Then files.CreateFolder files.BuildPath(runtime,"local")
Set env=shell.Environment("PROCESS")
env("TEMP")=files.BuildPath(runtime,"temp")
env("TMP")=files.BuildPath(runtime,"temp")
env("LOCALAPPDATA")=files.BuildPath(runtime,"local")
env("PSModuleAnalysisCachePath")=files.BuildPath(runtime,"module-cache")
command=Quote("C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe") & _
 " -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File " & Quote(files.BuildPath(root,"CreateNexus.ps1"))
WScript.Quit shell.Run(command,0,True)
Function Quote(value)
 If InStr(value,Chr(34))>0 Or InStr(value,vbCr)>0 Or InStr(value,vbLf)>0 Then WScript.Quit 1
 Quote=Chr(34) & value & Chr(34)
End Function
