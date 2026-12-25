Option Explicit
Dim fso, sh, root, py, launcher
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
root = fso.GetParentFolderName(WScript.ScriptFullName)
py = root & "\.venv\Scripts\pythonw.exe"
launcher = root & "\launcher.pyw"
If Not fso.FileExists(py) Then
    MsgBox "pythonw.exe not found: " & py, 16, "AI Architector"
    WScript.Quit 1
End If
sh.CurrentDirectory = root
' window style 0 = hidden; False = do not wait for the program to finish
sh.Run Chr(34) & py & Chr(34) & " " & Chr(34) & launcher & Chr(34), 0, False