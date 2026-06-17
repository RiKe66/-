@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$shell=New-Object -ComObject WScript.Shell; $desktop=[Environment]::GetFolderPath('Desktop'); $shortcut=$shell.CreateShortcut((Join-Path $desktop '小键盘快捷聊天.lnk')); $shortcut.TargetPath=(Join-Path (Resolve-Path '.\dist').Path 'QuickChatHotkeys.exe'); $shortcut.WorkingDirectory=(Join-Path (Resolve-Path '.\dist').Path ''); $shortcut.IconLocation=$shortcut.TargetPath; $shortcut.Save()"
echo 已创建桌面快捷方式：小键盘快捷聊天
pause
