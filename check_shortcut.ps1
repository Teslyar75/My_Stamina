$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\Desktop\Star Typing.lnk")
Write-Host "Target: $($Shortcut.TargetPath)"
Write-Host "WorkingDir: $($Shortcut.WorkingDirectory)"
Write-Host "Description: $($Shortcut.Description)"