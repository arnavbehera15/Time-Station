Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

folder = fso.GetParentFolderName(WScript.ScriptFullName)
script = folder & "\pc_clock.py"
quote = Chr(34)
command = "cmd.exe /c python " & quote & script & quote & " COM3"

' Keep Python running. If it exits or crashes, restart it after 2 seconds.
Do
    shell.Run command, 0, True
    WScript.Sleep 2000
Loop
