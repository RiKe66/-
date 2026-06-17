@echo off
cd /d "%~dp0"
py -m PyInstaller --noconfirm --onefile --windowed --name "QuickChatHotkeys" --icon "app_icon.ico" app.py
if errorlevel 1 python -m PyInstaller --noconfirm --onefile --windowed --name "QuickChatHotkeys" --icon "app_icon.ico" app.py
pause
