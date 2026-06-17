@echo off
cd /d "%~dp0"
where pyw >nul 2>nul
if not errorlevel 1 (
  start "" pyw "%~dp0app.py"
  exit /b
)

where pythonw >nul 2>nul
if not errorlevel 1 (
  start "" pythonw "%~dp0app.py"
  exit /b
)

py app.py
if errorlevel 1 python app.py
pause
