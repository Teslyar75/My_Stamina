Set WshShell = CreateObject("WScript.Shell")
Set shortcut = WshShell.CreateShortcut(WshShell.SpecialFolders("Desktop") & "\Star Typing.lnk")
shortcut.TargetPath = "D:\Star_Typing\Stamina.bat"
shortcut.WorkingDirectory = "D:\Star_Typing"
shortcut.Description = "Star Typing - тренажёр печати и изучения языков"
shortcut.Save
WScript.Echo "Ярлык создан на рабочем столе"