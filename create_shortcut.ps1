$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\Star Typing.lnk")
$Shortcut.TargetPath = "D:\Star_Typing\Stamina.bat"
$Shortcut.WorkingDirectory = "D:\Star_Typing"
$Shortcut.Description = "Star Typing - тренажёр печати и изучения языков"
$Shortcut.Save()
Write-Host "Ярлык создан на рабочем столе"